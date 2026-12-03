"""DAV multistatus handling for one exact resource or its immediate children."""
from dataclasses import dataclass
from xml.etree import ElementTree

from src.clinic.opencloud_transport import denied, encode_path, invalid_response, path_parts, segment


DAV = '{DAV:}'
OC = '{http://owncloud.org/ns}'
PROPERTIES = (b'<d:propfind xmlns:d="DAV:" xmlns:o="http://owncloud.org/ns"><d:prop>'
              b'<d:resourcetype/><d:getetag/><o:fileid/><o:permissions/><o:privatelink/>'
              b'</d:prop></d:propfind>')


class _NoDoctype(ElementTree.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise invalid_response()


def parse_xml(body):
    try:
        return ElementTree.fromstring(body, parser=ElementTree.XMLParser(target=_NoDoctype()))
    except ElementTree.ParseError:
        raise invalid_response() from None


@dataclass(frozen=True)
class Resource:
    path: tuple
    identity: str
    collection: bool
    permissions: str
    private_link: str
    etag: str

    @property
    def writable(self):
        return self.collection and 'C' in self.permissions


def properties(client, path, *, children=False):
    response = client.request('PROPFIND', encode_path(path), (207,),
                              headers={'Depth': '1' if children else '0', 'Content-Type': 'application/xml'},
                              data=PROPERTIES)
    multistatus = parse_xml(response.content)
    if multistatus.tag != DAV + 'multistatus':
        raise invalid_response()
    entries = {}
    for row in multistatus.findall(DAV + 'response'):
        actual = path_parts(client.origin, row.findtext(DAV + 'href'))
        if actual != path and (not children or actual[:-1] != path):
            raise invalid_response()
        props = {}
        for payload in row.findall(DAV + 'propstat'):
            code = payload.findtext(DAV + 'status', '').split()
            node = payload.find(DAV + 'prop')
            if len(code) >= 2 and code[1] == '200' and node is not None:
                props.update({child.tag: child for child in node})
        if DAV + 'resourcetype' not in props or OC + 'fileid' not in props:
            continue
        def value(key):
            return (props[key].text or '') if key in props else ''
        if actual in entries:
            raise invalid_response()
        entries[actual] = Resource(actual, segment(value(OC+'fileid')),
                                   props[DAV+'resourcetype'].find(DAV+'collection') is not None,
                                   value(OC+'permissions'), value(OC+'privatelink'), value(DAV+'getetag'))
    if path not in entries:
        raise denied()
    return entries.pop(path), list(entries.values())
