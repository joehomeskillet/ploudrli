# Auditprotokoll

[English](../../admin-guide/audit-log.md)

Öffnen Sie **Administration → Protokolle & Auswertungen → Systemprotokoll** (`/admin#/system/audit`) mit der Administrationsrolle. Poolleitung oder Identitätsadministration allein berechtigen nicht dazu. Bei einem bestehenden Konto in **Benutzer** öffnet **Systemaktivität dieses Kontos** das Protokoll mit diesem Konto als Filter (`/admin#/system/audit?konto=<id>`).

Das Protokoll erfasst Anmeldungen, Inhaltszugriffe, Änderungen und Administration in `audit_event`. Es ist standardmässig eingeschaltet. Es ist von der Revisions- und Workflowhistorie eines Diktats getrennt; nicht jeder Vorgang in der Klinik-Anwendung erhält einen Eintrag in dieser Tabelle.

## Ereignisse suchen und exportieren

Filtern Sie nach Zeitraum, Benutzer, Ereignisgruppe, Ereignis, Aufnahme-ID, Ergebnis oder Akteurtyp. Datumswerte in den Serverfiltern sind UTC. Der Benutzerfilter erfasst das handelnde oder betroffene Konto. Klinik-Auditeinträge verwenden die ganzzahlige Aufnahme-ID, meist die ID der Ankeraufnahme des Diktats, nicht die Diktat-UUID.

Der Endpunkt für Browsersitzungen `GET /admin/audit-log` liefert die neuesten Ereignisse zuerst, standardmässig 50 und höchstens 500 Zeilen pro Anfrage. Aktualisieren Sie vor dem Blättern zu älteren Ergebnissen. Der Leser schreibt zuvor die wartenden Ereignisse seines eigenen Prozesses; Ereignisse anderer Worker können später eintreffen.

Wählen Sie CSV für eine Tabellenkalkulation oder JSONL zur automatisierten Auswertung. `GET /admin/audit-log/export` verwendet dieselben Filter und exportiert die ältesten Zeilen zuerst, begrenzt durch die höchste passende Ereignis-ID beim Exportstart. Halten Sie Filter, Zeitzone und höchste exportierte ID bei einer Untersuchung fest. Lesen und Exportieren erzeugen `audit.viewed` und `audit.exported`; wiederholte Ansichten werden innerhalb von 30 Minuten zusammengefasst.

Der Klinik-Fork bietet keinen allgemeinen API-v1-Zugang und keine persönlichen API-Tokens zum Abrufen des Protokolls. Maschinenzugangsdaten sind dem Importagent-Kanal vorbehalten. Verwenden Sie für dieses Protokoll die Browsersitzung einer berechtigten Administration.

## Inhalt einer Zeile

| Feld | Bedeutung |
|---|---|
| `id`, `created_at` | Steigende Ereignis-ID und UTC-Zeit |
| `event`, `event_group` | Ereignisname und Gruppe: `auth`, `access`, `change`, `admin` oder `audit` |
| `actor_kind`, `actor_user_id`, `actor_token_id` | Akteurtyp und zugehörige Konto- oder Token-IDs; historische Tokenereignisse können erhalten bleiben |
| `recording_id`, `recording_owner_id`, `target_user_id`, `group_id` | Für das Ereignis relevante IDs; nicht jedes Ereignis belegt jedes Feld |
| `outcome` | `success`, `denied` oder `failed` |
| `ip`, `user_agent` | Clientadresse gemäss IP-Einstellung und höchstens 160 Zeichen User-Agent-Information; bei Systemakteuren leer |
| `details` | Ereignisspezifisch erlaubte Werte; zu grosse Details werden durch einen Kürzungshinweis ersetzt |

Die Positivliste schliesst Transkripte, Zusammenfassungen, Notizen, Titel, Dateinamen, Suchanfragen, Passwörter, Einmalcodes und Providerfehlertexte aus. Kontoerstellung und historische Kontolöschung können einen Benutzernamen erfassen. Behandeln Sie Adressen, User-Agent-Informationen und Exporte als schützenswert. Die Zeilen haben keine Fremdschlüssel zu den referenzierten Konten oder Aufnahmen; diese Referenzen können daher die ursprünglichen Objekte überdauern. IDs anderer Tabellen können unter SQLite erneut vergeben werden; interpretieren Sie sie zusammen mit Zeitpunkt und Löschhistorie.

## Klinikereignisse

| Ereignis oder Gruppe | Bedeutung |
|---|---|
| `auth.login.succeeded`, `auth.login.failed`, `auth.login.locked`, `auth.logout`, `auth.password.changed` | Lokale Anmeldung, Sperre, Abmeldung und Passwortänderungen |
| `recording.content.read` | Diktatinhalt oder inhaltstragende Metadaten wurden gelesen; `details.part` bezeichnet Details, Korrektur, Historie, Kontext, Audio oder Zusammenfassung |
| `recording.media.played`, `recording.media.downloaded` | Wiedergabe oder Download über die Medienrouten einer Aufnahme |
| `recording.edited` | Namen geänderter Felder oder Workflowschritte, nicht deren Inhalt |
| `recording.archived`, `recording.unarchived` | Archivübergang einer Aufnahme mit Regel und Geltungsbereich |
| `recording.reprocessed`, `recording.job.canceled` | Angeforderte Verarbeitung oder Abbruch |
| `admin.user.*`, `admin.setting.changed` | Konto- und Einstellungsverwaltung; das Register enthält auch historische Upstream-Vorgänge |
| `admin.device.changed`, `admin.device.assigned`, `admin.device.secret_set`, `admin.device.job_created` | Verwaltung von Diktiergeräten: Änderungen an Gerät/Vorgabe/Arbeitsplatz, Benutzerzuordnungen, abgewiesene Versuche zum Setzen eines Verschlüsselungskennworts (nur Geräte-ID und Typ) und Geräteaufträge |
| Details zu `admin.device.changed` | `fields` nennt die Änderung; `device_id`, `profile_id`, `station_id` und `job_id` nennen das Objekt. Ein ersetzter oder abgebrochener Auftrag erhält eine eigene Zeile `job_cancelled`, eine durch den Schlüsselwechsel zurückgezogene Übernahme `job_reopened` und ein Schreibvorgang mit offenem Ausgang `job_unknown`. Eine abgelaufene Importreservierung schreibt `job_import_expired`, eine durch die Verwaltung aufgehobene (`POST …/devices/<Gerät>/jobs/<Auftrag>/release-import`) `job_import_released`. Die Reservierung endet 60 Minuten nach Ablauf der Schreibfrist (`PLOUDRLI_DEVICE_IMPORT_HOLD_MINUTES`, 15 bis 1440); die Zeile `job_import_expired` entsteht mit der nächsten Zustandsmeldung oder Verwaltungsaktion. Ein Zertifikatswechsel (`POST …/devices/stations/<Arbeitsplatz>/replace-certificate`) schreibt `station_certificate` und `station_signing_key`; altes Zertifikat und alter Schlüssel gelten sofort nicht mehr |
| Details zu `admin.device.job_created` | `device_id`, `job_id`, `kind`, `desired_revision` und `trigger`: `manual` (von der Administration ausgelöst) oder `auto` (vom Server erzeugt, zum Beispiel das neue Lesen des Gerätestands nach `job_unknown`) |
| `admin.firmware.package_changed` | Gerätesoftware-Paket hochgeladen, freigegeben oder zurückgezogen (`device_type`, `version`, `status`) |
| `clinic.kis.case_handoff` | Das KIS hat Ploudrli mit einer Fall-ID in der URL geöffnet. Eine Zeile pro Übergabe; `outcome` ist `success` bei gültiger Fall-ID und `denied` bei ungültiger oder abgelehnter. Die Fall-ID wird nicht gespeichert, und es wird nichts ins KIS zurückgeschrieben |
| `clinic.team.people.read` | Die Personenliste für die Seite **Fachrechte** der Teamleitung wurde gelesen (`GET /api/clinic/v1/identity/grant-people`). Eine Zeile pro ausgegebener Liste mit lesender Person, Zeitpunkt und `count`; keine ID und kein Name aus der Liste |
| `audit.viewed`, `audit.exported`, `audit.write_failed` | Protokollzugriff und Nachweise fehlgeschlagener Schreibvorgänge |

Das aktuelle Panel **KI-Zusammenfassung** erfasst jedes Lesen seines Zustands als `recording.content.read` mit `part=summary` und jede manuelle Erzeugungsanfrage als `recording.reprocessed` mit `kind=summary`. Änderungen in **Modellwahl** werden als `admin.setting.changed` für `clinic_task_models` erfasst; der Modellkonfigurationswert wird nicht in die Auditdetails übernommen.

Das Modul zur Bereinigung alter Stimmdaten registriert bei seiner Verwendung `admin.upstream_voice.purge`. Phase und Zähler unterscheiden einen abgeschlossenen Datenbankschritt von verbleibenden Dateiarbeiten. Ein Ereignisname im Register belegt weder eine entsprechende Klinikoberfläche noch einen unterstützten Vorgang.

## Veraltete und übernommene Ereignisse

Das Register enthält weiterhin übernommene Upstream-Ereignisse. Sie sind veraltet: Der Klinik-Fork bietet die Funktionen hinter den meisten davon nicht an (SSO-Kontoverknüpfung, persönliche API-Tokens, öffentliche Freigaben und Löschung, Ordner, Gruppen); diese Ereignisse treten daher normalerweise nicht auf. Ihr Vorhandensein im Register belegt nicht, dass die Funktion angeboten wird. E-Mail und KIS-Zustellung haben hier keine Ereignisse, weil der Fork sie nicht anbietet.

| Ereignis | Bedeutung |
|---|---|
| `auth.sso.linked`, `auth.sso.unlinked`, `auth.sso.link_requested` | Veraltet: Verknüpfung externer Identitäten; Entra ist nicht aktiv, siehe [Anmeldung](sso-setup.md) |
| `token.created`, `token.changed`, `token.revoked`, `token.first_used` | Veraltet: Lebenszyklus von API-Tokens; Tokens bleiben dem Importagenten vorbehalten |
| `recording.viewed`, `recording.downloaded`, `recording.exported` | Veraltet: übernommene Anzeige-, Download- und Exportvorgänge; Klinik-Lesezugriffe verwenden `recording.content.read` und `recording.media.*` |
| `recording.deleted`, `recording.audio.deleted` | Veraltet: Löschung; der Klinik-Fork archiviert statt zu löschen, siehe [Aufbewahrung](retention.md) |
| `admin.user.created`, `admin.user.changed`, `admin.user.password_set`, `admin.user.unlocked`, `admin.user.role_changed`, `admin.user.deleted` | Ereignisse der Kontoverwaltung (die Gruppe `admin.user.*` oben) |
| `admin.retention.run` | Veraltet: übernommener Aufbewahrungslauf |
| `admin.inquire.processed` | Veraltet: Anfragen an den entfernten Inquire-Assistenten |
| `group.created`, `group.changed`, `group.deleted`, `group.member.added`, `group.member.role_changed`, `group.member.removed` | Übernommene Gruppenverwaltung; die Poolverwaltung hat eigene Verlaufstabellen |
| `audit.pruned` | Veraltet: Bereinigungsnachweis; der Klinik-Bereinigungsjob löscht keine Zeilen (siehe unten) |

## Pflichtnachweise und Lücken

Eine aktive Standortadministration kann fremde Transkripte oder Audiodateien über die eigenen Admin-Inhaltsrouten ohne Begründungsabfrage öffnen. Vor jeder erfolgreichen Öffnung muss die Auditzeile gespeichert sein; andernfalls antwortet der Server mit `503 audit_unavailable` und liefert keinen Inhalt. Dieser Lese- oder Wiedergabezugriff erteilt keine Bearbeitungs-, Freigabe- oder Exportrechte.

Lassen Sie `audit_log_enabled` und `audit_log_record_views` eingeschaltet: Das Ausschalten der ersten Einstellung verhindert diese Admin-Inhaltszugriffe; das Ausschalten der zweiten verhindert zusätzlich die Admin-Audiozugriffe. Die reine Metadatenübersicht der Administration schreibt selbst kein Inhaltsleseereignis. Jede fremde Diktatzeile, die die Arbeitsliste einer Standortadministration liefert, erhält ein eigenes Leseereignis mit `part=worklist`.

Archivübergänge einer Aufnahme und ihr verpflichtender Auditnachweis werden gemeinsam gespeichert. Auch Workflow-Senden, Abnahmeschritte und endgültige Freigabe benötigen transaktionale Nachweise. Der eigene Eintrag des Archivworkflows ist von einem Aufbewahrungsübergang einer Aufnahme getrennt; siehe [Aufbewahrung](retention.md).

Manche gewöhnlichen Lesezugriffe werden dedupliziert. Ablehnungen durch den Klinik-Routenwächter erzeugen nicht automatisch eine Auditzeile. Das Kopieren von Text oder Speichern einer bereits gelieferten Datei im Browser ist für den Server nicht sichtbar. Pool- und Rechtehistorie, Einwilligungshistorie, Ausgabequittungen und Diktatrevisionen besitzen zudem eigene Tabellen; dieses Protokoll ersetzt sie nicht.

## Konfiguration

Setzen Sie diese Werte in **Systemeinstellungen**. Gespeicherte Einstellungen haben Vorrang vor den entsprechenden Umgebungsvariablen.

| Einstellung | Umgebung | Standard und Wirkung |
|---|---|---|
| `audit_log_enabled` | `AUDIT_LOG_ENABLED` | `true`; schaltet gewöhnliche Ereignisse ein oder aus. Auditvorgänge, Änderungen der Auditeinstellungen und ausdrücklich verpflichtende Ereignisse bleiben erfasst. |
| `audit_log_retention_days` | `AUDIT_LOG_RETENTION_DAYS` | `365`; `0` hebt die Altersgrenze auf. Die Klinikbereinigung behält auch Zeilen jenseits der Grenze. |
| `audit_log_store_ip` | `AUDIT_LOG_STORE_IP` | `full`; `truncated` behält das IPv4-/24- oder IPv6-/48-Präfix, `off` lässt die Adresse weg. |
| `audit_log_record_views` | `AUDIT_LOG_RECORD_VIEWS` | `true`; ausgeschaltet entfallen gewöhnliche Aufnahmeansichts- und Wiedergabeereignisse, nicht Downloads oder Inhaltsleseereignisse. |

## Schutz, Aufbewahrung und Fehler

ORM-Listener verweigern Änderungen und Löschung von Auditzeilen. Zusätzlich richtet die Anwendung bei jedem Start Datenbanktrigger auf `audit_event` ein, die `UPDATE`, `DELETE` und unter PostgreSQL `TRUNCATE` ablehnen. Ein Trigger allein bindet den Tabelleneigentümer nicht, denn dieser darf ihn entfernen. Trennen Sie unter PostgreSQL den Eigentümer wie unten beschrieben. Die Seite des Auditprotokolls nennt den aktuellen Stand: **Vollständig** (getrennter Eigentümer), **Nur teilweise** (nur Trigger; beim Start zusätzlich als Warnung protokolliert) oder **Fehlt**. Lücken bei Ereignis-IDs allein beweisen keine Löschung, da auch Rollbacks und Deduplizierung Lücken hinterlassen können.

### Getrennter Audit-Eigentümer (PostgreSQL)

`scripts/clinic_audit_owner.py` überträgt `audit_event`, die ID-Sequenz, die Triggerfunktion und das Schema an die Rolle `audit_owner`, die sich nicht anmelden kann. Der Datenbankzugang der Anwendung behält auf der Tabelle nur `SELECT` und `INSERT`. Gehört ihm die Datenbank, geht auch deren Eigentum an `audit_owner`.

1. Datenbank sichern und die Sicherung prüfen. Anwendung stoppen.
2. `AUDIT_ADMIN_DATABASE_URL` auf eine Superuser-Verbindung zur Anwendungsdatenbank setzen. Nicht in die Anwendungskonfiguration übernehmen.
3. Trockenlauf: `python scripts/clinic_audit_owner.py --app-role <Zugang der Anwendung>`. Jede Anweisung wird ausgegeben und danach zurückgerollt.
4. Anwenden: denselben Befehl mit `--apply` wiederholen. Er bricht ohne Änderung ab, wenn der Zugang Auditzeilen weiterhin verändern könnte.
5. Anwendung starten und prüfen, dass die Auditseite **Vollständig** meldet.

Der Zugang der Anwendung muss eine einfache Rolle sein. Meldet sich die Anwendung noch als Superuser an (`POSTGRES_USER` des offiziellen Images), geben Sie bei `--app-role` einen neuen Rollennamen an und dessen Passwort in `AUDIT_APP_PASSWORD`. Das Skript legt die Rolle an und überträgt ihr die Objekte der Anwendung im Schema. Stellen Sie vor dem Start `SQLALCHEMY_DATABASE_URI` auf diesen Zugang um.

Rückbau: Anwendung stoppen, Befehl mit `--rollback` (Trockenlauf) und dann mit `--rollback --apply` ausführen. Beide Richtungen lassen sich wiederholen. Die Rollen bleiben bestehen; nach dem Wechsel auf einen neuen Zugang stellen Sie die bisherige Datenbank-URL wieder her.

Muss ein späteres Update den Aufbau von `audit_event` ändern, braucht es diesen Rückbau, einen Start der Anwendung und erneutes Anwenden.

### Privilegierte Eingriffe und Restrisiko

| Wer | Kann weiterhin | Verlangter Umgang |
|---|---|---|
| PostgreSQL-Superuser | Trigger abschalten, Zeilen ändern oder löschen, Eigentum ändern | Nur namentlich benannte Personen, nie in der Anwendungskonfiguration; jeder Eingriff zu zweit; Datum, Grund, Anweisungen und Personen ausserhalb dieser Datenbank festhalten |
| Administration von Host oder Container | Datenbankdateien erreichen, Superuser werden, das Volume ersetzen | Hostzugang beschränken; unabhängige Kopien aufbewahren |
| Zuständige für Sicherung und Wiederherstellung | Den Verlauf durch eine ältere oder bearbeitete Kopie ersetzen | Sicherungen und Exporte getrennt schützen; jede Wiederherstellung festhalten |
| Eine übernommene Anwendung | Falsche Zeilen hinzufügen oder keine neuen mehr schreiben; gespeicherte Zeilen kann sie nach der Trennung weder ändern noch entfernen | `AUDIT-FALLBACK`-Zeilen und unerwartetes Ausbleiben prüfen |

Ohne die Trennung kann der Zugang der Anwendung die Trigger selbst entfernen. Gegen die genannten Rollen ist der Schutz kein Nachweis, und es gibt keine externe manipulationssichere Kopie.

### Aufbewahrung

Die tägliche Klinikbereinigung löscht keine Auditzeilen. Sie protokolliert `Audit pruning withheld (separate_privileged_retention)` und die Anzahl jenseits der Altersgrenze. Der Helfer für privilegierte Aufbewahrung prüft nur eine Richtlinie und zählt geeignete Zeilen; er ist kein Löschdienst. Archivierungs- und Wiederherstellungsereignisse sind auch ausserhalb des Klinikmodus vor gewöhnlicher Bereinigung geschützt.

Fehlt ein erwartetes Ereignis auch nach Aktualisierung, prüfen Sie geschützte Dienstprotokolle auf `AUDIT-FALLBACK` und nachfolgende `audit.write_failed`-Zeilen. Bewahren Sie die Fallback-Nachweise bei der Untersuchung auf. Diese Einträge melden fehlgeschlagene Schreibvorgänge; sie rekonstruieren die fehlenden Datenbankereignisse nicht automatisch.

Siehe [Datenschutz](privacy.md) zur Datenhandhabung und [Dateispeicher](storage.md) zu Sicherungen.
