# Keycloak für die Südhang-Testbasis

Der öffentliche Issuer ist `https://keycloak.joelduss.xyz/realms/ploudrli-test`. Caddy veröffentlicht den Test-Realm und seine Anmelderessourcen. Der private Admin-Endpunkt ist `https://192.168.1.216:19443`. Der Container-Port ist an Loopback gebunden. PostgreSQL nutzt ein privates Netz und ein eigenes persistentes Volume. Keycloak liest die People- und Groups-Teilbäume der Test-OU.

## Start

[OpenCloud-Anmeldung öffnen](https://opelcoud.joelduss.xyz/login). Der Browser folgt der Weiterleitung auf `keycloak.joelduss.xyz` und verwendet seine normalen Zertifikatsprüfungen.

Der Test-DC muss unter `dc01.int.suedhang.ch` auf dem dedizierten Docker-Netz `ploudrli-oc-test-ldap` erreichbar sein. Die AD-Einrichtung liefert die lesende Bind-Identität, Persona-Passwörter und `/var/lib/ploudrli-oc-test/trust/ad-ca.crt`. Die privaten Administrationswerkzeuge auf dem Testhost verwenden zusätzlich `trust/keycloak-ca.crt` für den internen Caddy-Endpunkt. Der persönliche Login verwendet eine öffentliche Zertifikatskette.

Der Ploudrli-Backendprozess benötigt einen privaten Weg zum Caddy-Listener für die Directory-API. Der isolierte QA-Dienst bindet eine eigene Hosts-Datei mit `127.0.0.1 keycloak.joelduss.xyz` ein (systemd `BindReadOnlyPaths=/var/lib/ploudrli-oc-test/qa-hosts:/etc/hosts`). Container auf demselben Testhost können `keycloak.joelduss.xyz:host-gateway` verwenden, wie im OpenCloud-Compose. Browser und der übrige Host lösen den Namen über öffentliches DNS auf. Das TLS-Zertifikat gilt auf beiden Wegen.

Aus diesem Verzeichnis, jeweils als eigener Aufruf auf dem Testhost:

```sh
rtk python3 start.py
rtk python3 caddy_route.py opencloud
rtk python3 check_access.py
rtk python3 probe.py p-pflege --graph --check-audience-denial
rtk python3 probe.py p-assistenzaerztin --app-access --graph --check-audience-denial
rtk python3 verify_people.py
rtk python3 check_web.py p-pflege
rtk python3 check_web.py p-pflege --open-fixture
```

`start.py` prüft Compose, startet die zwei Container und gleicht den eigenen Realm ab. Bestehende Secrets werden beibehalten. Nach Austausch einer CA Keycloak neu starten, damit Java seinen Truststore neu einliest. DNS und LDAP des Produktivnetzes werden nicht verwendet. Die zugehörigen Test-Spaces und Dateien richtet das OpenCloud-Paket ein.

Die Programme verwenden System-Python mit `requests`, `beautifulsoup4`, `PyJWT[crypto]` und `playwright`. Der Browsertest verwendet System-Chromium mit einem frischen Profil und öffentlichem TLS-Vertrauen. `check_access.py` prüft das TLS-Vertrauen vom Host, im echten Ploudrli-Staging-Container mit den öffentlichen Vertrauensankern und in Chromium.

Für die Messung des Rechteentzugs während eines Testfensters `rtk python3 check_revocation.py` ausführen. Sie entfernt vorübergehend die direkte Ambulanz-Mitgliedschaft von `p-chefarzt` und sperrt das Konto kurz. Beide Schritte stellen den Ausgangszustand wieder her. Nach einer Unterbrechung den AD-Status und die Mitgliedschaft prüfen, bevor andere Tests mit diesem Konto beginnen.

## Clients und Geheimnisse

- `web` ist der öffentliche OpenCloud-Client. `ploudrli-infra-probe` dient ausschliesslich dem synthetischen Test über interaktives OIDC mit PKCE und Loopback-Callback.
- `ploudrli` ist ein eigener vertraulicher Client. Die vorgesehenen Callback-Pfade stehen in `configure_realm.py`. Die Benutzeroberfläche für diesen Client ist ein separates Produkt-WP.
- Für OpenCloud fordert dieser Client den optionalen Scope `opencloud-api` an. Die Probe prüft auch, dass OpenCloud ein normales Ploudrli-Token ohne die Audience zurückweist. Der Browserclient `web` bekommt die Audience standardmässig.
- Die Root-only-Dateien liegen in `/var/lib/ploudrli-oc-test/secrets`. `identity.env` enthält die dedizierten PostgreSQL- und Keycloak-Bootstrap-Secrets. `ploudrli-client.secret` gehört zum vertraulichen Client. `personas/<sAM>.password` gehört jeweils zu genau einem synthetischen AD-Konto. Keine Passwörter in URLs, Terminalausgaben oder Prüfberichte übernehmen.
- Die Einrichtung des OpenCloud-Adminbenutzers ist auf `oc-test-admin` aus dem föderierten Testbereich begrenzt. Alle Personas erhalten die Standardrolle. Das Admin-API des Realm und der Betrieb der PostgreSQL-Datenbank bleiben separat.
- `caddy_route.py` vergleicht die aktive Caddy-Konfiguration mit der Datei, validiert die Änderung und lädt den vorhandenen Dienst neu. Ein fremdes Fragment oder Konfigurationsdrift bricht den Vorgang ab.

## Gezielter Rückbau

Vorgesehen für einen späteren, ausdrücklich beauftragten Rückbau. Für weitere Abnahmen bleiben die Instanzen gestartet. Zuerst die verwalteten Testablagen und AD-Objekte mit den jeweiligen Dry-Runs inventarisieren. Für den Identity-Stack nur aus diesem Verzeichnis:

```sh
rtk python3 caddy_route.py opencloud --remove
rtk python3 caddy_route.py public-identity --remove
rtk python3 caddy_route.py identity --remove
rtk docker compose --env-file /var/lib/ploudrli-oc-test/secrets/identity.env down
```

Dies erhält das PostgreSQL-Volume. Die Löschung von Volumes, CA-Material und Konten ist ein gesonderter Schritt anhand des Inventars. Weder globale Caddy-Konfigurationen noch fremde Docker-Netze zurücksetzen.

Mit `--app-access` prüft die Probe den vertraulichen Client `ploudrli` mit dessen Verbindungs-Callback, PKCE und dem optionalen Scope `opencloud-api`. Keycloak stellt ein personenbezogenes Token aus. OpenCloud muss zur AD-GUID die passende Graph-Identität liefern und bei einem normalen Ploudrli-Login ohne diesen Scope den Zugriff verweigern. Diese Prüfung ruft die HTTP-Endpunkte der Identitätsdienste auf. Die Anmeldung im Ploudrli-Webclient wird im Produkt-WP separat abgenommen.

## AD-Gruppen am Client prüfen

| Testclient | Zulassung | Nachweis |
| --- | --- | --- |
| `ploudrli`, Anmeldung und optionaler OpenCloud-Scope | `AP-Ploudrli` | 17 klinische Personas und das einzeln geprüfte Testkonto `oc-test-admin` erhalten den Gruppenclaim durch ihre direkte AD-Mitgliedschaft. Frische Anmeldung und bestehende SSO prüfen denselben Zugang. |
| `web`, `ploudrli-infra-probe` | `AP-OpenCloud` | 33 Personas und dasselbe geprüfte technische Testkonto sind direkte AD-Mitglieder. Der signierte Gruppenclaim `AP-OpenCloud` erlaubt die persönliche Exportverbindung in Ploudrli. Die bestehende OpenCloud-Einzelzuweisung und Betreiberrolle bleiben erhalten. |

Die Ploudrli-Identität des technischen Betreibers ist das gebundene Konto `qa-oidc-oc-test-admin` mit normaler Autorenrolle. Die Anmeldung erfolgt über den Identitätsdienst. Lokales Passwortlogin und Ploudrli-Administrationsrechte sind deaktiviert. Die Betreiberrolle in OpenCloud gilt nur in OpenCloud. Die Parameter `--expect-ploudrli 17` und `--expect-cloud 33` zählen Personas. Der Prüfer durchläuft alle 34 Konten je einmal, vergleicht die Betreiber-GUID mit der aktuellen Seed-Matrix und prüft beim Export den signierten OpenCloud-Gruppenclaim und den persönlichen Graph-Zugriff.

Keycloak 26.8.2 übernimmt die Anmeldeausführungen des lokalen Standardflows einschliesslich SSO-Cookie und zweitem Faktor in einen erforderlichen Unterflow. Anschliessend wertet er in demselben Clientflow die aus der AD-Gruppe geerbte Rolle aus. Bei fehlender Rolle greift der explizite Deny-Authenticator. Die Zuordnung wirkt vor Ausgabe des Autorisierungscodes. Die OpenCloud-Space-Rechte bleiben beim jeweiligen Space. Der Realm verwendet für seine übrigen Clients den bisherigen Standardflow. [Keycloak Server Administration Guide](https://www.keycloak.org/docs/26.8.2/server_admin/)

Normale Refresh-Grants funktionieren am Token-Endpunkt. Die Online-Clientsitzung dauert maximal 900 Sekunden ab ihrer Erstellung. Ein Gruppenentzug kann während einer laufenden Clientsitzung daher verzögert wirksam werden. Zugangs-Tokens haben eine Laufzeit von höchstens 300 Sekunden. Jede neue Autorisierung prüft die aktuelle Gruppenmitgliedschaft, auch mit bestehendem Realm-Cookie. Bei abgelaufener Clientsitzung muss der spätere Ploudrli-Backendclient erneut den Authorization-Code-Flow starten. Ein vorhandenes, zulässiges Browser-SSO kann die erneute Passworteingabe ersparen. Die drei Clients erhalten keinen `offline_access`. Die Erstumstellung setzt ausschliesslich für diese Clients einmal `notBefore` und prüft auf null vorhandene Offline-Sitzungen. Wiederholte Einrichtung erhält den Stichtag. [Keycloak 26.8.2 – Sitzungsgrenzen](https://github.com/keycloak/keycloak/blob/26.8.2/server-spi-private/src/main/java/org/keycloak/models/utils/SessionExpirationUtils.java)

Nach Einrichtung der beiden AD-Gruppen läuft die Bindung beim Start über `configure_realm.py`. Beim einmaligen Übergang **vor** diesem Abgleich den untenstehenden Prüfer mit `--cutover` starten. Er prüft die drei alten, nur im Arbeitsspeicher gehaltenen Refresh-Grants beim Wechsel. Jeder Prüflauf erhält einen neuen Dateinamen. Der Pfad zu `Ploudrli-AD-Appgruppen.json` ist die quittierte Ausgabe des AD-WPs.

```sh
rtk python3 client_access.py --apply
rtk python3 verify_client_access.py --ad-receipt /var/lib/ploudrli-oc-test/evidence/appgroups-current/Ploudrli-AD-Appgruppen.json --expect-cloud 33 --expect-ploudrli 17 --evidence /tmp/appzugang-33.json
rtk python3 verify_people.py
rtk python3 check_web.py p-pflege --check-admission
rtk python3 check_web.py p-ceo --check-admission
```

Der Chromium-Test verwendet echte OpenCloud-Seiten und Graph-Daten. Mit demselben Browser-Cookie prüft er zusätzlich die Ploudrli-Autorisierungsantwort. Der Browser folgt dieser Antwort beim Prüfschritt nicht zum Produktcallback. Lokale Ploudrli-Anmeldungen, bestehende Flask-Sitzungen, fremde IdPs und zuvor separat ausgestellte OpenCloud-App-Passwörter liegen ausserhalb dieser Keycloak-Clientbindung. Der echte Ploudrli-App-Login und ein Export über die Produktoberfläche gehören in das Produkt-WP.

## Lesezugriff für die Ploudrli-Gruppenzuordnung

Der Dienstclient `ploudrli-directory-reader` liest Gruppen und Mitgliedschaften im Testrealm. Für das Servicekonto und den Rollenumfang des Clients wird `realm-management/view-users` gesetzt. Diese eingebaute Rolle umfasst `query-users` und `query-groups`. Der zusätzliche eingebaute Client-Scope `kc-admin-api` liefert die von Keycloak 26.8.2 geprüfte Admin-API-Audience. Das Diensttoken gilt für den Admin-REST-Lesezugriff. Für Benutzerexporte verwendet Ploudrli weiterhin das persönliche OpenCloud-Token.

Vom Testhost aus diesem Verzeichnis ausführen. Für eine neue Prüfquittung einen freien Dateinamen wählen.

```sh
rtk python3 directory_reader.py dry-run
rtk python3 directory_reader.py apply
rtk python3 directory_reader.py dry-run
rtk python3 verify_directory_reader.py --evidence /tmp/ploudrli-directory-reader.json
```

Der Ploudrli-Prozess benötigt `PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_ID=ploudrli-directory-reader` und `PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_SECRET_FILE` als Pfad zur eingebundenen Secret-Datei. Auf dem Testhost liegt sie unter `/var/lib/ploudrli-oc-test/secrets/directory-client.secret` mit Modus 0600. Der Bereitsteller erzeugt das Secret nur beim ersten Anlegen. Der Backend-Prozess benötigt Lesezugriff über sein eigenes Secret-Mount.

Die Zuordnung verwendet die Gruppen-ID des Realms zusammen mit dem Issuer. Die bestehende LDAP-Abbildung importiert ihre eigene Keycloak-Gruppen-ID. Das AD-`objectGUID` der Person steht im Benutzerattribut `LDAP_ID`. Die tatsächliche Testperson `p-pflege` zeigt sowohl ihre direkte Pflegegruppe als auch die in AD darüber verschachtelte Klinikgruppe. Der Prüfer liest Gruppen und Mitgliedschaften seitenweise und prüft die Signatur des Diensttokens und die Rechte an drei geschützten GET-Endpunkten. [Keycloak 26.8.2 Admin REST API](https://www.keycloak.org/docs-api/26.8.2/rest-api/index.html)
