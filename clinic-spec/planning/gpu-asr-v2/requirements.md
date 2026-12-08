# gpu-asr v2 – Anforderungen (EARS)

Stand: 8. Dezember 2026. Branch `docs/gpu-asr-sdd` (ab `fork/dev`, Bezugsstand `d0701f1f4`).
Teil des SDD «gpu-asr v2: OpenVINO-ASR als einziger Spracherkenner von Ploudrli», siehe [README.md](README.md).
Kein Produktcode. Kein Statuswechsel in `backlog.json` oder `tests/acceptance.json`.

## 1. Zweck und Ausgangslage

Der Owner will die CPU-Variante (Speaches 0.8.3) abschaffen. Es bleibt der OpenVINO-Dienst `gpu-asr` (Modell `whisper-large-v3-turbo-int8-ov` auf `GPU.0`). Dafür braucht er einen Realtime-Endpunkt für das Live-Diktat und die in [luecken.md](luecken.md) gelisteten Ergänzungen.

Belegter Ist-Stand (Pfade relativ zum Worktree; «Betrieb» = `/nvmetank1/projects/speakr-deploy/`, ausserhalb des Repos):

- gpu-asr ist ein Flask-Dienst mit genau zwei Routen: `GET /healthz` und `POST /v1/audio/transcriptions` (`deployment/gpu-asr-service/asr_service.py:84,100`). Es gibt weder WebSocket noch `/health` noch `/v1/models`.
- Alle Anfragen laufen über einen Ein-Thread-Executor strikt seriell (`asr_service.py:69-70,134-147`); gunicorn startet 1 Worker mit 4 Threads und `--timeout 0` (`deployment/gpu-asr-service/Dockerfile:60`).
- Das Live-Diktat spricht heute Speaches an: `CLINIC_LIVE_ASR_BASE_URL=http://speaches:8000/v1/realtime`, Modell `Systran/faster-whisper-large-v3` (Betrieb `docker-compose.yml:104-105`). Der Client ist ein Realtime-WebSocket-Client in `src/clinic/live_asr_transport.py`.
- Der Live-Adapter lehnt eine gpu-asr-URL heute ab (Allowlist: `src/clinic/live_asr_adapter.py:115-133,196-205`).
- Die Batch-Transkription läuft GPU-zuerst mit CPU-Fallback auf Speaches (`src/clinic/asr_fallback.py:1-13,206-231`, `src/services/transcription/registry.py:97-98`, Betrieb `docker-compose.yml:99-102`).
- Speaches bedient ausserdem Open WebUI (Spracheingabe, Netz `ai-net`; Betrieb `docker-compose.yml:12-15,48-50`) und im Code die lokale Sprachausgabe (`src/app.py:1291`, `src/clinic/local_tts.py:25-27,113`).

Host-Fakten (Angabe des Auftrags vom 8. Dezember 2026, im Repo nicht belegt): GPU.0 ist die Intel Arc Pro B50 (PCI 0000:03:00.0, 16 GB) und wird mit dem OpenVINO-Server :11436 (Zusammenfassungen, Embeddings, Reranker, VLM, eigenes Whisper-Turbo) und :11437 geteilt; Whisper-Turbo transkribiert einen kurzen Satz warm in 0,2 s, kalt in rund 8 s. Lesemessung am 8. Dezember 2026 (xpu-smi): 12'220 MiB von 16 GB belegt, davon gpu-asr 1,30 GB, :11436 9,73 GB, :11437 2,03 GB; frei rund 3,8 GB.

## 2. Schreibweise und ID-Schema

EARS-Muster auf Deutsch: **Ubiquitär** («Der Dienst MUSS …»), **Ereignis** («Wenn …, MUSS …»), **Zustand** («Solange …, MUSS …»), **Unerwünscht** («Falls …, MUSS …»), **Option** («Wo …, KANN …»). MUSS = verbindlich, SOLL = Standard mit begründeter Ausnahme, KANN = optional.

| Präfix | Bedeutung |
|---|---|
| `GA-F-nnn` | funktionale Anforderung (Gruppen 1xx Realtime, 2xx Batch, 3xx Planung, 4xx Bereitschaft, 5xx Beobachtung, 6xx Sicherheit, 7xx Ausfall, 8xx App, 9xx Ablösung) |
| `GA-N-nn` | nicht-funktionales Ziel |
| `GA-X-nn` | Nicht-Ziel |
| `GA-L-nn` | Lücke ([luecken.md](luecken.md)) |
| `GA-WP-nn` | Arbeitspaket ([tasks.md](tasks.md)) |
| `GA-O-nn` | offene Entscheidung des Owners ([entscheidungen.md](entscheidungen.md)) |

«P» = Priorität: P0 ohne sie kann Speaches nicht entfernt werden; P1 für den Pilotbetrieb nötig; P2 nützlich, aufschiebbar. Das Präfix `GA` ist neu: keine bestehende Konvention vergibt eines (Präzedenz: `ADM-F01` in `docs/design/admin/SDD_ADMIN.md:75`, `DM-nn`, `NS-nn`).

## 3. Funktionale Anforderungen

### 3.1 Realtime-Endpunkt (Live-Diktat)

Der Wire-Vertrag steht in [design.md §3](design.md#3-realtime-protokollvertrag). Er ist aus dem Client abgeleitet, nicht aus dem Speaches-Quelltext.

| ID | Anforderung | P | Rückverweis | Nachweis |
|---|---|---|---|---|
| GA-F-101 | Der Dienst MUSS auf Port 8000 einen WebSocket-Endpunkt `GET /v1/realtime` anbieten. `LiveAsrAdapter.stream_transcription` MUSS damit ohne Änderung des Wire-Formats einen Turn mit `manual_turn=True` abschliessen (Upgrade, `session.update`, `append`, `commit`, Final). | P0 | PAR-LIVE-001, V4-008, V4-007; `docs/13_Audio_Live_Editor.md:11` | GA-WP-08 Contract-Test mit dem echten `live_asr_transport` |
| GA-F-102 | Wenn ein Upgrade-Request eintrifft, MUSS der Dienst vor dem Status 101 prüfen: `intent=transcription`, `model` gleich dem bedienten Modell, `language` als ISO-639-Code (`^[a-z]{2,3}$`) oder leer, kein `Origin`-Header, Bearer-Token falls konfiguriert, Zustand READY, Sitzungsgrenze. Sonst MUSS er mit HTTP 400/401/403/404/503 ohne Upgrade antworten. | P0 | R-014; `docs/13:11` (kein Browser-Zugriff, Origin) | Contract-Test je Ablehnungsgrund |
| GA-F-103 | Wenn `session.update` eintrifft, MUSS der Dienst genau ein `session.updated` senden, das `input_audio_transcription.model` buchstabengleich spiegelt, `language` spiegelt (oder weglässt), `modalities` gleich `["text"]`, `type` gleich `"transcription"` und `turn_detection` gleich `null` trägt. Dies erfüllt die Annahmeregeln des Clients (`live_asr_transport.py:266-356`). | P0 | PAR-LIVE-001 | Contract-Test, Protokoll-Unit-Test |
| GA-F-104 | Falls `session.update` ein `turn_detection`-Objekt vom Typ `server_vad` mit `threshold < 1.0` enthält, MUSS der Dienst mit einem `error`-Ereignis (Code `unsupported_turn_detection`) antworten und darf nicht so tun, als arbeite eine Sprachaktivitätserkennung (Nicht-Ziel GA-X-03). Ein Objekt mit `threshold ≥ 1.0` und `create_response=false` gilt wie `null` und wird so gespiegelt, wie es kam. | P1 | docs/06 `:12` (VAD zunächst aus) | Protokoll-Unit-Test |
| GA-F-105 | Solange keine gültige `session.update` bestätigt wurde, MUSS der Dienst `append` und `commit` mit `error` (`session_not_configured`) ablehnen. | P1 | – | Protokoll-Unit-Test |
| GA-F-106 | Wenn `input_audio_buffer.append` eintrifft, MUSS der Dienst das Base64-Audio (PCM16, Little-Endian, mono, 24 kHz, ohne WAV-Kopf) puffern. Er MUSS je Append mindestens 9'600 und höchstens 65'536 dekodierte Bytes annehmen und je Turn höchstens 1'440'000 Bytes (30 s). Bei Überschreitung MUSS er mit `error` (`buffer_limit_exceeded`) antworten und den Puffer verwerfen. | P0 | `routes_live_stream.py:53-55` (RATE, MAX_AUDIO_SECONDS) | Protokoll-Unit-Test, Contract-Test |
| GA-F-107 | Wenn `input_audio_buffer.commit` eintrifft und der Puffer mindestens 4'800 Bytes (100 ms) hält, MUSS der Dienst zuerst `input_audio_buffer.committed` (mit `item_id`) und danach genau ein `conversation.item.input_audio_transcription.completed` (gleiche `item_id`, Feld `transcript`) senden. Bei weniger Audio MUSS er mit `error` (`input_audio_buffer_commit_empty`) antworten. | P0 | PAR-LIVE-001, PAR-LIVE-003 | Contract-Test |
| GA-F-108 | Der Dienst DARF vor dem `commit` kein `completed` senden und DARF NIE ein Ereignis senden, dessen Typ mit einem der verbotenen `response.*`-Präfixe beginnt (`live_asr_transport.py:53-62,471-476`). Der Client bricht sonst ab (`realtime final preceded the audio commit`, `generative realtime response refused`). | P0 | `docs/13:11` (Antwortgenerierung aus); `docs/16` (Realtime nur transcription-only) | Contract-Test mit Ereignisprotokoll |
| GA-F-109 | Der Dienst MUSS Fehler als `{"type":"error","error":{"type","code","message"}}` senden. Die Meldung DARF weder Audio, Transkript, Prompt noch Hotwords enthalten und DARF die Zeichenfolge `turn_detection` nur bei einem echten `turn_detection`-Fehler enthalten, weil der Client daraus einen Ersatzversuch ableitet (`live_asr_transport.py:303-321`). | P0 | R-014; `docs/06:18` (Logs ohne Inhalt) | Protokoll-Unit-Test |
| GA-F-110 | Wenn der Client die TCP-Verbindung ohne Close-Handshake trennt oder `Close` sendet, MUSS der Dienst binnen 1 s den Puffer verwerfen, noch nicht gestartete Engine-Aufträge der Sitzung aus der Warteschlange nehmen und den Sitzungszähler freigeben. Ein bereits laufender Engine-Aufruf läuft zu Ende, sein Ergebnis wird verworfen. Der Client schliesst nach dem Final ohne auf einen Close-Ack zu warten (`live_asr_transport.py:488-491,620-622`). | P0 | – | Contract-Test (abrupter Abbruch) |
| GA-F-111 | Der Dienst MUSS Sitzungen begrenzen: höchstens `ASR_MAX_LIVE_SESSIONS` gleichzeitig (Standard 4), ohne `session.update` binnen 10 s schliessen, nach 65 s Gesamtdauer schliessen (der App-Turn endet spätestens nach 58 s, `routes_live_stream.py:60-61`). | P1 | – | Contract-Test mit verkürzten Zeiten |
| GA-F-112 | Der Dienst MUSS `Ping` mit `Pong` und `Close` mit `Close` beantworten und Binärframes ignorieren. | P1 | – | Protokoll-Unit-Test |
| GA-F-113 | Wo `session.update` `input_audio_transcription.prompt` trägt, MUSS der Dienst dieselben Regeln anwenden wie im Batch: Prompt und Hotwords sind aus, solange `ASR_PROMPTS_ENABLED` nicht gesetzt ist; sonst gilt das gemeinsame Budget von 55 Wörtern (`asr_service.py:20,35-52`). Eine zu lange Eingabe DARF nie zu einem Fehler führen. | P1 | PAR-ASR-004/005 (Hotword ist kein Training); `docs/14:6` | Protokoll-Unit-Test |
| GA-F-114 | Der Dienst MUSS in v2.0 keine `…transcription.delta`-Ereignisse senden (nur Final). Das entspricht dem heutigen Verhalten mit Speaches, das ebenfalls keine Deltas sendet (`live_asr_transport.py:14-15`); die Browser-Anzeige verliert nichts. | P1 | PAR-LIVE-001 (Wording «Partialtext vorläufig», `docs/13:11`) | Contract-Test |
| GA-F-115 | Wenn ein Turn nur aus digitaler Stille besteht (alle Samples 0), SOLL der Dienst die Engine nicht aufrufen und ein `completed` mit leerem `transcript` senden. Die App verwirft solche Turns ohnehin (`src/clinic/asr_silence.py:77-78`). | P2 | FX-ASR-SILENCE (`PROGRESS.md`) | Protokoll-Unit-Test |

### 3.2 Batch-Endpunkt

| ID | Anforderung | P | Rückverweis | Nachweis |
|---|---|---|---|---|
| GA-F-201 | Der Dienst MUSS `POST /v1/audio/transcriptions` in Feldern, Statuscodes und Fehlerformat (`{error:{message,type,code}}`) abwärtskompatibel halten. Bestehende Tests (`tests/clinic/test_gpu_asr_service_contract.py`) bleiben unverändert grün. | P0 | R-014, PAR-ASR-001 | bestehende Contract-Tests |
| GA-F-202 | Wo `timestamp_granularities[]` gesetzt ist (der Client sendet es, `src/services/transcription/connectors/openai_whisper.py:153-158`), SOLL der Dienst `words` nur bei `word` und `segments` nur bei `segment` liefern. Ohne das Feld bleibt das heutige Verhalten (Segmente und Wörter, `asr_service.py:149-158`). Werte stammen ausschliesslich aus der Engine, nie erfunden. Felder, die die Engine nicht liefert (Konfidenz, erkannte Sprache), fehlen. | P1 | PAR-ASR-001; `docs/13:18`; `contracts/internal-adapters.md:8` | Contract-Test |
| GA-F-203 | Wenn das dekodierte Audio länger als `ASR_UNIT_S` (Standard 30 s) ist, SOLL der Dienst es in Einheiten zerlegen, jede Einheit als eigenen Planungsauftrag (GA-F-301) transkribieren und Text, Segmente und Wörter mit Zeitversatz zusammenführen. Falls die Dauer `ASR_MAX_AUDIO_S` (Standard 1'800 s) übersteigt, MUSS er mit HTTP 413 (`audio_too_long`) antworten. Die Entscheidung über Schnittpunkte stützt sich auf die Messung GA-WP-02. | P1 | R-016 (Ausfall blockiert Handarbeit nicht); `src/audio_chunking.py:97-110` (App-Chunking 300 s bleibt) | Unit-Test mit synthetischem Audio |
| GA-F-204 | Prompt und Hotwords MÜSSEN standardmässig aus bleiben. Aktivierung ist erst nach einer Wirksamkeitsmessung erlaubt; bis dahin gilt `hotword_bias` als `CAPABILITY_UNAVAILABLE` im Sinn von `docs/14:6`. | P1 | PAR-ASR-004/005, V4-008, X4-013 | Capability-Matrix GA-WP-19 |
| GA-F-205 | Der Dienst SOLL `GET /v1/models` mit dem bedienten Modell anbieten (Format OpenAI-kompatibel). | P1 | OpenAI-kompatible Clients (Open WebUI, GA-O-03); heute kennt der Dienst nur `/healthz` für die Modellliste (`src/clinic/task_models.py:82-93`) | Contract-Test |
| GA-F-206 | Wo der Owner Open WebUI an gpu-asr anbindet (GA-O-03), SOLL der Dienst zusätzlich `response_format=text` liefern. | P2 | – | Contract-Test |

### 3.3 Planung der einen Engine

| ID | Anforderung | P | Rückverweis | Nachweis |
|---|---|---|---|---|
| GA-F-301 | Der Dienst MUSS alle Engine-Aufrufe über eine Prioritätswarteschlange mit genau einem Worker-Thread führen. Live-Aufträge haben Vorrang vor Batch-Einheiten, innerhalb einer Klasse gilt FIFO. | P0 | – | Scheduler-Unit-Test |
| GA-F-302 | Die Warteschlange MUSS für Batch begrenzt sein (`ASR_QUEUE_MAX_BATCH`, Standard 8 wartende Einheiten). Falls sie voll ist, MUSS der Dienst HTTP 503 (`busy`, mit `Retry-After`) antworten. | P1 | – | Scheduler-Unit-Test |
| GA-F-303 | Jeder Auftrag MUSS eine Frist ab Eingang tragen. Ein Auftrag, dessen Frist vor dem Start abläuft, MUSS verworfen werden und mit `engine_timeout` enden (Batch HTTP 504, Realtime `error`). | P0 | – | Scheduler-Unit-Test |
| GA-F-304 | Falls ein laufender Engine-Aufruf länger als `ASR_ENGINE_HARD_TIMEOUT_S` (Standard 120 s je Einheit) dauert, MUSS der Dienst den Zustand FAILED setzen und den Prozess beenden, damit die Neustartregel des Containers greift. Ein Abbruch des Aufrufs ist nicht möglich. | P0 | Betriebsstörung 2026-12-06 (`clinic-spec/evidence/asr/ns10-messung-2026-12-06.md:40-55`) | Scheduler-Unit-Test mit Stub |

### 3.4 Bereitschaft, Aufwärmen, Selbstheilung

| ID | Anforderung | P | Rückverweis | Nachweis |
|---|---|---|---|---|
| GA-F-401 | Der Dienst MUSS `GET /health` anbieten: Status 200 nur im Zustand READY, sonst 503. Der Live-Adapter fragt genau diesen Pfad (`live_asr_adapter.py:210-221`). | P0 | `docs/14:18` (Fehler sichtbar) | Contract-Test |
| GA-F-402 | `GET /healthz` MUSS bestehen bleiben, mit unverändertem Körperformat (`model_loaded`, `model`, `device`, `versions`; `asr_fallback.py:62-87,146-158`) und dem gleichen Bereitschaftsverhalten wie `/health`. | P0 | – | bestehende und neue Contract-Tests |
| GA-F-403 | Nach dem Laden der Pipeline MUSS der Dienst vor READY eine Selbstprobe mit einem synthetischen Clip über die Engine laufen lassen. Bis dahin meldet er 503 mit Zustand `loading`. | P0 | – | Scheduler-Unit-Test |
| GA-F-404 | Solange der Dienst im Leerlauf ist, SOLL er alle `ASR_PROBE_INTERVAL_S` (Standard 60 s) die Selbstprobe wiederholen. Ein Fehlschlag MUSS den Zustand DEGRADED (503) setzen; `ASR_MAX_CONSEC_ENGINE_ERRORS` (Standard 3) Fehler in Folge MÜSSEN FAILED und damit das Prozessende auslösen. | P0 | R-016; Betriebsstörung 2026-12-06 | Scheduler-Unit-Test |
| GA-F-405 | Wenn die Selbstprobe wieder gelingt, MUSS der Dienst aus DEGRADED in READY zurückkehren, ohne Neustart. | P1 | – | Scheduler-Unit-Test |

### 3.5 Beobachtung

| ID | Anforderung | P | Rückverweis | Nachweis |
|---|---|---|---|---|
| GA-F-501 | Der Dienst MUSS `GET /metrics` im Prometheus-Textformat anbieten (Zähler und Verteilungen laut design.md §9). Die Metriken tragen keine Inhalte. | P1 | `docs/06:28` (Pilotmonitoring: ASR-Fehler, Queuealter) | Contract-Test |
| GA-F-502 | Der Dienst MUSS je Anfrage und je Sitzung eine strukturierte Logzeile schreiben (Anfrage-ID, Art, Status, Dauern, Audiosekunden, Wartezeit). Logs DÜRFEN nie Audio, Text, Prompt, Hotwords, Dateinamen, Token oder Fallnummern enthalten. | P0 | `docs/06:18`; R-014 | Test auf Log-Inhalt mit Marker-Text |
| GA-F-503 | Der Dienst SOLL eine mitgegebene `X-Request-ID` nur übernehmen, wenn sie dem UUID-Muster `^[0-9a-f-]{36}$` entspricht, und sonst eine neue erzeugen (eine freie Kennung könnte Fall- oder Patientenbezug tragen und GA-F-502 unterlaufen). | P2 | – | Contract-Test mit Marker-ID «fall-12345678» (wird nicht übernommen, erscheint nicht im Log) |

### 3.6 Sicherheit

| ID | Anforderung | P | Rückverweis | Nachweis |
|---|---|---|---|---|
| GA-F-601 | Der Dienst MUSS ohne veröffentlichten Port nur im Compose-Netz erreichbar bleiben (`expose 8000`). Er DARF nicht an `ai-net` hängen, solange GA-O-03 nicht ausdrücklich so entscheidet. | P0 | R-014; `docs/06:21` | Compose-Prüfung GA-WP-14a |
| GA-F-602 | Wo `ASR_API_KEY` gesetzt ist, MUSS der Dienst bei `/v1/*` und beim Upgrade ein passendes `Authorization: Bearer` verlangen (konstanter Zeitvergleich). Der Client sendet es bereits, wenn `CLINIC_LIVE_ASR_API_KEY` gesetzt ist (`live_asr_transport.py:115-126`). `/health`, `/healthz`, `/metrics` bleiben offen. | P1 | docs/13 `:11` (kein Token in der URL) | Contract-Test |
| GA-F-603 | Der Dienst MUSS Upgrade-Requests mit `Origin`-Header ablehnen (Browser dürfen nie direkt zu gpu-asr verbinden). | P0 | docs/13 `:11`; GESAMTDOSSIER `:147` | Contract-Test |
| GA-F-604 | Der Dienst MUSS Audio, Transkripte und Prompts ausschliesslich im Arbeitsspeicher halten und nichts auf Platte schreiben. | P0 | docs/06 `:18`; bestehender Test `test_no_audio_persisted` | bestehender Test bleibt grün, neuer Test für Realtime |
| GA-F-605 | Der Container SOLL ohne Root-Rechte laufen (Gruppe `render` über `group_add`) und das Basisimage per Digest pinnen. | P2 | docs/06 `:33` (SBOM, Image-Digests) | Image-Prüfung GA-WP-09 |

### 3.7 Ausfallverhalten ohne CPU-Fallback

| ID | Anforderung | P | Rückverweis | Nachweis |
|---|---|---|---|---|
| GA-F-701 | Falls gpu-asr nicht bereit ist (Zustand ungleich READY, Verbindung verweigert, Engine-Fehler), DARF die App nicht auf eine andere Erkennung ausweichen und MUSS den Fehler sichtbar melden. Für das Live-Diktat MUSS der Browser die Meldung «Die Spracherkennung ist momentan nicht verfügbar. Bitte versuchen Sie es später erneut.» erhalten (`static/js/clinic/compose-live.js:104,350-353`), also den Code `CAPABILITY_UNAVAILABLE`. Gilt für Fehler, die der Dienst vor Ablauf der Client-Frist meldet; läuft die Client-Frist zuerst ab, gilt `DEPENDENCY_UNAVAILABLE` (design.md §6 «Fristen»). | P0 | R-016, PAR-ASR-003; `docs/14:18` | GA-WP-11 Test |
| GA-F-702 | Falls die Batch-Transkription scheitert, MUSS der Auftrag als fehlgeschlagen enden und die manuelle Abschrift bei validem Audio erlauben. Eine später eintreffende ASR-Antwort DARF einen manuell bearbeiteten Text nie überschreiben. | P0 | R-016, PAR-ASR-003 (BT-ASR-003), `docs/14:18` | bestehende Tests der Wartepolitik (`src/clinic/asr_wait_policy.py`); Nachweis GA-WP-14c |
| GA-F-703 | Die App DARF nicht von gpu-asr abhängig starten: kein `depends_on` von `app` auf `gpu-asr` (auch nicht `service_healthy`). | P0 | R-016 («GPU-/Worker-Ausfall blockiert nicht die manuelle Bearbeitung») | Compose-Prüfung GA-WP-14b (`depends_on.speaches` entfällt in Phase 5) |
| GA-F-704 | Der Dienst MUSS einen Gerätefehler (z. B. `CL_OUT_OF_RESOURCES`) innerhalb von höchstens drei Minuten durch Erkennung, Prozessende und Neustart beheben können (GA-F-304, -404). | P0 | Betriebsstörung 2026-12-06 | Messung GA-WP-02/-14d; Alarm vor Phase 5 (GA-WP-20) |

### 3.8 Anpassungen in der App

| ID | Anforderung | P | Rückverweis | Nachweis |
|---|---|---|---|---|
| GA-F-801 | `validate_live_asr_url` MUSS eine Realtime-URL mit dem Dienstnamen `gpu-asr` und dem Pfad `/realtime` akzeptieren. Bis zur Ablösung bleibt die Speaches-Regel gültig; alle bestehenden Assertions bleiben. | P0 | PAR-LIVE-001 | GA-WP-10 |
| GA-F-802 | `LiveAsrAdapter.health_check` MUSS nur Status 200 als gesund werten (heute < 500, `live_asr_adapter.py:217`). | P0 | – | GA-WP-10 |
| GA-F-803 | `gpu-asr` MUSS in `DEFAULT_LOCAL_MODEL_HOSTS` stehen (`src/clinic/config.py:112`), damit die Capability-Registry das Ziel als lokal führt (`src/clinic/asr_capabilities.py:64`). | P0 | docs/14 `:6` | GA-WP-10 |
| GA-F-804 | Wenn der TCP-Verbindungsaufbau zu gpu-asr scheitert (Verbindung verweigert, Namensauflösung), MUSS der Live-Transport `CAPABILITY_UNAVAILABLE: realtime endpoint unreachable` melden statt `Live ASR streaming failed: …` (Belegstelle: der Verbindungsaufbau in `live_asr_transport.py:109-112`; der spätere Zweig `:143-150` sieht diesen Fehler nie, weil `except TranscriptionError: raise` ihn unverändert durchreicht). Zeitüberschreitung beim Connect bleibt `DEPENDENCY_UNAVAILABLE` (im Test festgeschrieben). | P0 | GA-F-701 | GA-WP-11 |
| GA-F-805 | Nach der Umstellung MÜSSEN `CLINIC_LIVE_ASR_MODEL`, `TRANSCRIPTION_MODEL` und der Warmup-Modellname alle `whisper-large-v3-turbo-int8-ov` lauten (der Client verlangt exakte Spiegelung des Modellnamens, `live_asr_transport.py:330-332`; der Warmup übernimmt `CLINIC_LIVE_ASR_MODEL`, `asr_warmup.py:56-71`). | P0 | – | GA-WP-14b/14c Konfigurationsprüfung |
| GA-F-806 | Nach der Ablösung MUSS der CPU-Fallback-Wrapper aus dem Code entfernt sein (`wrap_with_gpu_fallback`, `asr_fallback.py`, Aufruf in `registry.py:97-98`). Die Batch-Anbindung läuft über `TRANSCRIPTION_BASE_URL` direkt auf gpu-asr. Vorher MUSS das Ein-Ziel-Modell (design.md §13, E-09) alle weiteren Verbraucher von `asr_fallback` gelöst haben: `src/tasks/processing.py:1472,1482`, `src/clinic/routes_asr_profiles.py:38,165`, `src/clinic/task_models.py:83,112,142,155-161`, `src/services/transcription_defaults.py:283`; ausserdem MUSS die Engine-Provenienz (R-015) und die Profilseite bei gpu-asr als Ziel «gpu» zeigen und ein gespeichertes Override `asr_cpu` das Modell des gpu-asr-Ziels nie ändern. | P1 | FX-4c70e5 (Fallback-Tests); R-015 | GA-WP-17p, -17a/b; `rtk grep -rn "asr_fallback\|gpu_base_url\|fallback_enabled" src` ohne Treffer |

### 3.9 Ablösung von Speaches

| ID | Anforderung | P | Rückverweis | Nachweis |
|---|---|---|---|---|
| GA-F-901 | Speaches DARF erst aus dem Compose entfernt werden, nachdem (a) der Parallelbetrieb die Abnahmekriterien aus design.md §16 erfüllt hat, (b) Open WebUI nicht mehr von Speaches abhängt oder der Owner den Wegfall ausdrücklich akzeptiert (GA-O-03) und (c) die Sprachausgabe entschieden ist (GA-O-04) und (d) die Inventur der Speaches-Clients (GA-WP-15) im Zugriffslog der letzten 7 Tage vor Phase 9 keinen unbekannten Client zeigt. | P0 | – | GA-WP-16 Vorbedingungen |
| GA-F-902 | Die Spec-Stellen, die Speaches als Live-Backend nennen oder einen CPU-Pfad verlangen, MÜSSEN vor der Umschaltung nachgeführt sein (Liste in §7). | P0 | `clinic-spec/CLAUDE.md` Vorrang | GA-WP-01 |
| GA-F-903 | Vor der Entfernung MUSS eine Rücksicherung bestehen: Compose-Kopie, Image-Tag der alten gpu-asr-Version und das Verzeichnis `speaches-cache` bleibt mindestens 30 Tage erhalten (Betrieb, 3,0 GB). | P0 | – | GA-WP-16 |

## 4. Nicht-funktionale Ziele

Alle Zahlen sind Messziele oder Obergrenzen zur Bemessung, keine zugesagten SLOs: `docs/14:18` verbietet eine pauschale Genauigkeits- oder Latenzgarantie. Wo unten «zu messen» steht, ist der Wert ein Vorschlag; er wird in GA-WP-02 bestätigt oder geändert.

| ID | Ziel | Wert | Beleg und Hinweis |
|---|---|---|---|
| GA-N-01 | Latenz Live: vom `commit` bis `completed`, warm | P95 ≤ 3 s bis 10 s Audio; P95 ≤ 8 s bei 30 s Audio (zu messen) | Host-Fakt 0,2 s für einen kurzen Satz; Turn-Frist der App 55 s, Bereich 30–58 s (`routes_live_stream.py:56-61`), davon bis zu 30 s Aufnahme. Das Ziel lässt der Aufnahme mindestens 15 s Reserve. |
| GA-N-02 | Latenz Handshake: Upgrade bis `session.updated` | P95 ≤ 500 ms | Der Client wartet mit dem Audio auf diese Antwort (`live_asr_transport.py:266-356`). |
| GA-N-03 | Latenz Batch: Wartezeit eines Live-Auftrags hinter einer laufenden Batch-Einheit | ≤ Dauer einer Einheit (30 s Audio, zu messen) | Folge von GA-F-203 und GA-F-301. |
| GA-N-04 | Kaltstart: Containerstart bis `/health` 200 | ≤ 90 s inkl. Selbstprobe | Dockerfile `start-period 90s` (`Dockerfile:56`); Host-Fakt: erster Lauf kalt rund 8 s. Der erste Live-Turn nach READY darf höchstens 1 s länger dauern als ein warmer. |
| GA-N-05 | Gleichzeitige Live-Sitzungen | 4 (ASR_MAX_LIVE_SESSIONS); Annahme, Owner bestätigt in GA-O-06 | Nutzungszahlen sind nicht belegt: die Speaches-Logs der letzten 72 h zeigen keine WebSocket-Zeilen (Lesebefund Betrieb). |
| GA-N-06 | Gleichzeitige Batch-Aufträge | beliebig viele Anfragen, höchstens 8 wartende Einheiten, genau 1 laufend | GA-F-302. |
| GA-N-07 | VRAM-Budget auf GPU.0 | gpu-asr stabil ≤ 2,0 GB, Spitze ≤ 2,5 GB; freier Rest der Karte im ungünstigsten Lastfall ≥ 1,0 GB | Lesemessung 2026-12-08: gpu-asr 1,30 GB, Karte 12'220 von 16'384 MiB belegt. Die Spitzen unter Last und beim Laden von gemma-4-e4b-ov auf :11436 sind nicht gemessen (GA-WP-02). Messweg: `xpu-smi stats -d 0` (einmalig GA-WP-02, danach täglich als reine Zahlenaufzeichnung im Beobachtungsfenster, GA-WP-14d). Es gibt keine automatische Durchsetzung; bei Unterschreitung gilt die Entscheidungsregel aus design.md §16 Phase 7 (GA-O-05). |
| GA-N-08 | RAM und CPU des Containers | `mem_limit` 6 GB, `cpus` 4 | Ist: unbegrenzt, Leerlauf 1,2 GiB / 0,01 % (Lesebefund). Zu messen: ffmpeg-Resampling und 4 Sitzungen. |
| GA-N-09 | Verfügbarkeit | Selbstheilung nach Gerätefehler ≤ 3 min (GA-F-704); keine HA-Zusage | docs/06 `:23` (Compose ohne HA-Garantie). Ein Ausfall blockiert nie die manuelle Bearbeitung (GA-F-703). |
| GA-N-10 | Beobachtbarkeit | Fehlerquote, Warteschlangentiefe, Wartezeit und Bereitschaft sind ohne Inhalte abrufbar | docs/06 `:28`. |
| GA-N-11 | Qualität | Kein Qualitätsziel zugesagt; Vergleich turbo-int8 gegen Systran/faster-whisper-large-v3 auf Testsatz als Messauftrag, Ergebnis `not_run` bis Messung vorliegt | docs/14 `:18` (WER/CER, keine Garantie); GRK-T-03 und P10-Spike: kein freigegebener Testsatz (`PROGRESS.md`, `clinic-evidence/p10-asr-capability-spike.md`). |

## 5. Nicht-Ziele

| ID | Nicht-Ziel | Begründung |
|---|---|---|
| GA-X-01 | Kein Cloud-ASR und kein automatischer Ersatzpfad (weder CPU noch ein anderer Host) | Owner-Auftrag; `clinic-spec/CLAUDE.md` §6. Der einzige Ersatzweg ist die manuelle Abschrift (R-016). |
| GA-X-02 | Keine Teilergebnisse (Deltas) im Live-Diktat in v2.0 | Whisper arbeitet fensterweise; Speaches sendete auch keine; GA-F-114. |
| GA-X-03 | Keine serverseitige Sprachaktivitätserkennung (`server_vad`, mehrere Finals je Sitzung) | Einziger Produktivaufrufer nutzt `manual_turn=True` (`routes_live_stream.py:291-297`); `docs/06:12` setzt VAD «zunächst aus». Option in GA-O-07. |
| GA-X-04 | Keine Sprecherzuordnung (Diarisierung), keine Übersetzung, keine Zusammenfassung | docs/06 `:10`; weder GPU- noch Speaches-Pfad kennen Diarisierung (`openai_whisper.py:31-37`). |
| GA-X-05 | Kein Training und keine akustische Anpassung | `docs/14:6,12-15`; PAR-ASR-004/005 bleiben `not_supported_gap` (P10-Spike). |
| GA-X-06 | Kein Ersatz der Sprachausgabe (Kokoro/Piper) durch gpu-asr | gpu-asr ist nur Erkennung; Entscheidung in GA-O-04. |
| GA-X-07 | Keine Änderung am OpenVINO-Server :11436/:11437 und an rag-stack | Ausserhalb des Repos; nur Empfehlung in GA-O-05. |
| GA-X-08 | Keine Mehrmodell-Verwaltung, kein Nachladen anderer Modelle | Ein Modell, ein Gerät (`asr_engine.py:3-4`). |
| GA-X-09 | Keine Aussage zu 1:1-Parität, Qualität oder Klinikfreigabe | G-ASR-PARITY bleibt offen (`clinic-spec/planning/blockers.json:107`); dieser SDD schliesst keine WG (`web-parity-gaps.json`). |
| GA-X-10 | Kein Produktivdeploy | `AGENTS.md` «Hard boundaries»; alle Betriebspakete verlangen eigene Freigabe. |

## 6. Rückverweis-Matrix

| Bestehende ID | Bezug | GA-IDs |
|---|---|---|
| R-014 (Lokale ASR) | kein Egress, keine Patientendaten in Logs | GA-F-102, -109, -502, -601, -604 |
| R-015 (ASR-Nachweis) | Modell, Decoder, Parameter je Lauf | GA-F-202, -204; Modellrevision im `/healthz`-Körper (design.md §8) |
| R-016 (Manueller Arbeitsweg) | GPU-Ausfall blockiert nichts | GA-F-701, -702, -703, -704 |
| PAR-ASR-001, -003, -007 | Hintergrundtranskription, Wartezeit, Format | GA-F-201, -202, -702 |
| PAR-ASR-004, -005 | Optimierung/Training | GA-X-05, GA-F-204 |
| PAR-LIVE-001, -003 | Live-Erkennung, Entwurfssicherung je Phrase | GA-F-101 bis -115 |
| PAR-LIVE-008 (Vorlesen) | lokales TTS | GA-X-06, GA-O-04 |
| V4-007 (Live-Ereignisvertrag), X4-008 | Generationen, durable Commit | unberührt; der Endpunkt liefert nur Text (GA-F-107) |
| V4-008 (Echte ASR-Fähigkeiten), X4-013, X4-014 | Capability-Matrix | GA-F-204, GA-WP-19 |
| G-ASR-PARITY (Blocker) | Fähigkeiten tatsächlich nachgewiesen | bleibt offen (GA-X-09) |
| BT-LIVE-001, WB-015 | Live-Erkennung im eigenen Fenster | nicht passed durch diesen SDD; Softwarebeleg über GA-WP-13/-14 |

## 7. Spec-Konflikte, die der Owner-Auftrag auslöst

`clinic-spec/CLAUDE.md` geht jedem Plan vor. Folgende Stellen widersprechen «CPU/Speaches weg» und müssen durch GA-WP-01 nach einem formalen Owner-Entscheid (GA-O-01) nachgeführt werden. Ohne diesen Entscheid ist der SDD nur ein Entwurf.

| Stelle | Heutiger Wortlaut (gekürzt) | Nötige Änderung |
|---|---|---|
| `clinic-spec/CLAUDE.md` §4 | «dss-codec/FFmpeg und lokale Speaches-API nutzen» | «lokale OpenVINO-ASR (gpu-asr)» |
| `clinic-spec/docs/00_Entscheidungen.md:13` | «Lokale Speaches-Adapter; Live transcription-only» | neuer Entscheid, Adapter gegen gpu-asr |
| `clinic-spec/docs/06_Betrieb_Sicherheit.md:12` | «Keine Behauptung, private Arc-/AMD-Karten seien Klinikressourcen. Fehlende GPU führt zu CPU/Stub, nicht zu Cloud.» | Klinikressource und Ausfallverhalten neu fassen; siehe GA-O-02 |
| `clinic-spec/docs/13_Audio_Live_Editor.md:11` | «Backend delegiert an lokale Speaches-Realtime mit `intent=transcription`» | «lokale Realtime-Schnittstelle (gpu-asr)» |
| `clinic-spec/docs/14_Wortschatz_Profile_ASR.md:18` | «CPU ist Entwicklungs-/Funktionspfad, kein Nachweis geforderter Latenz» | Entwicklungspfad = `ASR_DEVICE=CPU` derselben OpenVINO-Engine (GA-O-08) |
| `clinic-spec/contracts/internal-adapters.md:8` | «Existing Speakr connector + Speaches» | Connector + gpu-asr |
| `clinic-spec/GESAMTDOSSIER_V4.md:76,118,955,1372,1374` | Speaches als ASR-Basis, «Keine neue ASR-API» | Nachtrag: gpu-asr ist ein Adapter, keine Produkt-API |

Weitere Dokumente mit dem Wort «Speaches» (Trefferzahl, kein Muss): `docs/20_Alle_101_Pflichtfunktionen.md` (17), `docs/09_Quellen.md` (5), `docs/18_Web_Quellen.md` (4), `docs/19_OSS_Wiederverwendung.md` (3), `docs/02_Architektur_Reuse.md` (2), `docs/01_OSS_Bewertung.md` (1). Quellenverzeichnisse bleiben historisch; GA-WP-01 entscheidet je Datei.

Hinweis: `clinic-spec/evidence/build-manifest.json` führt jede Datei unter `clinic-spec/` mit Hash (`clinic-spec/scripts/Verify-SuedhangPackage.py:163-168`). Neue Dateien in diesem Ordner machen den Paketvalidator erst grün, wenn das Manifest neu berechnet ist (`refresh_build_manifest.py` läuft in `speakr-ci` nach dem Merge; die Datei wurde in diesem Entwurf bewusst nicht angefasst, um Merge-Konflikte zu vermeiden).

## 8. Quellen

`clinic-spec/CLAUDE.md`, `AGENTS.md`, `clinic-spec/docs/06,13,14,16,17`, `clinic-spec/contracts/internal-adapters.md`, `clinic-spec/planning/requirements.json` (R-014/015/016, PAR-ASR-*, PAR-LIVE-*, V4-007/008), `clinic-spec/planning/blockers.json`, `clinic-spec/evidence/asr/ns10-messung-2026-12-06.md`, `clinic-evidence/p10-asr-capability-spike.md`, `src/clinic/live_asr_transport.py`, `src/clinic/live_asr_adapter.py`, `src/clinic/routes_live_stream.py`, `src/clinic/asr_fallback.py`, `src/clinic/asr_warmup.py`, `deployment/gpu-asr-service/*`, Betrieb `docker-compose.yml` und `.env` (nur Variablennamen), laufende Container (nur gelesen).
