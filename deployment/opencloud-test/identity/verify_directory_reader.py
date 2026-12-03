"""Read real synthetic directory groups, member pages and AD GUIDs with the read-only client."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

import jwt
import requests

from configure_realm import ADMIN_CA, ADMIN_ORIGIN, CA, ORIGIN, REALM, STATE
from directory_reader import CLIENT, read_secret

ISSUER = f'{ORIGIN}/realms/{REALM}'
BASE = f'{ORIGIN}/admin/realms/{REALM}'


def checked(session, method, url, expected=200, **kwargs):
    # The standalone admin probe uses the private listener and the token's public issuer.
    if url.startswith(BASE + '/'):
        url = ADMIN_ORIGIN + url[len(ORIGIN):]
        kwargs['verify'] = ADMIN_CA
    response = session.request(method,url,timeout=15,allow_redirects=False,**kwargs)
    if response.status_code != expected:
        raise RuntimeError(f'Expected {expected} for {method} {url}, received {response.status_code}')
    return response


def authenticate(session):
    response = checked(session,'POST',ISSUER+'/protocol/openid-connect/token',
                       auth=(CLIENT,read_secret()),data={'grant_type':'client_credentials'}).json()
    token = response['access_token']
    keys = checked(session,'GET',ISSUER+'/protocol/openid-connect/certs').json()['keys']
    kid = jwt.get_unverified_header(token)['kid']
    key = jwt.PyJWK(next(k for k in keys if k['kid']==kid))
    claims = jwt.decode(token,key.key,algorithms=['RS256'],audience=BASE,issuer=ISSUER)
    allowed = ['query-groups','query-users','view-users']
    resources = claims.get('resource_access',{})
    if (claims['azp'] != CLIENT or set(resources) != {'realm-management'}
            or sorted(resources['realm-management']['roles']) != allowed
            or claims.get('realm_access') or 'refresh_token' in response):
        raise RuntimeError('Unexpected reader token grants')
    session.headers['Authorization'] = 'Bearer ' + token
    return allowed


def pages(session, path, size=2, **params):
    found, ids = [], set()
    count = 0
    while True:
        rows = checked(session,'GET',BASE+path,params={**params,'first':len(found),'max':size}).json()
        count += 1
        if not isinstance(rows,list) or len(rows)>size:
            raise RuntimeError('Directory returned an invalid page')
        for row in rows:
            if not row.get('id') or row['id'] in ids:
                raise RuntimeError('Directory page repeated a record')
            ids.add(row['id'])
            found.append(row)
        if len(rows)<size:
            return found,count


def probe():
    sample = 'p-pflege'
    matrix = json.loads((STATE/'ad-matrix.json').read_text())
    ad = matrix['objects']
    if (sample not in ad['OC-Pflege']['members'] or 'OC-Pflege' not in ad['OC-Klinik']['members']
            or sample in ad['OC-Klinik']['members']):
        raise RuntimeError('Synthetic AD fixture is missing its indirect-only clinical membership')
    with requests.Session() as session:
        session.trust_env = False
        session.verify = CA
        roles = authenticate(session)
        groups, group_pages = pages(session,'/groups')
        by_name = {g['name']:g['id'] for g in groups}
        if len(by_name)!=len(groups) or group_pages < 2:
            raise RuntimeError('Expected unique group names and real pagination on this test fixture')
        again, _ = pages(session,'/groups',size=3)
        if by_name!={g['name']:g['id'] for g in again}:
            raise RuntimeError('Group identifiers changed across independent paginated reads')
        records, _ = pages(session,'/users',username=sample,exact='true')
        if len(records)!=1 or records[0]['username']!=sample:
            raise RuntimeError('Expected exactly the synthetic test person')
        uid = records[0]['id']
        person = checked(session,'GET',BASE+'/users/'+uid).json()
        if person.get('attributes',{}).get('LDAP_ID') != [ad[sample]['objectGUID']]:
            raise RuntimeError('The federated user no longer matches its stable AD objectGUID')
        active, membership_pages = pages(session,f'/users/{uid}/groups')
        effective = {g['id'] for g in active}
        for name in ('OC-Pflege','OC-Klinik'):
            gid = by_name[name]
            details = checked(session,'GET',BASE+'/groups/'+gid).json()
            if details['id']!=gid or details['name']!=name or gid not in effective:
                raise RuntimeError('Missing effective group membership')
            if any(details.get('access',{}).get(key) for key in ('manage','manageMembership')):
                raise RuntimeError('Reader unexpectedly has group management rights')
        clinical_members, member_pages = pages(session,f'/groups/{by_name["OC-Klinik"]}/members')
        if uid not in {r['id'] for r in clinical_members} or min(member_pages,membership_pages)<2:
            raise RuntimeError('Incomplete paged effective membership')
        denied = {}
        for endpoint in ('/components','/clients','/admin-events'):
            denied[endpoint] = checked(session,'GET',BASE+endpoint,403).status_code
        return {'utc':datetime.now(timezone.utc).isoformat(),'realm':REALM,'client':CLIENT,
                'signed_token_roles':roles,'group_ids':by_name,'page_size':2,'group_pages':group_pages,
                'stable_ids_second_page_size':3,'person':sample,'keycloak_user_id':uid,
                'ad_objectGUID':ad[sample]['objectGUID'],'membership_pages':membership_pages,
                'effective_group_names':sorted(g['name'] for g in active),
                'clinic_member_pages':member_pages,'effective_clinic_members':len(clinical_members),
                'indirect_clinic_membership_confirmed':True,'forbidden_admin_GET':denied}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path)
    args = parser.parse_args()
    data = json.dumps(probe(),indent=2)+'\n'
    if args.evidence:
        with args.evidence.open('x') as output:
            output.write(data)
    print(data,end='')
