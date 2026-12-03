"""Exclusive create and read-only reconciliation against the configured OpenCloud."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import re

import requests

from src.clinic.opencloud_dav import DAV, parse_xml, properties
from src.clinic.opencloud_targets import resolve
from src.clinic.opencloud_transport import CloudError, connect, encode_path, path_parts


LOCK = (b'<d:lockinfo xmlns:d="DAV:"><d:lockscope><d:exclusive/></d:lockscope>'
        b'<d:locktype><d:write/></d:locktype></d:lockinfo>')
SECONDS = 120
EMPTY_SHA256 = sha256(b'').hexdigest()


def validate_filename(filename):
    if (not isinstance(filename, str) or not filename or filename != filename.strip()
            or filename.endswith('.') or filename in ('.', '..')
            or any(c in '<>:"/\\|?*' or ord(c) < 32 or ord(c) == 127
                   or 0xD800 <= ord(c) <= 0xDFFF for c in filename)
            or len(filename.encode('utf-8')) > 255):
        raise CloudError(400, 'INVALID_FILENAME', 'Bitte gib einen gültigen Dateinamen ein.')
    return filename


def _unknown():
    return CloudError(202, 'UPLOAD_UNCERTAIN', 'Das Ergebnis ist offen. Bitte prüfe den Status.')


def _conflict():
    return CloudError(409, 'NAME_CONFLICT', 'Der Dateiname ist bereits belegt.')


def _expiry(lock, started):
    try:
        lease = parse_xml(lock.content).findtext('.//' + DAV + 'timeout', '')
    except CloudError:
        raise _unknown() from None
    if lease.lower() == 'infinite':
        return started + timedelta(seconds=SECONDS)
    match = re.fullmatch(r'Second-(\d{1,10})', lease, re.IGNORECASE)
    if not match:
        raise _unknown()
    return started + timedelta(seconds=min(SECONDS, int(match[1])))


def _write_folder(client, folder_id):
    here = resolve(client, folder_id)[2]
    if not here.writable:
        raise CloudError(403, 'READ_ONLY', 'Du hast für diesen Ordner nur Leserechte.')
    return here


def _live(expiry):
    if datetime.now(timezone.utc) >= expiry:
        raise _unknown()


def _definite(status):
    return 400 <= status < 500


def _same_locked_file(found, reserved):
    etag = reserved.etag
    if (found.collection or not reserved.identity or found.identity != reserved.identity
            or not etag or found.etag != etag
            or any(ord(char) < 32 or ord(char) == 127 for char in etag)):
        return False
    return True


def _body_empty(response):
    try:
        for chunk in response.iter_content(65536):
            if chunk:
                return False
    except requests.RequestException:
        raise _unknown() from None
    return True


def _drop_new_empty(client, url, path, token, reserved, expiry):
    """Delete the empty file a 201 LOCK created. Any doubt leaves every byte in place."""
    _live(expiry)
    current, _ = properties(client, path)
    if not _same_locked_file(current, reserved):
        raise _unknown()
    with client.request('GET', url, (200, 412), headers={'If-Match': reserved.etag},
                        stream=True) as response:
        if response.status_code != 200 or not _body_empty(response):
            raise _unknown()
    current, _ = properties(client, path)
    if not _same_locked_file(current, reserved):
        raise _unknown()
    _live(expiry)
    client.request('DELETE', url, (204,), headers={
        'If': f'({token})', 'If-Match': reserved.etag})


def _verify(client, path, digest, remote_id):
    before, _ = properties(client, path)
    if before.collection or before.identity != remote_id:
        return None
    calculated = sha256()
    headers = {'If-Match': before.etag} if before.etag else {}
    with client.request('GET', encode_path(path), (200, 412), headers=headers, stream=True) as response:
        if response.status_code == 412:
            return None
        try:
            for chunk in response.iter_content(65536):
                calculated.update(chunk)
        except requests.RequestException:
            raise _unknown() from None
    after, _ = properties(client, path)
    if (after.collection or after.identity != remote_id or before.etag != after.etag
            or calculated.hexdigest() != digest):
        return None
    if path_parts(client.origin, after.private_link) != ('f', remote_id):
        return None
    return {'file_id': remote_id, 'open_url': client.origin + encode_path(('f', remote_id))}


def check_saved(folder_id, filename, expected_sha256, remote_id):
    validate_filename(filename)
    # A LOCK itself creates an empty file. After a lost response only non-empty
    # matching bytes distinguish a completed PUT from an empty reservation.
    if not remote_id or expected_sha256 == EMPTY_SHA256:
        return None
    with connect() as client:
        folder = resolve(client, folder_id)[2]
        return _verify(client, (*folder.path, filename), expected_sha256, remote_id)


def save(folder_id, filename, content, mime, *, on_reserved):
    validate_filename(filename)
    digest = sha256(content).hexdigest()
    with connect() as client:
        folder = _write_folder(client, folder_id)
        path = (*folder.path, filename)
        url = encode_path(path)
        try:
            started = datetime.now(timezone.utc)
            lock = client.request('LOCK', url, (200, 201), data=LOCK, headers={
                'Depth': '0', 'Timeout': f'Second-{SECONDS}', 'Content-Type': 'application/xml'})
        except CloudError as exc:
            if exc.status >= 500:
                raise _unknown() from None
            raise
        token = lock.headers.get('Lock-Token', '')
        if not re.fullmatch(r'<[A-Za-z][A-Za-z0-9+.-]*:[^<>\s()]+>', token):
            raise _conflict() if lock.status_code == 200 else _unknown()
        reserved = None
        expiry = None
        put_started = False
        try:
            if lock.status_code != 201:
                raise _conflict()
            try:
                reserved, _ = properties(client, path)
            except CloudError:
                raise _unknown() from None
            if reserved.collection:
                raise _unknown()
            expiry = _expiry(lock, started)
            _live(expiry)
            # Folder PROPFIND first. The source check is the last decision before PUT.
            _write_folder(client, folder_id)
            _live(expiry)
            on_reserved(reserved.identity, expiry)
            _live(expiry)
            headers = {'If': f'({token})', 'Content-Type': mime}
            if reserved.etag:
                headers['If-Match'] = reserved.etag
            # Entering PUT means bytes may already be remote. Later failures stay read-only.
            put_started = True
            try:
                client.request('PUT', url, (201, 204), data=content, headers=headers)
            except CloudError as exc:
                if exc.status >= 500:
                    raise _unknown() from None
                raise
            try:
                result = _verify(client, path, digest, reserved.identity)
            except CloudError:
                raise _unknown() from None
            if result is None:
                raise _unknown()
            return result
        except CloudError as exc:
            if (lock.status_code == 201 and not put_started and reserved is not None
                    and expiry is not None and _definite(exc.status)):
                try:
                    _drop_new_empty(client, url, path, token, reserved, expiry)
                except CloudError:
                    raise _unknown() from None
            raise
        finally:
            try:
                client.request('UNLOCK', url, (204,), headers={'Lock-Token': token})
            except CloudError:
                # The negotiated lock expires. An unlock error must not erase
                # the confirmed write, conflict or callback outcome.
                pass
