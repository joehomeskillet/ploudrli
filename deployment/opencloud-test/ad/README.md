# Samba AD test fixture

These tools require the local Ubuntu operator Python with `cryptography` and `ldap3`, Docker access, the running `samba-ad-test` container, and a mode-0700 secrets directory at `/var/lib/ploudrli-oc-test/secrets`. The target is checked against the local DC name and base DN. The exported source data and original credentials are not inputs.

Connect the test DC and consumers to the dedicated internal Docker network `ploudrli-oc-test-ldap`. Give only the DC the alias `dc01.int.suedhang.ch` and preserve its default gateway and original network. The pre-existing host port 1636 publishes the DC's internal port 636. The verification command connects through the host loopback mapping and checks the exact DNS SAN. Consumer containers must also verify LDAPS through that private alias. The root CA file is public. Mount it read-only in each consumer.

Run from the worktree root as the test operator. Execute each line separately.

```bash
rtk python3 deployment/opencloud-test/ad/seed.py dry-run
rtk python3 deployment/opencloud-test/ad/seed.py apply
rtk python3 deployment/opencloud-test/ad/seed.py dry-run
rtk python3 deployment/opencloud-test/ad/tls.py prepare
rtk python3 deployment/opencloud-test/ad/tls.py activate
rtk python3 deployment/opencloud-test/ad/verify.py
```

The seed transaction owns `OU=Ploudrli-OpenCloud-Test,DC=int,DC=suedhang,DC=ch` and objects with its ownership marker. The three child OUs are People, Services and Groups. The seed rejects foreign name collisions and extra membership. The additional synthetic users are ordinary domain users. Their persona categories describe test scenarios. Shared-space memberships are configured separately. Use this 33-persona seed when regenerating the live GUID matrix. A repeated dry-run must print `[]`. The protected runtime directory contains one password per account. The public-to-operators matrix contains synthetic names, DNs, membership and GUIDs. When comparing Graph, LDAP or Keycloak results, use the actual GUID bytes and each consumer's byte-order convention.

`tls.py prepare` publishes only the CA certificate to `/var/lib/ploudrli-oc-test/trust/ad-ca.crt`. The CA signing key exists in memory during generation. `activate` changes the test-DC certificate and briefly restarts that container. Its original TLS directory stays on the DC's persistent volume. The command reverts the certificate if the post-start handshake fails. The leaf is valid for 365 days. For renewal, reserve a maintenance window, prepare a new bundle and deploy its CA to the consumers before the switchover.

The two reader accounts have ordinary AD user privileges. The live probe checks ability to read all fixture objects, their direct memberships, and the absence of writable attributes on the other fixture users and groups. The OpenCloud administrator is a regular AD user and receives application-admin rights only in OpenCloud. Other users receive OpenCloud rights through separate space membership and sharing configuration.

## Directory diagnostics and read-only retirement inventory

The source export manifest describes 180 OUs, 1,243 groups and 849 users. The source users are anonymised. Group names are not anonymised. Keep the mapping file on its original jump host. The dedicated fixture contains four OUs, 33 persona users, three technical users, five fixture groups and two application groups. These counts describe different scopes.

The Samba DC runs on `samba-ad-test_default` and `ploudrli-oc-test-ldap`; the latter supplies the alias `dc01.int.suedhang.ch`. LAM is attached only to the former network and talks to `ldap://samba-ad:389`. The host serves its login page at `http://127.0.0.1:1080/lam/`. The live Docker configuration publishes TCP ports 1080, 1389 and 1636 on all host interfaces. Restrict remote access at the test-network boundary. Opening the LAM login page verifies HTTP availability; it does not verify an administrative login.

The test-DC schema identifies `objectGUID` as a single-valued octet string (2.5.5.10/4), `userAccountControl` as a single-valued integer (2.5.5.9/2), and `member` and `memberOf` as multivalued DNs (2.5.5.1/127). The single-valued Unicode attributes `sAMAccountName`, `userPrincipalName`, `displayName` and `mail` use 2.5.5.12/64. Binary GUID lookups use the 16 AD bytes. Microsoft-style displayed GUIDs use little-endian order for the first three fields.

`testparm` on the existing DC reports overlapping idmap ranges for `* (tdb)` and `INT (ad)`. This affects the Unix ID mapping configuration. Treat POSIX UID/GID handling as unverified. The LDAPS identity proof matches objectGUIDs directly and does not use idmap.

```bash
rtk python3 deployment/opencloud-test/ad/inventory.py --dry-run
```

The inventory binds as the LDAP reader and issues only exact base-scope searches. A row appears only when its expected child OU, CN, account name, object type, ownership marker and both representations of its stored GUID agree. Exit 2 means at least one matrix item did not match. Such items are omitted. The matrix does not contain OU GUIDs, so all four OUs are excluded. This command has no delete operation.

## Provision the test application groups

Use the live matrix produced by seed.py and the versioned clinical/services/SAHAG persona roster. For a legacy 33-persona receipt, the operator GUID comes from the current runtime `ad-matrix.json`. The operator
command uses the local management API of the named test DC. Dry-run checks all user
GUIDs, account names and ownership markers. Apply manages direct membership of two
global security groups and rejects unexpected members. Run these commands from the
worktree root. Use a separate evidence directory for each run to retain the original
creation receipt.

AP-Ploudrli contains 17 clinical personas and the single operator `oc-test-admin`.
The current seed GUID, exact account name, managed People OU, ownership marker and
enabled user record must agree before any group write. AP-OpenCloud contains 33
personas plus the same operator. Direct membership supplies the signed group claim
required by Ploudrli export. The existing OpenCloud-only realm grant is retained.
A reader account or any other unrecognised direct member aborts the transaction.

```bash
rtk python3 deployment/opencloud-test/ad/app_groups.py dry-run --accounts /var/lib/ploudrli-oc-test/ad-matrix.json --categories clinic-spec/planning/Ploudrli-Personagruppen.md
rtk python3 deployment/opencloud-test/ad/app_groups.py apply --accounts /var/lib/ploudrli-oc-test/ad-matrix.json --categories clinic-spec/planning/Ploudrli-Personagruppen.md --evidence-dir /var/lib/ploudrli-oc-test/evidence/appgroups-current
```

For a read-only receipt on a converged directory, use `dry-run --evidence-dir <fresh-path>` with the same inputs. A pending change prevents the attestation.

The JSON and Markdown receipts contain the two verified group GUIDs, observed
members, the excluded reader identity, and both idempotence checks.

## Targeted rollback

Keep the fixture running for acceptance. For an approved TLS rollback, stop OpenCloud and Keycloak test traffic first. Verify that `/var/lib/samba/private/tls.pre-ploudrli` exists in the test DC. Move the active `tls` directory to a new unique backup name, then move `tls.pre-ploudrli` to `tls`, restarting only `samba-ad-test`. Verify the certificate expected by the original clients and restore their previous trust configuration. The old leaf may lack a SAN.

For an approved fixture retirement, disable the synthetic accounts first, then remove the test applications' space assignments. Retain the dedicated OU, matrix, secrets and volumes until the owner approves their deletion. Do not reset or reimport the AD export.
