"""List and resolve OpenCloud destinations under the current user's DAV identity."""
from urllib.parse import urljoin

from flask import current_app
from flask_login import current_user
from itsdangerous import BadData, URLSafeSerializer

from src.clinic.opencloud_dav import properties
from src.clinic.opencloud_transport import (
    CloudError, connect, denied, invalid_response, local_url, path_parts, segment,
)

DRIVES = '/graph/v1beta1/me/drives'
SHARES = '/graph/v1beta1/me/drive/sharedWithMe'
PAGE_SIZE = 50
READ_ONLY = 'Du kannst diesen Ordner lesen, aber hier keine Datei speichern.'


def _serializer(purpose):
    from src.clinic import opencloud_settings
    if not current_user.is_authenticated:
        raise CloudError(401, 'LOGIN_REQUIRED', 'Melde dich bei Ploudrli an.')
    # Each purpose, instance and local identity has a distinct signing namespace.
    salt = f'opencloud/1/{purpose}/{opencloud_settings.base_url()}/{current_user.id}'
    return URLSafeSerializer(current_app.secret_key, salt=salt)


def _load(purpose, value):
    if isinstance(value, str) and value:
        try:
            return _serializer(purpose).loads(value)
        except BadData:
            pass
    raise CloudError(400, 'INVALID_TARGET', 'Bitte wähle den Zielordner erneut aus.')


def _folder(mount, trail):
    return _serializer('folder').dumps([mount, trail])


def folder_key(folder_id):
    """A different navigation path to the same DAV identity returns the same key."""
    _, trail = _load('folder', folder_id)
    return trail[-1][1]


def resolve(client, folder_id, *, children=False):
    mount, trail = _load('folder', folder_id)
    path = ('dav', 'spaces', mount, *(name for name, _ in trail[1:]))
    here, items = properties(client, path, children=children)
    if not here.collection or here.identity != trail[-1][1]:
        raise denied()
    return mount, trail, here, items


def _graph(client, endpoint):
    url = client.origin + endpoint
    visited = set()
    while url:
        parsed = local_url(client.origin, url)
        if parsed.path != endpoint or url in visited:
            raise invalid_response()
        visited.add(url)
        try:
            page = client.request('GET', url).json()
        except ValueError:
            raise invalid_response() from None
        if not isinstance(page, dict) or not isinstance(page.get('value', []), list):
            raise invalid_response()
        for row in page.get('value', []):
            if not isinstance(row, dict):
                raise invalid_response()
            yield row
        link = page.get('@odata.nextLink')
        if link is not None and (not isinstance(link, str) or not link.strip()):
            raise invalid_response()
        url = urljoin(url, link) if link else None


def _roots(client):
    seen_mounts, seen_resources = set(), set()
    for endpoint in (DRIVES, SHARES):
        for row in _graph(client, endpoint):
            kind = row.get('driveType', 'mountpoint')
            if kind == 'virtual' or (endpoint == SHARES and 'file' in row):
                continue
            label = row.get('name')
            if not isinstance(label, str) or not label:
                raise invalid_response()
            advertised = (row.get('root') or {}).get('webDavUrl')
            if advertised:
                path = path_parts(client.origin, advertised)
                if len(path) != 3 or path[:2] != ('dav', 'spaces'):
                    raise invalid_response()
                mount = path[2]
            else:
                mount = segment(row.get('id'))
                path = ('dav', 'spaces', mount)
            if mount in seen_mounts:
                continue
            seen_mounts.add(mount)
            try:
                resource, _ = properties(client, path)
            except CloudError as exc:
                if exc.code == 'TARGET_UNAVAILABLE':
                    continue
                raise
            if not resource.collection or resource.identity in seen_resources:
                continue
            seen_resources.add(resource.identity)
            yield {'id': _folder(mount, [[label, resource.identity]]), 'label': label,
                   'kind': kind, 'canWrite': resource.writable}


def _page(items, scope, cursor):
    # Resume after the last observed label + id, even if earlier entries disappear.
    def key(row):
        return (row['label'].casefold(), row['label'], row['id'])
    after = None
    if cursor is not None:
        owner, last = _load('cursor', cursor)
        if owner != scope:
            raise CloudError(400, 'INVALID_CURSOR', 'Bitte lade den Ordner erneut.')
        after = tuple(last)
    rows = sorted((row for row in items if after is None or key(row) > after), key=key)
    result = rows[:PAGE_SIZE]
    following = None
    if len(rows) > PAGE_SIZE:
        following = _serializer('cursor').dumps([scope, key(result[-1])])
    return result, following


def targets(cursor=None):
    with connect() as client:
        items, cursor = _page(_roots(client), 'targets', cursor)
    return {'items': items, 'cursor': cursor}


def folders(parent, cursor=None):
    with connect() as client:
        mount, trail, here, entries = resolve(client, parent, children=True)
    crumbs = [{'id': _folder(mount, trail[:i]), 'label': trail[i-1][0]}
              for i in range(1, len(trail)+1)]
    children = ({'label': item.path[-1], 'canWrite': item.writable,
                 'id': _folder(mount, [*trail, [item.path[-1], item.identity]])}
                for item in entries if item.collection)
    items, cursor = _page(children, parent, cursor)
    return {'here': {**crumbs[-1], 'canWrite': here.writable,
                     'reason': None if here.writable else READ_ONLY},
            'trail': crumbs, 'items': items, 'cursor': cursor}
