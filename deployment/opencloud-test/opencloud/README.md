# OpenCloud-Testinstanz

OpenCloud 9.1.1 läuft hinter dem vorhandenen Caddy unter [opelcoud.joelduss.xyz](https://opelcoud.joelduss.xyz). Der Benutzer wählte diese Schreibweise im späteren Umsetzungsauftrag (Dialog `oc_name_only`). Der Loopback-Port ist 19280. Die Anmeldung am privaten Keycloak setzt Zugriff auf das Testnetz und Vertrauen in dessen Test-CA voraus.

Die Konfiguration übernimmt das Einzelcontainer-Modell der [offiziellen Compose-Basis](https://github.com/opencloud-eu/opencloud-compose/tree/61c99bcba87c7d672246c01d687e16ba53fd20d9). Das Image ist durch Version und Digest fixiert. LDAP liest die Personen und Gruppen der Test-OU. Der Bind-Benutzer darf das Verzeichnis nur lesen. Der OIDC-Claim `uuid` identifiziert die Person, `roles` ihre OpenCloud-Anwendungsrolle. Das Konto `oc-test-admin` verwaltet die Test-Spaces. Die regulären Personas verwenden ihre eigenen Anmeldungen.

## Start

Die folgenden Befehle werden aus diesem Verzeichnis ausgeführt. AD und Keycloak müssen betriebsbereit sein. Das vorhandene Docker-Netz heisst `ploudrli-oc-test-ldap`. Die mitgelieferten Identitätswerkzeuge liegen unter `../identity`. Die privaten Laufzeitdateien liegen auf dem Testhost unter `/var/lib/ploudrli-oc-test`. Die Umgebungsdatei ist optional. Siehe [.env.example](.env.example).

```bash
rtk python3 prepare.py
rtk docker compose -f compose.yaml config -q
rtk docker compose -f compose.yaml up -d
rtk curl --fail --silent --show-error https://opelcoud.joelduss.xyz/status.php
rtk env PYTHONPATH=../identity python3 fixtures.py seed
rtk env PYTHONPATH=../identity python3 fixtures.py verify
```

Der freigegebene synthetische Korpus liegt in `/var/lib/ploudrli-oc-test/dataset`. `corpus.py` prüft Pfade, exakte FID, Dateigrösse und SHA-256 vor dem ersten Upload. Es sendet die manifestierten Dateien als reguläre Klinikpersona in `Klinik/Faelle/<FID>` und liest sie bytegenau zurück. Beide Kommandos laufen nach dem Seed der Spaces; `verify` lässt sich nach dem Neustart wiederholen.

```bash
rtk env PYTHONPATH=../identity python3 corpus.py seed
rtk env PYTHONPATH=../identity python3 corpus.py verify
```

Den zweiten synthetischen Datensatz unter `dataset-v2` in eine eigene Version schreiben und erneut lesen:

```bash
rtk env PYTHONPATH=../identity python3 corpus.py seed --test-version --directory /var/lib/ploudrli-oc-test/dataset-v2
rtk env PYTHONPATH=../identity python3 corpus.py verify --test-version --directory /var/lib/ploudrli-oc-test/dataset-v2
```

Der erste Lauf erstellt `Klinik/Testdaten-<Manifest-SHA256>/Faelle/<FID>`. Er verlangt für die Ordner jeweils HTTP 201. Für jede Datei muss OpenCloud mit einem exklusiven DAV-Lock ein neues Objekt erstellen, bevor dessen Bytes geschrieben werden. Ein lokaler Beleg in `/var/lib/ploudrli-oc-test/opencloud/Testdaten-<Manifest-SHA256>.json` bindet Space, Versionsordner und Dateien an ihre OpenCloud-IDs. Bei erneutem Seed oder `verify` prüft das Skript ausschliesslich die gelisteten IDs und Bytes. Ein bereits belegter Versionsname ohne Beleg, ein unvollständiger Beleg nach einer Unterbrechung oder ein geändertes Objekt führen zum Abbruch. Die Teilversion bleibt zur Prüfung erhalten.

`persona_corpus.py --seed` ergänzt für die Rollenprüfung höchstens vier geschützte Testkopien aus `dataset-v2`: ein persönliches Word-Dokument, Excel und Video im Team Ambulanz sowie ein PDF in der Lesemappe. Der Aufruf ohne Flag liest die Dateien mit den jeweiligen Testkonten und prüft OpenCloud-ID und SHA-256. Er kontrolliert zudem alle zehn klinischen Beispieldateien für die Sozialarbeit, den Pflegezugriff über die berechtigte Untergruppe sowie die verweigerten Klinikzugriffe von IT und ambulanter Psychologie. Das Autorenfeld verleiht keine Zugriffsrechte.

```bash
rtk env PYTHONPATH=../identity python3 persona_corpus.py --seed
rtk env PYTHONPATH=../identity python3 persona_corpus.py
```

`prepare.py` benötigt Rechte zum Erstellen der geschützten Bind-Datei für UID 1000. Nach erneuter Vorbereitung (zum Beispiel nach einer Rotation) den OpenCloud-Container mit `rtk docker compose -f compose.yaml up -d --force-recreate opencloud` neu erstellen, damit er die neu bereitgestellten Dateien öffnet. Seine benannten Volumes enthalten die Instanzkonfiguration und Daten.

## Persönliche Testdateien für die 21 zusätzlichen Konten

Beim Ausbau von zwölf auf 33 Personen können die vorhandenen Space-Grants und die anfänglichen Testdateien erhalten bleiben. Der folgende Abgleich liest die 21 zusätzlichen Profile aus `clinic-spec/planning/personas`, kontrolliert pro Sitzung die Graph-Kennung des persönlichen Space-Besitzers und erstellt bei Bedarf eine synthetische Markdown-Datei. Eine exklusive DAV-Reservierung schützt den Namen. Eine vorhandene Datei muss bytegenau stimmen. Der Kontrolllauf muss 21 bestehende und null fehlende Dateien melden.

```bash
rtk env PYTHONPATH=../identity python3 personal_markers.py dry-run
rtk env PYTHONPATH=../identity python3 personal_markers.py apply
rtk env PYTHONPATH=../identity python3 personal_markers.py dry-run
```

## Testdaten und Prüfungen

Der Seed verwendet ausschliesslich den konfigurierten OpenCloud-Origin. Das synthetische Administrationskonto erstellt Klinik, Team Hauptklinik, Team Ambulanz und Lesemappe. Die Vorlage enthält `Allgemein`, `Faelle/00142/Verlauf/Berichte`, `Faelle/142` und `Faelle/FID-0007`. Die archivierten Unterlagen der Lesemappe sind für die Datenschutz-Persona lesbar. Das ambulante Schreibdienstkonto erhält explizit Zugriff auf einen separaten Ordner im persönlichen Space des synthetischen Administrators. Die Zuordnung der Personen zu Gruppen stammt aus dem AD-Testpaket. Wenn OpenCloud die verschachtelte Pflege-Mitgliedschaft nicht auflöst, erteilt der Seed der vorhandenen Pflege-Untergruppe direkten Zugriff auf den Klinik-Space.

`fixtures.py seed` merkt sich erstellte Space-IDs in `/var/lib/ploudrli-oc-test/opencloud/fixtures.json`. Bei Namenskollisionen mit einem unregistrierten Space bricht es ab. Alle Testpersonen erhalten einen persönlichen Space. Je Person legt der Seed ein synthetisches Markdown-Dokument im persönlichen Hauptverzeichnis und in den beschreibbaren Testzielen an. Ein erneuter Lauf prüft vorhandene Dateiinhalte. Bei einer unerwarteten Abweichung bricht er ab.

`fixtures.py verify` meldet jede Persona erneut mit Authorization Code und PKCE an. Es prüft persönliche und erwartete Projekt-Spaces, synthetische Dateibytes, DAV-Ordnerrechte, Ablehnung eines Uploads für die Datenschutz-Persona, den verweigerten Direktzugriff auf ein fremdes Team und die explizite Teilordnerfreigabe. Zur Persistenzprüfung eine erste erfolgreiche Prüfung protokollieren, nur den Dienst `opencloud` neu starten und die gleiche Prüfung wiederholen. Gleiche Space-IDs und identische Dokumente nach dem Neustart belegen die Persistenz.

```bash
rtk docker compose -f compose.yaml restart opencloud
rtk env PYTHONPATH=../identity python3 fixtures.py verify
```

## Graph-/WebDAV-Vertrag mit Ploudrli-Benutzertoken

`save_contract.py` verwendet den vertraulichen Testclient `ploudrli`, eine frisch angemeldete Klinikpersona und die geprüften Bytes aus dem Korpus. Der erste Aufruf liest beide gewählten Ziele. Der ausdrückliche zweite Aufruf speichert eine Markdown-Datei im persönlichen Hauptverzeichnis und eine Word-Datei in `Klinik/Faelle/00142/Verlauf/Berichte`. Für jeden Lauf eine neue UUID einsetzen. Vorhandene Dateinamen führen beim Vorabcheck zum Abbruch. Die JSON-Ausgaben enthalten Objekt-IDs, private Öffnungslinks, SHA-256 und HTTP-Status.

```bash
rtk env PYTHONPATH=../identity python3 save_contract.py --run-id a9db3648-2623-4150-9458-dcfe808bfc29
rtk env PYTHONPATH=../identity python3 save_contract.py --run-id a9db3648-2623-4150-9458-dcfe808bfc29 --save
rtk env PYTHONPATH=../identity python3 save_contract.py --run-id a9db3648-2623-4150-9458-dcfe808bfc29 --probe-move
```

OpenCloud 9.1.1 antwortete auf den zweiten PUT mit identischen Bytes und `If-None-Match: *` für beide Formate mit HTTP 204. Das Skript signalisiert diese fehlende Konfliktablehnung mit Exit 2. Der separate MOVE-Test erstellt eine frische persönliche Testmappe. Für `Overwrite: F` ergab sich bei einem freien Namen HTTP 201, bei einem vorhandenen Namen HTTP 412. Die Zieldatei und die abgewiesene Quelle blieben bytegenau erhalten. Der Vergleich von Graph-`webUrl` und DAV-`oc:privatelink`, der Abruf der Webadresse und der authentifizierte Bytevergleich prüfen den HTTP-Vertrag. Die Bedienung der Ploudrli-Oberfläche ist ein eigenes Abnahmepaket.

## Gezielt ausser Betrieb nehmen

`rtk docker compose -f compose.yaml stop opencloud` beendet ausschliesslich den Testdienst. `rtk docker compose -f compose.yaml up -d` startet ihn wieder. Für einen Rückbau mit erhaltenen Daten entfernt `rtk docker compose -f compose.yaml down` den Container. Die Volumes `ploudrli-oc-cloud_config` und `ploudrli-oc-cloud_data` sowie das externe LDAP-Netz bleiben vorhanden. Die Caddy-Route und das private Identitätssystem werden durch ihre jeweiligen Betriebspakete verwaltet.
