from contextlib import nullcontext
from datetime import datetime, timezone
from hashlib import sha256

import pytest

from src.clinic import opencloud_upload as upload
from src.clinic.opencloud_dav import Resource
from src.clinic.opencloud_transport import CloudError, connection_error


class Response:
    def __init__(self, status=200, data=b'', headers=None):
        self.status_code = status
        self.content = data
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def iter_content(self, size):
        yield self.content


class DAV:
    origin = 'https://cloud.example'
    folder_path = ('dav', 'spaces', 'test')

    def __init__(self):
        self.methods = []
        self.data = None
        self.fail = None
        self.read_only = False
        self.identity = 'fileID'
        self.link = self.origin+'/f/fileID'

    def request(self, method, path, allowed=(200,), **kw):
        self.methods.append(method)
        if method == self.fail:
            raise connection_error()
        if method == 'LOCK':
            status = 200 if self.data is not None else 201
            if status==201:
                self.data = b''
            return Response(status, b'<d:prop xmlns:d="DAV:"><d:timeout>Second-60</d:timeout></d:prop>',
                            {'Lock-Token':'<urn:uuid:synthetic>'})
        if method == 'PUT':
            assert kw['headers']['If'] == '(<urn:uuid:synthetic>)'
            assert kw['headers']['If-Match'] == '"etag"'
            self.data = kw['data']
            return Response(204)
        if method == 'GET':
            return Response(200,self.data)
        if method == 'DELETE':
            assert kw['headers']['If'] == '(<urn:uuid:synthetic>)'
            assert kw['headers']['If-Match'] == '"etag"'
            assert self.data == b''
            self.data = None
            return Response(204)
        assert method=='UNLOCK'
        return Response(204)

    def folder(self, client, handle):
        return None, None, Resource(self.folder_path,'folder',True,
                                    '' if self.read_only else 'CK','',''), []

    def props(self, client, path):
        return Resource(path,self.identity,False,'W',self.link,'"etag"'), []


@pytest.fixture
def dav(monkeypatch):
    client = DAV()
    monkeypatch.setattr(upload,'connect',lambda:nullcontext(client))
    monkeypatch.setattr(upload,'resolve',client.folder)
    monkeypatch.setattr(upload,'properties',client.props)
    return client


def write(data, callback=lambda *_:None):
    return upload.save('signed','Test 00142.md',data,'text/markdown',on_reserved=callback)


def test_save_verify_and_conflict(dav):
    seen = []
    def remember(fid, until):
        assert dav.data == b''
        assert 0 < (until-datetime.now(timezone.utc)).total_seconds() <= 60
        seen.append(fid)
    result = write(b'# 00142',remember)
    assert result == {'file_id':'fileID','open_url':dav.origin+'/f/fileID'}
    assert seen == ['fileID']
    assert dav.methods == ['LOCK','PUT','GET','UNLOCK']
    sha = sha256(dav.data).hexdigest()
    dav.methods.clear()
    assert upload.check_saved('signed','Test 00142.md',sha,'other') is None
    assert dav.methods == []
    assert upload.check_saved('signed','Test 00142.md',sha,'fileID') == result
    assert dav.methods == ['GET']
    with pytest.raises(CloudError) as error:
        write(b'changed',remember)
    assert error.value.status == 409 and dav.methods[-2:] == ['LOCK','UNLOCK']
    assert dav.data == b'# 00142' and seen == ['fileID']


def test_source_recheck_raises_and_lock_always_releases(dav):
    def changed(*_):
        raise CloudError(409,'stale_document','neu')
    with pytest.raises(CloudError,match='neu'):
        write(b'test',changed)
    assert dav.methods == ['LOCK','GET','DELETE','UNLOCK'] and dav.data is None
    assert upload.check_saved('signed','name.md',sha256(b'').hexdigest(),'fileID') is None


def test_write_right_rechecked_after_reservation(dav, monkeypatch):
    seen = {'n': 0}
    original = dav.folder

    def folder(client, handle):
        seen['n'] += 1
        if seen['n'] == 2:
            dav.read_only = True
        return original(client, handle)

    monkeypatch.setattr(upload, 'resolve', folder)
    with pytest.raises(CloudError) as error:
        write(b'data')
    assert error.value.status == 403
    assert dav.methods == ['LOCK','GET','DELETE','UNLOCK'] and dav.data is None
    dav.methods.clear()
    with pytest.raises(CloudError) as error:
        write(b'data')
    assert error.value.status == 403 and dav.methods == []


@pytest.mark.parametrize('stage', ['LOCK','PUT','GET'])
def test_transport_error_after_write_is_unresolved_and_never_replayed(dav,stage):
    dav.fail = stage
    with pytest.raises(CloudError) as error:
        write(b'data')
    assert error.value.status == 202
    assert dav.methods.count(stage) == 1
    assert 'DELETE' not in dav.methods
    if stage == 'LOCK':
        assert dav.methods == ['LOCK']
    else:
        assert dav.methods[-1] == 'UNLOCK'


def test_unsafe_or_unconfirmed_private_link_never_becomes_a_receipt(dav):
    dav.link='https://other.example/f/fileID'
    with pytest.raises(CloudError) as error:
        write(b'data')
    assert error.value.status==202
    assert 'DELETE' not in dav.methods and dav.methods[-1]=='UNLOCK'
    dav.link=dav.origin+'/f/wrongID'
    assert upload.check_saved('signed','name.md',sha256(b'data').hexdigest(),'fileID') is None


def test_negotiated_shorter_lock_and_invalid_or_expired_lease(dav,monkeypatch):
    expired = datetime.now(timezone.utc)
    monkeypatch.setattr(upload,'_expiry',lambda *_:expired)
    with pytest.raises(CloudError) as error:
        write(b'test')
    assert error.value.status==202 and dav.methods==['LOCK','UNLOCK']


@pytest.mark.parametrize('name',['','..','note.','note.md ','a/b.md','a\\b.md','a\x00b','x'*252+'.mdx'])
def test_filename_rejected_before_remote_access(dav,name):
    with pytest.raises(CloudError) as error:
        upload.save('signed',name,b'test','text/markdown',on_reserved=lambda *_:None)
    assert error.value.status==400 and dav.methods==[]
