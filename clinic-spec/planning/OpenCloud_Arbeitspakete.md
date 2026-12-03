# OpenCloud-Arbeitspakete

Die Tabelle zeigt den Prüfstand vom 3. Dezember 2026. Auf dem Produktcommit `48b9b53d26fdb3818916ff3b78bdbee3a783d086` bestanden alle sechs Repository-Gates. Die Laufzeiten, Belege und ihre jeweiligen Revisionen stehen im [technischen Abnahmestand](../docs/21_OpenCloud_Testumgebung_und_Export.md#technische-abnahme-am-3-dezember-2026). Die Einzelaufträge darunter enthalten den ursprünglichen Auftrag und seine Abnahmekriterien. [Betriebshandbuch](../../deployment/opencloud-test/README.md#umfang) · [Browserablauf](../evidence/opencloud-product-browser.json) · [Gruppenzuordnung](../evidence/opencloud/produkt-gruppenzuordnung.json)

Lesepaket für alle Aufträge: `AGENTS.md`, `clinic-spec/CLAUDE.md` und [Spezifikation mit HTTP-Vertrag](../docs/21_OpenCloud_Testumgebung_und_Export.md). [Maschinenlesbare Einzelaufträge](opencloud-wps.json).

Pro Auftrag gilt ein eigener Worktree auf der geprüften Projektbasis. Die Zeit ist reine Umsetzung ohne Gate, Bild-/Sprachmodell oder Betreiberwartezeit. Befehle laufen im Repository-Stamm mit `rtk`. Die Standardgates und der WP-Bericht bleiben verbindlich. Bei neuen Dateien sind Routenregistrierung, erforderliche Schemaänderungen und die im Auftrag genannten Tests Teil des Ergebnisses. Status «Testaufbau» und «Testdaten» bezeichnen den Bereich; bestandene Einzelprüfungen stehen im SDD. Unabhängige Pakete dürfen nach ihren Vorgängern parallel laufen. Für denselben Renderer, dieselbe Routenregistrierung oder dieselbe sichtbare Komponente arbeitet jeweils nur ein Paket.

| WP | Ergebnis | Vorgänger | Min. | Bereich |
| --- | --- | --- | ---: | --- |
| [OC-01](#oc-01) | Testhost, Verzeichnis und TLS | – | 50 | Testaufbau |
| [OC-02](#oc-02) | Persona-Testkonten und Matrix | 01 | 70 | 33 Konten und beide AD-Gruppen geprüft |
| [OC-03](#oc-03) | Keycloak, Postgres und bestehender Caddy | 01 | 75 | Testaufbau |
| [OC-04](#oc-04) | Lesende LDAP-Föderation und Audience | 02, 03 | 75 | Testaufbau |
| [OC-05](#oc-05) | OpenCloud starten und von innen/aussen prüfen | 04 | 75 | Testaufbau |
| [OC-06](#oc-06) | Spaces, Ordner und effektive Zugriffe | 04, 05 | 75 | Testaufbau |
| [OC-07](#oc-07) | Lokaler Generator und Manifest | 02 | 55 | Zwei Erzeugungen desselben fachlichen Korpus, je 30 Dateien |
| [OC-08](#oc-08) | Dokumente, Tabellen und PDFs | 07 | 65 | Testdaten |
| [OC-09](#oc-09) | Lokale Diktate und Videoclips | 08 | 75 | Testdaten |
| [OC-10](#oc-10) | Paket, optionale Testbefüllung und Persistenz | 06, 09 | 60 | Testdaten |
| [OC-15v](#oc-15v) | HTML-Vorlagen und Persona-Aufgaben | 02, 06 | 75 | Gestaltungsvorlage |
| [OC-11](#oc-11) | Andere Dienste und Konfigurationsstatus | 05, 15v | 55 | Im Produktkandidaten geprüft |
| [OC-12a](#oc-12a) | Zusätzlichen Keycloak-Login an lokale ID binden | 04, 11 | 80 | 17/17 zugelassen, 16/16 abgewiesen, OpenCloud 33/33 |
| [OC-12b](#oc-12b) | Persönliche Verbindung und Tokenablage | 12a | 75 | Persönliche Autorisierung geprüft |
| [OC-12c](#oc-12c) | Zugängliche Vaults und eingehende Freigaben | 12b, 06 | 65 | Mehrere Teams und Fremdfreigabe geprüft |
| [OC-12d](#oc-12d) | Unterordner, Pfad und effektive Rechte | 12c | 65 | 52 reale Unterordner auf Seiten zu 50 und 2 |
| [OC-12e](#oc-12e) | Bestätigte Version als Markdown oder Word | 11 | 50 | Markdown und Word bytegenau zurückgelesen |
| [OC-13](#oc-13) | Konfliktfreier DAV-Abschluss | 12d, 12e | 80 | DAV-Konflikt und Rückleseprüfung belegt |
| [OC-14](#oc-14) | Operation, Doppelklick und Statusklärung | 13 | 75 | Worker gewechselt, identische Datei, kein weiterer DAV-Schreibzugriff |
| [OC-15a](#oc-15a) | Dokumentkarte und Popup-Navigation | 12d, 12e, 15v | 80 | Desktop und Mobil im Produkt geprüft |
| [OC-15b](#oc-15b) | Format, Speichern, Fehler und Wiederfinden | 14, 15a | 60 | Beide Formate im echten OpenCloud geöffnet |
| [OC-16a](#oc-16a) | Simuliertes Interview vor der UI-Entscheidung | 02, 15v | 45 | 12/12 Antworten mit Nachlauf |
| [OC-16b](#oc-16b) | Realer Ploudrli-End-to-End-Test | 15b, 10 | 90 | Markdown tief, Word im persönlichen Hauptverzeichnis, beides nachgelesen |
| [OC-16c](#oc-16c) | Simulierter Desktop- und Mobil-Walkthrough | 15b, 16a, 16b | 45 | 12 Bildsätze und 12/12 originale Bildantworten mit Nachlauf |
| [OC-16d](#oc-16d) | Verständnistest zu Fokus, Hauptverzeichnis und Kindordner | 16c, fachliche Freigabe | 35 | Optional |
| [OC-16e](#oc-16e) | Verständnistest zu Leserechten an der Kopie | 16c, fachliche Freigabe | 35 | Optional |
| [OC-17](#oc-17) | Betrieb, Entzug und gezielter Rückbau | 10 | 55 | Testaufbau |
| [OC-18](#oc-18) | Verzeichnisleser und Gruppenkatalog | 04 | 50 | Sieben echte Gruppen, Paging geprüft |
| [OC-19](#oc-19) | Zuordnung bei der Anmeldung | 18, 12a | 70 | Direktes und indirektes Mitglied geprüft |
| [OC-20](#oc-20) | Administration Keycloak | 11, 18, 19 | 60 | Admin-UI im echten Browser geprüft |
| [OC-21](#oc-21) | Live-Abnahme der Gruppenzuordnung | 18, 19, 20 | 55 | Zuweisung und Entzug im echten Browser geprüft |

<a id="oc-01"></a>

### OC-01 · Testhost, Verzeichnis und TLS

**Ausgangslage** Der bestehende Testhost und das Projekt sind zugänglich. **Aufwand** 50 Minuten. Günstiges Modell mit Betreiber für Live-System.

**Lesepaket und Dateien** `/nvmetank1/projects/samba-ad-test/{README.md,docs/SPEC.md,docker-compose.yml,import/ad-export-2026-05-20-1842/README.md}`, `deployment/opencloud-test/ad/{tls.py,verify.py}`.

**Auftrag** Den DC per Container-ID und LDAP-RootDSE identifizieren. Lokales DNS, LDAPS-Kette mit SAN und CA, LAM sowie die idmap-Warnung prüfen. Importbestand, Docker-Netze, Volumes und Caddy-Routen vorher inventarisieren.

**Prüfung** `rtk python3 deployment/opencloud-test/ad/verify.py`

**Erwartete Evidenz** 15 positive synthetische Binds, Test-DC eindeutig, überlappende Unix-ID-Bereiche separat im Betriebsprotokoll.

<a id="oc-02"></a>

### OC-02 · Persona-Testkonten und Matrix

**Ausgangslage** Die Ergebnisse von OC-01 liegen vor. **Aufwand** 70 Minuten. Günstiges Modell mit Betreiber für Live-System.

**Lesepaket und Dateien** `scripts/persona_panel/personas/*.agent.json`, `deployment/opencloud-test/ad/{seed.py,directory.py,README.md}`.

**Auftrag** Für alle 33 Persona-IDs stabile Anmeldenamen in der verwalteten Test-OU führen. Vorhandene Konten wiederverwenden. objectGUID per LDAP auslesen und binär korrekt dekodieren. AP-Ploudrli mit den 17 IDs aus «Klinik – Versorgung und Patientendokumentation» belegen. AP-OpenCloud mit allen 33 Persona-IDs belegen. Anwendungssicherheitsgruppen vergeben keine Datei-, Diktier- oder Administratorrolle. Dry-run, Apply und Wiederholung mit Eigentumsprüfung dokumentieren.

**Prüfung** `rtk python3 deployment/opencloud-test/ad/seed.py dry-run`

**Erwartete Evidenz** 33 eindeutige Persona-IDs, SAM, UPN und GUID aus LDAP. Gruppe AP-Ploudrli enthält genau die 17 Klinikpersonen, AP-OpenCloud genau die 33 Persona-Konten. Gegen die namentliche Matrix vergleichen. Zweiter Apply und Dry-run ohne Mutation. Kennwörter, fremde Objekte und fachliche ACLs bleiben geschützt. Der Live-Beleg steht in clinic-spec/evidence/opencloud/ad-appgruppen-33.json.

<a id="oc-03"></a>

### OC-03 · Keycloak, Postgres und bestehender Caddy

**Ausgangslage** Die Ergebnisse von OC-01 liegen vor. **Aufwand** 75 Minuten. Günstiges Modell mit Betreiber für Live-System.

**Lesepaket und Dateien** `deployment/opencloud-test/identity/{compose.yaml,.env.example,identity.caddy,start.py,README.md}`.

**Auftrag** Gepinnte Images und eigene Volumes verwenden. LAN-Issuer und lokales CA-Vertrauen für Browser und Backend dokumentieren. Caddy validieren, nur eigene Route hinzufügen. Getrennte Clientregistrierungen einrichten.

**Prüfung** `rtk docker compose -f deployment/opencloud-test/identity/compose.yaml config -q`

**Erwartete Evidenz** Discovery-Issuer entspricht dem Browser-Issuer. TLS-Verbindung und PostgreSQL-Persistenz nach Neustart im Protokoll.

<a id="oc-04"></a>

### OC-04 · Lesende LDAP-Föderation und Audience

**Ausgangslage** Die Ergebnisse von OC-02, OC-03 liegen vor. **Aufwand** 75 Minuten. Erfahrenes Modell oder fachlicher Review der Identitäts-/Konsistenzentscheidungen.

**Lesepaket und Dateien** `deployment/opencloud-test/identity/{configure_realm.py,probe.py,verify_people.py,README.md}`.

**Auftrag** AD-Benutzer/Gruppe lesend über LDAPS anbinden. Vertraulichen Client ploudrli mit optionalem OpenCloud-Scope registrieren. Bindungen, AD-GUID, Token-Audience und Zuordnung je Persona prüfen.

**Prüfung** `rtk python3 deployment/opencloud-test/identity/probe.py p-pflege`

**Erwartete Evidenz** OIDC-Anmeldung am Test-AD mit korrekter GUID und indirekter Klinikmitgliedschaft. Keine Bindung über Mail. Der Live-Beleg mit 27 Persona-Konten, getrenntem technischem Betreiber und zwei Chromium-Gegenproben steht in clinic-spec/evidence/opencloud/keycloak-appgruppen.json. Für den aktuellen Stand gilt clinic-spec/evidence/opencloud/keycloak-appgruppen-33.json (17 reguläre Ploudrli-Freigaben, 16 Verweigerungen und 33 persönliche OpenCloud-Zugänge). Die Browserprüfung endet vor dem Produktcallback. Erneuerung der Benutzersitzungen und API-Zugriff sind separat geprüft.

<a id="oc-05"></a>

### OC-05 · OpenCloud starten und von innen/aussen prüfen

**Ausgangslage** Die Ergebnisse von OC-04 liegen vor. **Aufwand** 75 Minuten. Günstiges Modell mit Betreiber für Live-System.

**Lesepaket und Dateien** `deployment/opencloud-test/opencloud/{compose.yaml,.env.example,prepare.py,start.sh,README.md}`, `deployment/opencloud-test/identity/opencloud.caddy`.

**Auftrag** Gepinnte offizielle Basis, eigene Datenvolumes, Shared User Directory mit separatem read-only Bind. Öffentlichen Host am vorhandenen Caddy einrichten, bestehende Routen nachprüfen. Keycloak und App-Netz prüfen.

**Prüfung** `rtk curl --fail --silent --show-error https://opelcoud.joelduss.xyz/status.php`

**Erwartete Evidenz** Erreichbar per HTTPS mit gültiger Kette. Browser einer Testperson und Backend erreichen die vorgesehenen Ziele. Datenvolumes und lokale Logins dokumentiert. Anschliessend mit probe.py p-assistenzaerztin --app-access --graph --check-audience-denial persönliche API-Audience positiv und negativ belegen.

<a id="oc-06"></a>

### OC-06 · Spaces, Ordner und effektive Zugriffe

**Ausgangslage** Die Ergebnisse von OC-04, OC-05 liegen vor. **Aufwand** 75 Minuten. Günstiges Modell mit Betreiber für Live-System.

**Lesepaket und Dateien** `deployment/opencloud-test/opencloud/{fixtures.py,README.md}`, `synthetische ad-matrix.json`.

**Auftrag** Zwei Teams, gemeinsame Klinik, Nur-Lese-Ordner, persönliche und eingehende Freigabe einrichten. Testgruppe ohne direkten Klinik-Beitritt prüfen. Bei Bedarf Pflege-Gruppe als zweiten Editor auf demselben Space berechtigen.

**Prüfung** `rtk env PYTHONPATH=/var/lib/ploudrli-oc-test/tools/identity python3 deployment/opencloud-test/opencloud/fixtures.py verify`

**Erwartete Evidenz** Jede persönliche Ablage getrennt. Beide Teams für Leitung. Direkter/indirekter Klinikzugriff, lesender Bereich und fremdes Team per realer API geprüft. Wiederholter Seed ohne Duplikate. Jede Persona mit Rolle User besitzt genau einen echten persönlichen Space. Teams sind organisationsgebundene Spaces. Ein Fall bleibt ein gewöhnlicher Ordner der Klinik.

<a id="oc-07"></a>

### OC-07 · Lokaler Generator und Manifest

**Ausgangslage** Die Ergebnisse von OC-02 liegen vor. **Aufwand** 55 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `scripts/generate_testdata.py`, `scripts/testdata/{README.md,cases.yaml}`, `tests/clinic/test_opencloud_fixture_contract.py`.

**Auftrag** Fallzahl, Seed und Ziel konfigurierbar machen. Dieselben Zeichenketten/Persona-IDs in allen Formaten verwenden. Lokale Werkzeuge und Modelle vor Schreibbeginn prüfen. Manifest mit Pfaden, Sollwerten, Identität, Bereich, Transkript und Bildfolge schreiben.

**Prüfung** `rtk python3 scripts/generate_testdata.py --cases 3 --seed 42 --out /tmp/oc-wp07-preview --dry-run`

**Erwartete Evidenz** Vorschau ohne Schreibvorgang. Identischer Seed hat dieselben fachlichen Werte und Pfade. Fehlende Pflichtwerkzeuge führen zu verständlicher Meldung und Fehlerstatus.

<a id="oc-08"></a>

### OC-08 · Dokumente, Tabellen und PDFs

**Ausgangslage** Die Ergebnisse von OC-07 liegen vor. **Aufwand** 65 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `scripts/testdata/media.py (render_case und verify_case für Office/PDF/MD)`, `scripts/testdata/cases.yaml`.

**Auftrag** DOCX mit Überschrift, Absätzen, Tabelle. XLSX mit mehreren Blättern und FID-Textzellen. Durchsuchbares PDF und gerenderter, rein bildbasierter Scan. Bestehende YAML-Schlüssel mit Zeichenketten. Pflichtwarnung sichtbar.

**Prüfung** `rtk python3 scripts/generate_testdata.py --verify /var/lib/ploudrli-oc-test/dataset`

**Erwartete Evidenz** DOCX und XLSX lesbar, Überschrift/Tabelle und Blattzahl erkannt. PDF-Seiten gerendert, Text- und OCR-Resultate zeigen dieselben FIDs. Markdown-Parser bestätigt fall_id, autor, zugriff, typ.

<a id="oc-09"></a>

### OC-09 · Lokale Diktate und Videoclips

**Ausgangslage** Die Ergebnisse von OC-08 liegen vor. **Aufwand** 75 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `scripts/testdata/media.py (Piper, FFmpeg und verify_case)`, `scripts/testdata/README.md`.

**Auftrag** Pro Fall ein kurzes deutsches Diktat aus Wortlaut mit lokaler CPU-Stimme erzeugen. Zwei lesbare künstliche PNGs mit sichtbarem Wechsel, H.264-MP4. Prüfer dekodiert Medien, spricht FID ziffernweise, vergleicht ASR und Bildfolge.

**Prüfung** `rtk python3 scripts/generate_testdata.py --verify /var/lib/ploudrli-oc-test/dataset`

**Erwartete Evidenz** Echte Sprache, Referenztexte, beide PNGs und Videos vorliegend. Zeit, FIDs und Themen mit lokalem ASR/OCR/Decoder belegt. Keine externen Dienste.

<a id="oc-10"></a>

### OC-10 · Paket, optionale Testbefüllung und Persistenz

**Ausgangslage** Die Ergebnisse von OC-06, OC-09 liegen vor. **Aufwand** 60 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `scripts/generate_testdata.py`, `deployment/opencloud-test/opencloud/{corpus.py,fixtures.py,README.md}`.

**Auftrag** ZIP mit Manifest und Prüfbericht erstellen. Separater Operator-Schritt darf ausschliesslich registrierte Test-Ressourcen füllen. Pro Persona persönlichen/Team-/Klinik-/Lesefall und verweigerten Bereich gegen die Matrix prüfen. Neustart nur der Testdienste, dann vollständige Rückleseprobe.

**Prüfung** `rtk env PYTHONPATH=/var/lib/ploudrli-oc-test/tools/identity python3 deployment/opencloud-test/opencloud/corpus.py verify`

**Erwartete Evidenz** Drei Fälle, sechs Formate, referenzierte Begleitdateien. SHA-256 und FIDs der Zieldateien stimmen vor/nach Neustart. Zeitstempel getrennt von fachlicher Reproduzierbarkeit beurteilt.

<a id="oc-15v"></a>

### OC-15v · HTML-Vorlagen und Persona-Aufgaben

**Ausgangslage** Die Ergebnisse von OC-02, OC-06 liegen vor. **Aufwand** 75 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `tests/fixtures/prototypes/opencloud-{save,connection}/`, `static/css/tokens.css`, `scripts/persona_panel/personas/`, `clinic-spec/planning/OpenCloud_Gestaltungsvorlagen.md`.

**Auftrag** Öffne die lokalen Vorlagen. Vergleiche die zwölf Testprofile mit AD-Matrix und nachgewiesenen Space-Rechten. Pflege die rollenspezifischen Aufgaben und prüfe die Gestaltungen bei 390×844 und 1440×900. Die Produkt-WPs verwenden die Ansichten und Zustände als Vorlage.

**Prüfung** `rtk python3 tests/fixtures/prototypes/opencloud-save/verify_preview.py tests/fixtures/prototypes/opencloud-save/index.html --chromium /usr/bin/chromium --output /tmp/oc-vorlage`

**Erwartete Evidenz** Browserprotokolle für zwölf Profile je Bildschirmgrösse, tatsächliche Screens der Vorlagen und reproduzierbare Prüfung der Konto-/Administrationsansicht. Offline bleiben Klicks auf Verbinden, Speichern und Öffnen lokal. Das Konzeptinterview führt OC-16a durch.

<a id="oc-11"></a>

### OC-11 · Andere Dienste und Konfigurationsstatus

**Ausgangslage** Die Ergebnisse von OC-05, OC-15v liegen vor. **Aufwand** 55 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `templates/admin.html`, `src/clinic/routes_identity_providers.py als Vorbild`, `neu src/clinic/routes_opencloud_admin.py und tests/clinic/test_opencloud_admin.py`, `clinic-spec/planning/OpenCloud_Gestaltungsvorlagen.md`, `tests/fixtures/prototypes/opencloud-connection/index.html`.

**Auftrag** Registriere Admin-GET/PATCH gemäss SDD mit vorhandener Settings-/Adminprüfung und streng erlaubter Instanz. Zeige aktiv, nicht konfiguriert, nicht erreichbar. Token und Verzeichnispfade bleiben serverseitig. Zentrale Dienstfreigabe und Prüfstatus an der Administrationsvorlage ausrichten.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_opencloud_admin.py`

**Erwartete Evidenz** Berechtigte Person kann speichern und Status prüfen; normale Benutzer erhalten 403. API/Logs enthalten keine Zugangsdaten.

<a id="oc-12a"></a>

### OC-12a · Zusätzlichen Keycloak-Login an lokale ID binden

**Ausgangslage** Die Ergebnisse von OC-04, OC-11 liegen vor. **Aufwand** 80 Minuten. Erfahrenes Modell oder fachlicher Review der Identitäts-/Konsistenzentscheidungen.

**Lesepaket und Dateien** `src/clinic/{identity.py,entra_link_intent.py,routes_identity_providers.py}`, `templates/login.html`, `neu src/clinic/routes_keycloak_login.py und tests/clinic/test_opencloud_login.py`, `clinic-spec/planning/OpenCloud_Gestaltungsvorlagen.md`, `tests/fixtures/prototypes/opencloud-connection/index.html`.

**Auftrag** Eigene Keycloak-Registrierung per Code Flow/PKCE, Nonce und Issuer prüfen. Erlaubte explizite Verknüpfung zu bestehender interner Benutzer-ID. Lokale Anmeldung und bisherige Bindungen erhalten. Eindeutige DB-Constraints bei Konkurrenz. Regulären Zugang zu Ploudrli auf die geprüfte AP-Ploudrli-Mitgliedschaft begrenzen. Ein technischer Login allein berechtigt weder zur Ploudrli-Nutzung noch zu einzelnen Aktionen. Für bereits föderiert gebundene Konten die Zugangsvoraussetzung mit erhaltener interner ID durchsetzen; ungebundene bestehende lokale Passwortkonten behalten bei expliziter Deployment-Zulassung (`PLOUDRLI_KEYCLOAK_ALLOW_LOCAL_LOGIN=1`) ihren lokalen Zugang ohne OpenCloud-Autorisierung, während ohne Opt-in das strikte Standardverhalten gilt.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_opencloud_login.py tests/clinic/test_wp_identity_login_wire.py`

**Erwartete Evidenz** Gleiche Mail, anderer sub/GUID bleibt getrennt. Kontosperre, abgelaufener Callback, lokale Anmeldung und reale Persona an Staging geprüft. Die persönliche Verbindung ist auf dem eigenen Konto verständlich. Abbrechen und abgelaufene Anmeldung lösen keinen Export aus. Klinikmitglied öffnet Ploudrli. Je eine Services- und SAHAG-Person kann OpenCloud verwenden, erhält aber über dieselbe bestehende SSO-Sitzung oder einen lokalen Zugang keinen regulären Ploudrli-Zugriff. Neue Mitgliedschaft oder Entzug mit wirksamen Sitzungslaufzeiten belegen.

<a id="oc-12b"></a>

### OC-12b · Persönliche Verbindung und Tokenablage

**Ausgangslage** Die Ergebnisse von OC-12a liegen vor. **Aufwand** 75 Minuten. Erfahrenes Modell oder fachlicher Review der Identitäts-/Konsistenzentscheidungen.

**Lesepaket und Dateien** `deployment/opencloud-test/identity/probe.py (Vertrag)`, `src/clinic/routes_keycloak_login.py`, `neu src/clinic/opencloud_connection.py und tests/clinic/test_opencloud_connection.py`, `clinic-spec/planning/OpenCloud_Gestaltungsvorlagen.md`, `tests/fixtures/prototypes/opencloud-connection/index.html`.

**Auftrag** GET/POST/Callback/DELETE nach SDD. Zugriffstoken mit passender Audience, verschlüsselt pro lokaler ID und Instanz. Rotierendes Refresh-Token atomar ersetzen. Verlorene/entzogene Autorisierung fordert Neuanmeldung, keine implizite Übertragung.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_opencloud_connection.py`

**Erwartete Evidenz** Kein Token in Browserpersistenz, URL oder Logs. Zwei Benutzer getrennt; lokaler Login ohne OpenCloud-Autorisierung kann keine Dateien senden. Echte Graph-Probe. Die persönliche Verbindung ist auf dem eigenen Konto verständlich. Abbrechen und abgelaufene Anmeldung lösen keinen Export aus.

<a id="oc-12c"></a>

### OC-12c · Zugängliche Vaults und eingehende Freigaben

**Ausgangslage** Die Ergebnisse von OC-12b, OC-06 liegen vor. **Aufwand** 65 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `src/clinic/opencloud_connection.py`, `neu src/clinic/opencloud_targets.py und tests/clinic/test_opencloud_targets.py`, `OpenCloud-Graph-Belege`.

**Auftrag** Drives und sharedWithMe als Benutzer bis zur letzten Seite auflösen. Einträge nach kanonischer Ressource deduplizieren; benutzerspezifische Root-Handles verwenden. Pagination-Cursor an Ursprung und Benutzer binden.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_opencloud_targets.py`

**Erwartete Evidenz** Mehrere Seiten einschliesslich leerer/letzter Seite geprüft. Persönliche, mehrere Team-, Klinik-, weitere und explizit fremde Ziele erscheinen gemäss Matrix.

<a id="oc-12d"></a>

### OC-12d · Unterordner, Pfad und effektive Rechte

**Ausgangslage** Die Ergebnisse von OC-12c liegen vor. **Aufwand** 65 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `src/clinic/opencloud_targets.py`, `neu src/clinic/opencloud_folders.py und tests/clinic/test_opencloud_folders.py`.

**Auftrag** Eltern-ID im Benutzerkontext auflösen, DAV Depth 1 listen. Für jede Sammlung Navigation und Schreibberechtigung separat bestimmen, alle lesbaren Kinder zeigen. Ahnentrail bis zur jeweiligen berechtigten Wurzel.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_opencloud_folders.py`

**Erwartete Evidenz** Root, drei oder mehr Ebenen, Unicode und freie Ordnerwahl funktionieren. Nur-Lese-Ziel navigierbar; fremde Ressourcen mit regulärem Konto abgewiesen.

<a id="oc-12e"></a>

### OC-12e · Bestätigte Version als Markdown oder Word

**Ausgangslage** Die Ergebnisse von OC-11 liegen vor. **Aufwand** 50 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `src/clinic/{routes_dictation_documents.py,dictation_documents.py}`, `static/js/clinic/document-ui.js`, `neu tests/clinic/test_opencloud_document_bytes.py`.

**Auftrag** Gemeinsamen Einstieg für vorhandene Word-Renderlogik extrahieren. Markdown aus unverändertem gespeichertem UTF-8-Text bereitstellen. Sichtbarkeit und zugehörige aktuelle Dokument-ID vor der Übertragung prüfen. Keine KI-Generierung.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_opencloud_document_bytes.py`

**Erwartete Evidenz** Markdown bytegleich zum Download, Word gleicher Briefkopf/Inhalt und Entwurfsstatus. FIDs mit Nullen, Präfix und fehlender FID. Veraltete/fremde Version abgewiesen. Bestätigte strukturierte Quell-FID und Export-FID unterscheiden sich nur in führenden Nullen: keinen Export ausführen. Ein anders benannter Zielordner löst keine Änderung aus.

<a id="oc-13"></a>

### OC-13 · Konfliktfreier DAV-Abschluss

**Ausgangslage** Die Ergebnisse von OC-12d, OC-12e liegen vor. **Aufwand** 80 Minuten. Erfahrenes Modell oder fachlicher Review der Identitäts-/Konsistenzentscheidungen.

**Lesepaket und Dateien** `deployment/opencloud-test/opencloud/{corpus.py,save_contract.py}`, `neu src/clinic/opencloud_upload.py und tests/clinic/test_opencloud_upload.py`.

**Auftrag** Nach bestätigtem Speichern exklusiven DAV-LOCK für den Namen beantragen. Nur 201 mit Token erlaubt ein PUT mit If-Bedingung. Remote-ID vorher sichern. LOCK 200 ohne PUT freigeben, 423 als belegt melden. Inhalt und Identität lesen, danach UNLOCK. Beleg für eigene leere Reservierungen und Ablauf der Sperre pflegen.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_opencloud_upload.py`

**Erwartete Evidenz** 30 echte Erstreservierungen. Vorhandenes Ziel erhielt LOCK 200 und UNLOCK 204 ohne PUT oder Änderung der Datei. Test der eigenen Anwendung deckt zwei gleichzeitige Aufträge, Ablauf und Unterbruch nach LOCK ab.

<a id="oc-14"></a>

### OC-14 · Operation, Doppelklick und Statusklärung

**Ausgangslage** Die Ergebnisse von OC-13 liegen vor. **Aufwand** 75 Minuten. Erfahrenes Modell oder fachlicher Review der Identitäts-/Konsistenzentscheidungen.

**Lesepaket und Dateien** `src/clinic/opencloud_upload.py`, `neu src/clinic/routes_opencloud_exports.py und tests/clinic/test_opencloud_operations.py`, `bestehendes DB-Migrationsmuster`.

**Auftrag** POST/GET-Vertrag verdrahten. DB-Eindeutigkeit pro Benutzer/operation_id, Reservierung je kanonischem Ordner und Zieldatei bei konkurrierenden Ploudrli-Aufträgen. Nach Timeout oder Worker-Neustart gespeicherte Remote-ID und Inhalt lesen. Keine neue Queue.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_opencloud_operations.py`

**Erwartete Evidenz** Doppelklick führt zu einer Operation. Rechte-/Versionswechsel abgewiesen. Unklares LOCK-/PUT-Ergebnis wird lesend geklärt oder als ungeklärt angezeigt. Keine stillen Konflikte.

<a id="oc-15a"></a>

### OC-15a · Dokumentkarte und Popup-Navigation

**Ausgangslage** Die Ergebnisse von OC-12d, OC-12e, OC-15v liegen vor. **Aufwand** 80 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `static/js/clinic/document-ui.js`, `static/js/app-dialog.js`, `tests/clinic/ui/dictation-document-tab.test.js`, `neu static/js/clinic/opencloud-save-dialog.js`, `clinic-spec/planning/OpenCloud_Gestaltungsvorlagen.md`, `tests/fixtures/prototypes/opencloud-save/index.html`.

**Auftrag** Bestehende Karte ergänzen. Vaults und tatsächliche Ordner, Zurück/Oben/klickbarer Pfad, Root und lange Pfade. Tastatur, Escape, Fokusrückgabe, 44/48-px-Aktionen. Während des Browsens ausschliesslich lesen. Beschriftungen, Reihenfolge, Fokus und mobiler Umbruch folgen der HTML-Vorlage. Alle Ziele und Rechte kommen im Produkt vom Backend.

**Prüfung** `rtk npm test -- tests/clinic/ui/dictation-document-tab.test.js`

**Erwartete Evidenz** Desktop/Mobil ohne abgeschnittene Aktionen. Abruf aller Seiten, kein Schreiben beim Öffnen, Navigieren oder Abbrechen. Bestehende drei Kartenaktionen nutzbar. Eine gemeinsame Liste mit allen lesbaren Einstiegen, ohne vorangestellte Typwahl. Der sichtbare Zielpfad bewahrt die Namen aus OpenCloud.

<a id="oc-15b"></a>

### OC-15b · Format, Speichern, Fehler und Wiederfinden

**Ausgangslage** Die Ergebnisse von OC-14, OC-15a liegen vor. **Aufwand** 60 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `static/js/clinic/opencloud-save-dialog.js`, `neu tests/clinic/ui/opencloud-save.test.js`, `clinic-spec/planning/OpenCloud_Gestaltungsvorlagen.md`, `tests/fixtures/prototypes/opencloud-save/index.html`.

**Auftrag** Dateiname/Endung für Markdown/Word mit Serverregeln abstimmen. Nur expliziten Speichern-Klick senden. Ungespeicherte Änderungen und lesbare Ziele erklären. Nach bestätigtem Erfolg Namen, Ziel und Link zeigen. Vor Absenden Zielpfad und Hinweis «Für die Kopie gelten die Zugriffsrechte dieses Ordners.» zeigen. Lesbare Ziele ohne Schreibrecht tragen «Nur lesen».

**Prüfung** `rtk npm test -- tests/clinic/ui/opencloud-save.test.js`

**Erwartete Evidenz** Doppelklick, Konflikt, Ablauf, Netzfehler und Versionswechsel je sichtbarer Status. Nur bestätigte Datei lässt sich als derselbe Nutzer öffnen. Nach Abbruch kein LOCK, PUT, MKCOL oder MOVE. Zustände mit derselben Aufgabe am Prototyp und an der echten UI in beiden Bildschirmgrössen vergleichen.

<a id="oc-16a"></a>

### OC-16a · Simuliertes Interview vor der UI-Entscheidung

**Ausgangslage** Die Ergebnisse von OC-02, OC-15v liegen vor. **Aufwand** 45 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `scripts/persona_panel/{persona_panel.py,personas/}`, `clinic-spec/evidence/opencloud/persona-interview.json`, `historischer P16-Bericht`, `clinic-spec/planning/OpenCloud_Gestaltungsvorlagen.md`, `scripts/persona_panel/opencloud_2x6.py`.

**Auftrag** Alle zwölf vorhandenen Rollen gemäss Aufgabenmatrix mit dem Originalrunner zum beschriebenen Dialog befragen. Historische P16-Ergebnisse separat ausweisen. Jede neue Anregung einer Ansicht und einem Produkt-WP zuordnen. Zwei Prozesse mit je sechs verschiedenen IDs und 60 000 Tokens gleichzeitig starten. Identischen Interviewtext verwenden, Originalberichte getrennt halten und nach Persona-ID zusammenführen.

**Prüfung** `rtk env PERSONA_PANEL_MODEL=grok-4.7 python3 scripts/persona_panel/opencloud_2x6.py start /var/lib/ploudrli-oc-test/panels/20261202-opencloud-grok`

**Erwartete Evidenz** Je Persona Antwort oder dokumentierter Laufzeitblocker. report.md und raw.json mit überprüfbaren Aussagen referenzieren. Empfehlungen mit Entscheidung und Akzeptanzkriterium protokollieren. Zwölf eindeutige IDs, keine Überschneidung, zwei Paar Originalberichte und ein Gesamtbericht mit originaler Quelle je Antwort.

<a id="oc-16b"></a>

### OC-16b · Realer Ploudrli-End-to-End-Test

**Ausgangslage** Die Ergebnisse von OC-15b, OC-10 liegen vor. **Aufwand** 90 Minuten. Erfahrenes Modell oder fachlicher Review der Identitäts-/Konsistenzentscheidungen.

**Lesepaket und Dateien** `tests/clinic/browser/`, `neu tests/clinic/browser/test_opencloud_export.py`, `deployment/opencloud-test/{identity,opencloud}/README.md`, `clinic-spec/planning/OpenCloud_Gestaltungsvorlagen.md`.

**Auftrag** Staging mit synthetischen Konten, beide Formate und Originaldownloads, gewählter Vault/Root/tiefer Pfad. Netzwerkzählung vor Absenden und nach Abbrechen. Reale Rücklese, Dateiname, FID, richtiger Benutzer und Link. Screenshots nur synthetisch. Mit allen zwölf Testkonten jeweils den vorgesehenen Sichtbarkeitsfall ausführen. Technische Nachweise und visuelle Abweichungen getrennt erfassen.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/browser/test_opencloud_save_dialog.py` prüft den Produktdialog im Browser. Die separat durchgeführte Live-Prüfung mit OpenCloud steht in den Prüfprotokollen unter `Live/Bedienerskript.json`. Dateiname, FID, Zielordner und Rücklese gegen die bestätigte Quellversion vergleichen.

**Erwartete Evidenz** Reale positive/negative Matrix, Netz-/Namenskonflikt, Rechteentzug, abgelaufene Anmeldung, Mobil und Desktop. Ploudrli-Inhalt und Freigaben unverändert. Testinstanzen bleiben verfügbar. Eine private gespeicherte Ploudrli-Quelle aus einem Team-Ordner als berechtigtes zweites Teammitglied öffnen; dieselbe Person erhält weiterhin keinen Zugriff auf das private Original. Das Testkonto ohne Team-Mitgliedschaft kann die Kopie nicht lesen. Die mobile Abnahme umfasst eine geöffnete native Bildschirmtastatur. Der fokussierte Dateiname und die Speicheraktion bleiben erreichbar. Separat Clientzugang für 17/33 und 33/33 prüfen. Services und SAHAG dürfen OpenCloud mit ihren eigenen Rechten verwenden. Mindestens ein Klinik- und ein Services-Konto durch beide tatsächlichen Anmeldewege führen. AP-OpenCloud allein erlaubt keinen Zugriff auf nicht freigegebene Spaces.

<a id="oc-16c"></a>

### OC-16c · Simulierter Desktop- und Mobil-Walkthrough

**Ausgangslage** Die Ergebnisse von OC-15b, OC-16a, OC-16b liegen vor. **Aufwand** 45 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `scripts/persona_panel/{persona_panel.py,capture.py}`, `tests/clinic/test_persona_panel_capture.py`, `eigener Staging-Capture aus OC-16b`, `clinic-spec/planning/OpenCloud_Gestaltungsvorlagen.md`.

**Auftrag** Alle zwölf vorhandenen Rollen den eigenen synthetischen Ploudrli-Dialog beurteilen lassen. Ansichten 390×844 und 1440×900. Automatische Own-View nur auf speakr.joelduss.xyz; Schreibdienst auf die Arbeitsliste führen. Für den geöffneten Dialog pro Rolle die zulässigen, vorab geprüften eigenen Staging-Screens aus OC-16b an den Bildmodus des Runners übergeben. Keycloak-/OpenCloud-Weiterleitungen separat technisch prüfen. Die fachlichen Gruppen gemäss Ploudrli-Personagruppen.md unterscheiden (17 Versorgung und Patientendokumentation, 15 Klinik Services, eine SAHAG-Persona). Den ergänzenden Marken- und Bedienreview mit Vera Aeschlimann (marketing_ci_ux) separat ausführen. Synthetische Staging-Aufnahmen bereitstellen; klinische oder administrative Zugänge sind dafür nicht erforderlich. Fragen zur eigenen Diktataufnahme nur klinischen Personen mit passender Tätigkeit stellen. Alle anderen ausschliesslich zu den für sie relevanten Themen befragen, etwa Dokumentbearbeitung, Ablage oder Gestaltung.

**Prüfung** `rtk python3 scripts/persona_panel/persona_panel.py walkthrough 'OpenCloud: eigener Speicherdialog' /tmp/oc-staging/sozialarbeit-desktop.png /tmp/oc-staging/sozialarbeit-mobil.png --personas sozialarbeit --cap-tokens 10000`

**Erwartete Evidenz** Je Originalrolle eigene Staging-Bilder bei 390×844 und 1440×900 und ein Paar report.md/raw.json oder konkreter Blocker. Aufgaben für Anmeldung, Vault, Navigation, Leserechte, Abbruch und Öffnen auswerten. Gefundene Hürden dem betroffenen Produkt-WP zuordnen. Separater Originalbericht und Rohdaten für die Marketingperspektive, mit Ansicht, nächstem Schritt und begründeter Designentscheidung.

**Ausgeführte Prüfung der zwölf Originalrollen** Staging war für die Aufnahmen 139,8 Sekunden auf den gegateten Kandidaten geschaltet. Der ursprüngliche Dienst war danach wieder unter seiner bisherigen Route erreichbar. Alle zwölf Originalrollen erhielten je einen freigegebenen Bildsatz aus ihrem zulässigen Bereich. Vier Originalantworten im ersten Budgetfenster und acht im genehmigten Nachlauf ergeben zwölf Bildantworten bei 251 154 Tokens. Die 43 Bilder deckten sieben eigene Dokumentabläufe, drei zugeteilte Schreibdienstaufträge und zwei eigene Kontoansichten ab. Zwei freigegebene Bilder der öffentlichen Anmeldung gehören zum separaten Designinterview mit Vera Aeschlimann. [Beobachtungen und Gegenproben](../docs/21_OpenCloud_Testumgebung_und_Export.md#was-die-rollen-auf-den-staging-bildern-erkannten)

<a id="oc-16d"></a>

### OC-16d · Erkennen des aktuellen Speicherorts

**Auftrag nach fachlicher Freigabe** 35 Minuten Auswertung, Modelllauf und Gates separat. Ein günstiges Modell kann die Antworten nach dem folgenden Schema auswerten. Vorausgesetzt sind OC-16c, freigegebene synthetische Bilder aus `Ploudrli-OpenCloud-Personatest.zip` und ein genehmigtes Interviewbudget. Das Ergebnis ist ein Kurzprotokoll je Rolle und Bildschirmgrösse. Die Prüfung ändert keine Produktdatei.

**Lesepaket und Schritte** Im [Dialog](../../static/js/clinic/opencloud-save-dialog.js) die Anzeige für aktuellen Ort, Unterordner und Fokus lesen. Ambulante Medizin und klinische Psychologie sehen ihren zulässigen Desktop- und Mobilbildsatz. Zuerst ohne Hinweis den Zielort benennen lassen, dann dieselbe Frage im Hauptverzeichnis und im geöffneten «Allgemein» mit sichtbarem Kind «Unterlagen» stellen. Nur wo der eigene Bildsatz die Aufgabe zeigt, die Antwort werten. Für die Gegenprobe «Unterlagen» im zulässigen Testbereich ausdrücklich öffnen und die Vorhersage mit dem tatsächlichen Pfad vergleichen. Ist eine ergänzende Aufnahme nötig, setzt sie erneut ein freigegebenes Staging-Fenster voraus.

**Kriterium und Beleg** Vor der Bereichswahl gibt es kein gültiges Ziel. Nach dem Öffnen des Bereichs ist dessen Hauptverzeichnis gültig. Unter «Allgemein» wechselt der Zielpfad erst beim Öffnen von «Unterlagen». Den je Zustand erwarteten Pfad, wörtliche Vorhersage, Treffer oder Abweichung und tatsächlich gezeigtes Bild festhalten. Mit Sozialarbeit und Pflege zusätzlich prüfen, ob sie bei bewusst verschiedenem Fallordner die unveränderte FID der Quelle und den gewählten Speicherort benennen. Eine Variante kann beide Angaben getrennt beschriften. Keine FID aus Ordnernamen vergleichen oder ableiten, keine Ablage wegen des Namens sperren. Technische Gegenprobe mit `rtk npm test -- tests/clinic/ui/opencloud-save.test.js`. Die fachliche Leitung entscheidet anhand der Antworten, ob eine klarere Pfad- oder Fokusdarstellung erprobt wird.

<a id="oc-16e"></a>

### OC-16e · Leserkreis der exportierten Kopie erklären

**Auftrag nach fachlicher Freigabe** 35 Minuten Auswertung zuzüglich Modelllauf und Gates. Ein günstiges Modell kann Originalantworten den Beobachtungen zuordnen. Voraussetzung ist OC-16c mit freigegebenem Material und Interviewbudget. Ergebnis ist ein Vergleich persönlich/gemeinsam. OC-16d und OC-16e können dieselben bereits genehmigten Aufnahmen verwenden, die Auswertungen erfassen unterschiedliche Fragen.

**Lesepaket und Schritte** [Space-Rechte und Prüfanleitung](../../deployment/opencloud-test/opencloud/README.md), Schutz des Originals im [SDD](../docs/21_OpenCloud_Testumgebung_und_Export.md#persönlicher-vault-team-vaults-und-klinik-vault) sowie die vorhandenen persönlichen und gemeinsamen Ansichten lesen. Assistenzärztin und ambulante Psychologie vor dem Speichern fragen, wer die Kopie am gewählten Ziel lesen könnte, welche Rechte am Original gelten und was sie bei unklarem Empfängerkreis tun würden.

**Kriterium und Beleg** Die Antwort ordnet die Kopie den effektiven OpenCloud-Zielrechten zu und behandelt die Ploudrli-Freigabe separat. Welche Einzelpersonen lesen dürfen, kann bei fehlender Empfängeranzeige offenbleiben. Pro Rolle und Bild die Antwort mit der bekannten Test-ACL und der vorhandenen Lese- oder Verweigerungsquittung abgleichen. `rtk venv/bin/python -m pytest -q tests/clinic/test_opencloud_navigation.py` prüft den technischen Navigationsvertrag. Eine Änderung des Hinweises benötigt einen eigenen Entscheid. Die Aufgaben erfordern weder eine Empfängerliste noch eine Rechteverwaltung in Ploudrli.

<a id="oc-17"></a>

### OC-17 · Betrieb, Entzug und gezielter Rückbau

**Ausgangslage** Die Ergebnisse von OC-10 liegen vor. **Aufwand** 55 Minuten. Günstiges Modell mit Betreiber für Live-System.

**Lesepaket und Dateien** `deployment/opencloud-test/{README.md,ad/inventory.py,identity/check_revocation.py,opencloud/README.md}`.

**Auftrag** Status, TLS, Neustart, Sicherung und Rückbau je eigenem Dienst beschreiben. Inventar auf Test-OU, Ownership-Marker und GUID begrenzen. Gruppen- und Kontosperrverzögerungen messen und Testzustand wiederherstellen.

**Prüfung** `rtk python3 deployment/opencloud-test/ad/inventory.py --dry-run`

**Erwartete Evidenz** Alle aktuell verwalteten Benutzer und Gruppen anhand der geprüften Testmatrix, der gespeicherten GUIDs und der Eigentumsmarker identifiziert. Das historische Inventar mit 20 Objekten beschreibt nur den ersten Teststand. Unbekannte Objekte und OUs ohne registrierte GUID sind vom Rückbau ausgeschlossen. Kein Datenverlust, bestehende Routen/Volumes erhalten. Betriebsbericht mit Zeiten.

<a id="oc-18"></a>

### OC-18 · Verzeichnisleser und Gruppenkatalog

**Ausgangslage** Die Ergebnisse von OC-04 liegen vor. Die Leser-Quittung vom 3. Dezember 2026 liegt ebenfalls vor und wird nicht erneut als Produktabnahme gewertet. **Aufwand** 50 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `clinic-spec/docs/21_OpenCloud_Testumgebung_und_Export.md`, `deployment/opencloud-test/identity/{directory_reader.py,verify_directory_reader.py}`, `neu src/clinic/keycloak_directory.py und tests/clinic/test_keycloak_directory.py`.

**Auftrag** Den Dienstclient `ploudrli-directory-reader` nur lesend für den Gruppenkatalog verwenden. Realm-Gruppen seitenweise übernehmen. Schlüssel sind Issuer und Realm-Gruppen-ID. Anzeigename und, soweit die Föderation sie liefert, AD-objectGUID getrennt speichern. Benutzer nur für die spätere Zuordnung über Keycloak-sub und LDAP_ID lesen. Kein Schreibaufruf gegen Keycloak, kein reguläres Exporttoken und keine Space-Rechte. Secret und Token bleiben serverseitig.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_keycloak_directory.py`

**Erwartete Evidenz** Ein Fixtur-Katalog trennt AD-objectGUID, Keycloak-Benutzer-ID und Realm-Gruppen-ID. Der Katalogschlüssel ist nur die Realm-Gruppen-ID mit Issuer. Die Live-Quittung in Commit `b71c43590` des Geschwisterworktrees `oc-directory-reader` bleibt der Leser-Beleg: drei Token-Rollen, drei Admin-GET mit 403, stabile Seiten. Sie ist kein bestandener Produktkatalog.

<a id="oc-19"></a>

### OC-19 · Zuordnung bei der Anmeldung

**Ausgangslage** Die Ergebnisse von OC-18, OC-12a liegen vor. **Aufwand** 70 Minuten. Erfahrenes Modell oder fachlicher Review der Identitäts-/Konsistenzentscheidungen.

**Lesepaket und Dateien** `src/clinic/{identity.py,routes_keycloak_login.py}`, `src/models/organization.py`, `neu src/clinic/keycloak_group_map.py und tests/clinic/test_keycloak_group_map.py`.

**Auftrag** Bei erfolgreicher Keycloak-Anmeldung eines bereits verknüpften Kontos mit erfüllter AP-Ploudrli-Prüfung die expliziten Zuordnungen anwenden. Nur eine bestehende `group.id` mit Mitgliedsrolle `member`. `is_admin`, `is_identity_admin`, `create_groups` und Gruppenrolle `admin` abweisen. Manuelle Mitgliedschaften und manuelle Gruppenrollen behalten. Eine fehlgeschlagene Lesung entzieht nichts. Ausgeschaltete Integration vergibt nichts Neues. Personen ausserhalb von AP-Ploudrli erhalten weder Login noch Mitgliedschaft. Die lokale Anmeldung ohne neuen Verzeichnisstand ändert die Zuordnung nicht. OpenCloud nicht aufrufen. In der Loginroute von OC-12a nur den einen Aufruf ergänzen.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_keycloak_group_map.py`

**Erwartete Evidenz** Klinikkonto erhält nur die zugeordnete bestehende Gruppe als member. Services- und SAHAG-Konto bleiben ohne Ploudrli-Zugang und ohne neue Mitgliedschaft. Manuelle Mitgliedschaft übersteht Wegfall und Lesefehler. Administratorziele werden abgewiesen. Kein OpenCloud-Aufruf.

<a id="oc-20"></a>

### OC-20 · Administration Keycloak

**Ausgangslage** Die Ergebnisse von OC-11, OC-18, OC-19 liegen vor. **Aufwand** 60 Minuten. Günstiges Coding-Modell geeignet.

**Lesepaket und Dateien** `templates/admin.html`, `src/clinic/routes_preferences.py als Vorbild für CSRF und If-Match`, `neu src/clinic/routes_keycloak_admin.py und tests/clinic/test_keycloak_admin.py`.

**Auftrag** GET und PUT `/api/clinic/v1/admin/keycloak` gemäss SDD registrieren. Aktive Site-Administration, CSRF-Header und Revisionsprüfung testen. Unter Administration → Andere Dienste nur den Abschnitt Keycloak ergänzen. Die OpenCloud-Felder aus OC-11 nicht ändern. Speichern ist ein sichtbarer Knopf, mindestens 44 px und auf Berührung 48 px, mit sichtbarem Fokus. Eine primäre Aktion. Hochdeutsch mit «ss». Zuordnungen wählen vorhandene lokale Gruppen. Globale Administratorrollen werden nicht angeboten.

**Prüfung** `rtk venv/bin/python -m pytest -q tests/clinic/test_keycloak_admin.py`

**Erwartete Evidenz** Berechtigte Person liest und speichert mit gültigem CSRF und passender Revision. Veraltete Revision ergibt 409, fehlendes If-Match 428, fehlendes CSRF oder fehlendes Adminrecht 403, administratives Ziel 422. Normale Benutzer erhalten 403. Antwort und Protokoll enthalten keine Zugangsdaten. Der OpenCloud-Abschnitt bleibt unverändert.

<a id="oc-21"></a>

### OC-21 · Live-Abnahme der Gruppenzuordnung

**Ausgangslage** Die Ergebnisse von OC-18, OC-19, OC-20 liegen vor. **Aufwand** 55 Minuten. Günstiges Modell mit Betreiber für Live-System.

**Lesepaket und Dateien** `deployment/opencloud-test/identity/verify_directory_reader.py`, `tests/clinic/test_keycloak_admin.py`, `clinic-spec/docs/21_OpenCloud_Testumgebung_und_Export.md`.

**Auftrag** Auf der Testumgebung eine explizite Zuordnung einer Realm-Gruppe auf eine bereits vorhandene lokale Gruppe speichern. Mit einer Klinikperson aus AP-Ploudrli anmelden und nur diese Mitgliedschaft prüfen. Mit einer Services-Person prüfen, dass Ploudrli verweigert bleibt und OpenCloud im eigenen Benutzerkontext erreichbar bleibt. Eine veraltete Admin-Revision abweisen. Den lesenden Client erneut quittieren, ohne sein Recht zu erweitern. Keine globale Administratorrolle vergeben und keine manuelle Mitgliedschaft entfernen.

**Prüfung** `rtk python3 deployment/opencloud-test/identity/verify_directory_reader.py --evidence /tmp/ploudrli-directory-reader-oc21.json`

**Erwartete Evidenz** Neue Quittung mit denselben drei Token-Rollen und verweigerten Admin-GET. Getrennte Produktnotiz für die Klinikperson, die ausgeschlossene Person und die abgelehnte Revision. Die Quittung vom 3. Dezember 2026 ersetzt diese Abnahme nicht. OpenCloud-Space-Rechte bleiben die bereits gemessenen.
