# gpu-asr v2 – Arbeitspakete

Stand: 8. Dezember 2026. Branch `docs/gpu-asr-sdd` (ab `fork/dev`, Bezugsstand `d0701f1f4`).
Quellen: [requirements.md](requirements.md), [design.md](design.md), [luecken.md](luecken.md), [entscheidungen.md](entscheidungen.md).
Kein Produktcode. Kein Statuswechsel in `backlog.json` oder `tests/acceptance.json`. Alle Aufwandszahlen sind Schätzungen, keine Messwerte.

Aufwand wie in `ns16-19-arbeitspakete.md`: **S** bis rund 80 Zeilen, **M** rund 80–150 Zeilen, **L** Betrieb oder Hardware. Angabe «Produkt/Test» = geänderte Zeilen Produktcode und neue Testzeilen getrennt; die Grenze von rund 150 Zeilen gilt für den Produktcode je Paket. Reine Löschungen zählen nicht als Änderung und sind als solche gekennzeichnet.

## 1. Regeln für alle Pakete

- Worker-Vertrag aus `AGENTS.md`: eigener Worktree unter `.claude/worktrees/` ab `dev`, Commit nur lokal auf dem Paket-Branch, Bericht mit Commit-Hash und wörtlicher Gate-Ausgabe, letzte Zeile `WP-REPORT: DONE — …` oder `WP-REPORT: BLOCKED — …`. Jede Shell als `rtk <cmd>`, ein Befehl je Aufruf, keine Ketten, kein `rtk proxy`. Diesen Vertrag in jeden Worker-Prompt aufnehmen.
- Neuer Domänencode unter `src/clinic/`, Tests unter `tests/clinic/`; der Dienst lebt unter `deployment/gpu-asr-service/` und importiert **nichts** aus `src/`. Keine neue allgemeine Queue in der App (`ProcessingJob`/`JobQueue` bleiben). Kein Framework-Umbau.
- Bestehende Tests werden nicht abgeschwächt. Neue Fälle kommen in **neue** Testdateien. Tests entfernter oder ersetzter Speaches-Funktionen ändern nur die Pakete GA-WP-17/-18 und nur mit der Markierung `allow_upstream_tests` und einer Begründung je Test im Bericht.
- Nutzersichtbare Texte: Schweizer Hochdeutsch mit «ss». Dieser SDD ändert **keinen** Benutzertext und keine Datei unter `static/` oder `templates/`; die Design-Gates entfallen, solange das so bleibt. Berührt ein Paket doch UI, gelten `docs/design/DESIGN_MANIFEST.md` 1.2 und die Checkliste.
- Ein Test ist nur mit wörtlicher Ausgabe der echten Ausführung «passed». Stub-Läufe belegen den Vertrag, nicht die Erkennung; `BT-LIVE-001`, `WB-015` und `G-ASR-PARITY` bleiben `not_run` bzw. offen.
- Den Eintrag in `clinic-spec/PROGRESS.md` (`clinic-spec/CLAUDE.md` §9) schreibt der Paket-Branch **nicht** (sonst garantierter Merge-Konflikt bei parallelen Paketen, Welle 1 hat sechs); der Bericht trägt den Eintragstext, der Orchestrator hängt ihn beim Merge nacheinander an. Gelesene Quellen und tatsächliche Upstreampfade dieses SDD gehören nach `clinic-spec/evidence/upstream-map.json` (`clinic-spec/CLAUDE.md:15`); GA-WP-01 trägt sie ein. Das Build-Manifest `clinic-spec/evidence/build-manifest.json` berechnet `speakr-ci` nach dem Merge neu (`/root/work/wp-backlog/par-impl/refresh_build_manifest.py`).
- Kein Produktivdeploy, kein Push, kein Merge ohne Freigabe. Betriebspakete (GA-WP-14a–d, -15, -16, -20) laufen nur mit ausdrücklicher Freigabe je Phase und sichern vorher Compose und `.env` (Muster `docker-compose.yml.bak-<datum>-<tag>`).

## 2. Übersicht

| ID | Ziel | Dateien | Akzeptanz (Kern) | Tests | Abhängig | Blocker | Aufwand | Hot-File-Konflikt |
|---|---|---|---|---|---|---|---|---|
| GA-WP-01 | Spec-Nachführung nach Owner-Entscheid | `clinic-spec/docs/00,06,13,14`, `contracts/internal-adapters.md`, `clinic-spec/CLAUDE.md` §4, `clinic-spec/evidence/upstream-map.json` | Entscheid mit ID; die 7 Stellen aus requirements.md §7 geändert; keine Fähigkeit als erfüllt behauptet | `Verify-SuedhangPackage.py` | – | GA-O-01, -02, -08 | S (Doku, ~70) | `CLAUDE.md`, `upstream-map.json` |
| GA-WP-02 | Messbasis GPU.0 (Latenz, VRAM, Langaudio, Gleichzeitigkeit, Wiederholung `CL_OUT_OF_RESOURCES`) | `scripts/asr_probe/gpu_baseline.py` (neu), `clinic-spec/evidence/asr/gpu-asr-v2-baseline-<datum>.md` (neu) | Bericht mit P50/P95, Einheitslaufzeit, VRAM vor/während, Befund zu >30 s; Entscheid über Zerlegung (§4.4) | `tests/clinic/test_gpu_baseline.py` | – | Freigabe Messlauf auf Staging-GPU | M (~130/40) | – |
| GA-WP-03 | Audio-Pfad der Engine | `deployment/gpu-asr-service/asr_engine.py` | 24 → 16 kHz, `split_units`, Stille, `probe()` | `tests/clinic/test_gpu_asr_engine_audio.py` | – (nutzt GA-WP-02 für die Array-Frage) | – | M (~90/110) | `asr_engine.py` |
| GA-WP-04 | Scheduler mit Priorität, Fristen, Watchdog, Zuständen | `deployment/gpu-asr-service/asr_scheduler.py` (neu) | GA-F-301…304, -403…405 (Hook-Standard: keiner, siehe design.md §8.4) | `tests/clinic/test_gpu_asr_scheduler.py` | – | – | M (~140/140) | – |
| GA-WP-05 | Realtime-Protokollkern (rein) | `deployment/gpu-asr-service/asr_realtime.py` (neu) | GA-F-103…109, -112…115 | `tests/clinic/test_gpu_asr_realtime_protocol.py` | – | – | M (~140/140) | – |
| GA-WP-06 | Metriken und Log ohne Inhalte | `deployment/gpu-asr-service/asr_metrics.py` (neu) | GA-F-501, -502 | `tests/clinic/test_gpu_asr_metrics.py` | – | – | S (~90/70) | – |
| GA-WP-07a | Service-Verdrahtung Teil 1: Scheduler, Gesundheit nach Zustand, Auth, Request-ID, WS-Register | `deployment/gpu-asr-service/asr_service.py` | GA-F-201, -401, -402, -502, -503, -602; Verträglichkeit mit den Bestandstests (design.md §8.4) | `tests/clinic/test_gpu_asr_service_v2.py` (neu); `tests/clinic/test_gpu_asr_realtime_service.py` (neu: Contract-Fälle 4, 5, 7, 14, 15); `test_gpu_asr_service_contract.py` unverändert grün | GA-WP-03, -04, -06, -08 | – | M (~90/100) | `asr_service.py` |
| GA-WP-07b | Service-Verdrahtung Teil 2: Batch-Zerlegung, Granularitäten, `/v1/models`, `/metrics`, 413/503 | `deployment/gpu-asr-service/asr_service.py` | GA-F-202, -203, -205, -302 | `tests/clinic/test_gpu_asr_service_batch_v2.py` (neu); `tests/clinic/test_gpu_asr_realtime_service_batch.py` (neu: Contract-Fälle 11, 13, 19) | GA-WP-07a | – | M (~80/100) | `asr_service.py` |
| GA-WP-08 | WebSocket-Endpunkt und **Contract-Test** (ohne Service-Verdrahtung) | `deployment/gpu-asr-service/asr_ws.py` (neu) | GA-F-101, -102, -110, -111, -603; Contract-Fälle 1–3, 6, 8–10, 12, 16–18 aus design.md §17; der Test legt in `tmp_path` ein Startmodul mit einer Mini-App (Stub-Engine, Scheduler, `asr_ws.register`) an | `tests/clinic/test_gpu_asr_realtime_contract.py` | GA-WP-04, -05, -06 | – | M (~120/120) | – |
| GA-WP-09 | Image, Abhängigkeiten, Snippet | `Dockerfile`, `requirements.txt`, `docker-compose.snippet.yml` | alle Module kopiert, `wsproto==1.3.2`, 16 Threads, Access-Log, Healthcheck `/health`, `USER`, `ASR_MODEL_REVISION` | `tests/clinic/test_gpu_asr_image_files.py`; Build in Phase 2 | GA-WP-03…08 | Netz für Build | S (~40/50) | `Dockerfile` |
| GA-WP-10 | Allowlist, Health, Hosts im App-Adapter | `src/clinic/live_asr_adapter.py`, `src/clinic/config.py` | GA-F-801…803; alle bestehenden Assertions bleiben | `tests/clinic/test_gpu_asr_live_adapter.py` (neu) | – | – | S (~30/70) | `live_asr_adapter.py`, `config.py` |
| GA-WP-11 | Live-Fehlermeldung bei unerreichbarem Dienst; Klärung Audioerhalt | `src/clinic/live_asr_transport.py` | GA-F-701, -804; Bericht zu GA-L-29 | `tests/clinic/test_gpu_asr_live_unreachable.py` (neu) | – | – | S (~10/60) | `live_asr_transport.py` |
| GA-WP-12 | Betriebsanleitung gpu-asr | `deployment/gpu-asr-service/BETRIEB.md` (neu) | Build, Tags, Rollback, Störungsablauf, Variablen | Gegenlesen gegen `Dockerfile` und design.md | GA-WP-09 | – | S (~80, Doku) | – |
| GA-WP-13 | Live-Probe gegen echten Transport | `scripts/asr_probe/live_probe.py` (neu) | treibt `LiveAsrAdapter` gegen eine Basis-URL; schreibt nur Dauern | `tests/clinic/test_live_probe.py` (neu) | GA-WP-08 | – | M (~120/60) | – |
| GA-WP-14a | Cutover Staging Phase 2–4: Image bauen, gpu-asr tauschen, Parallelprobe | Betrieb: `docker-compose.yml`; Repo: `clinic-spec/evidence/asr/gpu-asr-v2-cutover-<datum>.md` | Abnahme Phase 2–4 aus design.md §16 | Konfigurationsprüfung, Live-Probe, Batch-Import | GA-WP-02, -07a, -07b, -08, -09, -12, -13; GA-O-01, -02 | Freigabe je Phase | L | – |
| GA-WP-14b | Phase 4b/5: App-Release mit GA-WP-10/-11 ausrollen, `depends_on.speaches` entfernen, Live umschalten | Betrieb: `docker-compose.yml`, `.env`; `speakr-ci`-Release; Evidenz-Datei | Abnahme Phase 4b/5 aus design.md §16: Release-Hash im Protokoll, Gatus-Probe, `docker compose config` ohne `depends_on` auf speaches, Live-Turn | Konfigurationsprüfung, Live-Probe, Neustartprobe | GA-WP-14a, -10, -11, -19, -20; GA-O-06 | Freigabe | L | – |
| GA-WP-14c | Phase 6: Batch umschalten | Betrieb: `docker-compose.yml`, `.env`; Evidenz-Datei | Abnahme Phase 6 (u. a. Engine im Job-Protokoll = `gpu`, Neuverarbeitung mit Override ohne 404) | Batch-Import, Neuverarbeitung | GA-WP-14b, -17p, -19 | Freigabe | L | – |
| GA-WP-14d | Phase 7: Beobachtungsfenster (mindestens 5 Betriebstage, tägliche VRAM-Aufzeichnung) | Betrieb: Host-Cron oder Betriebsskript für `xpu-smi` (nur Zahlen); Evidenz-Datei | Kriterien GA-O-09, Entscheidungsregel VRAM-Reserve (design.md §16) | Neustartprobe, VRAM-Reihe | GA-WP-14c; GA-O-09 | Freigabe | L | – |
| GA-WP-15 | Inventur der Speaches-Clients, Open WebUI und Sprachausgabe (Phase 8) | Betrieb: Open-WebUI-Einstellung; Repo: Evidenz-Datei | gemäss GA-O-03/-04; Clientliste mit Quell-IP aus dem Zugriffslog (mindestens 14 Tage), Containernamen aufgelöst, `audio.stt.*` **und** `audio.tts.*` in Open WebUI, litellm-Konfiguration und Host-Skripte geprüft | Bedienprobe, Sicherung der Einstellung | GA-WP-14d; GA-O-03, -04 | Open WebUI läuft | L | – |
| GA-WP-16 | Speaches stoppen, nach Frist entfernen (Phase 9/10) | Betrieb: `docker-compose.yml`; Repo: Evidenz-Datei | GA-F-901…903; keine unbekannten Clients im Log der letzten 7 Tage vor Phase 9 | `docker compose config` | GA-WP-14d (Phase 7 bestanden), GA-WP-15 | Freigabe | L | – |
| GA-WP-17p | Ein-Ziel-Modell: Verbraucher von `asr_fallback` lösen (vor Phase 6) | `src/clinic/task_models.py`, `src/clinic/routes_asr_profiles.py`, `src/services/transcription_defaults.py`, `src/tasks/processing.py`, `src/services/transcription/base.py`; angepasste Tests: `test_task_models.py`, `test_asr_model_target.py`, `test_par_asr_engine_capability.py`, `test_wp_asr_engine_race.py`, `test_wp_asr_engine_wire.py`, `test_wp_gpu_word_granularity.py` (Liste mit `rtk grep -rln "asr_fallback\|gpu_base_url\|fallback_enabled\|task_models" tests` abgleichen) | siehe Paketblock | `tests/clinic/test_gpu_asr_single_target.py` (neu) | GA-WP-10 | GA-O-01, `allow_upstream_tests` | M (~120/100) | `transcription_defaults.py`, `config.py` nie parallel zu GA-WP-10/-18a |
| GA-WP-17a | Wrapper aus der Registry lösen | `src/services/transcription/registry.py`, `tests/clinic/test_gpu_connector_everywhere.py` | GA-F-806 Teil 1 | `tests/clinic/test_gpu_asr_direct_connector.py` (neu) | GA-WP-17p, GA-WP-16 | `allow_upstream_tests` | S (~10/60) | `registry.py` |
| GA-WP-17b | `asr_fallback.py` und seine Tests löschen | `src/clinic/asr_fallback.py`, `tests/clinic/test_asr_fallback.py` | GA-F-806 Teil 2 | `rtk grep -rn "asr_fallback\|gpu_base_url\|fallback_enabled" src tests` ohne Treffer ausser Historie; Gate | GA-WP-17a | `allow_upstream_tests` | S (reine Löschung ~230) | – |
| GA-WP-18a | Speaches-Spuren im Code | `live_asr_adapter.py`, `live_asr_transport.py`, `asr_warmup.py`, `config.py`, `src/services/transcription/local_only.py` | Allowlist ohne `speaches`; Texte neutral | angepasste Tests | GA-WP-16, -10, -11, -17p | `allow_upstream_tests` | M (~120) | `live_asr_adapter.py`, `live_asr_transport.py`, `config.py` |
| GA-WP-18b1 | Speaches-gebundene Tests anpassen (1/3) | `tests/clinic/test_live_asr_speaches_083.py`, `tests/clinic/test_audit_live_asr_transport.py`, `tests/clinic/test_wp_live_adapter.py` | Fake-Peer bleibt als Protokollreferenz, Name und Bezug neutral | Gate | GA-WP-18a | `allow_upstream_tests` | M (~120) | die genannten Testdateien |
| GA-WP-18b2 | Speaches-gebundene Tests anpassen (2/3) | `tests/clinic/test_audit_live_stream_api.py`, `tests/clinic/test_asr_capability_probe.py`, `tests/clinic/test_asr_local_only.py` | wie 18b1 | Gate | GA-WP-18a | `allow_upstream_tests` | M (~100) | die genannten Testdateien |
| GA-WP-18b3 | Speaches-gebundene Tests anpassen (3/3) | `tests/test_connector_architecture.py` und weitere Treffer aus `rtk grep -rli "speaches" tests` ausser den Dateien von 18b1/18b2/18c (Liste im Bericht, höchstens 3 Dateien je Paket, sonst teilen) | wie 18b1 | Gate | GA-WP-18a, GA-WP-17b (`test_connector_architecture.py` kann beide Stränge betreffen) | `allow_upstream_tests` | S–M | die genannten Testdateien |
| GA-WP-18c | Sprachausgabe nach GA-O-04 umsetzen | `src/app.py` (`:1291`), `src/clinic/local_tts.py`, `tests/clinic/test_audit_tts_app_wiring.py`, `tests/clinic/test_audit_local_tts_engine.py` | (a) TTS-Pfad entfernen oder hinter `CAPABILITY_UNAVAILABLE` legen; (b) neuer Ziel-Host; danach `rtk grep -rn -i "speaches" src` ohne Treffer | Gate | GA-WP-18a, GA-O-04 | `allow_upstream_tests` | M | die genannten Dateien |
| GA-WP-19 | Capability-Matrix und Qualitätsvergleich | `clinic-spec/evidence/asr/gpu-asr-capability-matrix.md` (neu) | je Fähigkeit: implementiert, Modell, Testsatz-Hash, Evidenz, Grenzen; `hotword_bias` nicht verfügbar | Ausgabe von GA-WP-13/-02 | GA-WP-02, -13, -14a | freigegebener Testsatz (GRK-T-03) | M (Doku) | – |
| GA-WP-20 | Monitoring-Eintrag | Betrieb: `/docker-yaml/gatus/config/config.yaml` | Alarm bei `/health` 503; Probe mit gestopptem gpu-asr bestätigt den Alarm, bevor Phase 5 beginnt | Probe | GA-WP-09, -14a (vor Phase 5) | Freigabe | S | – |

## 3. Reihenfolge und Parallelisierung

| Welle | Pakete | Parallel? | Voraussetzung |
|---|---|---|---|
| 0 | GA-WP-01, GA-WP-02 | ja | GA-WP-01 braucht GA-O-01; GA-WP-02 schreiben ohne Freigabe, **Messlauf** nur mit Freigabe |
| 1 | GA-WP-03, -04, -05, -06, -10, -11 | ja, dateidisjunkt | keine; GA-WP-03 nutzt den Befund von GA-WP-02 zur Frage «Array statt Liste», sonst bleibt die Liste |
| 2 | GA-WP-08, danach GA-WP-07a, danach GA-WP-07b | nacheinander (alle drei in einem Strang; 07a/07b ändern dieselbe Datei) | GA-WP-04, -05, -06 gemerged; GA-WP-07a ruft `asr_ws.register` auf; der Contract-Test von 08 läuft ohne Service-Verdrahtung (Mini-App), die übrigen Fälle gehören 07a/07b |
| 3 | GA-WP-09, -12, -13 | ja | Welle 2 gemerged |
| 4 | GA-WP-14a (Phase 2–4), danach GA-WP-19, GA-WP-20 | 19 und 20 parallel | Wellen 0–3; Image v2 läuft (14a); GA-WP-19 nutzt Speaches im Parallelbetrieb (Phase 4) für den Vergleich |
| 5 | GA-WP-17p (vor Phase 6, parallel zu 14a/19/20 möglich), danach GA-WP-14b → 14c → 14d → GA-WP-15 → GA-WP-16 | Betrieb **strikt seriell**; 17p ist Code und läuft vorher | Wellen 0–4, Owner-Entscheide GA-O-01…O-04, -06, -09; 14b braucht ein App-Release mit GA-WP-10/-11 und GA-WP-20; 14c braucht das Release mit GA-WP-17p |
| 6 | GA-WP-17a → 17b, GA-WP-18a → 18b1/18b2 (parallel) → 18b3, GA-WP-18c | 17a → 17b und 18a → 18b1/18b2 laufen parallel (verschiedene Dateien); 18b3 erst nach 17b | GA-WP-16 abgeschlossen; 18c braucht GA-O-04 |

**Speaches wird erst in Welle 5 gestoppt und entfernt, nachdem der Parallelbetrieb (Phase 4) und das Beobachtungsfenster (Phase 7) bestanden sind.** Code, der Speaches noch erwähnt, bleibt bis Welle 6 unverändert, damit der Rückweg jederzeit offen ist. Ausnahme: GA-WP-17p (Ein-Ziel-Modell) ist eine Vorbedingung von Phase 6 und ändert nur die Verbraucher des Wrappers, nicht den Wrapper selbst; der Rückweg über die Variablen bleibt offen.

Absicherung vor Entfernung: Das Monitoring (GA-WP-20) ist vor Phase 5 eingerichtet, nicht erst in Welle 6; ohne CPU-Pfad gibt es sonst im Beobachtungsfenster keinen Alarm.

## 4. Hot-File-Regeln

- `asr_service.py` ändern nur GA-WP-07a und danach GA-WP-07b (seriell); `asr_engine.py` nur GA-WP-03; `Dockerfile`, `requirements.txt` nur GA-WP-09.
- `live_asr_adapter.py` und `config.py`: GA-WP-10, später GA-WP-18a. `live_asr_transport.py`: GA-WP-11, später GA-WP-18a. Nie gleichzeitig. `transcription_defaults.py`: GA-WP-17p, sonst niemand in dieser Reihe. `tests/test_connector_architecture.py`: nur GA-WP-18b3 (nach 17b).
- `tests/clinic/test_gpu_asr_service_contract.py` wird nie angefasst. Die neuen Dienst-Tests laden die Module nach dem gleichen Muster (`importlib.util.spec_from_file_location`, `tests/clinic/test_gpu_asr_service_contract.py:15-36`) in **eigenen** Fixtures; es gibt kein gemeinsames Hilfsmodul.
- Die Stub-Engine im bestehenden Test hat keine Methode `probe` (`:39-60`). Die Selbstprobe ruft `engine.probe()` nur, wenn sie existiert; eine Engine ohne `probe` gilt als bereit. So ändern sich die Aufrufzähler der bestehenden Tests nicht.
- Paketgrösse: Zeilenschätzungen sind vor dem Spike nicht belastbar. GA-WP-03, -04, -05 und -08 liegen an der Grenze von rund 150 Zeilen Produktcode; liegt das Ergebnis darüber, teilt der Worker das Paket und meldet das (vor dem Merge), statt zu überschreiten.

## 5. Paketblöcke

Jeder Block nennt Auftrag, Akzeptanz (prüfbar) und Prüfung. Prüfbefehle laufen vom Worktree-Wurzelverzeichnis, je ein Aufruf.

### GA-WP-01 – Spec-Nachführung

- **Auftrag:** Nach dem Owner-Entscheid GA-O-01 die Stellen aus requirements.md §7 ändern; zuerst `parity-matrix.json` (PAR-LIVE-001, PAR-ASR-*), `conflicts-resolved.json` und `docs/11,12` lesen (in der Lückenliste als ungeprüft vermerkt). `docs/20_Alle_101_Pflichtfunktionen.md`, `09_Quellen.md`, `18_Web_Quellen.md`, `19_OSS_Wiederverwendung.md` nur dort ändern, wo Speaches als **Ziel-Backend** steht; Quellenverzeichnisse bleiben historisch. Neue Entscheidzeile in `docs/00_Entscheidungen.md`. `docs/06:5,10` (Dev-Profil) nach GA-O-08 nachführen. Eine `owner-scope-deviation` für die Sprachausgabe gehört nicht in dieses Paket (GA-WP-15).
- **Akzeptanz:** Der Entscheid hat ID, Datum und den vom Owner bestätigten Wortlaut. Keine Stelle behauptet CPU-Fallback oder Speaches als Live-Backend. Keine neue Fähigkeit gilt als implementiert (`docs/14:6`). `G-ASR-PARITY` und alle `WG-*` bleiben unverändert.
- **Prüfung:** `rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec` (nach Neuberechnung des Manifests); `rtk grep -rn -i "speaches" clinic-spec/docs/13_Audio_Live_Editor.md clinic-spec/docs/06_Betrieb_Sicherheit.md clinic-spec/docs/14_Wortschatz_Profile_ASR.md clinic-spec/contracts/internal-adapters.md clinic-spec/CLAUDE.md` ohne Treffer als Backend.

### GA-WP-02 – Messbasis

- **Auftrag:** Skript `scripts/asr_probe/gpu_baseline.py` (neben `measure.py` und `audio_fixtures.py`, deren Eignung zu prüfen ist) sendet synthetische oder frei lizenzierte Clips an `POST /v1/audio/transcriptions` und schreibt nur Dauern, Audiolängen und Statuscodes (nie Text). Messreihen: (a) Clips von etwa 4, 13, 28 s wie in `ns10-messung-2026-12-06.md`, n ≥ 20, kalt und warm, P50/P95; (b) 60 s und 300 s Audio: Laufzeit und Verhalten über 30 s (Fenster, Wiederholungen, Auslassungen) als Befund; (c) Laufzeit einer 30-s-Einheit; (d) Dauer des ffmpeg-Resamplings 24 → 16 kHz; (e) Soak: gleichzeitig eine Zusammenfassung an :11436 und Erkennung an gpu-asr, `xpu-smi stats -d 0` und `xpu-smi ps -d 0` vor, während, nach; (f) einmalig im Container prüfen, ob `WhisperPipeline.generate` ein numpy-Array annimmt (`rtk docker exec …`, nur Lesen/Rechnen, kein Neustart).
- **Akzeptanz:** Bericht unter `clinic-spec/evidence/asr/` mit Rohzahlen, Messzeitpunkt, Gerätestand und dem Widerspruch zwischen 2026-12-06 (alle Läufe `CL_OUT_OF_RESOURCES`) und 2026-12-08 (0,2 s warm) als geklärt oder als offen; Entscheid zu §4.4 (Zerlegung ja/nein, Einheit); bestätigte oder geänderte Werte für GA-N-01…N-03, N-07, N-08. Keine Patientendaten, keine privaten Fixtures (`clinic-spec/CLAUDE.md` §7).
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_baseline.py -q -p no:cacheprovider` (Statistik, Berichtsformat, Test, dass kein Text im Bericht steht); der Messlauf selbst ist ein Betriebsnachweis mit Ausgabe als Evidenz.

### GA-WP-03 – Audio-Pfad der Engine

- **Auftrag:** In `asr_engine.py`: `decode_pcm16(data, rate=24000)` (ffmpeg wie in design.md §4.1, Frist 10 s, Fehler als `AudioDecodeError`); `split_units(samples, unit_s, search_s)` (§4.4) mit Zeitversatz je Einheit; `is_digital_silence(pcm)`; erzeugter Probe-Clip und `OpenVinoWhisperEngine.probe()` (eine kurze `generate()`-Anfrage, Ergebnis verworfen); Rückgabe der Dekodierung als `array('f')`, Umwandlung in eine Liste erst an der Grenze zu `generate()`, solange GA-WP-02 nichts anderes belegt.
- **Akzeptanz:** 1 s Sinus bei 24 kHz ergibt 16'000 ± 2 Samples und dieselbe Frequenz (±2 % über Nulldurchgänge); ungerade Länge wird gekürzt; leere Eingabe `AudioDecodeError`; `split_units` schneidet in einer eingebauten Stille, jede Einheit ≤ `unit_s`, Summe der Längen gleich Eingabe, Versatz stimmt; Stille-Erkennung nur bei lauter Nullen. Bestehende `decode_audio`-Verträge unverändert.
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_engine_audio.py -q -p no:cacheprovider`. Ist ffmpeg im Testumfeld nicht vorhanden, meldet der Bericht diese Tests als `not_run` (ein Skip ist kein Nachweis).

### GA-WP-04 – Scheduler

- **Auftrag:** `asr_scheduler.py`: Klassen `Job`, `Scheduler` mit `submit(kind, fn, deadline, owner)`, `cancel(owner)`, `state()`, `start_probe_loop()`; Zustände `loading/ready/degraded/failed`; Watchdog; Zähler für Fehler in Folge; Prozessende über einen **injizierbaren** Hook (kein Standard-Hook im Scheduler; `create_wsgi_app()` in `asr_service.py` setzt SIGTERM an den Elternprozess, nach 5 s `os._exit(70)`; Ladefehler lösen den Hook nicht aus, design.md §8.4). Zeit aus einer injizierbaren Uhr, damit Tests ohne Warten laufen.
- **Akzeptanz:** Live-Auftrag überholt wartende Batch-Aufträge, nie den laufenden; FIFO je Klasse; voller Batch-Raum ⇒ Ausnahme `Busy`; abgelaufene Frist ⇒ Auftrag läuft nicht an; `cancel` entfernt wartende Aufträge des Eigentümers; Engine-Fehler setzt `degraded`, erfolgreiche Probe führt zurück; N Fehler in Folge oder Watchdog rufen den Hook genau einmal; Engine ohne `probe` gilt als bereit; kein Auftrag läuft je parallel zu einem anderen (Zähler `max_active == 1`).
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_scheduler.py -q -p no:cacheprovider`.

### GA-WP-05 – Realtime-Protokollkern

- **Auftrag:** `asr_realtime.py` ohne Netz und ohne Abhängigkeit zu Flask: `RealtimeSession(model, language, limit_prompts, now)` mit `on_text(raw) -> list[Action]` (Aktionen: Ereignis senden, Commit-Auftrag mit PCM, Schliessen); Konstanten für Grenzen; Bau der Ereignisse S1…S5 (design.md §3.3) und der Fehlercodes (§3.5). Prompt-Regel über eine hineingereichte Funktion (kein Import aus `asr_service`).
- **Akzeptanz:** Folge `session.update → append* → commit` ergibt `session.updated`, `committed` und nach dem Ergebnis `completed` mit gleicher `item_id`; `session.updated` erfüllt Zeichen für Zeichen die Annahmeregeln aus `live_asr_transport.py:266-356` (Test ruft `_ack_ok` des Clients mit der Antwort auf, soweit importierbar, sonst eine Kopie der Regeln mit Verweis); `turn_detection` Objekt mit Schwelle 0,9 ⇒ `unsupported_turn_detection`; Schwelle 1,0 mit `create_response=false` wird wie `null` behandelt; `append` vor Bestätigung, zu grosser `append`, zu langer Turn, leerer Commit, ungültiges Base64 ⇒ je ein `error` mit dem Code aus §3.5; Fehlertexte enthalten nie `turn_detection` ausser bei `unsupported_turn_detection` und nie Eingabedaten; 100-Wörter-Prompt erzeugt keinen Fehler; kein Ereignistyp beginnt mit einem verbotenen Präfix (Test über alle erzeugbaren Typen).
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_realtime_protocol.py -q -p no:cacheprovider`.

### GA-WP-06 – Metriken und Log

- **Auftrag:** `asr_metrics.py`: Zähler, Messwerte, Verteilungen mit festen Eimern, Textausgabe im Prometheus-Format; `log_event(**felder)` schreibt eine JSON-Zeile mit Whitelist der Felder aus design.md §9 (unbekannte Schlüssel werden verworfen, nicht geschrieben).
- **Akzeptanz:** Format entspricht der Textspezifikation (HELP/TYPE, Labels sortiert, Eimer kumulativ); ein Aufruf mit einem Feld `text`, `prompt` oder `filename` erzeugt keine Ausgabe dieses Feldes; Threads zählen ohne Verlust (Test mit 8 Threads).
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_metrics.py -q -p no:cacheprovider`.

### GA-WP-07a – Service-Verdrahtung Teil 1

- **Auftrag:** `asr_service.py` nutzt den Scheduler für alle Engine-Aufrufe; `/health` und `/healthz` nach Zustand (design.md §8.1, Zustand aus `state['engine']` zur Anfragezeit); Bearer-Prüfung bei `ASR_API_KEY` (`hmac.compare_digest`); `X-Request-ID` nur bei UUID-Muster; Aufruf `asr_ws.register(app, ctx)`; `model_revision` aus der Umgebung. Verträglichkeit mit den Bestandstests nach design.md §8.4: `sys.path` um das eigene Verzeichnis ergänzen, Ladefehler ohne Prozessende, Prozessende-Hook nur über `create_wsgi_app()`, im Quelltext von `asr_service.py` und `asr_engine.py` weder `open(` noch `.save(`, `mkstemp`, `NamedTemporaryFile` (auch nicht als Teilstring wie `fdopen(`, `urlopen(`).
- **Akzeptanz:** Alle 19 Tests aus `test_gpu_asr_service_contract.py` bleiben **unverändert** grün (Beleg: wörtliche Ausgabe), insbesondere `test_requests_are_serialized_on_one_engine` (Engine wird nach `create_app` ausgetauscht), `test_healthz_503_when_engine_fails_to_load` (503, Prozess lebt) und `test_service_source_never_writes_audio_to_disk`. Neue Tests: `/health` 503 bei `loading`, `load_failed`, `degraded`, `failed` und 200 bei `ready`; `/healthz`-Körper behält die alten Felder; Auth 401 bei falschem Token, `/health` offen; falsches Modell 404; nicht bereit 503; `X-Request-ID` «fall-12345678» wird nicht übernommen und erscheint nicht im Log; Marker-Text nirgends im Log. Contract-Fälle 4, 5, 7, 14, 15 in `test_gpu_asr_realtime_service.py`.
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_service_contract.py tests/clinic/test_gpu_asr_service_v2.py tests/clinic/test_gpu_asr_realtime_service.py -q -p no:cacheprovider`.

### GA-WP-07b – Service-Verdrahtung Teil 2

- **Auftrag:** Batch zerlegt in Einheiten (nach GA-WP-02), reiht jede Einheit erst nach Ende der vorigen ein, begrenzt auf `ASR_MAX_AUDIO_S`; `GET /v1/models`; `GET /metrics`; `timestamp_granularities[]`; neue Fehlercodes `audio_too_long` und `busy`. Das Formularfeld `timeout` und alle bestehenden Felder bleiben. Dieselbe Quelltext-Regel wie in 07a.
- **Akzeptanz:** Bestandstests weiter unverändert grün. `timestamp_granularities` schaltet `words` und `segments`; Audio über der Grenze ⇒ 413; Warteschlange voll ⇒ 503 mit `Retry-After`; Frist zählt ab Eingang; lange Audios werden zusammengesetzt (Offsets). Contract-Fälle 11 (abrupter Abbruch, Zähler über `/metrics`), 13 (laufender Batch verzögert Live höchstens um eine Einheit) und 19 (28 s Audio im Schub, gebremste Stub-Engine, Sitzungsfrist ab Upgrade, design.md §6) in `test_gpu_asr_realtime_service_batch.py`.
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_service_contract.py tests/clinic/test_gpu_asr_service_batch_v2.py tests/clinic/test_gpu_asr_realtime_service_batch.py -q -p no:cacheprovider`.

### GA-WP-08 – WebSocket-Endpunkt und Contract-Test

- **Auftrag:** `asr_ws.py` mit `register(app, ctx)` (ohne Abhängigkeit von `asr_service.py`; der Test bringt eine Mini-App mit Stub-Engine und Scheduler selbst mit, damit das Paket vor GA-WP-07a abnehmbar ist): Route `GET /v1/realtime`, Prüfungen vor dem Upgrade (design.md §3.1), Nachbau von `UpgradeResponse` nach `routes_live_stream.py:92` und der Socket-Übernahme (`:231-238`), Lese-/Schreibschleife mit wsproto, Idle- und Gesamtfristen, Abbruch-Behandlung, Übergabe an den Protokollkern und den Scheduler, Antworten `committed` vor dem Auftrag und `completed` nach dem Ergebnis. Der Test startet gunicorn als Unterprozess mit einem Startmodul in `tmp_path` (Stub-Engine) und treibt **den echten `live_asr_transport`** sowie einen rohen wsproto-Client für Ablehnungsfälle.
- **Akzeptanz:** Die Fälle 1–3, 6, 8–10, 12, 16–18 aus design.md §17 (die Fälle 4, 5, 7, 11, 13, 14, 15, 19 brauchen Auth, Gesundheit nach Zustand, `/metrics` oder Batch-Einheiten und gehören GA-WP-07a/-07b), darunter: der echte Client schliesst einen Turn mit `manual_turn=True` ab und liefert den Text der Stub-Engine; Ereignisprotokoll zeigt `committed` vor `completed`, genau ein `completed`, keine verbotenen Typen; abrupter Abbruch räumt Sitzungszähler und Warteschlange (über den Scheduler der Mini-App abgefragt); Burst von 12 s Audio in unter 12 s wird angenommen.
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_realtime_contract.py -q -p no:cacheprovider`. Ein Lauf, der wegen fehlendem gunicorn übersprungen wird, ist `not_run`.

### GA-WP-09 – Image, Abhängigkeiten, Snippet

- **Auftrag:** `Dockerfile`: `COPY` aller Module, `--threads 16`, `--access-logfile - --access-logformat '%(m)s %(U)s %(s)s %(L)s'`, `HEALTHCHECK` auf `/health`, `ENV ASR_MODEL_REVISION=$MODEL_REV`, Kommentar zur Revision berichtigen (`:36-38`), nicht-privilegierter Benutzer mit Gruppe `render` (Prüfung: `/dev/dri` lesbar). `requirements.txt`: `wsproto==1.3.2` (und `h11`, falls nicht transitiv). `docker-compose.snippet.yml`: Image-Name, `RENDER_GID`-Standard und neue Variablen wie im Betrieb, Hinweis «Noch nicht Default-ASR» entfernt.
- **Akzeptanz:** Statischer Test: jedes `import asr_*` im Dienst hat eine `COPY`-Zeile; `requirements.txt` nennt `wsproto` mit Pin; Snippet und Dockerfile nennen dieselben Variablennamen wie design.md §11.1. Image-Bau mit SHA-Prüfung des Modells gelingt (Nachweis in Phase 2, nicht im Standard-Gate).
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_image_files.py -q -p no:cacheprovider`; Bau: `rtk docker build -t speakr-gpu-asr:v2-test deployment/gpu-asr-service` (Phase 2).

### GA-WP-10 – Adapter: Allowlist, Health, Hosts

- **Auftrag:** `validate_live_asr_url` um einen Zweig für den Dienstnamen `gpu-asr` und `/realtime` ergänzen (Speaches-Zweig bleibt); `health_check` wertet nur Status 200 als gesund; Fehlertext der Allowlist neutral formulieren; `'gpu-asr'` in `DEFAULT_LOCAL_MODEL_HOSTS`.
- **Akzeptanz:** `http://gpu-asr:8000/v1/realtime` und `ws://gpu-asr:8000/v1/realtime` sind gültig, `http://gpu-asr:8000/v1/chat/completions` nicht; alle bestehenden Aussagen in `test_wp_live_adapter.py:55-90` und `test_live_asr_speaches_083.py:276-296` gelten unverändert (diese Dateien werden nicht angefasst); 404 und 503 gelten als nicht gesund, 200 als gesund; `is_local_model_url('http://gpu-asr:8000/v1')` ist wahr.
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_live_adapter.py tests/clinic/test_wp_live_adapter.py tests/clinic/test_live_asr_speaches_083.py tests/clinic/test_audit_live_asr_transport.py -q -p no:cacheprovider`.

### GA-WP-11 – Unerreichbarer Dienst, Audioerhalt

- **Auftrag:** In `live_asr_transport.py:109-112` (der Verbindungsaufbau `_connect` steht in einem **eigenen** `try`, der jeden `OSError` sofort in `TranscriptionError("Live ASR streaming failed: …")` umwandelt; der spätere `except TranscriptionError: raise` bei `:143-144` reicht ihn unverändert durch, der `OSError`-Zweig bei `:147-150` sieht ihn nie) vor `except OSError` einen Zweig `except (ConnectionRefusedError, socket.gaierror) as exc: raise TranscriptionError("CAPABILITY_UNAVAILABLE: realtime endpoint unreachable") from exc` einfügen. `socket.timeout`/`TimeoutError` (Unterklassen von `OSError`) beim Connect bleiben bewusst im alten Zweig (`DEPENDENCY_UNAVAILABLE`); der Test schreibt das fest. Der Zweig bei `:145-146` («timed out», nach dem Aufbau) bleibt unverändert. Zusätzlich lesen: `routes_live_stream.py:283-314`, `static/js/clinic/live-capture-ui.js` und die Recovery-Routen; Bericht, ob das Audio eines gescheiterten Turns erhalten bleibt (GA-L-29), ohne Änderung der Dateien unter `static/`.
- **Akzeptanz:** Verbindung zu einem geschlossenen Port ergibt `_stream_error(...) == "CAPABILITY_UNAVAILABLE"` (Test über den Transport und `_stream_error`); Namensauflösung schlägt fehl ⇒ dasselbe; Zeitüberschreitung beim Connect und nach dem Aufbau bleibt `DEPENDENCY_UNAVAILABLE`; alle bestehenden Transport-Tests grün. Der Bericht belegt die Aussage zu GA-L-29 mit Datei:Zeile oder nennt sie offen.
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_live_unreachable.py tests/clinic/test_audit_live_asr_transport.py tests/clinic/test_audit_live_stream_api.py -q -p no:cacheprovider`.

### GA-WP-12 – Betriebsanleitung

- **Auftrag:** `deployment/gpu-asr-service/BETRIEB.md`: Bau und Tagging (`v2-<sha9>`, Rollback-Tag `v1-20261118`), Variablen (design.md §11.1), Starten und Prüfen (`/health`, `/metrics`), Störungsablauf (Zustände, Neustart, Logs), Rückweg je Phase, Hinweis auf geteilte Karte und `xpu-smi`.
- **Akzeptanz:** Jede Variable und jeder Befehl stimmt mit `Dockerfile` und design.md überein; keine Secrets.
- **Prüfung:** Gegenlesen; `rtk grep -n "ASR_" deployment/gpu-asr-service/BETRIEB.md` gegen §11.1.

### GA-WP-13 – Live-Probe

- **Auftrag:** `scripts/asr_probe/live_probe.py`: baut `LiveAsrAdapter` aus `--base-url`, `--model`, optional `--api-key-env` (Name der Variable, nie der Wert), sendet einen oder mehrere synthetische Clips als 24-kHz-PCM in 20-ms-Frames mit `manual_turn=True` und schreibt Dauern (Handshake, Commit bis Final), Ausgang und Fehlercode, **nie** Text. Dient Phase 4 (Speaches und gpu-asr mit denselben Clips) und WP-19.
- **Akzeptanz:** Lauf gegen den Test-Server aus GA-WP-08 gelingt; gegen einen toten Port meldet er `CAPABILITY_UNAVAILABLE` ohne Stacktrace; Bericht enthält keine Transkripte.
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_live_probe.py -q -p no:cacheprovider`.

### GA-WP-14a/b/c/d – Cutover Staging

Betrieb in vier Paketen, je mit Freigabe je Phase, Sicherung der Dateien und Betriebsprotokoll `clinic-spec/evidence/asr/gpu-asr-v2-cutover-<datum>.md`. Die Aufteilung löst die Schleife GA-WP-14 ↔ GA-WP-19 (Image v2 muss laufen, bevor die Messung den Umschaltentscheid trägt) und macht jede Stufe einzeln abnehmbar.

- **14a (Phase 2–4):** Image bauen und taggen, gpu-asr tauschen, Parallelprobe gegen Speaches und gpu-asr. **Abnahme:** beide Tags vorhanden, `/health` 200 binnen 90 s, Live-Probe ohne Protokollfehler, Latenz P50/P95 neben Speaches protokolliert. Rückweg erprobt für Phase 3.
- **14b (Phase 4b/5):** Vorbedingung: App-Release mit GA-WP-10 und -11 über `speakr-ci` ausgerollt (Release-Hash im Protokoll; der laufende Release `4847fa61` kennt die Allowlist für `gpu-asr` nicht und würfe `ConfigurationError`), GA-WP-20 aktiv. Dann `depends_on.speaches` entfernen, `DISABLE_ASR_WARMUP=1`, Live umschalten. **Abnahme:** `docker compose config` ohne `depends_on` auf speaches (GA-F-703), Gatus-Eintrag aktiv und Probe mit gestopptem gpu-asr bestätigt den Alarm, Konfigurationsprüfung (`CLINIC_LIVE_ASR_MODEL` gleich `whisper-large-v3-turbo-int8-ov`, `CLINIC_LIVE_TURN_TIMEOUT_SECONDS` grösser als `ASR_LIVE_SESSION_DEADLINE_S`, `.env:24` bereinigt: GA-L-25, `mem_limit` und `cpus` gesetzt), Live-Turn mit synthetischem Diktat bis zum gespeicherten Entwurf. Rückweg erprobt: Variablen und `depends_on` zurück, App neu anlegen, bei Bedarf vorheriger Release-Hash.
- **14c (Phase 6):** Vorbedingung: Release mit GA-WP-17p. `TRANSCRIPTION_*` auf gpu-asr, `CLINIC_GPU_ASR_*` entfernen, `DISABLE_ASR_WARMUP` zurück auf Standard. **Abnahme:** Import mit synthetischem Audio fertig; Warmup-Zeile «completed»; Engine im Job-Protokoll und auf der Profilseite ist `gpu` (R-015); Neuverarbeitung eines Auftrags mit gespeichertem Override `asr_cpu` ergibt kein `404 model_not_found`; `TRANSCRIPTION_MODEL` und Warmup-Modell gleich `whisper-large-v3-turbo-int8-ov` (GA-F-805).
- **14d (Phase 7):** Beobachtungsfenster, mindestens 5 Betriebstage (Vorschlag GA-O-09). Tägliche Aufzeichnung von `xpu-smi stats -d 0` (nur Zahlen, Host-Cron oder Betriebsskript), Neustartprobe mit `docker kill` und Zeit bis `/health` 200. **Abnahme:** Kriterien aus GA-O-09; Entscheidungsregel VRAM: Reserve unter 1,0 GB ⇒ Entscheid GA-O-05 (Variante B: Whisper aus :11436 entfernen), kleineres Zusammenfassungsmodell oder zweite GPU; keine Erfolgsquote aus kleinen Zahlen (`docs/17`).
- **Prüfung (alle):** Betriebsnachweis mit wörtlicher Ausgabe (`docker compose config`, `docker ps`-Zustand, Live-Probe, Import, Neustartprobe).

### GA-WP-15 – Open WebUI und Sprachausgabe

- **Auftrag:** Zuerst Inventur der Clients von Speaches: Quell-IPs aus dem Zugriffslog (mindestens 14 Tage), Containernamen im Netz `ai-net` auflösen; prüfen auf `audio.stt.*` **und** `audio.tts.*` in Open WebUI, litellm-Konfiguration und Host-Skripte; die 7 beobachteten `POST /v1/audio/speech`-Aufrufe und den `GET /v1/audio/voices`-Aufruf der letzten 168 h (Quelle 10.213.77.1, Host/Gateway) einem Verursacher zuordnen (GA-O-04). Ergebnis in design.md §14 als Rolle 8 ff. Danach nach GA-O-03 die Einstellung `audio.stt.*` in Open WebUI ändern (Sicherung der Tabelle `config` vorher, Containername nicht mehr verwenden) oder den Wegfall bestätigen; nach GA-O-04 die Abweichung für PAR-LIVE-008 in `clinic-spec/planning/owner-scope-deviations.json` eintragen lassen (eigenes Spec-Paket, Statuswechsel nur durch den Owner).
- **Akzeptanz:** Clientliste mit Verursacher je Quell-IP liegt vor; Open WebUI ist ohne Speaches nutzbar oder der Wegfall ist schriftlich bestätigt; kein unbekannter Client im Log der letzten 7 Tage vor Phase 9; Evidenz in `clinic-spec/evidence/asr/`.
- **Prüfung:** Bedienprobe nach Wiederherstellung von Open WebUI (derzeit Neustartschleife, Lesebefund).

### GA-WP-16 – Speaches stoppen und entfernen

- **Auftrag:** Phase 9 (`docker compose stop speaches`, 7 Tage), danach Phase 10: Dienst und nicht mehr benötigten Netzeintrag aus der Compose-Datei entfernen; `speaches-cache` 30 Tage aufbewahren.
- **Akzeptanz:** `docker compose config` gültig; die App startet ohne Speaches; Live-Turn und Import laufen; Sicherungsdateien vorhanden (GA-F-903). **Vorbedingung:** GA-WP-14d (Phase 7) bestanden, GA-WP-15 erledigt (GA-F-901). `depends_on.speaches` ist seit Phase 5 weg; Phase 10 entfernt nur noch Dienst und Netzeintrag.
- **Prüfung:** wörtliche Ausgabe der genannten Befehle als Evidenz.

### GA-WP-17p – Ein-Ziel-Modell (Vorpaket, vor Phase 6)

- **Auftrag:** Im Quelltext importieren ausser `registry.py:97-98` weitere Module `asr_fallback`: `src/tasks/processing.py:1472,1482` (`FallbackTranscriptionConnector`), `src/clinic/routes_asr_profiles.py:38,165` (`gpu_base_url`), `src/clinic/task_models.py:83,112,142,155-161` (`health_url`, `served_gpu_model`, `gpu_base_url`, `GPU_MODEL_ENV`) und `src/services/transcription_defaults.py:283` (`fallback_enabled`). Das Paket löst sie und legt das Ein-Ziel-Modell fest (design.md E-09): Das ASR-Ziel kommt aus `TRANSCRIPTION_BASE_URL` statt `CLINIC_GPU_ASR_BASE_URL`; `_engine_plan()` meldet `selected: gpu`, wenn das Ziel `gpu-asr` ist (sonst R-015 falsch); `routes_asr_profiles._engine_and_capabilities` zeigt configured/actual `gpu`; `task_models.gpu_choices` fragt `/v1/models` (Fallback `/healthz`) des Ziels; `base.py:_effective_model` ignoriert das gespeicherte Override `asr_cpu` für das gpu-asr-Ziel (sonst `404 model_not_found` bei gespeichertem Systran-Modell oder Neuverarbeitung, `asr_service.py:108-110`). Die Rollenschlüssel `asr_gpu` und `asr_cpu` bleiben unverändert (keine Datenmigration, kein Benutzertext; GA-O-15).
- **Akzeptanz:** Mit gesetztem `TRANSCRIPTION_BASE_URL=http://gpu-asr:8000/v1` und ohne `CLINIC_GPU_ASR_BASE_URL` meldet der Engine-Plan `gpu`; die Profilseite zeigt `gpu`; ein gespeichertes Override `asr_cpu` (z. B. `Systran/faster-whisper-large-v3`) und eine Neuverarbeitung ergeben den Modellnamen des Dienstes, nicht das Override; `rtk grep -rn "asr_fallback" src/tasks src/services/transcription_defaults.py src/clinic/task_models.py src/clinic/routes_asr_profiles.py` ohne Treffer. Bestehende Tests nur mit `allow_upstream_tests` und Begründung je Test angepasst (Liste im Bericht).
- **Prüfung:** `rtk venv/bin/python -m pytest tests/clinic/test_gpu_asr_single_target.py tests/clinic/test_task_models.py tests/clinic/test_asr_model_target.py tests/clinic/test_par_asr_engine_capability.py -q -p no:cacheprovider`, danach volles Gate nach `AGENTS.md` (§6).

### GA-WP-17a/b – Wrapper entfernen

- **Auftrag 17a:** `registry.py:97-98` (Aufruf von `wrap_with_gpu_fallback`) entfernen; `test_gpu_connector_everywhere.py` auf das neue Verhalten umschreiben (Begründung je Test). **17b:** `asr_fallback.py` und `test_asr_fallback.py` löschen; Verweise bereinigen. Nach GA-WP-17p gibt es in `src` keinen Verbraucher mehr; ohne 17p erzeugte die Löschung `ImportError` in vier Modulen.
- **Akzeptanz:** Batch läuft ohne Wrapper gegen gpu-asr (neuer Test mit Stub-Server); die Behaviour-Tests des Fallbacks sind mit dem Fallback entfernt; `rtk grep -rn "asr_fallback\|gpu_base_url\|fallback_enabled\|wrap_with_gpu_fallback" src tests` ohne Treffer ausser Historie; Liste der gelöschten und geänderten Tests samt Grund im Bericht.
- **Prüfung:** volles Gate nach `AGENTS.md` (§6).

### GA-WP-18a/b1/b2/b3/c – Speaches-Spuren

- **Auftrag 18a:** In `live_asr_adapter.py` den `speaches`-Zweig der Allowlist entfernen; `speaches` aus `DEFAULT_LOCAL_MODEL_HOSTS` und dem Kommentar in `local_only.py:27`; Warn- und Logtexte in `asr_warmup.py` neutral; Docstrings in `live_asr_transport.py` und `live_asr_adapter.py` nachführen, **ohne** das Wire-Format zu ändern. **18b1–18b3:** Speaches-gebundene Tests umbenennen und neu beziehen; der Fake-Peer bleibt als Protokollreferenz. Die Dateien stehen einzeln in der Übersichtstabelle (je Paket höchstens 3 Dateien); 18b3 listet die übrigen Treffer von `rtk grep -rli "speaches" tests` im Bericht auf und teilt, wenn es mehr als drei sind. **18c:** Sprachausgabe nach dem Entscheid GA-O-04: bei (a) den TTS-Pfad (`src/app.py:1291`, `local_tts.py`) entfernen oder hinter `CAPABILITY_UNAVAILABLE` legen und die zugehörigen Tests mit `allow_upstream_tests` anpassen, bei (b) den neuen Ziel-Host eintragen.
- **Akzeptanz:** Nach 18a: `rtk grep -rn -i "speaches" src` nennt nur noch die Sprachausgabe; Transport- und Adapter-Tests grün. Nach 18c: `rtk grep -rn -i "speaches" src` ohne Treffer.
- **Prüfung:** volles Gate nach `AGENTS.md`.

### GA-WP-19 – Capability-Matrix und Qualitätsvergleich

- **Auftrag:** (Vorbedingung: Image v2 läuft, GA-WP-14a; Speaches läuft für den Vergleich noch.) Matrix nach `docs/14:6` für gpu-asr: `batch_transcription`, `live_transcription`, `hotword_bias`, `negative_lexicon` (OSD-Q-18: nicht verfügbar), `pronunciation_*`, `language_adaptation`, `acoustic_adaptation`, `profile_checkpoint`, `alignment` (Wortzeiten ja, Konfidenz nein), `local_tts` (nein). Vergleich turbo-int8 gegen Systran/faster-whisper-large-v3 mit demselben synthetischen Testsatz über `gpu_baseline.py` und `live_probe.py`; WER/CER nur, wenn ein freigegebener Testsatz vorliegt.
- **Akzeptanz:** Keine Fähigkeit als implementiert ohne Evidenzverweis; das Ergebnis zur Qualität steht `not_run`, bis GRK-T-03 gelöst ist; keine Genauigkeitsaussage (`docs/14:18`).
- **Prüfung:** Gegenlesen gegen `docs/14`; Evidenzdateien existieren.

### GA-WP-20 – Monitoring

- **Auftrag:** (Vor Phase 5, nicht erst nach der Entfernung von Speaches: GA-F-704, GA-N-09 und die Abnahme von Phase 7 setzen einen Alarm voraus.) Gatus-Eintrag für `http://gpu-asr:8000/health` (Status 200) aus dem Netz, in dem Gatus läuft; Prometheus-Scrape von `/metrics` nur falls dort vorgesehen. Datei ausserhalb des Repos; Pflege durch den Betreiber.
- **Akzeptanz:** Alarm bei `/health` 503 sichtbar; kein Eintrag enthält Secrets.
- **Prüfung:** Probe mit gestopptem Dienst (nur auf Staging, mit Freigabe).

## 6. Gates und Evidenz

Befehle aus `AGENTS.md` «Gate», je ein Aufruf, Ausgabe wörtlich im Bericht:

```
rtk uv pip install --python venv/bin/python --require-hashes --no-deps -r requirements.lock -r requirements-dev.lock
rtk scripts/build_css.sh
rtk venv/bin/python -m pytest tests/ -q -n 4 --dist loadfile -p no:cacheprovider --timeout=120
rtk venv/bin/python -m pytest tests/clinic -q -p no:cacheprovider
rtk venv/bin/python -I clinic-spec/scripts/Verify-SuedhangPackage.py --root clinic-spec
rtk npm test
```

Nicht gefahrene Gates sind im Bericht zu nennen. Die Design-Gates entfallen (keine UI-Änderung). Das Release-Gate (`scripts/run_release_gates.py`) gehört dem Orchestrator. Evidenz unter `clinic-spec/evidence/asr/` mit Datum; Laufmanifest-Felder nach `docs/17` (Commit, Modell, Fixture-Hashes, Zeitstempel UTC) für jede Messung.

## 7. Dieser SDD schliesst nichts

Keine `WG-*`, kein `G-ASR-PARITY`, kein Test aus `acceptance.json` wird durch diese Pakete `passed`. Sie schaffen Voraussetzungen und Softwarebelege.
