# gpu-asr v2 – OpenVINO-ASR als einziger Spracherkenner von Ploudrli (SDD)

Stand: 8. Dezember 2026. Branch `docs/gpu-asr-sdd` (ab `fork/dev`, Bezugsstand `d0701f1f4`).
Art: Spec-Driven Design (Anforderungen, Design, Aufgaben) als Planungsdokument. **Kein Produktcode. Kein Statuswechsel in `backlog.json` oder `tests/acceptance.json`. Nichts wurde ausgerollt, committet oder am Betrieb verändert.**

Auftrag des Owners (8. Dezember 2026): Die CPU-Variante (Speaches 0.8.3) soll weg; es bleibt nur die OpenVINO-Variante (`gpu-asr`). Dafür braucht `gpu-asr` einen Realtime-Endpunkt, der zum bestehenden Live-Adapter passt, und alles, was sonst noch fehlt.

## Ablageort und Format

Es gibt genau einen bestehenden SDD (`docs/design/admin/SDD_ADMIN.md`), er gehört zum Design-Manifest-Bereich der Verwaltungsseiten. Planungs- und Arbeitspaketdokumente liegen unter `clinic-spec/planning/` (`ns16-19-arbeitspakete.md`, `device-management-plan.md`, `OpenCloud_Arbeitspakete.md`). Dieser SDD betrifft Betrieb und Spec und folgt deshalb dem Planungsmuster: Deutsch (Schweizer Hochdeutsch, «ss»), Kopf mit Stand und Branch, WP-Tabelle mit Spalten «Dateien / Akzeptanz / Tests / Abhängig / Blocker / Aufwand / Hot-File-Konflikt», Wellen, Hot-File-Regeln, Owner-Fragen. Das ID-Präfix `GA` ist neu (keine Konvention vergibt eines).

| Datei | Inhalt |
|---|---|
| [requirements.md](requirements.md) | Anforderungen im EARS-Stil (`GA-F-nnn`), nicht-funktionale Ziele (`GA-N-nn`), Nicht-Ziele (`GA-X-nn`), Rückverweis auf R-/PAR-/V4-IDs, Spec-Konflikte |
| [design.md](design.md) | Realtime-Protokollvertrag als Tabellen, Audio-Pipeline, Batch-Erweiterungen, Planung der einen GPU, Gesundheit und Selbstheilung, Metriken, Sicherheit, Konfiguration, Ausfallverhalten, Ablösung von Speaches, Compose, Rollout und Rollback, Teststrategie, Risiken, Entwurfsentscheide |
| [luecken.md](luecken.md) | «Was gpu-asr sonst noch fehlt», 32 Lücken mit Priorität und Zuordnung |
| [tasks.md](tasks.md) | 30 Arbeitspakete (dateidisjunkt, Abhängigkeiten, Akzeptanz, Prüfbefehle), Wellen, Hot-File-Regeln, Gates |
| [entscheidungen.md](entscheidungen.md) | 15 offene Entscheidungen für den Owner mit Empfehlung |

## Die wichtigsten Befunde

1. **Der Live-Adapter lehnt gpu-asr heute ab.** `validate_live_asr_url` akzeptiert nur URLs mit «speaches» oder «live» plus «asr»/«transcribe» (`src/clinic/live_asr_adapter.py:115-133,196-205`). Mit `http://gpu-asr:8000/v1/realtime` wirft `LiveAsrAdapter` einen `ConfigurationError`. Der Entwurf erweitert die Regel gezielt (GA-WP-10) und nutzt nicht den Umweg über einen Pfad wie `/live/asr`, den der Transport ohnehin ignoriert.
2. **Der Wire-Vertrag ist aus dem Client abgeleitet, nicht aus Speaches.** Wichtige Zwänge: `session.updated` muss das Modell **buchstabengleich** spiegeln (daher Live-Modell `whisper-large-v3-turbo-int8-ov` und kein Alias `whisper-1`); ohne `session.updated` wird kein Audio gelesen; vor dem Commit darf kein Final kommen; kein `response.*`-Ereignis; nach dem Ack ist jedes `error` fatal; `/health` (nicht `/healthz`) ist die Probe des Adapters und 404 gilt dort als gesund.
3. **Eine Engine, eine Reihe.** Der Dienst führt alle Aufrufe seriell mit unbegrenzter Warteschlange, ohne Priorität, mit Frist ab Submit und ohne Abbruch laufender Aufträge. Ein 5-Minuten-Batch würde ein Live-Final über die Turn-Frist (55 s) hinaus blockieren. Der Entwurf führt Priorität, Einheiten ≤ 30 s, Fristen, Watchdog und Prozessende ein.
4. **Der Gesundheitsstatus lügt.** Am 6. Dezember 2026 meldete `/healthz` `ok`, während jede Erkennung `CL_OUT_OF_RESOURCES` lieferte (`clinic-spec/evidence/asr/ns10-messung-2026-12-06.md:40-55`). Der Entwurf prüft die Engine mit einer Selbstprobe und beendet den Prozess nach wiederholten Fehlern. Die Ursache des Fehlers ist ungeklärt und die Heilung durch Neustart nicht belegt (design.md §18, Risiko RK-02).
5. **Ohne CPU-Pfad zeigt der Browser bei «Verbindung verweigert» die falsche Meldung.** Der Transport meldet das als `DEPENDENCY_UNAVAILABLE` («Bitte verbinden Sie sich erneut …», `static/js/clinic/compose-live.js:101,355`); die richtige Meldung «Die Spracherkennung ist momentan nicht verfügbar …» (`:104`) gehört zu `CAPABILITY_UNAVAILABLE`. GA-WP-11 stellt das im Verbindungsaufbau des Transports richtig (`live_asr_transport.py:109-112`; der spätere Zweig `:143-150` sieht den Fehler nie), ohne UI-Änderung.
6. **Die App darf nicht an gpu-asr hängen.** Heute hängt `app` mit `service_healthy` an Speaches. Nach dem Umbau gibt es **kein** `depends_on` auf gpu-asr, sonst blockiert ein GPU-Ausfall den Start der App und damit die manuelle Bearbeitung (R-016).
7. **Speaches hat sieben Rollen**, nicht nur das Live-Diktat: Batch-CPU-Ziel, Open WebUI (Einstellung in der Open-WebUI-Datenbank, nicht in Compose), Sprachausgabe im Code (im Staging ausgeschaltet), Host-Allowlist, `depends_on`, Texte und Tests (design.md §14); dazu weitere Clients im Zugriffslog (Sprachausgabe-Aufrufe vom Host), die GA-WP-15 vor dem Stopp inventarisiert. `depends_on.speaches` entfällt schon in Phase 5. Entfernt wird Speaches erst nach Parallelbetrieb und Beobachtungsfenster (tasks.md Welle 5).
8. **Die Spec widerspricht dem Auftrag.** `clinic-spec/CLAUDE.md` §4, `docs/06:12` («Fehlende GPU führt zu CPU/Stub»), `docs/13:11`, `docs/14:18` und `contracts/internal-adapters.md:8` nennen Speaches bzw. einen CPU-Pfad. `clinic-spec/CLAUDE.md` geht jedem Plan vor; GA-WP-01 braucht daher einen formalen Owner-Entscheid (GA-O-01). Ausserdem sagt `docs/06:12`, die Arc-Karte sei keine Klinikressource: Eine Klinik-Produktion braucht eine eigene GPU (GA-O-02).
9. **Die geteilte B50 ist das Hauptrisiko.** 12'220 von 16 GB belegt (gpu-asr 1,30 GB), der Rest rund 3,8 GB. Es ist nicht belegt, ob Speicherdruck die Störung auslöste. Die Messbasis (GA-WP-02) kommt vor jeder Umschaltung.
10. **Qualität ist nicht belegt.** Der Wechsel von `Systran/faster-whisper-large-v3` auf `whisper-large-v3-turbo-int8-ov` ist für Klinik-Deutsch nicht gemessen; ein freigegebener Testsatz fehlt (GRK-T-03). Das Ergebnis bleibt `not_run`.
11. **Die Ablösung ist nicht code-frei.** Ohne `CLINIC_GPU_ASR_BASE_URL` meldet der Engine-Plan «cpu» (R-015), zeigt die Profilseite «cpu» und kann ein gespeichertes Override `asr_cpu` den Modellnamen auf 404 treiben; ausserdem importieren vier weitere Module `asr_fallback`. GA-WP-17p (Ein-Ziel-Modell) ist Vorbedingung von Phase 6.
12. **Die Frist des Dienstes zählt ab Sitzungsstart**, weil die Client-Frist die Aufnahme umfasst (design.md §6).

## Wie belegt wurde

- Die vier Dateien `live_asr_transport.py`, `live_asr_adapter.py`, `asr_warmup.py` und `local_only.py` sind im Release `4847fa61…` und im Worktree byte-identisch (`rtk diff`). Der Vertrag gilt damit für die laufende App.
- Betrieb (`/nvmetank1/projects/speakr-deploy/`) und Container wurden nur gelesen: Compose, Variablennamen der `.env` (keine Werte zitiert), `docker ps/stats/inspect`, `pip list` und `ffmpeg -version` im gpu-asr-Container, Speaches- und App-Logs (nur Zählungen), `xpu-smi`. Es wurde nichts gestartet, gestoppt oder geändert.
- «Beleg» heisst Datei:Zeile im Worktree. Befunde vom laufenden Betrieb sind als «Lesebefund» oder «Host-Fakt» gekennzeichnet. Wo etwas im Repo nicht belegt ist, steht **Annahme**.

## Nicht geprüft

`clinic-spec/docs/11,12`, `parity-matrix.json`, `conflicts-resolved.json`, `sources/dns-functional/state/open_questions.json`, das Verhalten von `openvino_genai.WhisperPipeline` über 30 s, die Latenzen unter Last, die Heilung eines echten `CL_OUT_OF_RESOURCES` durch Neustart und die Audioerhaltung eines gescheiterten Live-Turns. Sie sind als Pakete oder Annahmen im SDD geführt (GA-WP-01, -02, -11).

## Hinweis zum Paketvalidator

`clinic-spec/evidence/build-manifest.json` führt jede Datei unter `clinic-spec/` mit Hash; `Verify-SuedhangPackage.py` vergleicht die Dateimenge (`clinic-spec/scripts/Verify-SuedhangPackage.py:163-167`). Die neuen Dateien in diesem Ordner sind dort noch nicht eingetragen; `speakr-ci` berechnet das Manifest nach dem Merge (`/root/work/wp-backlog/par-impl/refresh_build_manifest.py`). Es wurde hier nicht angefasst, um Merge-Konflikte zu vermeiden. Der Validator wurde nicht ausgeführt.

## Nächster Schritt

Owner-Entscheide GA-O-01 und GA-O-02 (Spec-Wortlaut, Klinik-Hardware), danach GA-WP-01 und GA-WP-02; parallel die Pakete der Welle 1 in [tasks.md](tasks.md).
