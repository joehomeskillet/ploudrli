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
        try:
            if lock.status_code == 200:
                raise _conflict()
            try:
                reserved, _ = properties(client, path)
            except CloudError:
                raise _unknown() from None
            if reserved.collection:
                raise _unknown()
            # Persist ownership before handing content to the transport. This
            # callback also revalidates the Ploudrli version and its source ACL.
            expiry = _expiry(lock, started)
            on_reserved(reserved.identity, expiry)
            _write_folder(client, folder_id)
            if datetime.now(timezone.utc) >= expiry:
                raise _unknown()
            headers = {'If': f'({token})', 'Content-Type': mime}
            if reserved.etag:
                headers['If-Match'] = reserved.etag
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
        finally:
            try:
                client.request('UNLOCK', url, (204,), headers={'Lock-Token': token})
            except CloudError:
                # The negotiated lock expires. An unlock error must not erase
                # the confirmed write, conflict or callback outcome.
                pass
