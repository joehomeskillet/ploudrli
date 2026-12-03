from contextlib import nullcontext
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import pytest
from flask import Flask
from flask_login import LoginManager, UserMixin, login_user

from src import clinic
from src.clinic import opencloud_targets as nav
from src.clinic.opencloud_dav import DAV, OC, Resource, properties
from src.clinic.opencloud_transport import CloudError, path_parts
from src.clinic.routes_opencloud_targets import blueprint

ORIGIN = 'https://cloud.example'


@pytest.fixture
def signed(monkeypatch):
    app = Flask(__name__)
    app.secret_key = 'synthetic-navigation-tests'
    app.register_blueprint(blueprint)
    manager = LoginManager(app)

    @manager.user_loader
    def load(uid):
        user = UserMixin()
        user.id = uid
        return user

    cfg = SimpleNamespace(base_url=lambda: ORIGIN)
    monkeypatch.setattr(clinic, 'opencloud_settings', cfg, raising=False)
    with app.test_request_context():
        login_user(load('one'))
        yield cfg, load


def resource(path, *, fileid=None, rights='CK', collection=True):
    return Resource(path, fileid or path[-1], collection, rights, '', '')


def test_complete_drive_and_share_pages_and_bound_cursor(signed, monkeypatch):
    drives = [{'id':'my-home','name':'Persönlich','driveType':'personal'},
              {'id':'virtual','name':'Shares','driveType':'virtual'}]
    incoming = {'id':'share','name':'Fremdfreigabe','folder':{}}
    pages = {
        nav.DRIVES: {'value':drives, '@odata.nextLink':'?page=2'},
        nav.DRIVES+'?page=2': {'value':[{'id':'unavailable','name':'Weg'}, incoming]},
        nav.SHARES: {'value':[incoming], '@odata.nextLink':ORIGIN+nav.SHARES+'?page=2'},
        nav.SHARES+'?page=2': {'value':[{'id':'other','name':'Nur lesen'}, {'id':'file','name':'File','file':{}}]},
    }
    used = []

    class Graph:
        origin = ORIGIN

        def request(self, method, url):
            assert method == 'GET'
            used.append(url)
            return SimpleNamespace(json=lambda:pages[url.removeprefix(ORIGIN)])

    def dav(client, path):
        if path[-1] == 'unavailable':
            raise CloudError(403, 'TARGET_UNAVAILABLE', '')
        return resource(path, rights='' if path[-1]=='other' else 'CK'), []

    monkeypatch.setattr(nav, 'connect', lambda:nullcontext(Graph()))
    monkeypatch.setattr(nav, 'properties', dav)
    monkeypatch.setattr(nav, 'PAGE_SIZE', 2)
    page = nav.targets()
    last = nav.targets(page['cursor'])
    rows = page['items'] + last['items']
    assert last['cursor'] is None
    assert [(r['label'],r['canWrite']) for r in rows] == [
        ('Fremdfreigabe',True),('Nur lesen',False),('Persönlich',True)]
    assert len(used)==8
    cfg, load = signed
    handle = rows[0]['id']
    assert nav.folder_key(handle) == 'share'
    cfg.base_url = lambda:'https://other.example'
    with pytest.raises(CloudError):
        nav.folder_key(handle)
    cfg.base_url = lambda:ORIGIN
    login_user(load('two'))
    with pytest.raises(CloudError):
        nav.folder_key(handle)
    with pytest.raises(CloudError):
        nav.targets(page['cursor'])


@pytest.mark.parametrize('next_link', ['https://other.example/graph/v1beta1/me/drives',
                                     '/dav/spaces/target', ORIGIN+nav.DRIVES])
def test_graph_only_follows_pagination_on_its_own_endpoint(next_link):
    seen = []
    def get(method, url):
        seen.append(url)
        return SimpleNamespace(json=lambda:{'value':[], '@odata.nextLink':next_link})
    with pytest.raises(CloudError):
        list(nav._graph(SimpleNamespace(origin=ORIGIN,request=get), nav.DRIVES))
    assert seen == [ORIGIN+nav.DRIVES]


def test_folder_trail_and_paging_do_not_redirect_or_enumerate_files(signed, monkeypatch):
    path = ('dav','spaces','drive','00142','Bericht #1')
    trail = [['Klinik','root'], ['00142','case'], ['Bericht #1','folder']]
    handle = nav._folder('drive',trail)
    calls = []
    def dav(client, request_path, children=False):
        calls.append((request_path,children))
        return resource(path,fileid='folder',rights=''), [
            resource((*path,'Unterordner')), resource((*path,'Dokument.md'), collection=False)]
    monkeypatch.setattr(nav,'connect', lambda:nullcontext(object()))
    monkeypatch.setattr(nav,'properties',dav)
    result = nav.folders(handle)
    assert calls == [(path,True)]
    assert [r['label'] for r in result['trail']] == [t[0] for t in trail]
    assert [nav.folder_key(r['id']) for r in result['trail']] == [t[1] for t in trail]
    assert [r['label'] for r in result['items']] == ['Unterordner']
    assert not result['here']['canWrite'] and result['here']['reason']
    changed = nav._folder('drive',[*trail[:-1],['Bericht #1','old']])
    with pytest.raises(CloudError,match='Zielordner'):
        nav.folders(changed)
    with pytest.raises(CloudError):
        nav.folder_key('https://other.example/')


def test_dav_accepts_only_successful_properties_and_direct_children():
    root = ET.Element(DAV+'multistatus')
    def add(href, status, fileid):
        row = ET.SubElement(root,DAV+'response')
        ET.SubElement(row,DAV+'href').text = href
        item = ET.SubElement(row,DAV+'propstat')
        ET.SubElement(item,DAV+'status').text = 'HTTP/1.1 '+status
        prop = ET.SubElement(item,DAV+'prop')
        ET.SubElement(ET.SubElement(prop,DAV+'resourcetype'),DAV+'collection')
        ET.SubElement(prop,OC+'permissions').text = 'K'
        ET.SubElement(prop,OC+'fileid').text = fileid
    add('/dav/spaces/drive/','200 OK','root')
    add('/dav/spaces/drive/Gr%C3%BCn%20%23%201','200 OK','child')
    add('/dav/spaces/drive/unsichtbar','403 Forbidden','hidden')
    client = SimpleNamespace(origin=ORIGIN,request=lambda *a,**kw:SimpleNamespace(content=ET.tostring(root)))
    here, children = properties(client,('dav','spaces','drive'),children=True)
    assert not here.writable
    assert [r.path[-1] for r in children] == ['Grün # 1']
    add('/dav/spaces/other/a','200 OK','foreign')
    with pytest.raises(CloudError):
        properties(client,('dav','spaces','drive'),children=True)
    for href in ('//other.example/x','https://user@cloud.example/x','/dav/spaces/drive/%2F'):
        with pytest.raises(CloudError):
            path_parts(ORIGIN,href)
