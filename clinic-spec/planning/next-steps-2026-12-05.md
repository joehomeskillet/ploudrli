# Nächste Arbeitspakete (Stand 5. Dezember 2026, 18:40 Uhr)

Dieses Dokument ist nur ein Plan. Es ändert kein Produktverhalten und keinen Status in `backlog.json`, `web-parity-gaps.json`, `parity-matrix.json` oder `tests/acceptance.json`. Alle 13 WG bleiben `open`. Basis: `46c8f3b4c` (`integrate/train-20261205-1436`).

## Ausgangslage

- `tests/acceptance.json`: 39 von 252 Tests `passed`, 213 `not_run`, keiner `blocked`. Alle 101 Original-BT sind `not_run`.
- `backlog.json` (34 Aufgaben): 1 `passed`, 4 `deployed_to_staging`, 14 `in_progress`, 15 `not_started`. Die Stände von S- und P-Paketen hinken dem Code teilweise nach.
- Admin-Register: 22 Seiten, 28 Zustände `passed`, 699 `not_run`.
- Weblücken: Die Webalternativen WG-WP-01, 02, 04, 05, 07 und 09 sind im Code beziehungsweise als Beleg vorhanden, WG-WP-06 ging in DM-07 auf. WG-WP-08 hat die Messspalte im Protokoll, die Messung fehlt. WG-WP-03 wird nicht gebaut (O-WG-03).
- Geräteverwaltung: DM-00 bis DM-07 sind im Code (Gerätedienst nur mit Simulator). Offen sind DM-08 bis DM-10.
- Live-Diktat: Der Staging-Durchlauf nach dem Deploy mit ausgeliefertem Code speicherte 3 von 3 Sätzen (Protokoll `.wp/e2e/nach-deploy.json` im Worktree `live-staging-check`, nicht eingecheckt). Der erste Satz (10 s Audio) war 34 s nach `ready` gespeichert. Ein Reststück von 2,3 s ergab den falschen Text «Nichts ist gestorben.» (Testaudio englisch, Erkennung auf Deutsch).
- Bereits in der Release-Warteschlange und deshalb hier nicht neu geplant: `fix/neu-aufnahme-css`, `feat/icon-02-anwenden`, `feat/admin-seiten-muster`, `docs/labortest-diktiergeraet`, `docs/release-notiz-2026-12-05`.

Aufwand: **S** = bis etwa 80 Zeilen in 1–2 Dateien oder eine kurze Prüfung. **M** = etwa 80–250 Zeilen in 2–4 Dateien oder ein halber Labortag. **L** = mehr Code, viele Belege oder mehrtägige Laborarbeit.

## Vorschlag Reihenfolge (Top 10)

| Rang | Paket | Nutzen für die Klinik | Aufwand | Abhängigkeiten / Blocker |
|---|---|---|---|---|
| 1 | **NS-01 Live-Diktat: keinen erfundenen Text bei kurzen Reststücken und Stille** | Im Bericht steht nichts, was niemand gesagt hat. | M | Synthetisches deutsches Testaudio; Prüfung mit echter Stille auf Staging (`not_run`, auch für die Zusammenfassung «Bis zum nächsten Mal.») |
| 2 | **NS-02 Live-Diktat: verständliche Rückmeldung beim Warten** (während der Erkennung und nach «Beenden»; Anzeige «0 Sätze» nach Neuladen klären) | Die Person weiss, dass gespeichert wird, und bricht nicht ab. | S | Nach NS-01 (gleiche Live-Dateien); Persona-Panel |
| 3 | **NS-03 Datenbank-Sicherung vor jedem Deploy mit Rückspielprobe** | Ein fehlerhafter Stand vernichtet keine Diktate. | M | `speakr-ci` liegt ausserhalb dieses Repositorys; Beitrag zu S10 und G-OPS |
| 4 | **NS-04 Reste aus dem Persona-Lauf b9** (Ausgaberechte der Staging-Konten prüfen, gesperrte Ausgabetabelle, leerer Wortvorschlag-Dialog) | Schreibkräfte sehen nur, was sie tun können, und schliessen keine leeren Fenster. | S | Owner-Fragen F1 und F2 |
| 5 | **NS-05 Gerätelabor** (Laborplan L1–L11, Pedal- und Handmikrofonmessung WG-WP-08, Importnachweis P-223) | Klärt, ob die Philips-Geräte der Klinik importiert und gepflegt werden können. | M | Labor: Gerät SpeechMike / LFH 9600, Windows-Laborrechner, Termin (F5); Vorbereitung liegt in der Warteschlange |
| 6 | **NS-06 Einfügen in Word und LibreOffice Writer prüfen** (WG-WP-04, Laborteil) | Belegt, ob Absätze, Fett und Listen beim Einfügen erhalten bleiben. | S | Labor: Windows-Rechner mit Word; BT-EXP-004/005 bleiben `not_run` |
| 7 | **NS-07 iPhone-Abnahme der Handyaufnahme** (UX-HANDY-A1 bis A4, UX-LOGIN) | Ärztinnen und Therapeuten können sich auf die Aufnahme am Handy verlassen. | S | Echtes iPhone und Bedienperson (F6) |
| 8 | **NS-08 AWP-08: Regression und Übergabe der Verwaltung** (Register mit commitbezogenen Belegen, `--phase implementation`) | Jede Verwaltungsfunktion ist nach dem Umbau nachweislich erreichbar. | L | Nach Deploy von `feat/admin-seiten-muster`; die Bindung der Belege an den Commit ist noch nicht automatisiert |
| 9 | **NS-09 Abnahmewelle in Software und Backlog nachführen** (ohne Hardware ausführbare T-, X4- und WB-Tests; Stände von S00–S06, P01, P02, S07) | Zeigt ehrlich, was vor einem Pilot noch fehlt. | L | keine; `passed` nur mit echter Ausgabe |
| 10 | **NS-10 Spracherkennung: Fähigkeitsprobe und Tempo** (P10-Spike, Messung Live auf GPU gegen CPU) | Diktieren ohne lange Wartezeit; früh sichtbar, welche Profil- und Trainingsfunktionen fehlen. | M–L | G-ASR-PARITY; Owner-Frage F3; heute 14–18 s Erkennung je Satz auf CPU |

## Weitere Pakete (nach den Top 10)

### Ohne äussere Blocker

| Paket | Nutzen für die Klinik | Aufwand | Abhängigkeiten / Blocker |
|---|---|---|---|
| NS-11 Spracherkennungsmodell nach Neustart vorwärmen | Der erste Live-Satz des Tages scheitert nicht an der Ladezeit (gemessen 9,9 s). | S | Betrieb Staging |
| NS-12 UX-HANDY-A3: Vergleich Vorlage, Transkript und Zusammenfassung mit synthetischen Diktaten belegen | Zusammenfassungen von Sitzungen sind nachvollziehbar. | S | keine; M6 auf iPhone in NS-07 |
| NS-13 Verwaltung: Reste (altes Audit-Fixture `scripts/design/fixtures/diktiergeraete.html`, umrandete Teilflächen in «Fachrechte», DM-07 des Manifests) | Einheitliches Bild und eine Designprüfung, die die echte Geräteseite prüft. | S | Nach `feat/admin-seiten-muster` |
| NS-14 Dokumente nachführen (`PROGRESS.md` «Offene Grenzen» zur Upload-Integrität: `502c25f83` ist enthalten; Geräteplan Abschnitte zu OQ-5) | Entscheide beruhen auf dem richtigen Stand. | S | Korrektur vor der Nachführung gegen den Test belegen |
| NS-15 Bekannter Wackeltest im Audit-Log: Ursache finden | Prüfläufe werden schneller und glaubwürdiger. | S–M | Test nicht abschwächen |
| NS-30 Niedrige Befunde aus Persona-Lauf b9 (nicht Teil von `fix/persona-b9-befunde`: Texte für Schreibkraft und Word-Kopie, Hinweis «ohne Patientennamen» beim Entwurfsnamen, Schloss am Handy, grüne Linie, Hinweis zum Speichern mehrerer Dateien, Statussymbol, Rundung der Dauer) | Weniger Zögern bei wenig technikerfahrenen Personen. | S–M | Zuerst am aktuellen Stand nachprüfen |
| NS-16 Zentrale Vorgaben, Vorlagen und Metadaten (P04) | Einheitliche Vorgaben für alle Standorte, ohne IT vor Ort. | L | P01 |
| NS-17 Korrekturparität: Satz- und Wortanker, Tempo, Pedalmodi (P08) | Schreibkräfte in Bern korrigieren schneller. | L | P05; F7 (DOCX laden) |
| NS-18 Wortschatz, Befehle und Aussprachefälle (P09) | Weniger Korrekturen bei Fachwörtern. | L | P01, P04, P06; Wirksamkeitsnachweis (G-ASR-PARITY) |
| NS-19 Live-Diktat- und Ausgabeparität (P06, P11) und Importzentrale (P07) | Schliesst die grössten Funktionslücken gegenüber dem alten System. | L | P05, P08; für P07 zusätzlich S07 und Gerätelabor |

### Mit äusseren Blockern

| Paket | Nutzen für die Klinik | Aufwand | Abhängigkeiten / Blocker |
|---|---|---|---|
| NS-20 Keycloak-Verzeichnis auf der Testumgebung einrichten und belegen (Quelle ist gebaut, WG-WP-05) | Benutzer werden mit dem AD abgeglichen statt von Hand gepflegt. | S–M | Eigenes lesendes Dienstkonto (O-WG-05 entschieden); G-IWA, P-237 |
| NS-21 OpenCloud: Export und Rücklesen auf aktuellem Staging, Rollenabnahme (OC-16c) | Dokumente kommen nachweislich am gewählten Ort an. | S | Rollenkonten auf Staging; echtes iPhone offen |
| NS-22 Philips-SDK beantragen (Vorlage `docs/devices/philips-sdk-antrag.md`) | Ohne Antwort des Herstellers gibt es keine Gerätepflege aus Ploudrli. | S (Organisation) | Klinik oder IT stellt den Antrag (OQ-3); Rechtsprüfung AGPL |
| NS-23 DM-08 Herstelleradapter | Geräteeinstellungen werden beim Anschliessen von selbst übertragen. | L | SDK (NS-22), Labor (NS-05) |
| NS-24 DM-09 Gerätesoftware Ende zu Ende, DM-10 Nachweise | Gerätesoftware wird kontrolliert aktualisiert. | L | NS-23, Laborgerät, gesonderte Autorisierung zum Aufspielen |
| NS-25 Betrieb und Wiederherstellung (Rest S10: Handbücher, signierte Agentenpakete, Sourceangebot) | Der Betrieb ist bei Ausfall und Personalwechsel möglich. | L | S07, S08; G-OPS (Verantwortliche, RPO/RTO) |
| NS-26 KIS-Anbindung klären (S05 MockKIS bis echter Adapter, S11) | Berichte landen ohne Abtippen in der Krankengeschichte. | L | G-KIS: Herstellervertrag ines |
| NS-27 Entra- und LDAP-Aktivierung (S09) | Anmeldung mit dem Klinikkonto. | L | G-ENTRA, G-LDAP; kein Startblocker für den lokalen Pilot |
| NS-28 Remotesitzungen, Webhardware, Statistik (P12) | Klärt den Betrieb an den Arbeitsplätzen der Ambulatorien. | L | G-REMOTE; OSD-Q-21 gilt weiter |
| NS-29 Referenzvergleich 101 BT (P13) und Pilotmigration (S12) | Erst damit darf das alte System ganz abgelöst werden. | L | Alle Gates, echte Referenz im Labor, ausdrückliche Freigabe |

## Nicht vorgeschlagen

- WG-WP-03 (Einfügebestätigung): Owner «Noch nicht bauen».
- Handmikrofon ohne Browserfokus (nur Pause und Weiter): erst nach der Messung in NS-05 (O-WG-08).
- Markdown-Umschaltung: bleibt wie sie ist (O-MD-TOGGLE).
- Geräte-PIN und Aufnahmeverschlüsselung: nie (OQ-4, OQ-5).
- Feste Klinik-Obergrenzen für Admin-Einstellungen: nichts sperren (T-060).

## Owner-Fragen

| Nr. | Frage | Empfehlung | Betrifft |
|---|---|---|---|
| F1 | Soll nach «Beenden» im Live-Diktat das Fenster «Wörter und Sprachbefehle prüfen» wegbleiben, wenn es keine Vorschläge gibt? Dafür muss ein bestehender Kliniktest umgeschrieben werden. | Ja. | NS-04 |
| F2 | Soll die gesperrte Ausgabetabelle verschwinden, wenn jemand nicht ausgeben darf, und stattdessen ein Satz sagen, wer ausgibt? Dafür muss ein bestehender Test angepasst werden. | Ja. | NS-04 |
| F3 | Für die Erkennung fertiger Aufnahmen wurde am 18. November die Grafikkarte als Staging-Standard gewählt (W9). Darf auch das Live-Diktat, das heute über Speaches läuft, versuchsweise dort laufen (lokal, kein Cloud-Dienst)? | Ja, zuerst messen, mit Rückweg auf den heutigen Stand. | NS-10 |
| F4 | Soll die Fahne auf dem Knopf «Prüfmarken» entfallen, sodass sie nur noch «Prüfmarke einfügen» bedeutet? Offen seit ICON-02. | Entfallen, wie in ICON-00 (Q4) vorgeschlagen. | Warteschlange `feat/icon-02-anwenden` |
| F5 | An welchem Tag steht das Diktiergerät für das Labor bereit, und wer bedient den Windows-Laborrechner? | Ein halber Tag nächste Woche, eine Person aus der IT. | NS-05, NS-06 |
| F6 | Wer prüft auf einem echten iPhone, und wann? | Eine Stunde mit einer Checkliste, zusammen für alle offenen M-Prüfungen. | NS-07, NS-12, NS-21 |
| F7 | PAR-COR-001: Soll eine Schreibkraft eine DOCX-Datei von der Festplatte in den Schreibplatz laden können? | Nein, OSD-Q-13 schliesst den Dokumentimport aus. | NS-17 |
| F8 | Wird der Antrag für das Philips-SDK jetzt gestellt? | Ja, sofort durch Klinik oder IT, weil die Antwortzeit unbekannt ist. | NS-22 bis NS-24 |
| F9 | Soll die Klinik den Hersteller des KIS (ines) jetzt wegen des Schnittstellenvertrags anfragen? | Ja, die Anfrage kostet wenig und blockiert sonst die echte Ausgabe. | NS-26 |

## Quellen

`backlog.json`, `web-parity-gaps.json`, `blockers.json`, [wg-alternatives-plan.md](wg-alternatives-plan.md), [device-management-plan.md](device-management-plan.md), [WPS_ADMIN.md](../../docs/design/admin/WPS_ADMIN.md), `docs/design/admin/ADMIN_REGISTRY.json`, [Persona-Lauf b9](../evidence/persona/2026-12-04-b9/persona.md), [ICON_AUDIT.md](../../docs/design/ICON_AUDIT.md), [acceptance.json](../tests/acceptance.json), [PROGRESS.md](../PROGRESS.md). Ausserhalb des Repositorys gelesen: Handoff, Owner-Antwortregister, Release-Warteschlange und Arbeitsberichte der Worktrees im Hauptcheckout. Von den früheren Persona-Läufen (b6, b8) wurde nur der in b9 nachgeführte Vergleich berücksichtigt.
