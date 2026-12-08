# gpu-asr v2 – Design

Stand: 8. Dezember 2026. Branch `docs/gpu-asr-sdd`. Anforderungen: [requirements.md](requirements.md). Arbeitspakete: [tasks.md](tasks.md).
Kein Produktcode. Pfade relativ zum Worktree; «Betrieb» = `/nvmetank1/projects/speakr-deploy/` (ausserhalb des Repos, nur gelesen). Unbelegtes steht als **Annahme**.

## 1. Ausgangslage in Kürze

| Bereich | Ist | Beleg |
|---|---|---|
| Dienst gpu-asr | Flask, Routen `/healthz` und `/v1/audio/transcriptions`; `ThreadPoolExecutor(1)`; Pipeline `WhisperPipeline(..., word_timestamps=True)` auf `GPU.0` | `deployment/gpu-asr-service/asr_service.py:70,84,100`; `asr_engine.py:51` |
| Prozess | gunicorn 1 Worker, 4 Threads, `--timeout 0`, kein Access-Log | `Dockerfile:60` |
| Audio-Dekodierung | ffmpeg über stdin, `float32@16 kHz`, danach `array.tolist()` (Python-Liste) | `asr_engine.py:23-38` |
| Fehler | jede Engine-Ausnahme wird `EngineError` (HTTP 500), kein Neuaufbau, kein Prozessende | `asr_engine.py:66-69`; `asr_service.py:146-147` |
| Bereitschaft | `/healthz` prüft nur «Modell beim Start geladen» | `asr_service.py:84-98` |
| Betriebsstörung | 2026-12-06: `/healthz` ok, aber jede Erkennung `500 engine_error CL_OUT_OF_RESOURCES` | `clinic-spec/evidence/asr/ns10-messung-2026-12-06.md:40-55` |
| Live-Client | eigener WebSocket-Client (wsproto) mit fester Handshake- und Ereignisfolge | `src/clinic/live_asr_transport.py` |
| App-Gegenstück | gunicorn-Socket-Übernahme für den Browser-WebSocket mit wsproto | `src/clinic/routes_live_stream.py:92,231-238,346-349` |
| Gerät | geteilt mit :11436/:11437, 12,2 von 16 GB belegt (Lesemessung) | Host-Fakten, §7 |

Versionen im laufenden Image (gelesen mit `pip list`): Flask 3.1.3, gunicorn 25.3.0, numpy 2.4.6 (nur als Abhängigkeit von openvino), openvino und openvino-genai 2026.0.0, ffmpeg 6.1.1. `wsproto` ist im Dienst-Image **nicht** installiert; die App pinnt `wsproto==1.3.2` (`requirements.lock:1703`).

## 2. Zielarchitektur

```
Browser --WS clinic-live-v1--> app (gunicorn gthread)
                                 |  LiveAsrAdapter (pro Turn)         |  OpenAIWhisperConnector (Batch)
                                 v  ws://gpu-asr:8000/v1/realtime     v  http://gpu-asr:8000/v1/audio/transcriptions
 +--------------------------- gpu-asr (1 gunicorn-Worker, 16 Threads) ----------------------------+
 |  asr_service.py   HTTP: /health /healthz /v1/models /v1/audio/transcriptions /metrics          |
 |  asr_ws.py        GET /v1/realtime (Upgrade, Socket-Übernahme, wsproto-Schleife)               |
 |  asr_realtime.py  Protokollkern: Ereignisse prüfen, Antworten bauen, Puffergrenzen (rein)       |
 |  asr_scheduler.py Prioritätswarteschlange, 1 Worker-Thread, Fristen, Watchdog, Zustand, Probe   |
 |  asr_metrics.py   Zähler, Verteilungen, JSON-Log (ohne Inhalte)                                 |
 |  asr_engine.py    ffmpeg-Dekodierung, Zerlegung, WhisperPipeline GPU.0                          |
 +-------------------------------------------------------------------------------------------------+
```

Grundsätze: (1) Eine Engine, ein Worker, ein Warteschlangen-Owner im Dienst. (2) Der Realtime-Kern ist reine Logik ohne Netz und lässt sich ohne GPU und ohne Socket testen. (3) Die Socket-Übernahme folgt dem bewährten Muster der App (`routes_live_stream.py:231-238`), damit keine neue Web-Bibliothek ins gesperrte Lock kommt: nur `wsproto==1.3.2` (plus sein `h11`) wird im Dienst-Image ergänzt (**Annahme**: `h11` wird transitiv mit installiert; GA-WP-09 prüft das). (4) Kein CPU-Pfad im Betrieb; `ASR_DEVICE=CPU` derselben Engine bleibt ein ausdrücklich gesetzter Entwicklungswert (GA-O-08).

## 3. Realtime-Protokollvertrag

Quelle der Wahrheit ist der Client `src/clinic/live_asr_transport.py` (identisch im Release `4847fa61` und im Worktree, `rtk diff`: «Files are identical»). Speaches-Verhalten gilt nur, soweit der Code oder die Testkommentare es festhalten (aufgezeichnet am 2026-12-04, `tests/clinic/test_live_asr_speaches_083.py:1-9`).

### 3.1 Verbindungsaufbau

| Punkt | Vertrag | Beleg |
|---|---|---|
| Request | `GET /v1/realtime?intent=transcription&model=<M>&language=<L>`, Parameterreihenfolge genau so; `M` per `quote` kodiert (`/` wird `%2F`); `L` Standard `de`. Pfad und Query der konfigurierten URL werden vom Client **ignoriert**. | `live_asr_transport.py:165-194`; `tests/clinic/test_audit_live_asr_transport.py:151,319-321` |
| Header | nur die wsproto-Standardheader; `Authorization: Bearer <key>` nur wenn `CLINIC_LIVE_ASR_API_KEY` nicht leer; kein `Sec-WebSocket-Protocol`, kein `Origin` | `live_asr_transport.py:115-126,243-263` |
| Antwort Erfolg | HTTP 101 mit `Sec-WebSocket-Accept`; der Server darf **kein** Subprotokoll nennen | `live_asr_transport.py:254-255` |
| Antwort Ablehnung | jede Nicht-101-Antwort wird zu `CAPABILITY_UNAVAILABLE: realtime upgrade rejected (<status>)` | `live_asr_transport.py:256-260` |
| Fristen | **eine** Frist für Verbindung, Upgrade, `session.update`, Audio und Final: `TURN_TIMEOUT` (55 s, Bereich 30–58) | `live_asr_transport.py:108-112,431-433`; `routes_live_stream.py:60-78,297` |
| Modell | der Client verweigert `""`, `tts` und `systran/faster-distil-whisper-small.en` vor jedem Socket | `live_asr_transport.py:51-52,156-162` |
| Ortsprüfung | `is_local_base_url` auf `<scheme>://<host>:<port>/v1/realtime`; ein Ein-Label-Host wie `gpu-asr` gilt als lokal | `live_asr_transport.py:156-212`; `src/services/transcription/local_only.py:58-64` (Lesebefund) |

Ablehnungsgründe des Servers vor dem Upgrade (alle ohne Körper-Zwang, der Client liest nur den Status):

| Status | Grund | Anforderung |
|---|---|---|
| 400 | `intent` fehlt oder ungleich `transcription`; `language` ungültig; kein gültiger WebSocket-Request | GA-F-102 |
| 401 | `ASR_API_KEY` gesetzt, Bearer fehlt oder falsch | GA-F-602 |
| 403 | `Origin`-Header vorhanden | GA-F-603 |
| 404 | `model` ungleich `ASR_MODEL_NAME` (Realtime akzeptiert **nicht** `whisper-1`, weil der Client exakte Spiegelung verlangt) | GA-F-102, GA-F-805 |
| 503 | Zustand ungleich READY oder Sitzungsgrenze erreicht (mit `Retry-After: 5`) | GA-F-102, -111 |

### 3.2 Ereignisse Client → Server

Alle Texte sind kompaktes JSON (`separators=(",", ":")`), Textframes. Der Client sendet **nie** `input_audio_buffer.clear`, `response.*`, `conversation.item.truncate`, `session.id` oder `input_audio_format` (`live_asr_transport.py:127-139`).

| # | Ereignis | Felder | Regeln für den Server |
|---|---|---|---|
| C1 | `session.update` | `session.modalities=["text"]`, `session.input_audio_transcription={model, language[, prompt]}`, `session.turn_detection` | Wird **sofort nach dem Upgrade** gesendet, ohne `session.created` abzuwarten. Produktiv (`manual_turn=True`): `turn_detection=null` (Schlüssel vorhanden, Wert null). `prompt` nur bei nicht leeren Hotwords, Format `"Keywords: a, b"`. (`live_asr_transport.py:71-82,127-139,210-224`) |
| C1b | zweites `session.update` | gleiches Format, `turn_detection={"type":"server_vad","threshold":1.0,"prefix_padding_ms":0,"silence_duration_ms":550,"create_response":false}` | Nur als einmaliger Ersatzversuch, wenn der Server vor dem `session.updated` einen Fehler meldet, dessen Text `turn_detection` enthält (`live_asr_transport.py:83-85,266-321`). Ein konformer Server löst ihn nie aus (GA-F-109). |
| C2 | `input_audio_buffer.append` | `audio` = Base64 (Standardalphabet, ASCII) von PCM16-LE, mono, 24 kHz, ohne WAV-Kopf | Der Browser liefert Frames von 960 Bytes (20 ms), höchstens 4'800 Bytes, je Turn höchstens 1'440'000 Bytes. Der Client liest die Quelle in 4'800-Byte-Stücken und fasst Stücke bis mindestens 4'800 Bytes zusammen: ein Append hat normal rund 4'800 Bytes (6'400 Base64-Zeichen), im ungünstigsten Fall knapp 9'600. Die Warteschlange des Clients fasst 4 Einträge. Gesendet wird ohne Taktung: nach «finish» kann der Rückstand schneller als in Echtzeit eintreffen (`live_asr_transport.py:50,413,501-557`; `routes_live_stream.py:53-55,164-179`; `tests/clinic/test_live_asr_speaches_083.py:315-331`). |
| C3 | `input_audio_buffer.commit` | keine | Genau einmal, nachdem die Audioquelle EOF meldet (der Browser sendet `finish` ab 4'800 Bytes, `routes_live_stream.py:171-173`). |
| C4 | WebSocket `Close` | Code 1000, Grund `done`, `cancelled` oder `refused` | Der Client schliesst nach dem Final **ohne** das Close-Ack abzuwarten und trennt den Socket (`live_asr_transport.py:488-491,620-622`). Der Server muss einen abrupten TCP-Abbruch ertragen. |
| C5 | `Pong` | – | Antwort auf ein `Ping` des Servers. |

### 3.3 Ereignisse Server → Client

Alle anderen Typen ignoriert der Client (`session.created`, `conversation.item.created`, `rate_limits` usw.). `event_id` wertet er nicht aus; der Dienst setzt sie trotzdem (OpenAI-Konvention).

| # | Ereignis | Pflichtfelder | Hinweis |
|---|---|---|---|
| S1 | `session.created` (SOLL) | `session.id`, `session.type="transcription"`, `session.model` | Wird ignoriert; erleichtert generische Clients. Darf **kein** `turn_detection` mit `create_response=true` tragen. |
| S2 | `session.updated` (MUSS) | `session.type="transcription"`, `session.modalities=["text"]`, `session.input_audio_transcription.model` (**exakt** die angefragte Zeichenkette, gross/klein beachten), `…language` (gleich der Anfrage oder weglassen), `session.turn_detection=null` | Erst nach diesem Ereignis liest der Client Audio. Annahmeregeln: Modell exakt gleich; Sprache fehlt oder gleich; bei `manual_turn` Schlüssel `turn_detection` mit `null` **oder** Objekt mit `create_response=false` und `threshold ≥ 1.0`; `create_response=true` wird verweigert; «transcription-only» gilt, wenn eines von `type=="transcription"`, `create_response==false` oder `modalities==["text"]` zutrifft (`live_asr_transport.py:266-356`). |
| S3 | `input_audio_buffer.committed` | `item_id` (nicht leer), `previous_item_id=null` | Zuerst nach `commit`. Der Client erklärt das erste `committed` nach seinem Commit zum «eigenen» Element (`live_asr_transport.py:358-399`). Ein `completed` ohne `item_id` würde nach dem Commit toleriert; der Dienst sendet die Kennung trotzdem. |
| S4 | `conversation.item.input_audio_transcription.completed` | `item_id` (gleich S3), `content_index=0`, `transcript` (String), `usage={"type":"duration","seconds":N}`, optional `logprobs=null` | Genau eines je Commit. Der Client beendet den Turn mit dem ersten Final (`live_asr_transport.py:560-607`; aufgezeichnete Form `test_live_asr_speaches_083.py:57-81`). |
| S5 | `error` | `error.type`, `error.code`, `error.message` | Der Client liest `error.message`, sonst `error.code`. **Nach** dem Ack ist jedes `error` fatal (`CAPABILITY_UNAVAILABLE: <Text>`). **Vor** dem Ack ebenso, ausser Text enthält `turn_detection` (einmaliger Ersatzversuch) oder genau «`session.turn_detection.prefix_padding_ms` is not supported» (wird ignoriert) (`live_asr_transport.py:303-321,477-478`). |
| S6 | `Ping` / `Pong` / `Close` | – | Der Client antwortet auf `Ping` mit `Pong`; ein `Close` des Servers vor dem Final wird zu `Live ASR streaming failed: peer closed the session`. |

Verbotene Typen: jeder Typ, der mit `response.created`, `response.done`, `response.text.`, `response.audio.`, `response.output_text.`, `response.output_audio.`, `response.audio_transcript.` oder `response.content_part.` beginnt, führt zum Abbruch mit `CAPABILITY_UNAVAILABLE: generative realtime response refused` (`live_asr_transport.py:53-62,471-476`). Der Dienst erzeugt diese Typen nie.

### 3.4 Reihenfolge (manual_turn, Produktion)

| Schritt | Client | Server | Prüfung durch den Client |
|---|---|---|---|
| 1 | TCP, Upgrade-Request | HTTP 101 | sonst Ablehnung (§3.1) |
| 2 | – | `session.created` (optional) | ignoriert |
| 3 | `session.update` (sofort nach Schritt 1) | `session.updated` | Annahmeregeln S2; **vorher wird kein Audio gelesen** |
| 4 | `append` × n | – (keine Antwort je Append) | – |
| 5 | `commit` nach EOF | `committed{item_id=X}` | – |
| 6 | – | optional `conversation.item.created` | ignoriert |
| 7 | – | `completed{item_id=X, transcript}` | ein `completed` vor dem Commit ⇒ Abbruch «realtime final preceded the audio commit» |
| 8 | `Close 1000 done`, TCP zu | – | – |

### 3.5 Fehlercodes des Dienstes

Codes in `error.error.code` (nach dem Ack) und die Folge in der App. Alle werden vom Browser als «Spracherkennung momentan nicht verfügbar» gezeigt, weil die Route `CAPABILITY_UNAVAILABLE` aus dem Präfix ableitet (`routes_live_stream.py:352-361`; `compose-live.js:104,350-353`).

| Code | Auslöser | Folge |
|---|---|---|
| `unsupported_turn_detection` | `session.update` mit `server_vad` und `threshold < 1.0` | Turn bricht ab; tritt mit `manual_turn=True` nie auf |
| `session_not_configured` | `append`/`commit` vor `session.updated` | tritt bei konformem Client nie auf |
| `buffer_limit_exceeded` | Append > 65'536 Bytes oder Turn > 1'440'000 Bytes | Turn bricht ab |
| `invalid_audio` | Base64 ungültig oder Audiofeld fehlt | Turn bricht ab |
| `input_audio_buffer_commit_empty` | Commit mit weniger als 4'800 Bytes | Turn bricht ab |
| `engine_timeout` | Sitzungsfrist (`ASR_LIVE_SESSION_DEADLINE_S`, Standard 50 s ab Upgrade) vor oder während des Laufs überschritten | Turn bricht ab |
| `engine_error` | Engine-Ausnahme | Turn bricht ab; zählt für die Selbstheilung (§8) |
| `server_busy` | Warteschlange voll (Live: nie, weil durch Sitzungsgrenze beschränkt) | reserviert |

## 4. Audio-Pipeline

### 4.1 Ablauf je Turn

1. **Annahme**: Base64 streng dekodieren (`validate=True`), an einen `bytearray` anhängen. Ein ungerades Byte am Ende wird bis zum nächsten Append mitgeführt; beim Commit wird ein verbleibendes ungerades Byte verworfen.
2. **Grenzen** (GA-F-106): je Append bis 65'536 Bytes (der Client sendet normal rund 4'800, höchstens knapp 9'600; kleinere Appends sind erlaubt), je Turn 1'440'000 Bytes, mindestens 4'800 Bytes beim Commit. Der Speicher je Sitzung ist damit auf rund 1,4 MB beschränkt.
3. **Commit**: Puffer in einem Aufruf umrechnen:
   `ffmpeg -v error -f s16le -ar 24000 -ac 1 -i pipe:0 -f f32le -ac 1 -ar 16000 pipe:1`, Frist 10 s. Es ist dasselbe Werkzeug und dieselbe Zielform (`float32@16 kHz`) wie im Batch (`asr_engine.py:23-38`); damit entsteht keine neue Abhängigkeit und kein zweiter Resampler. Das Ergebnis geht als `array('f')` an die Engine (Umwandlung in eine Liste an der Engine-Grenze wie heute, solange GA-WP-02 nicht zeigt, dass numpy-Eingaben akzeptiert werden; **Annahme**, ungeprüft).
4. **Stillefilter**: Sind alle Samples 0, wird die Engine nicht aufgerufen; `completed` trägt einen leeren `transcript` (GA-F-115). Alle anderen Puffer gehen unverändert an die Engine. Der Dienst erfindet keinen Text und filtert keine Floskeln: Whisper-Halluzinationen bei Stille («Thank you», «Untertitel der Amara.org-Community») verwirft weiter die App (`src/clinic/asr_silence.py:15-26,71-80`); der Dienst darf diese Zeile nicht ersetzen.
5. **Engine**: genau ein `generate()`-Aufruf mit `task=transcribe`, `language=<Anfrage>` (Standard `de`), ohne Zeitstempel. Prompt und Hotwords nur nach GA-F-113.
6. **Antwort**: `committed` vor dem Planungsauftrag senden (der Client wartet darauf nicht vor dem Final, aber es entspricht der aufgezeichneten Reihenfolge), danach `completed`.

### 4.2 Längen

Der Browser begrenzt einen Turn auf 30 s (`routes_live_stream.py:55`). Ein Whisper-Fenster umfasst 30 s (**Annahme** aus der Modellfamilie, im Repo nicht belegt; GA-WP-02 prüft das Verhalten von `WhisperPipeline` bei genau 30 s und knapp darüber). Ein Live-Turn ist daher **ein** Engine-Aufruf und braucht keine Zerlegung.

### 4.3 VAD-Segmentierung

Version 2.0 enthält **keine** Sprachaktivitätserkennung (GA-X-03): Der Turn wird vom Browser begrenzt (`manual_turn`), ein Commit erzeugt genau ein Final. Das erfüllt `docs/06:12` («VAD zunächst aus, bis Tests … Qualität belegen»). Wo ein Client `server_vad` mit `threshold < 1.0` verlangt, antwortet der Dienst ehrlich mit `unsupported_turn_detection` statt eine Erkennung vorzutäuschen.

Option Stufe 2 (nur bei Owner-Entscheid GA-O-07, nicht Teil der Arbeitspakete): Energie-Erkennung über 20-ms-Rahmen mit Hysterese, `speech_stopped` vor `committed` je Abschnitt, mehrere Finals in Audioreihenfolge. Referenz für die geforderte Reihenfolge ist der bestehende Fake-Peer `tests/clinic/test_live_asr_speaches_083.py:87-92,242-250`; ein VAD-Abschnitt, der beim Commit noch offen ist, darf die Sitzung nicht beenden (bei Speaches endet sie dort ohne Close-Frame, `:256-261`).

### 4.4 Zerlegung langer Batch-Audios

`split_units(samples, unit_s=ASR_UNIT_S, search_s=2.0)` in `asr_engine.py`: Die Eingabe wird in Einheiten von höchstens `unit_s` geteilt; die Schnittstelle liegt jeweils am Punkt mit der geringsten Energie (50-ms-Rahmen, kleinste RMS) innerhalb der letzten `search_s` Sekunden einer Einheit. Keine Überlappung, keine Wiederholung. Zeitstempel (Segmente, Wörter) erhalten den Versatz der Einheit. Text wird mit einem Leerzeichen verbunden. Risiko: Ein Schnitt mitten in einem Wort bei durchgehender Sprache; das Ausmass ist ungemessen (GA-WP-02). Wenn die Messung zeigt, dass `WhisperPipeline` lange Audios selbst zuverlässig in Fenster teilt, entfällt die Zerlegung bis auf die Planungsgranularität; dann wird `ASR_UNIT_S` auf die Pipeline-Fenstergrösse gesetzt und die Anforderung GA-F-203 auf die reine Planung reduziert (Entscheid im Bericht von GA-WP-02).

## 5. Batch-Endpunkt: Erweiterungen

| Thema | v1 (Ist) | v2 | Beleg Ist |
|---|---|---|---|
| Felder | `file, model, response_format (json/verbose_json), language, timeout, prompt, hotwords` | unverändert; zusätzlich `timestamp_granularities[]` | `asr_service.py:105-122` |
| Wortzeiten | `words` und `segments` immer bei `verbose_json` | nur angeforderte Granularität; ohne Feld wie bisher | `asr_service.py:149-158`; Client sendet das Feld (`openai_whisper.py:153-158`) |
| Konfidenz, Sprache | `language` ist der Request-Wert, keine Konfidenzfelder | unverändert; fehlende Felder bleiben fehlend, nichts wird erfunden | `asr_service.py:153`; `docs/13:18` |
| Lange Audios | ein `generate()` für die ganze Datei, Float-Liste im Speicher (rund 32 Byte je Probe, **Annahme** aus Python-Listen: 1 h ≈ 1,8 GB, ungemessen) | Zerlegung (§4.4), Grenze `ASR_MAX_AUDIO_S` (1'800 s) mit 413 `audio_too_long`; `array('f')` statt Liste, soweit die Engine es annimmt | `asr_engine.py:23-38`; `asr_service.py:31` |
| Dekodier-Frist | ffmpeg fest 120 s | unverändert; Frist des Dienstes gilt zusätzlich ab Eingang | `asr_engine.py:30` |
| Prompt, Hotwords | aus; sonst gemeinsames Budget 55 Wörter | unverändert aus (GA-F-204); gleiche Regel im Live-Pfad | `asr_service.py:20,35-52` |
| Modelle | `MODEL_NAME` und `whisper-1`, sonst 404 | zusätzlich `GET /v1/models` | `asr_service.py:78,108-110` |
| Antwortformate | json, verbose_json | optional `text` (GA-F-206) | `asr_service.py:19,111-113` |
| Fehlercodes | `invalid_request, model_not_found, invalid_audio, engine_unavailable, engine_error, engine_timeout, payload_too_large` | zusätzlich `audio_too_long` (413), `busy` (503, `Retry-After`); `engine_unavailable` auch im Zustand DEGRADED | `asr_service.py:55-58,80-82,104` |
| Timeout-Kette | Dienst 300 s < Wrapper 900 s < App 3600 s; Dienst-Frist zählt ab Submit | Dienst-Frist zählt ab Eingang und gilt für alle Einheiten einer Anfrage gemeinsam; nach Wegfall des Wrappers bleibt Dienst 300 s < App 3600 s | `asr_service.py:28,134-147`; `asr_fallback.py:40,229`; Betrieb `.env:23` |

Die App zerlegt lange Dateien weiter selbst (`CHUNK_LIMIT=300 s`, `src/audio_chunking.py:97-110`; `src/tasks/processing.py:1163-1253`). Der Dienst ersetzt das nicht; er zerlegt nur zur Planung und Genauigkeit innerhalb einer Anfrage.

## 6. Nebenläufigkeit und GPU-Planung

**Aufbau.** `asr_scheduler.py` besitzt: eine `PriorityQueue` mit Einträgen `(Klasse, laufende Nummer, Auftrag)`, genau einen Worker-Thread, der als Einziger die Engine aufruft, und einen Watchdog. Klassen: `0 = live`, `1 = batch`. Ein Auftrag trägt `deadline` (monotonic, ab Eingang), `cancelled` (Ereignis), `owner` (Sitzung oder Anfrage), `fn` und einen Future.

**Ablauf des Workers.** Auftrag holen; ist die Frist vorbei oder `cancelled` gesetzt: verwerfen (Future mit `EngineTimeout` bzw. Abbruch). Sonst Watchdog mit `ASR_ENGINE_HARD_TIMEOUT_S` (120 s) starten, `fn()` rufen, Watchdog stoppen, Zähler für Engine-Fehler führen (§8).

**Priorität.** Ein Live-Auftrag wartet höchstens auf die gerade laufende Einheit. Eine Batch-Anfrage besteht aus Einheiten (§4.4) und reiht jede Einheit **einzeln** und erst nach Ende der vorherigen ein; so kann ein Live-Auftrag zwischen zwei Einheiten laufen. Der Aufruf einer Einheit ist nicht unterbrechbar. Das Ziel GA-N-03 hängt daher an der gemessenen Laufzeit einer 30-s-Einheit (GA-WP-02).

**Warteschlange und Sitzungen.** Batch: höchstens `ASR_QUEUE_MAX_BATCH` (8) wartende Einheiten; mehr ergibt 503 `busy` (GA-F-302). Live: durch die Sitzungsgrenze (4) begrenzt, also nie mehr als 4 wartende Live-Aufträge.

**Threads.** gunicorn läuft mit `--threads 16` (heute 4). Jede Live-Sitzung belegt einen Thread für ihre ganze Dauer, jede Batch-Anfrage einen für die Dauer ihres Wartens. 4 Sitzungen + 8 wartende Batch-Anfragen lassen 4 Threads für `/health`, `/metrics` und weitere Anfragen. Bei Überlast ohne freien Thread kann der Docker-Healthcheck fehlschlagen; das ist gewollt sichtbar (Annahme: akzeptabel, weil die Last dann ohnehin über der Zusage liegt).

**Fristen.**

| Auftrag | Frist | Quelle |
|---|---|---|
| Live-Sitzung (ab Upgrade, **umfasst die Aufnahme**) | `ASR_LIVE_SESSION_DEADLINE_S` = 50 s | Die Frist des Clients läuft absolut ab Verbindungsstart und umfasst die Aufnahme in Echtzeit (`live_asr_transport.py:108,431-433`; `routes_live_stream.py:60-61,160,297`: Standard 55 s, Bereich 30–58 s, Aufnahme bis 30 s). Eine Frist von 45 s ab Commit liefe nach 30 s Diktat erst nach 75 s ab und käme dem Client nie zuvor. Die Dienst-Frist zählt daher ab Sitzungsstart und muss unter `CLINIC_LIVE_TURN_TIMEOUT_SECONDS` bleiben (Konfigurationsprüfung GA-WP-14b). Bleibt nach dem Commit zu wenig Zeit, meldet der Dienst `engine_timeout`; läuft die Client-Frist trotzdem zuerst ab (`Live ASR streaming timed out`, `live_asr_transport.py:145-146,433`, ohne Präfix `CAPABILITY_UNAVAILABLE`), meldet die Route `DEPENDENCY_UNAVAILABLE` (`routes_live_stream.py:355-360`) und der Browser zeigt «Bitte verbinden Sie sich erneut …». Dieser Randfall ist ehrlich Teil des Vertrags (Contract-Fall 19). |
| Batch-Anfrage | `ASR_TIMEOUT_S` = 300 s (Formfeld `timeout` darf kürzen) | `asr_service.py:28,118` |
| Engine-Aufruf | `ASR_ENGINE_HARD_TIMEOUT_S` = 120 s je Einheit | neu |
| Selbstprobe | 30 s | neu |

**Sitzungsende.** Schliesst der Client, setzt der Sitzungs-Thread `cancelled` auf den offenen Auftrag, gibt den Zähler frei und beendet sich (GA-F-110).

## 7. Konsolidierung und Abgrenzung zur Whisper-Kopie auf :11436

Fakten (Lesebefund Betrieb 2026-12-08, ausserhalb des Repos): Der Server :11436 lädt beim Start ein eigenes Whisper-Turbo-Modell (`OV_WHISPER_DEVICE=GPU.0`, `OV_WHISPER_MODEL=…/whisper-large-v3-turbo-int8-ov`, `/nvmetank1/projects/rag-stack/bin/openvino-coder-server:427-429,1241,1260`) und bietet `POST /v1/audio/transcriptions`, aber keinen Realtime-Endpunkt. Das Modell liegt damit zweimal auf GPU.0; gemessen ist nur die gpu-asr-Kopie (1,30 GB). Der Whisper-Anteil in den 9,73 GB von :11436 ist nicht ausgewiesen.

| Option | Wirkung | Bewertung |
|---|---|---|
| A: beide behalten, klare Rollen | Ploudrli nutzt nur gpu-asr; :11436 bedient Open WebUI und Chat-Audio. Ein Absturz von :11436 reisst die Erkennung nicht mit. Doppelter Modellspeicher bleibt. | **Empfehlung**, solange GA-WP-02 keinen Speicherengpass zeigt |
| B: Whisper aus :11436 entfernen | gewinnt Speicher (Grösse ungemessen); Open WebUI muss auf gpu-asr (neu an `ai-net`, Schlüssel nötig) | nur nach GA-O-03 (Variante «gpu-asr») und Messung |
| C: gpu-asr ruft :11436 | koppelt Ploudrli an den Coder-Dienst (Leerlauf-Entladung 600 s, Wartung), kein Realtime | verworfen |

Folgen für die Planung der Karte: GPU.0 ist von drei Prozessen belegt; der Aufbau von `gemma-4-e4b-ov` auf :11436 (derzeit nicht geladen, Entladung nach 600 s Leerlauf) kann Speicher beanspruchen, den gpu-asr braucht. Ob dies die Ursache von `CL_OUT_OF_RESOURCES` am 2026-12-06 war, ist **nicht belegt**. GA-WP-02 lässt eine Zusammenfassung auf :11436 und eine Erkennung gleichzeitig laufen und misst den freien Speicher. Entscheid GA-O-05.

## 8. Bereitschaft, Aufwärmen und Selbstheilung

### 8.1 Zustände

| Zustand | Bedeutung | `/health` | `/healthz` | Übergang |
|---|---|---|---|---|
| `loading` | Prozess startet, Pipeline lädt, Selbstprobe läuft | 503 | 503 (`model_loaded=false` bis geladen) | → ready, load_failed |
| `ready` | Probe gelang, kein Fehler in Folge | 200 | 200 | → degraded |
| `degraded` | letzte Probe oder ein Auftrag scheiterte | 503 | 503 | → ready (Probe gelingt), → failed |
| `failed` | N Fehler in Folge oder Watchdog | 503 | 503 | Prozessende (§8.3) |
| `load_failed` | Modell liess sich beim Start nicht laden (`state['load_error']`) | 503 | 503 (`model_loaded=false`, `error` gesetzt) | **kein** Prozessende; nur Alarm (Docker-Healthcheck, Gatus) |

Beide Pfade liefern denselben Körper: bestehende Felder (`status`, `model_loaded`, `model`, `device`, `versions`, `error`; `asr_service.py:84-98`) plus `state`, `ready`, `queue_depth`, `live_sessions`, `last_probe_age_s`, `model_revision`. Der Fallback-Code der App liest `model_loaded` und `versions` (`asr_fallback.py:146-158`); beide bleiben. `model_revision` stammt aus dem Build-Argument `MODEL_REV` (`Dockerfile:40`), das als `ENV ASR_MODEL_REVISION` ins Image geschrieben wird; das liefert den Modellnachweis nach R-015.

### 8.2 Selbstprobe und Aufwärmen

Die Probe nutzt einen erzeugten, nicht sprachlichen Clip (1 s Sinuston 440 Hz, Amplitude 0,1, 16 kHz) und prüft nur, dass die Engine ohne Ausnahme antwortet (Gerät und Pipeline leben); sie prüft **keine Erkennungsqualität**. Sie läuft (a) nach dem Laden vor READY, (b) alle `ASR_PROBE_INTERVAL_S` (60 s), wenn in dieser Zeit kein Auftrag lief, und (c) als Planungsauftrag der Klasse 1, damit sie Live nie verdrängt. Eine Engine ohne Methode `probe` (so die Stub-Engines der bestehenden Tests, `tests/clinic/test_gpu_asr_service_contract.py:39-60`) gilt als bereit und wird nicht angesprochen; so ändern sich deren Aufrufzähler nicht. Die Probe dient zugleich als Aufwärmen: Der kalte erste Lauf (rund 8 s, Host-Fakt) fällt in die Startphase und trifft keine Nutzerin. Der App-Warmup (`src/clinic/asr_warmup.py`, alle 30 Minuten über den Batch-Connector) bleibt als Ende-zu-Ende-Prüfung des Weges App → gpu-asr bestehen.

### 8.3 Selbstheilung

- Ein Engine-Fehler (Ausnahme im Aufruf) erhöht den Zähler und setzt `degraded`; eine sofort folgende Probe entscheidet: gelingt sie, bleibt es ein einzelner Auftragsfehler (Zähler auf 0, zurück zu `ready`); scheitert sie, bleibt `degraded` und die nächste Probe läuft nach 10 s.
- `ASR_MAX_CONSEC_ENGINE_ERRORS` (3) fehlgeschlagene Proben oder Aufträge in Folge oder ein Watchdog-Auslöser setzen `failed`.
- `failed` beendet den Prozess: SIGTERM an den gunicorn-Master (`os.kill(os.getppid(), SIGTERM)`), nach 5 s `os._exit(70)` aus dem Worker. Die Containerrichtlinie `restart: unless-stopped` startet neu (`docker-compose.yml:63`); sie greift nur bei Prozessende (Betrieb `RestartCount=0` trotz manueller Neustarts, Lesebefund). Ein neuer Prozess bedeutet einen neuen OpenCL-Kontext. **Annahme**: Docker verzögert wiederholte Neustarts mit wachsendem Abstand; eine harte Neustartschleife ist damit gedämpft. Ob ein Neustart `CL_OUT_OF_RESOURCES` heilt, ist nicht belegt (Risiko RK-02). Der Hook wird **nur** von `create_wsgi_app()` gesetzt; `create_app()` setzt ohne Konfiguration keinen Hook (Standard in Tests: aus). Ein Ladefehler (`load_failed`) löst ihn nie aus.
- Der Auslöser der Selbstheilung ist ausschliesslich ein technischer Zähler; Inhalte werden nie geprüft.

### 8.4 Verträglichkeit mit den bestehenden Dienst-Tests

Die 19 Tests in `tests/clinic/test_gpu_asr_service_contract.py` bleiben unverändert grün (GA-F-201). Was das Design dafür festlegt:

1. **Importpfad.** Die Fixture lädt nur `asr_engine` und `asr_service` per `spec_from_file_location` und trägt `SERVICE_DIR` nicht in `sys.path` ein (`:15-36`); `pytest.ini` setzt kein `pythonpath`. `asr_service.py` ergänzt `sys.path` deshalb um sein eigenes Verzeichnis, bevor es `asr_scheduler`, `asr_metrics`, `asr_ws` und `asr_realtime` importiert; sonst schlagen alle Tests mit `ModuleNotFoundError` fehl.
2. **Bereitschaft aus `state['engine']`.** `test_requests_are_serialized_on_one_engine` (`:211-231`) tauscht die Engine erst **nach** `create_app` in `app.extensions['gpu_asr']['engine']` aus (der Loader wirft dort per `NameError`). Bereitschaft und Scheduler lesen die Engine daher bei jedem Auftrag aus `state`, nicht aus einem beim Start gebildeten Scheduler-Zustand.
3. **Ladefehler ohne Prozessende.** `test_healthz_503_when_engine_fails_to_load` (`:95-100`) erwartet 503 und einen lebenden Prozess; der Prozessende-Hook (§8.3) ist in `create_app` standardmässig aus und nur in `create_wsgi_app()` aktiv.
4. **Quelltext-Regel.** `test_service_source_never_writes_audio_to_disk` (`:243-248`) verbietet die Teilstrings `.save(`, `NamedTemporaryFile`, `mkstemp` und `open(` in `asr_service.py` und `asr_engine.py` (auch `fdopen(`, `urlopen(` träfen). Neuer Code dort vermeidet sie; Dateizugriffe gehören in andere Module oder nutzen andere Aufrufe.
5. **Stub-Engine ohne `probe`** gilt als bereit (§8.2).

## 9. Metriken und Logging

Alle Metriken ohne Inhalte, im Prometheus-Textformat von Hand erzeugt (keine neue Bibliothek, rund 60 Zeilen), nur im internen Netz abrufbar (`GET /metrics`).

| Metrik | Typ | Labels |
|---|---|---|
| `gpu_asr_requests_total` | Zähler | `kind` (live, batch), `status` (ok, error, timeout, busy, rejected) |
| `gpu_asr_engine_seconds` | Verteilung | Eimer 0,25 / 0,5 / 1 / 2 / 4 / 8 / 16 / 32 / 64 s |
| `gpu_asr_queue_wait_seconds` | Verteilung | `kind` |
| `gpu_asr_audio_seconds_total` | Zähler | `kind` |
| `gpu_asr_queue_depth` | Messwert | `class` |
| `gpu_asr_live_sessions_active` | Messwert | – |
| `gpu_asr_state` | Messwert | `state` (1 für den aktuellen) |
| `gpu_asr_engine_errors_total` | Zähler | – |
| `gpu_asr_probe_last_success_timestamp_seconds` | Messwert | – |

**Logzeile** (eine JSON-Zeile je Anfrage und je Sitzung): `ts`, `request_id` (aus `X-Request-ID` nur bei UUID-Muster `^[0-9a-f-]{36}$`, sonst neu erzeugt: GA-F-503), `kind`, `status`, `queue_wait_ms`, `engine_ms`, `audio_s`, `units`, `state`. Niemals: Audio, Transkript, Prompt, Hotwords, Dateiname, Token, Fallnummer, Query-String. Der gunicorn-Access-Log läuft mit dem Format der App (`--access-logformat '%(m)s %(U)s %(s)s %(L)s'`, `docker-compose.yml:79`), das keine Query enthält. Fehlertexte aus der Engine werden auf 300 Zeichen gekürzt (wie heute, `asr_service.py:147`) und dürfen bei Fehlern nur Typ und Gerätemeldung tragen; ein Test mit einem Marker-Text im Audio-Dateinamen und im Prompt belegt, dass er nirgends im Log erscheint.

## 10. Sicherheit

| Thema | Entscheidung |
|---|---|
| Netz | `expose 8000`, kein `ports`; nur Netz `default` des Compose-Projekts. Kein Beitritt zu `ai-net` ohne GA-O-03. `/health` und `/metrics` sind im Compose-Netz ohne Token lesbar (nur Zähler und Zustand, keine Inhalte, GA-F-501); andere Container im selben Netz können sie lesen. |
| local_only | Die App prüft die URL vor jedem Socket (`live_asr_transport.py:156-212`); `gpu-asr` besteht als Ein-Label-Host. Zusätzlich kommt `gpu-asr` in `DEFAULT_LOCAL_MODEL_HOSTS` (`src/clinic/config.py:112`), weil die Capability-Registry sonst `CAPABILITY_UNAVAILABLE` liefert (`src/clinic/asr_capabilities.py:64-70`). Alternativ per `CLINIC_LOCAL_MODEL_HOSTS` im Betrieb (heute nicht gesetzt, Lesebefund). |
| Allowlist | `validate_live_asr_url` (`live_asr_adapter.py:115-133`) lehnt `http://gpu-asr:8000/v1/realtime` heute ab: weder `speaches` noch `live` stehen darin, und `LiveAsrAdapter` wirft dann `ConfigurationError` (`:196-205`). **Entscheid dieses SDD:** die Regel gezielt erweitern (Dienstname `gpu-asr` plus `/realtime`, GA-F-801), nicht den Pfad `…/live/asr` als Umgehung verwenden: der Transport ignoriert den Pfad ohnehin, die Umgehung wäre irreführend. |
| Token | `ASR_API_KEY` optional. Wird er gesetzt, setzt die App `CLINIC_LIVE_ASR_API_KEY` und das Batch-Token `TRANSCRIPTION_API_KEY` gleich (Werte nie in Dokumenten oder Logs). Standard: nicht gesetzt (Verhalten wie heute, `asr_service.py` prüft keine Auth); empfohlen, sobald ein zweiter Abnehmer hinzukommt. |
| Origin | Upgrade mit `Origin` wird abgelehnt (GA-F-603): Browser dürfen nie direkt zu gpu-asr. Der Browser spricht nur mit der App (`routes_live_stream.py:215`). |
| Transport | unverschlüsselt (`http`/`ws`) im internen Compose-Netz, wie heute. Patientendiktat läuft damit im Klartext über die Docker-Bridge des Hosts (Restrisiko RK-07, Owner nimmt es mit GA-O-02 zur Kenntnis). |
| Prozess | Container ohne Root (`USER` `asr`, Gruppe `render` über `group_add`), Basisimage per Digest (GA-F-605, P2). |
| Speicher | nichts auf Platte; Puffer nur je Sitzung im RAM (GA-F-604). |

## 11. Konfiguration

### 11.1 Dienst (Umgebungsvariablen von gpu-asr)

| Variable | Standard | Zweck | Neu |
|---|---|---|---|
| `ASR_MODEL_DIR`, `ASR_MODEL_NAME`, `ASR_DEVICE` | wie `asr_service.py:25-27` | Modellpfad, Name, Gerät (`GPU.0`; `CPU` nur als Entwicklungswert) | nein |
| `ASR_TIMEOUT_S` | 300 | Frist je Batch-Anfrage | nein |
| `ASR_PROMPTS_ENABLED`, `ASR_PROMPT_MAX_WORDS` | 0 / 55 | Prompt und Hotwords | nein |
| `ASR_MAX_UPLOAD_BYTES` | 512 MiB | Upload-Grenze | nein |
| `ASR_UNIT_S` | 30 | Einheit für Zerlegung und Planung | ja |
| `ASR_MAX_AUDIO_S` | 1800 | längstes Batch-Audio | ja |
| `ASR_ENGINE_HARD_TIMEOUT_S` | 120 | Watchdog je Einheit | ja |
| `ASR_LIVE_SESSION_DEADLINE_S` | 50 | Frist einer Live-Sitzung ab Upgrade (kleiner als `CLINIC_LIVE_TURN_TIMEOUT_SECONDS`) | ja |
| `ASR_MAX_LIVE_SESSIONS` | 4 | gleichzeitige Sitzungen | ja |
| `ASR_QUEUE_MAX_BATCH` | 8 | wartende Batch-Einheiten | ja |
| `ASR_PROBE_INTERVAL_S` | 60 | Leerlauf-Probe | ja |
| `ASR_MAX_CONSEC_ENGINE_ERRORS` | 3 | Fehler in Folge bis `failed` | ja |
| `ASR_API_KEY` | leer | Bearer-Pflicht (leer = aus) | ja |
| `ASR_MODEL_REVISION` | aus Image | Modellrevision im `/healthz`-Körper | ja |

Alle neuen Variablen tragen das Präfix `ASR_` wie die bestehenden. Ungültige Werte fallen mit Warnung auf den Standard zurück (Muster wie `CLINIC_LIVE_TURN_TIMEOUT_SECONDS`, `routes_live_stream.py:66-75`). Nur die Werte ändern sich im Betrieb; es gibt keine Konfigurierbarkeit für Dinge, die sich nie ändern (YAGNI).

### 11.2 App (nach der Umstellung)

| Variable | Heute | Neu | Beleg Ist |
|---|---|---|---|
| `CLINIC_LIVE_ASR_BASE_URL` | `http://speaches:8000/v1/realtime` | `http://gpu-asr:8000/v1/realtime` | Betrieb `docker-compose.yml:104` |
| `CLINIC_LIVE_ASR_MODEL` | `Systran/faster-whisper-large-v3` | `whisper-large-v3-turbo-int8-ov` | `:105` |
| `TRANSCRIPTION_BASE_URL` | `http://speaches:8000/v1` | `http://gpu-asr:8000/v1` | `:100` |
| `TRANSCRIPTION_MODEL` | `Systran/faster-whisper-large-v3` | `whisper-large-v3-turbo-int8-ov` | `:102` |
| `CLINIC_GPU_ASR_BASE_URL`, `CLINIC_GPU_ASR_TIMEOUT` | in `.env`; `CLINIC_GPU_ASR_BASE_URL` ist **gesetzt** (Lesebefund, Wert nicht zitiert; Wrapper aktiv: GPU-Ziel gpu-asr, Speaches als CPU-Fallback) | erst in Phase 6 nach GA-WP-17p entfernt (Wrapper danach inaktiv, später Code entfernt) | Betrieb `.env:22-24` |
| `CLINIC_GPU_ASR_MODEL` | im `environment` des app-Dienstes | entfernt | `docker-compose.yml:93` |
| `CLINIC_LIVE_TURN_TIMEOUT_SECONDS` | Standard 55 | unverändert | `routes_live_stream.py:66-78` |
| `DISABLE_ASR_WARMUP`, `ASR_WARMUP_INTERVAL_MINUTES` | Standard | `DISABLE_ASR_WARMUP=1` von Phase 5 bis Phase 6, danach Standard. **Annahme:** Der Warmup nimmt ab Phase 5 `CLINIC_LIVE_ASR_MODEL` (`asr_warmup.py:63-65`), läuft aber bis Phase 6 über den Wrapper mit Speaches als Basis; fällt gpu-asr aus, ginge der OV-Modellname an Speaches und scheiterte dort (nur Lograuschen, aber die Reihenfolge Phase 5 → 6 wäre unbegründet) | `asr_warmup.py` |
| `CLINIC_TTS_ENDPOINT` | leer (TTS aus) | unverändert, bis GA-O-04 | Lesebefund `printenv`; `src/app.py:1291-1292` |

Bei der Umstellung der Batch-URL entfällt der Fallback **für den Aufruf**: ohne `CLINIC_GPU_ASR_BASE_URL` gibt `wrap_with_gpu_fallback` den Connector unverändert zurück (`asr_fallback.py:206-216`, Docstring). **Das ist keine code-freie Stufe.** Ohne die Variable (a) liefert `_engine_plan()` `{selected: 'cpu'}` (`src/services/transcription_defaults.py:282-286`), die Engine-Provenienz (R-015) jedes Auftrags würde «cpu» lauten, obwohl er auf der GPU lief; (b) zeigt `routes_asr_profiles._engine_and_capabilities` configured/actual «cpu» (`routes_asr_profiles.py:165-166`); (c) setzt der direkte `OpenAIWhisperConnector` nicht mehr `clinic_gpu_target` (`asr_fallback.py:225`), und bei lokalem `base_url` schlägt dann ein gespeichertes Override `asr_cpu` den Modellnamen der Anfrage (`src/services/transcription/base.py:301-306`): ein gespeichertes Modell (z. B. `Systran/faster-whisper-large-v3`) oder das Modell einer Neuverarbeitung ergäbe `404 model_not_found` (`asr_service.py:108-110`); auch der Warmup mit `CLINIC_LIVE_ASR_MODEL` ist betroffen. Ausserdem importieren `src/tasks/processing.py:1472,1482`, `src/clinic/routes_asr_profiles.py:38,165`, `src/clinic/task_models.py:83,112,142,155-161` und `src/services/transcription_defaults.py:283` aus `asr_fallback`. Phase 6 setzt daher GA-WP-17p voraus (Ein-Ziel-Modell, E-09); das Löschen des toten Wrappers folgt erst danach (GA-WP-17a/b).

Zu beachten: `TRANSCRIPTION_MODEL` muss `whisper-large-v3-turbo-int8-ov` oder `whisper-1` lauten, sonst antwortet der Dienst 404 (`asr_service.py:78,108-110`); der Warmup nutzt `CLINIC_LIVE_ASR_MODEL`, sobald die Variable existiert (`asr_warmup.py:63-65`).

## 12. Fehlerverhalten bei GPU-Ausfall ohne CPU-Fallback

Grundsatz: Der Ausfall ist sichtbar, wird gemeldet und blockiert nie die manuelle Bearbeitung (R-016). Die App hängt nicht vom Start von gpu-asr ab (GA-F-703); die Begründung steht in der Compose-Kopfzeile: absichtlich kein `depends_on` (`docker-compose.yml:58-60`).

| Szenario | Erkennung | Live: was die Nutzerin sieht | Batch: was die Nutzerin sieht | Meldung an den Betrieb |
|---|---|---|---|---|
| S1 Container fehlt oder startet (Verbindung verweigert) | TCP-Fehler | heute `Live ASR streaming failed: …` ⇒ `DEPENDENCY_UNAVAILABLE` ⇒ «Bitte verbinden Sie sich erneut, um den Speicherstand zu prüfen.» (`compose-live.js:101,355`); **neu** (GA-F-804) `CAPABILITY_UNAVAILABLE` ⇒ «Die Spracherkennung ist momentan nicht verfügbar. Bitte versuchen Sie es später erneut.» (`:104,350-353`) | Auftrag scheitert mit Verbindungsfehler; der Editor bietet Handarbeit an (**Lesebefund**: `src/clinic/asr_wait_policy.py:38-40`, Angebot nach 120 s, harter Timeout 900 s) | Docker-Status, `/health` nicht erreichbar, Gatus-Eintrag (GA-WP-20) |
| S2 Zustand loading oder degraded | `/health` 503, Upgrade 503 | wie S1 neu (Upgrade-Ablehnung wird zu `CAPABILITY_UNAVAILABLE`, `live_asr_transport.py:256-260`) | HTTP 503 `engine_unavailable` | `gpu_asr_state` |
| S3 Engine-Fehler mitten im Turn | `error`-Ereignis | wie S1 neu; bereits gespeicherte Phrasen bleiben (dauerhaftes Commit vor Quittung, V4-007/X4-008) | HTTP 500 `engine_error` | Logzeile, `gpu_asr_engine_errors_total` |
| S4 Frist in der Warteschlange | `error` `engine_timeout` | wie S1 neu, solange die Dienst-Frist vor der Client-Frist abläuft; sonst `DEPENDENCY_UNAVAILABLE` (§6 «Fristen») | HTTP 504 | Verteilung `queue_wait` |
| S5 Warteschlange voll (nur Batch) | 503 `busy` | – | Auftrag scheitert nach Wiederholungen des Clients | `requests_total{status=busy}` |
| S6 Sitzungsgrenze (5. Sitzung) | Upgrade 503 | wie S1 neu | – | `live_sessions_active` |
| S7 Gerät hängt | Watchdog 120 s | Turn endet mit `engine_timeout` (Sitzungsfrist 50 s; bei langer Aufnahme kann die Frist des Clients zuerst ablaufen, dann `DEPENDENCY_UNAVAILABLE`) | HTTP 504 | Logzeile, Prozessende, Neustart |
| S8 Falsche Modellkonfiguration | Upgrade 404, Batch 404 | wie S1 neu | Auftrag scheitert mit `model_not_found` | beim Cutover durch die Konfigurationsprüfung (GA-WP-14b/14c) |

Offen und nicht belegt: ob das Audio eines fehlgeschlagenen Live-Turns beim Browser erhalten bleibt und nachträglich im Batch erkannt werden kann (Messgrenze «unbestätigter Audiopuffer» in PAR-LIVE-003/BT-LIVE-003). **Annahme:** nein. GA-WP-11 klärt das gegen `static/js/clinic/live-capture-ui.js` und die Recovery-API; der Text der Meldung darf erst auf «Aufnahme bleibt erhalten» lauten, wenn das belegt ist.

Die Meldung selbst ist Benutzertext im Schweizer Hochdeutsch und bleibt unverändert (`compose-live.js:104`); es ändert sich nur, welcher Code sie auslöst. Damit entfällt eine UI-Änderung und die Design-Gates greifen nicht (**Annahme**; GA-WP-11 bestätigt, dass keine Datei unter `static/` berührt wird).

## 13. Anpassungen in der App (Code)

| Datei | Änderung | WP |
|---|---|---|
| `src/clinic/live_asr_adapter.py` | `validate_live_asr_url`: zusätzlicher Zweig für Dienstname `gpu-asr` und `/realtime`; `health_check`: nur 200 gilt als gesund (Speaches antwortet auf `/health` mit 200, `docker-compose.yml:52`); Fehlertext der Allowlist neutral | GA-WP-10 |
| `src/clinic/config.py` | `DEFAULT_LOCAL_MODEL_HOSTS` um `gpu-asr` ergänzen | GA-WP-10 |
| `src/clinic/live_asr_transport.py` | Verbindungsaufbau-Fehler (`ConnectionRefusedError`, `socket.gaierror`) als `CAPABILITY_UNAVAILABLE: realtime endpoint unreachable`, im Block des Verbindungsaufbaus `live_asr_transport.py:109-112` (nicht im späteren Zweig `:143-150`: dort reicht `except TranscriptionError: raise` den Fehler unverändert durch); Timeout beim Connect bleibt `DEPENDENCY_UNAVAILABLE` | GA-WP-11 |
| `src/clinic/task_models.py:83,112,142,155-161`, `src/clinic/routes_asr_profiles.py:38,165`, `src/services/transcription_defaults.py:283`, `src/tasks/processing.py:1472,1482`, `src/services/transcription/base.py:301-306` | Ein-Ziel-Modell (E-09): ASR-Ziel aus `TRANSCRIPTION_BASE_URL`; `_engine_plan` meldet `gpu` für das Ziel gpu-asr; `gpu_choices` fragt `/v1/models` des Ziels; `_effective_model` ignoriert das Override `asr_cpu` für das gpu-asr-Ziel; die Prüfung auf `FallbackTranscriptionConnector` entfällt | GA-WP-17p |
| `src/clinic/asr_fallback.py`, `src/services/transcription/registry.py:97-98` | Wrapper und Aufruf entfernen (nach Ablösung) | GA-WP-17a/b |
| `src/clinic/asr_warmup.py`, `live_asr_adapter.py`, `live_asr_transport.py` | Texte und Docstrings von «Speaches» auf «gpu-asr/Realtime-Dienst» | GA-WP-18a |
| `src/services/transcription/local_only.py:27` (Beispielname im Kommentar), `DEFAULT_LOCAL_MODEL_HOSTS` | `speaches` entfernen | GA-WP-18a |

Nicht geändert: Wire-Format des Clients, `routes_live_stream.py`, Browser-Code, Datenmodell, Auditpfad.

## 14. Ablösung von Speaches

Speaches erfüllt heute sieben Rollen. Jede braucht eine Antwort, bevor der Dienst entfällt.

| # | Rolle | Beleg | Nachfolger |
|---|---|---|---|
| 1 | Live-Diktat (Realtime) | `docker-compose.yml:104-105` | gpu-asr `/v1/realtime` (GA-WP-08) |
| 2 | Batch-Ziel des CPU-Fallbacks und Basisconnector | `docker-compose.yml:99-102`; `registry.py:215-229` | gpu-asr direkt (Stufe 1), Ein-Ziel-Modell (GA-WP-17p), Wrapper entfernen (GA-WP-17a/b) |
| 3 | Open WebUI, Spracheingabe | Compose-Kommentar `:12`; Einstellung in der Open-WebUI-Datenbank (`audio.stt.openai.api_base_url` auf den Containernamen `speakr-clinic-speaches-1`, Lesebefund, Werte nicht ausgegeben), nicht in `/docker-yaml/ai-stack.yml` | GA-O-03 |
| 4 | Sprachausgabe (Kokoro/Piper) | `src/app.py:1291`; `src/clinic/local_tts.py:25-27,113`; `CLINIC_TTS_ENDPOINT` ist im laufenden app-Container leer, TTS ist dort aus (Lesebefund) | GA-O-04 |
| 5 | Host-Allowlist | `src/clinic/config.py:112` | `gpu-asr` (GA-WP-10), `speaches` entfällt (GA-WP-18a) |
| 6 | `depends_on` der App | `docker-compose.yml:84-85` | Eintrag entfällt **schon in Phase 5** (App-Neuanlage, GA-WP-14b), nicht erst in Phase 10: sonst startet jedes `docker compose up -d app` Speaches wieder; kein Ersatz (GA-F-703) |
| 7 | Texte, Tests, Dokumente | siehe unten | GA-WP-17a/b, -18a/b1–b3/-18c, GA-WP-01 |
| 8 | Weitere Clients im Zugriffslog der letzten 168 h (Lesebefund): `/v1/audio/transcriptions` von 172.25.0.14 (`ai-net`, Open WebUI); 7 × `POST /v1/audio/speech` und 1 × `GET /v1/audio/voices` von 10.213.77.1 (Host/Gateway); Zugriffe von 10.213.77.3 und 10.213.77.4 (nicht aufgelöst). Das Netz `ai-net` hat nach dem Prüfbefund 19 Container (u. a. litellm, voxtral, hydra-proxy, mcpo), die nicht einzeln geprüft sind | Speaches-Zugriffslog (nur Zählung der Pfade und Quell-IPs, keine Inhalte) | Inventur in GA-WP-15; Verursacher der Sprachausgabe-Aufrufe benennen (GA-O-04) |

**Open WebUI (GA-O-03).** Variante 1 (Empfehlung): Open WebUI bedient sich am bestehenden `POST /v1/audio/transcriptions` auf :11436 (gleiches Modell, Route vorhanden, Lesebefund); gpu-asr bleibt ausserhalb von `ai-net`. Variante 2: gpu-asr tritt `ai-net` bei; dann sind `GET /v1/models`, `response_format=text` und `ASR_API_KEY` Pflicht. Variante 3: Wegfall der Spracheingabe in Open WebUI. Die Umstellung ist eine Einstellung in Open WebUI (Datenbank-Schlüssel `audio.stt.*`, Sicherung der Tabelle vorher) und liegt ausserhalb des Repos. Open WebUI steht derzeit in einer Neustartschleife (Lesebefund); die Prüfung braucht einen laufenden Dienst.

**Inventur der Speaches-Clients (GA-WP-15, vor Phase 9).** Die Liste der Rollen 1–7 stützt sich auf Compose und Code und ist nicht als vollständig belegt. Das Zugriffslog zeigt Clients ausserhalb davon (Rolle 8): Aufrufe von Open WebUI, sieben Sprachausgabe-Aufrufe und ein `voices`-Aufruf vom Host. Vor dem Stopp: Quell-IPs aus dem Zugriffslog über mindestens 14 Tage zählen und Containernamen auflösen; `audio.stt.*` **und** `audio.tts.*` in Open WebUI, die litellm-Konfiguration und Host-Skripte prüfen. Phase 9 beginnt erst, wenn im Log der letzten 7 Tage kein unbekannter Client mehr steht (GA-F-901).

**Tests, die an Speaches gebunden sind** (Treffer von «speaches», Auswahl): `tests/clinic/test_live_asr_speaches_083.py` (Fake-Peer, 18 Treffer), `test_audit_live_asr_transport.py` (14), `test_wp_live_adapter.py` (14), `test_audit_live_stream_api.py` (13), `test_asr_capability_probe.py` (12), `test_audit_tts_app_wiring.py` (10), `test_asr_local_only.py` (10), `test_audit_local_tts_engine.py` (9), `tests/test_connector_architecture.py` (6) und weitere. Regel: Bis zur Ablösung bleiben alle Assertions bestehen; neue Fälle kommen in neue Dateien. Beim Rückbau (GA-WP-17/-18) werden Tests entfernter Speaches-Funktionen mit der Funktion gelöscht und Tests ersetzten Verhaltens umgeschrieben, nur in Paketen mit `allow_upstream_tests` und mit Begründung je Test im Bericht (`AGENTS.md` «Hard boundaries»).

## 15. Compose-Änderungen

Alle Änderungen betreffen den Betrieb (`speakr-deploy`, ausserhalb des Repos) und brauchen eine Freigabe je Phase (§16). Zeilen beziehen sich auf den Stand vom 2026-12-08.

**Dienst gpu-asr (`docker-compose.yml:58-72`), Ziel:**

```yaml
  gpu-asr:
    image: speakr-gpu-asr:v2-<sha9>        # neuer Tag; Rollback-Tag v1-20261118
    restart: unless-stopped
    devices:
      - /dev/dri:/dev/dri
    group_add:
      - "${RENDER_GID:-993}"
    environment:
      ASR_DEVICE: GPU.0
      ASR_TIMEOUT_S: "300"
      ASR_MAX_LIVE_SESSIONS: "4"
      ASR_QUEUE_MAX_BATCH: "8"
    mem_limit: 6g
    cpus: 4
    expose:
      - "8000"
```

Der Dockerfile-Healthcheck zeigt künftig auf `/health` (`Dockerfile:56-57`). Kein `depends_on` von `app`. Die Kommentarzeilen `docker-compose.yml:58-60` («the app falls back to Speaches») werden angepasst.

**Dienst app (`:74-125`):** `depends_on.speaches` (`:84-85`) entfällt **bereits in Phase 5** (App-Neuanlage; sonst startet jede Neuanlage der App Speaches wieder); Umgebungswerte laut §11.2; Zeile `:93` entfällt.

**Dienst speaches (`:33-56`) und Netz `ai-net` (`:12-15`):** Dienst wird in Phase 9 gestoppt, in Phase 10 aus der Datei entfernt; `ai-net` bleibt eingetragen, solange Variante 2 von GA-O-03 nicht entschieden ist und gpu-asr oder ein anderer Dienst es braucht, sonst entfällt auch dieser Block. Das Verzeichnis `./speaches-cache` (3,0 GB) wird nicht gelöscht (GA-F-903).

**`.env`:** `CLINIC_GPU_ASR_BASE_URL`, `CLINIC_GPU_ASR_TIMEOUT`, `CLINIC_GPU_ASR_MODEL` (Fremdwert in `:24`) entfernen (Betrieb `.env:22-24`; Werte nicht zitiert). Vor jeder Änderung: `docker-compose.yml.bak-<datum>-gpuasr` und `.env.bak-<datum>-gpuasr` (Muster der bestehenden Sicherungen).

**Ablage im Repo:** `deployment/gpu-asr-service/docker-compose.snippet.yml` ist veraltet (Image `ploudrli-gpu-asr:local`, `RENDER_GID`-Standard 109, Betrieb: `speakr-gpu-asr:local` und 993; `snippet.yml:5,10`). GA-WP-09 gleicht es an den Zielzustand an.

## 16. Rollout und Rollback

Voraussetzungen vor jeder Phase: Owner-Freigabe der Phase (`AGENTS.md`: kein Produktivdeploy ohne Freigabe; das ist eine Staging-Instanz mit synthetischen Daten, `docker-compose.yml:1-2`); Sicherung der Dateien aus §15; ein Betriebsprotokoll unter `clinic-spec/evidence/asr/` je Phase.

| Phase | Aktion | Abnahme | Rückweg |
|---|---|---|---|
| 0 | Owner-Entscheide GA-O-01…O-04; Spec-Nachführung (GA-WP-01) | Entscheid dokumentiert, Paketvalidator grün | – |
| 1 | Messbasis (GA-WP-02) gegen die laufende gpu-asr mit synthetischem Audio | Bericht liegt vor; Latenz, VRAM, Langaudio, Gleichzeitigkeit mit :11436 | nur Lesen/Senden synthetischer Clips |
| 2 | Image v2 bauen (GA-WP-09); altes Image `speakr-gpu-asr:local` (ID `1ff2fa56eaf4`, 2026-11-18) zusätzlich als `v1-20261118` taggen | beide Tags vorhanden; Build läuft die SHA-Prüfung des Modells durch | neuen Tag löschen |
| 3 | gpu-asr auf v2 tauschen (nur dieser Dienst, `up -d --no-deps gpu-asr`) | `/health` 200 binnen 90 s; bestehende Batch-Tests grün; während des Tauschs fällt Batch auf Speaches zurück (Wrapper aktiv: `CLINIC_GPU_ASR_BASE_URL` in `.env:22` gesetzt, Lesebefund) | Image-Tag zurück auf `v1-20261118`, `up -d --no-deps gpu-asr` |
| 4 | Parallelbetrieb ohne Änderung der laufenden App (die Probe läuft aus dem Worktree-Code, nicht aus dem Release `4847fa61`): `scripts/asr_probe/live_probe.py` (GA-WP-13) treibt den echten `live_asr_transport` gegen Speaches und gpu-asr mit denselben synthetischen Clips | Contract-Test grün; Probe ohne Protokollfehler gegen gpu-asr; Latenz P50/P95 gemessen und neben Speaches protokolliert | keine Änderung nötig |
| 4b | App-Release mit GA-WP-10 und -11 über `speakr-ci` ausrollen (GA-WP-14b). Der laufende Release kennt die Allowlist für `gpu-asr` nicht (`ConfigurationError`, README Befund 1) und stellt die Meldung bei «Verbindung verweigert» noch nicht richtig | Release-Hash im Protokoll; App gesund; Live läuft weiter über Speaches unverändert | voriger Release-Hash (`4847fa61…`) |
| 4c | Monitoring: Gatus-Eintrag für `/health` (GA-WP-20) | Eintrag aktiv; Probe mit gestopptem gpu-asr (Staging, Freigabe) löst den Alarm aus; danach `/health` 200 | Eintrag entfernen |
| 5 | Live umschalten: `CLINIC_LIVE_ASR_BASE_URL` und `CLINIC_LIVE_ASR_MODEL` (§11.2), `depends_on.speaches` entfernen, `DISABLE_ASR_WARMUP=1` setzen, `up -d --no-deps app` ausserhalb der Nutzungszeit (aktive Live-Sitzungen enden mit dem Neustart) | Live-Turn mit synthetischem Diktat bis zum gespeicherten Entwurf; `live_asr_available()` wahr; `docker compose config` ohne `depends_on` auf speaches; Phase 4b und 4c abgenommen | Variablen und `depends_on` zurücksetzen, App neu anlegen, bei Bedarf voriger Release-Hash |
| 6 | Batch umschalten (nur mit Release GA-WP-17p, Vorbedingung): `TRANSCRIPTION_*` auf gpu-asr, `CLINIC_GPU_ASR_*` entfernen | Import mit synthetischem Audio fertig; Warmup-Zeile «completed» im App-Log (`DISABLE_ASR_WARMUP` wieder Standard); Engine im Job-Protokoll und auf der Profilseite «gpu» (R-015); Neuverarbeitung mit gespeichertem Override `asr_cpu` ohne `404` | Variablen zurücksetzen (Wrapper und Speaches-Ziel sind wieder aktiv) |
| 7 | Beobachtungsfenster, **Vorschlag** mindestens 5 Betriebstage | kein ungeklärter Gerätefehler; Selbstheilung durch `docker kill`-Neustart belegt (Neustart bis `/health` 200 ≤ 90 s); VRAM-Reserve ≥ 1,0 GB bei gleichzeitiger Zusammenfassung; keine Erfolgsquote aus kleinen Zahlen (`docs/17`). Messweg VRAM: tägliche `xpu-smi stats -d 0`-Aufzeichnung (nur Zahlen, GA-WP-14d). **Entscheidungsregel:** Reserve unter 1,0 GB ⇒ Entscheid GA-O-05 (Variante B, Whisper aus :11436), kleineres Zusammenfassungsmodell oder zweite GPU; das ist ein Entscheidungskriterium, keine automatische Durchsetzung | Phase 5/6 zurück |
| 8 | Open WebUI und Sprachausgabe nach GA-O-03/-O-04 | Open WebUI lässt sich ohne Speaches ansprechen oder Wegfall bestätigt | Einstellung zurück (Sicherung der Tabelle) |
| 9 | Speaches **stoppen**, nicht entfernen (`docker compose stop speaches`) | 7 Tage ohne Rückgriff | `docker compose start speaches` und Phase 5/6 zurück |
| 10 | Speaches aus der Compose-Datei entfernen (GA-WP-16), `speaches-cache` 30 Tage aufbewahren; danach Code-Rückbau (GA-WP-17/-18) | Compose ohne `speaches` gültig (`docker compose config`); Gates grün | Compose-Sicherung zurückspielen, Image ist per Digest festgelegt (`docker-compose.yml:36`) |

Phase 3 hat keine Nutzer-Auswirkung ausser einer kurzen Zeit, in der Batch über den noch vorhandenen Fallback läuft. Ab Phase 6 gibt es keinen Fallback mehr; das Risiko wird durch Phase 7 bewusst über eine Beobachtungszeit abgesichert, nicht durch einen zweiten Pfad.

## 17. Teststrategie

| Ebene | Inhalt | Ort | Hinweis |
|---|---|---|---|
| Protokoll-Unit | Ereignisse prüfen, Antworten bauen, Grenzen, Fehlercodes | `tests/clinic/test_gpu_asr_realtime_protocol.py` | ohne Netz und GPU |
| Scheduler-Unit | Priorität, Fristen, Abbruch, Watchdog, Zustände, Selbstprobe, Prozessende (injizierter Hook) | `tests/clinic/test_gpu_asr_scheduler.py` | Stub-Engine mit Verzögerung |
| Engine-Audio | ffmpeg 24 → 16 kHz mit erzeugtem Signal, `split_units`, Stille | `tests/clinic/test_gpu_asr_engine_audio.py` | echtes ffmpeg; wo nicht vorhanden, ist ein Skip **kein Nachweis** und wird als `not_run` berichtet |
| **Contract-Test (Pflicht)** | Der **echte** `live_asr_transport` bzw. `LiveAsrAdapter.stream_transcription` gegen den echten WebSocket-Pfad des Dienstes | `tests/clinic/test_gpu_asr_realtime_contract.py` | gunicorn als Unterprozess mit Stub-Engine (der Socket-Übernahme-Pfad braucht `gunicorn.socket`); der Test legt in `tmp_path` ein kleines Startmodul an, damit der Produktcode keinen Testhaken trägt |
| Dienst-Vertrag Bestand | 19 Tests mit Stub-Engine | `tests/clinic/test_gpu_asr_service_contract.py` | bleibt unverändert grün (GA-F-201), sofern §8.4 gilt |
| App-Adapter | Allowlist, Health, Hosts, Transportfehler | `tests/clinic/test_gpu_asr_live_adapter.py` | neue Datei; bestehende Dateien unangetastet |
| Gerät | Probe mit echtem Gerät: Latenz, Gleichzeitigkeit, Neustart | `scripts/asr_probe/live_probe.py`, `gpu_baseline.py` | Betriebsnachweis, nicht Teil des pytest-Standardlaufs; Ausgabe unter `clinic-spec/evidence/asr/` |

Fälle des Contract-Tests (jeder mit Ereignisprotokoll, damit auch die Reihenfolge und das Fehlen verbotener Typen geprüft werden): (1) Turn mit `manual_turn=True` liefert den Text der Stub-Engine; (2) `committed` vor `completed`, genau ein `completed`, kein `response.*`; (3) `session.updated` spiegelt Modell, Sprache, `turn_detection=null`; (4) falsches Modell ⇒ Ablehnung 404; (5) nicht bereit ⇒ 503; (6) `Origin` ⇒ 403; (7) Bearer-Pflicht ⇒ 401 und mit Schlüssel 101; (8) Append zu gross ⇒ `error`; (9) leerer Commit ⇒ `error`; (10) Engine-Fehler ⇒ `CAPABILITY_UNAVAILABLE` im Client; (11) abrupter TCP-Abbruch ⇒ Auftrag aus der Warteschlange, Sitzungszähler zurück (über `/metrics`); (12) fünfte Sitzung ⇒ 503; (13) laufender Batch verzögert Live höchstens um eine Einheit; (14) `/health` wechselt bei `degraded`; (15) Marker-Text erscheint nicht im Log; (16) 12 s Audio im Schub (schneller als Echtzeit) werden angenommen; (17) `server_vad` mit 0,9 ⇒ `unsupported_turn_detection`; (18) 100-Wörter-Prompt ⇒ kein Fehler.

Fall (19): 28 s Audio im Schub gegen eine gebremste Stub-Engine zeigt, ob die Sitzungsfrist ab Upgrade (§6) oder die Frist des Clients zuerst greift; der Test hält das tatsächliche Ergebnis fest (`engine_timeout` bzw. `Live ASR streaming timed out`).

Zuordnung der Fälle: GA-WP-08 (Mini-App) 1–3, 6, 8–10, 12, 16–18; GA-WP-07a 4, 5, 7, 14, 15; GA-WP-07b 11, 13, 19.

Abnahme-Status: Alle Tests, die ausschliesslich gegen Stubs laufen, belegen den Vertrag, nicht die Erkennung (`clinic-spec/CLAUDE.md` §8: Mock ist kein Nachweis für Hardware). `BT-LIVE-001`, `WB-015` und `G-ASR-PARITY` bleiben `not_run` bzw. offen.

## 18. Risiken

| ID | Risiko | Wirkung | Massnahme |
|---|---|---|---|
| RK-01 | Geteilte B50: Speicherdruck durch :11436/:11437 | `CL_OUT_OF_RESOURCES` wie am 2026-12-06; Diktat und Zusammenfassung fallen gleichzeitig aus | Soak-Messung (GA-WP-02), Beobachtungsfenster, tägliche VRAM-Aufzeichnung (GA-WP-14d) mit Entscheidungsregel Reserve ≥ 1,0 GB (§16 Phase 7, GA-O-05); keine automatische Durchsetzung |
| RK-02 | Neustart heilt den Gerätefehler nicht | dauerhaft kein ASR, App ohne CPU-Pfad | manuelle Abschrift (R-016); Rollback-Tag; Entscheid GA-O-02 zu Klinik-Hardware; Alarm über Gatus |
| RK-03 | Realtime blockiert hinter langem Batch | Live-Turn läuft in die Frist | Einheiten ≤ 30 s, Priorität, Messziel GA-N-03 |
| RK-04 | Qualität turbo-int8 schlechter als large-v3 für Klinik-Deutsch | höhere Korrekturzeit | Vergleichsmessung (GA-WP-19); Ergebnis bleibt `not_run` bis ein freigegebener Testsatz existiert (GRK-T-03) |
| RK-05 | Zerlegung schneidet Wörter | Fehler an Einheitsgrenzen | Schnitt am Energieminimum; Messung; Entscheid im Bericht GA-WP-02 |
| RK-06 | Socket-Übernahme im Dienst weicht vom Verhalten in der App ab | Instabile Sitzungen | Muster aus `routes_live_stream.py`; Contract-Test mit echtem gunicorn |
| RK-07 | Klartext im Docker-Netz | Diktatinhalt im Host sichtbar | wie heute; interne Bridge, Owner-Kenntnisnahme (GA-O-02) |
| RK-08 | Open WebUI verliert die Spracheingabe | Funktionsverlust ausserhalb von Ploudrli | GA-O-03 vor Phase 9 |
| RK-09 | Prozessende bei Fehlalarm | kurze Unterbrechung | Fehler **in Folge** und Probe als Entscheidung; Docker-Neustart bis `/health` ≤ 90 s |
| RK-10 | Spec-Änderung ohne Owner-Wortlaut | Verstoss gegen den Vorrang von `clinic-spec/CLAUDE.md` | GA-WP-01 beginnt erst mit GA-O-01 |
| RK-11 | Doppelte Socket-Logik (App und Dienst) | Pflege an zwei Orten | bewusst; der Dienst darf nichts aus `src/` importieren; ca. 40 Zeilen |

## 19. Entwurfsentscheide (ADR-Kurzform)

Reversible Entscheide, die der Entwurf selbst trifft (`clinic-spec/CLAUDE.md` §5). Nichts davon ist eine Owner-Frage; jede Zeile nennt, was dagegen spricht und was dann zu ändern wäre.

| # | Entscheid | Alternative | Warum diese Wahl | Wenn falsch |
|---|---|---|---|---|
| E-01 | WebSocket im Dienst mit `wsproto` und Socket-Übernahme von gunicorn (Muster `routes_live_stream.py:231-238,346-349`) | `flask-sock` (bringt `simple-websocket`, im Lock nicht vorhanden); ASGI-Umbau (uvicorn/Starlette) | Nur eine Abhängigkeit (`wsproto==1.3.2`, bereits in `requirements.lock:1703`); gleiche Technik wie die App; kein Framework-Wechsel (`AGENTS.md` «No framework rewrite») | nur `asr_ws.py` ersetzen; der Protokollkern `asr_realtime.py` bleibt |
| E-02 | Resampling 24 → 16 kHz mit ffmpeg | numpy-Polyphasenfilter (braucht scipy oder Eigenbau) | Werkzeug und Zielformat wie im Batch (`asr_engine.py:23-38`), null neue Abhängigkeiten | Latenz je Turn messen (GA-WP-02); bei Bedarf Prozess-Pool oder Eigenbau |
| E-03 | Planung mit eigener Prioritätswarteschlange im Dienst | zweite Pipeline für Live; Prioritätslogik in der App | eine Karte mit 3,8 GB freiem Speicher trägt keine zweite Pipeline sicher (Lesemessung); die App hat keinen Einblick in die GPU-Auslastung | zweite Pipeline erst nach Messung (VRAM-Soak) |
| E-04 | Zerlegung in Einheiten ≤ 30 s im Dienst | nur Planung nach App-Chunks (300 s) | Ein 300-s-Chunk wäre ein nicht unterbrechbarer Aufruf und würde Live bis zur Frist blockieren | entfällt, wenn GA-WP-02 zeigt, dass ein 300-s-Aufruf kurz genug ist |
| E-05 | Prozessende bei `failed` (SIGTERM an den Master, Neustart durch Docker) | Pipeline im Prozess neu laden | Neuer Prozess = neuer OpenCL-Kontext; der OpenCL-Treibertext warnt, dass Folgeaufrufe hängen können (`ns10-messung-2026-12-06.md:40-55`) | Neuaufbau im Prozess, falls Prozessende nicht heilt (Messung nach dem ersten echten Fehler) |
| E-06 | Metriken von Hand im Textformat | `prometheus-client` | rund 60 Zeilen statt neuer Abhängigkeit; `docs/06:33` verlangt Lizenz- und Lockprüfung je Paket | Bibliothek nachrüsten |
| E-07 | Allowlist gezielt erweitern | Pfad `/live/asr` als Umgehung; Allowlist durch Hostliste ersetzen | Die Erweiterung ist ehrlich und klein; die Umgehung nutzt aus, dass der Transport den Pfad ignoriert (`live_asr_transport.py:165-194`) | später auf eine Hostliste umbauen |
| E-08 | Batch ohne Wrapper: `TRANSCRIPTION_BASE_URL` direkt auf gpu-asr | Wrapper als reiner GPU-Vorprüfer behalten | Der Wrapper existiert für den CPU-Fallback (`asr_fallback.py:1-13`); ohne Fallback bringt er nur einen weiteren Pfad | Vorprüfung per Connector nachrüsten |
| E-09 | Ein-Ziel-Modell für ASR in der App: Ziel aus `TRANSCRIPTION_BASE_URL`, Engine-Plan und Profilseite zeigen `gpu`, Override `asr_cpu` wirkt nicht auf das gpu-asr-Ziel; die Rollenschlüssel `asr_gpu`/`asr_cpu` bleiben (GA-O-15) | `asr_fallback` mit gesetztem `CLINIC_GPU_ASR_BASE_URL` dauerhaft behalten (hält den Wrapper am Leben); Rollen sofort zusammenlegen | `asr_fallback` hat fünf weitere Verbraucher (`processing.py`, `routes_asr_profiles.py`, `task_models.py`, `transcription_defaults.py`, `registry.py`); ohne Ersatz brächen Löschung (ImportError) und Provenienz (R-015) | Rollen später zusammenlegen (GA-O-15), eigenes Paket |
| E-10 | Sitzungsfrist des Dienstes zählt ab Upgrade (`ASR_LIVE_SESSION_DEADLINE_S` 50 s) | Frist ab Commit (45 s) | Die Client-Frist läuft ab Verbindungsstart und umfasst die Aufnahme (`live_asr_transport.py:108,431-433`) | bei Bedarf Frist des Clients im Betrieb erhöhen (`CLINIC_LIVE_TURN_TIMEOUT_SECONDS`, Bereich 30–58) |
