"""Provision the dedicated reader only inside the owner-marked synthetic Keycloak realm."""
import argparse
import fcntl
import json
import os
import secrets
import stat

from configure_realm import Realm, SECRETS, master

CLIENT = 'ploudrli-directory-reader'
MARKER = 'ploudrli-test/directory-reader/v1'
SECRET_FILE = SECRETS / 'directory-client.secret'
POLICY = {
    'clientId': CLIENT, 'protocol':'openid-connect', 'enabled':True,
    'publicClient':False, 'bearerOnly':False, 'clientAuthenticatorType':'client-secret',
    'serviceAccountsEnabled':True, 'standardFlowEnabled':False, 'implicitFlowEnabled':False,
    'directAccessGrantsEnabled':False, 'fullScopeAllowed':False,
    'redirectUris':[], 'webOrigins':[],
}


def read_secret():
    fd = os.open(SECRET_FILE, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd) as stream:
        state = os.fstat(fd)
        if (not stat.S_ISREG(state.st_mode) or stat.S_IMODE(state.st_mode) != 0o600
                or state.st_uid != os.geteuid()):
            raise RuntimeError('Directory reader secret requires a private regular owner file (0600)')
        result = stream.read().strip()
    if len(result) < 32:
        raise RuntimeError('Invalid directory reader secret file')
    return result


def new_secret():
    try:
        fd = os.open(SECRET_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    except FileExistsError:
        return read_secret()
    with os.fdopen(fd, 'w') as stream:
        stream.write(secrets.token_urlsafe(48) + '\n')
    return read_secret()


def find_client(realm, client_id):
    matches = realm.call('GET','/clients',params={'clientId':client_id}).json()
    exact = [x for x in matches if x['clientId'] == client_id]
    if len(exact) > 1:
        raise RuntimeError('Ambiguous test client')
    return exact[0] if exact else None


def ensure_mapping(realm, path, management, role, apply, changes, label):
    mapping = realm.call('GET',path).json()
    assigned = mapping.get('clientMappings') or {}
    # Keycloak's default realm role is an automatic assignment on the service user.
    realm_roles = {r['name'] for r in (mapping.get('realmMappings') or [])}
    if realm_roles - {'default-roles-ploudrli-test'} or set(assigned) - {'realm-management'}:
        raise RuntimeError('Reader has unexpected role assignments; refusing to broaden or replace them')
    roles = {r['id'] for r in assigned.get('realm-management',{}).get('mappings',[])}
    if roles - {role['id']}:
        raise RuntimeError('Reader has unexpected realm-management permissions')
    if role['id'] not in roles:
        changes.append(label)
        if apply:
            realm.call('POST',f'{path}/clients/{management}',json=[role])


def configure(apply):
    changes = []
    with master() as privileged:
        realm = Realm(privileged,create=False)
        item = find_client(realm,CLIENT)
        if item is None:
            changes.append('create managed reader client')
            if not apply:
                return changes + ['assign view-users','scope view-users','enable kc-admin-api audience']
            realm.call('POST','/clients',json={**POLICY,'secret':new_secret(),
                       'attributes':{'infra.owner':MARKER},
                       'defaultClientScopes':['basic','roles'],'optionalClientScopes':[]})
            item = find_client(realm,CLIENT)
        cid = item['id']
        if item.get('attributes',{}).get('infra.owner') != MARKER:
            raise RuntimeError('Client name is occupied by another owner')
        if any(item.get(key) != value for key,value in POLICY.items()):
            raise RuntimeError('Managed client has unexpected configuration')
        if not SECRET_FILE.is_file():
            raise RuntimeError('Managed secret file missing; refusing automatic rotation')
        read_secret()
        management = find_client(realm,'realm-management')['id']
        role = realm.call('GET',f'/clients/{management}/roles/view-users').json()
        agent = realm.call('GET',f'/clients/{cid}/service-account-user').json()
        if agent['username'] != 'service-account-' + CLIENT:
            raise RuntimeError('Unexpected Keycloak service account')
        ensure_mapping(realm,'/users/'+agent['id']+'/role-mappings',management,role,apply,changes,'assign view-users')
        ensure_mapping(realm,f'/clients/{cid}/scope-mappings',management,role,apply,changes,'scope view-users')
        # 26.8 validates this realm-specific Admin REST audience before evaluating roles.
        defaults = {s['name'] for s in realm.call('GET',f'/clients/{cid}/default-client-scopes').json()}
        optional = realm.call('GET',f'/clients/{cid}/optional-client-scopes').json()
        # Keycloak attaches service_account when service accounts are enabled.
        if defaults - {'basic','roles','service_account','kc-admin-api'} or optional or not {'basic','roles'} <= defaults:
            raise RuntimeError('Reader client scope configuration has drifted')
        if 'kc-admin-api' not in defaults:
            scopes = realm.call('GET','/client-scopes').json()
            audience = next(s for s in scopes if s['name']=='kc-admin-api')
            changes.append('enable kc-admin-api audience')
            if apply:
                realm.call('PUT',f'/clients/{cid}/default-client-scopes/'+audience['id'])
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['dry-run','apply'])
    args = parser.parse_args()
    fd = os.open(SECRETS, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        changes = configure(args.mode=='apply')
        print(json.dumps({'client':CLIENT,'mode':args.mode,'changes':changes}))
    finally:
        os.close(fd)


if __name__=='__main__':
    main()
