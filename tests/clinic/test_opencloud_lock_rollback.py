from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from hashlib import sha256

import pytest
import requests

from src.clinic import opencloud_upload as upload
from src.clinic.opencloud_dav import Resource
from src.clinic.opencloud_transport import CloudError, connection_error, encode_path


NAME = 'Test 00142.md'


class Response:
    def __init__(self, status=200, data=b'', headers=None):
        self.status_code = status
        self.content = data
        self.headers = headers or {}
        self.broken = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def iter_content(self, size):
        if self.broken:
            raise requests.ConnectionError('reset')
        yield self.content


class Remote:
    origin = 'https://cloud.example'
    folder_path = ('dav', 'spaces', 'test')

    def __init__(self):
        self.methods = []
        self.events = []
        self.data = None
        self.identity = 'fileID'
        self.etag = '"etag"'
        self.token = '<urn:uuid:synthetic>'
        self.link = self.origin + '/f/fileID'
        self.read_only = False
        self.readonly_at = None
        self.folder_calls = 0
        self.collection = False
        self.get_status = None
        self.get_error = None
        self.break_body = False
        self.delete_error = None
        self.delete_race = None
        self.delete_headers = None
        self.delete_path = None
        self.delete_count = 0
        self.deleted = False
        self.put_error = None
        self.put_writes = False
        self.put_headers = None
        self.on_prop = None
        self.prop_n = 0

    def request(self, method, path, allowed=(200,), **kw):
        self.methods.append(method)
        self.events.append(method)
        if method == 'LOCK':
            status = 200 if self.data is not None else 201
            if status == 201:
                self.data = b''
            body = b'<d:prop xmlns:d="DAV:"><d:timeout>Second-60</d:timeout></d:prop>'
            return Response(status, body, {'Lock-Token': self.token})
        if method == 'GET':
            if self.get_error:
                raise self.get_error
            response = Response(self.get_status or 200, b'' if self.data is None else self.data)
            response.broken = self.break_body
            return response
        if method == 'PUT':
            self.put_headers = kw.get('headers')
            if self.put_error:
                if self.put_writes:
                    self.data = kw['data']
                raise self.put_error
            self.data = kw['data']
            return Response(204)
        if method == 'DELETE':
            self.delete_count += 1
            self.delete_path = path
            self.delete_headers = dict(kw.get('headers') or {})
            if self.delete_error:
                raise self.delete_error
            if self.delete_race is not None:
                self.data = self.delete_race
                raise CloudError(409, 'NAME_CONFLICT', 'belegt')
            headers = self.delete_headers
            if headers.get('If') != f'({self.token})' or headers.get('If-Match') != self.etag:
                raise CloudError(409, 'NAME_CONFLICT', 'unguarded')
            self.data = None
            self.deleted = True
            return Response(204)
        if method == 'UNLOCK':
            return Response(204)
        raise AssertionError(method)

    def folder(self, client, handle):
        self.folder_calls += 1
        self.events.append('folder')
        if self.readonly_at == self.folder_calls:
            self.read_only = True
        perms = '' if self.read_only else 'CK'
        return None, None, Resource(self.folder_path, 'folder', True, perms, '', ''), []

    def props(self, client, path):
        self.prop_n += 1
        self.events.append('props')
        if self.on_prop:
            self.on_prop(self)
        return Resource(path, self.identity, self.collection, 'W', self.link, self.etag), []


@pytest.fixture
def remote(monkeypatch):
    client = Remote()
    monkeypatch.setattr(upload, 'connect', lambda: nullcontext(client))
    monkeypatch.setattr(upload, 'resolve', client.folder)
    monkeypatch.setattr(upload, 'properties', client.props)
    return client


def save(callback):
    return upload.save('signed', NAME, b'data', 'text/markdown', on_reserved=callback)


def reject(status, code):
    def callback(file_id, until):
        assert file_id == 'fileID'
        assert until > datetime.now(timezone.utc)
        raise CloudError(status, code, 'nein')
    return callback


@pytest.mark.parametrize('status, code', [(409, 'stale_document'), (403, 'source_forbidden')])
def test_stale_or_forbidden_source_leaves_no_file(remote, status, code):
    def callback(file_id, until):
        remote.events.append('source')
        assert file_id == 'fileID' and until > datetime.now(timezone.utc)
        assert remote.data == b'' and remote.folder_calls == 2 and remote.methods == ['LOCK']
        raise CloudError(status, code, 'nein')

    with pytest.raises(CloudError) as error:
        save(callback)
    assert error.value.status == status and error.value.code == code
    assert remote.deleted and remote.data is None and remote.delete_count == 1
    assert remote.delete_headers['If'] == '(<urn:uuid:synthetic>)'
    assert remote.delete_headers['If-Match'] == '"etag"'
    assert remote.delete_path == encode_path((*remote.folder_path, NAME))
    assert remote.events == [
        'folder', 'LOCK', 'props', 'folder', 'source', 'props', 'GET', 'props', 'DELETE', 'UNLOCK']


def test_readonly_folder_recheck_leaves_no_file(remote):
    remote.readonly_at = 2
    called = []
    with pytest.raises(CloudError) as error:
        save(lambda *args: called.append(args))
    assert error.value.status == 403 and error.value.code == 'READ_ONLY'
    assert called == [] and remote.deleted and remote.data is None
    assert remote.events.count('folder') == 2
    assert remote.events[-3:] == ['props', 'DELETE', 'UNLOCK']


def test_source_check_is_the_last_step_before_put(remote):
    def callback(file_id, until):
        remote.events.append('source')
        assert file_id == 'fileID' and until > datetime.now(timezone.utc)
        assert remote.data == b'' and remote.folder_calls == 2 and remote.methods == ['LOCK']

    result = save(callback)
    assert result == {'file_id': 'fileID', 'open_url': remote.origin + '/f/fileID'}
    assert remote.put_headers['If'] == '(<urn:uuid:synthetic>)'
    assert remote.put_headers['If-Match'] == '"etag"'
    assert remote.data == b'data' and remote.deleted is False
    assert remote.events == [
        'folder', 'LOCK', 'props', 'folder', 'source', 'PUT', 'props', 'GET', 'props', 'UNLOCK']


@pytest.mark.parametrize('at, marker, field', [
    (2, b'FOREIGN', 'identity'),
    (3, b'RACE', 'etag'),
])
def test_identity_or_etag_change_before_delete_keeps_bytes(remote, at, marker, field):
    def shift(client):
        if client.prop_n == at:
            if field == 'identity':
                client.identity = 'other'
            else:
                client.etag = '"moved"'
            client.data = marker

    remote.on_prop = shift
    with pytest.raises(CloudError) as error:
        save(reject(409, 'stale_document'))
    assert error.value.status == 202 and error.value.code == 'UPLOAD_UNCERTAIN'
    assert remote.data == marker and remote.deleted is False and remote.delete_count == 0


def test_nonempty_proof_is_not_deleted(remote):
    def fill(client):
        if client.prop_n == 2:
            client.data = b'BYTES'

    remote.on_prop = fill
    with pytest.raises(CloudError) as error:
        save(reject(409, 'stale_document'))
    assert error.value.status == 202
    assert remote.data == b'BYTES' and 'DELETE' not in remote.methods


@pytest.mark.parametrize('prepare', ['status', 'error', 'broken'])
def test_unreadable_body_is_not_deleted(remote, prepare):
    if prepare == 'status':
        remote.get_status = 412
    elif prepare == 'error':
        remote.get_error = connection_error()
    else:
        remote.break_body = True
    with pytest.raises(CloudError) as error:
        save(reject(403, 'source_forbidden'))
    assert error.value.status == 202 and remote.data == b'' and remote.delete_count == 0


def test_lost_delete_is_not_retried(remote):
    remote.delete_error = connection_error()
    with pytest.raises(CloudError) as error:
        save(reject(409, 'stale_document'))
    assert error.value.status == 202 and remote.delete_count == 1
    assert remote.data == b'' and remote.deleted is False


def test_conditional_delete_rejection_keeps_the_new_bytes(remote):
    remote.delete_race = b'LATE'
    with pytest.raises(CloudError) as error:
        save(reject(409, 'stale_document'))
    assert error.value.status == 202 and remote.data == b'LATE' and remote.delete_count == 1


def test_expired_lock_is_not_deleted(remote, monkeypatch):
    state = {'now': datetime(2026, 1, 1, tzinfo=timezone.utc)}

    class Clock:
        def now(self, tz=None):
            return state['now']

    monkeypatch.setattr(upload, 'datetime', Clock())

    def callback(file_id, until):
        assert file_id == 'fileID'
        state['now'] = state['now'] + timedelta(seconds=61)
        raise CloudError(409, 'stale_document', 'neu')

    with pytest.raises(CloudError) as error:
        save(callback)
    assert error.value.status == 202 and remote.data == b'' and remote.delete_count == 0


@pytest.mark.parametrize('etag', ['', '"bad\r\nX: y"'])
def test_unguarded_etag_keeps_the_file(remote, etag):
    remote.etag = etag
    with pytest.raises(CloudError) as error:
        save(reject(409, 'stale_document'))
    assert error.value.status == 202 and remote.data == b'' and remote.delete_count == 0


def test_collection_and_bad_token_delete_nothing(remote):
    def forbidden(*_args):
        raise AssertionError('called')

    remote.collection = True
    with pytest.raises(CloudError) as error:
        save(forbidden)
    assert error.value.status == 202 and remote.data == b'' and remote.methods == ['LOCK', 'UNLOCK']

    remote.collection = False
    remote.token = 'nope'
    remote.data = None
    remote.methods.clear()
    with pytest.raises(CloudError) as error:
        save(forbidden)
    assert error.value.status == 202 and remote.data == b'' and remote.methods == ['LOCK']
    assert remote.delete_count == 0


@pytest.mark.parametrize('preset', [b'kept', b''])
def test_existing_resource_is_never_deleted(remote, preset):
    remote.data = preset
    called = []

    def callback(*args):
        called.append(args)
        raise CloudError(409, 'stale_document', 'neu')

    with pytest.raises(CloudError) as error:
        save(callback)
    assert error.value.status == 409 and error.value.code == 'NAME_CONFLICT'
    assert called == [] and remote.data == preset and remote.methods == ['LOCK', 'UNLOCK']


@pytest.mark.parametrize('failure, status', [
    (CloudError(409, 'NAME_CONFLICT', 'belegt'), 409),
    (connection_error(), 202),
])
def test_put_outcome_is_not_deleted(remote, failure, status):
    remote.put_error = failure
    remote.put_writes = True
    with pytest.raises(CloudError) as error:
        save(lambda *_: None)
    assert error.value.status == status and remote.data == b'data'
    assert remote.deleted is False and remote.methods[-1] == 'UNLOCK'
    assert 'DELETE' not in remote.methods


def test_reconciliation_after_uncertain_put_is_read_only(remote):
    remote.put_error = connection_error()
    remote.put_writes = True
    with pytest.raises(CloudError):
        save(lambda *_: None)
    remote.methods.clear()
    found = upload.check_saved('signed', NAME, sha256(b'data').hexdigest(), 'fileID')
    assert found == {'file_id': 'fileID', 'open_url': remote.origin + '/f/fileID'}
    assert remote.methods == ['GET'] and remote.deleted is False


def test_unexpected_errors_do_not_delete(remote):
    def crash(*_args):
        raise RuntimeError('boom')

    with pytest.raises(RuntimeError, match='boom'):
        save(crash)
    assert remote.data == b'' and remote.deleted is False and remote.methods[-1] == 'UNLOCK'
    remote.data = None
    remote.methods.clear()

    def offline(*_args):
        raise CloudError(503, 'CLOUD_OFFLINE', 'weg')

    with pytest.raises(CloudError) as error:
        save(offline)
    assert error.value.status == 503 and remote.data == b'' and 'DELETE' not in remote.methods
