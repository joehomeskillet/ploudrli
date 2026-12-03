#!/bin/sh
set -eu
# Inject the directory credential only into the server process.
OC_LDAP_BIND_PASSWORD=$(cat /bootstrap/ldap-bind)
export OC_LDAP_BIND_PASSWORD
if [ ! -s /etc/opencloud/opencloud.yaml ]; then
    opencloud init --insecure=false --quiet
fi
exec opencloud server
