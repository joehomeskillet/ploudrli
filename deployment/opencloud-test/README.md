# Ploudrli-Testumgebung

OpenCloud läuft unter https://opelcoud.joelduss.xyz/. Keycloak authentifiziert die 33 synthetischen Persona-Konten am Test-AD. Alle 33 erhalten OpenCloud-Zugang, die 17 Klinikpersonen zusätzlich Ploudrli-Zugang. Die verwalteten Appgruppen und die fachlichen Space-Mitgliedschaften werden getrennt vergeben. Für die Anmeldung verwendet OpenCloud den öffentlichen Issuer `https://keycloak.joelduss.xyz/realms/ploudrli-test`. Der Browser prüft das öffentliche TLS-Zertifikat.

## Zugang

Auf `speakr.joelduss.xyz` gilt `PLOUDRLI_KEYCLOAK_ALLOW_LOCAL_LOGIN=1` im Ploudrli-Container. Damit behalten aktive lokale Konten ohne AD-Bindung ihre Passwortanmeldung. Für Konten mit AD-Bindung verlangt Ploudrli eine aktuelle Anmeldung über `AP-Ploudrli`. Für einen Export verbindet die Person ihr eigenes OpenCloud-Konto.

| Dienst | Benutzer | Kennwortquelle auf dem Testhost |
| --- | --- | --- |
| OpenCloud, regulärer Test | z. B. `p-pflege` | `/var/lib/ploudrli-oc-test/secrets/personas/p-pflege.password` |
| OpenCloud, Einrichtung | `oc-test-admin` | `/var/lib/ploudrli-oc-test/secrets/opencloud-admin.password` |
| Vorhandener LDAP Account Manager | `Administrator` im Anmeldeformular | `ADMIN_PASS` der bestehenden Samba-Testkonfiguration |

LAM ist auf dem Testhost unter `http://127.0.0.1:1080/lam/` erreichbar. Für Fernzugriff per SSH kann der Betreiber ausschliesslich seinen lokalen Port weiterleiten, z. B. mit `ssh -L 11080:127.0.0.1:1080 BENUTZER@192.168.1.216`. Anschliessend im eigenen Browser `http://127.0.0.1:11080/lam/` öffnen.

## Einrichtung auf dem Testhost

Voraussetzungen sind der vorhandene Samba-Test-DC, Caddy, Docker Compose und die in den Teilpaketen genannten lokalen Programme. Alle Pfade unten sind relativ zur gemeinsamen Projektwurzel. Für die erste Bereitstellung das Docker-Subnetz gegen bestehende Routen prüfen. Das verwendete externe Bridge-Netz heisst `ploudrli-oc-test-ldap` und verwendet `10.241.182.0/28`. Keycloak reserviert zusätzlich `10.241.182.16/28` für seine interne PostgreSQL-Verbindung.

1. Beim erstmaligen Aufbau das LDAP-Netz mit `rtk docker network create --subnet 10.241.182.0/28 ploudrli-oc-test-ldap` erstellen. Den laufenden Test-DC mit `rtk docker network connect --alias dc01.int.suedhang.ch --gw-priority -1 ploudrli-oc-test-ldap samba-ad-test` anschliessen. Bei Wiederholung Namen, Subnetz, Alias und ursprüngliches DC-Netz prüfen.
2. Gemäss [AD-Einrichtung](ad/README.md) den Dry-Run, Apply und zweiten Dry-Run ausführen. Das Verzeichnis `/var/lib/ploudrli-oc-test/trust` anlegen. Die CA vorbereiten, den Test-DC umstellen und die LDAPS-Binds prüfen. Die GUID-Matrix liegt unter `/var/lib/ploudrli-oc-test/ad-matrix.json`.
3. Vor dem Start des Realms die zwei Appgruppen mit der soeben geschriebenen GUID-Matrix und dem [Persona-Roster](../../clinic-spec/planning/Ploudrli-Personagruppen.md) bereitstellen. Die Befehle stehen unter [Provision the test application groups](ad/README.md#provision-the-test-application-groups). Die öffentliche lokale Caddy-CA nach `/var/lib/ploudrli-oc-test/trust/keycloak-ca.crt` kopieren. Den [Identity-Stack](identity/README.md) starten und die Caddy-Route für OpenCloud registrieren. Anschliessend den [lesenden Verzeichnisclient](identity/README.md#lesezugriff-für-die-ploudrli-gruppenzuordnung) mit Dry-run, Apply und Kontrolllauf einrichten. Die beiden Variablen für sein Secret-Mount stehen in [identity/.env.example](identity/.env.example). Keycloak und PostgreSQL behalten ihre Daten beim Neustart.
4. [OpenCloud](opencloud/README.md) vorbereiten, den gepinnten Container starten und dessen Status prüfen. Für die folgenden Einrichtungstools `PYTHONPATH` auf den absoluten Pfad von `deployment/opencloud-test/identity` setzen.
5. Mit `fixtures.py seed` die Test-Spaces, Ordner und Freigaben einrichten. `fixtures.py verify` prüft persönliche Ablagen, Lese- und Schreibrechte sowie fremde Freigaben über Graph und WebDAV.
6. Den [lokalen Generator](../../scripts/testdata/README.md) ausführen. Für den aktuellen Beispieldatensatz ein neues Ausgabeverzeichnis verwenden und anschliessend den versionierten Korpus mit `corpus.py seed --test-version --directory <Verzeichnis>` in den verwalteten Klinik-Space übertragen. `corpus.py verify --test-version --directory <Verzeichnis>` vergleicht entfernte IDs und Bytes mit der gespeicherten Quittung. Die [OpenCloud-Prüfbefehle](opencloud/README.md) enthalten die benutzten Verzeichnisse und den Identitäts-Importpfad.
7. Den Neustart der drei neuen Container prüfen. Danach `verify_people.py`, `check_web.py p-pflege --open-fixture`, `fixtures.py verify` und `corpus.py verify` erneut ausführen. Persönliche Space-IDs, Gruppenrechte und Dateiinhalte müssen vor und nach dem Neustart übereinstimmen.

## Umfang

Die gemeinsame Klinikablage verwendet die OpenCloud-Space-Rolle Editor für die Klinikgruppe und direkt für die untergeordnete Pflegegruppe. Die Prüfung dieser OpenCloud-Version erforderte die zusätzliche Freigabe an die Pflegegruppe. Keycloak erkennt auch die indirekte Mitgliedschaft.

Die Testbefüllung arbeitet in den registrierten Test-Spaces und den persönlichen Ablagen synthetischer Konten. Die [Produkt-Browserprüfung](evidence/browser.json) bestätigt den manuellen Export einer gespeicherten Version aus Ploudrli in Markdown und Word mit dem persönlichen AD-Konto. Sie lief an einem isolierten Ploudrli-Kandidaten mit den echten Testdiensten. Das [Desktopbild](evidence/desktop-targets.png) zeigt die verfügbaren Ziele, das [Mobilbild](evidence/mobile-folder.png) die Ordnerwahl. [DAV-Rücklesen](evidence/dav-live.json), [gleichzeitiger Schreibversuch](evidence/dav-race.json), [33 Benutzerzugänge](evidence/identity-readback.json) und [Verzeichnis-Leserechte](identity/evidence/directory-reader.json) dokumentieren die technischen Gegenproben. Die Prüfdateien für Excel, PDF, Audio und Video dienen der Testablage.

Die [Prüfquittung für persönliche Ablagen](evidence/personal-corpus-33.json) enthält 33 einzeln geprüfte Testkonten, die DAV-IDs der ergänzten 21 persönlichen Markdown-Dateien und 17 Lese- oder Verweigerungsprüfungen am Mehrformat-Korpus. Der Kontrolllauf fand dieselben 21 Marker unverändert. Die Anleitungen der drei Teilpakete beschreiben den gezielten Rückbau. Der laufende Testaufbau bleibt zur Abnahme verfügbar.

Die [Abbruchprüfung](evidence/abgebrochene-reservierung.json) verwendet das Konto p-chefarzt. Nach einer abgelehnten Quellversion war die neu reservierte Datei per GET und PROPFIND nicht auffindbar. Eine bereits vorhandene Datei behielt ihre Datei-ID und ihren SHA-256-Wert. Bei beiden Versuchen wurde kein PUT gesendet.
