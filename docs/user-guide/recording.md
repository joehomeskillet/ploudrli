# Record, upload and live dictation

English · [Deutsch](../de/user-guide/recording.md)

## Recording types under «Neue Aufnahme»

Under **Neue Aufnahme** (`/#/neu`), choose the recording type first:

| Recording type | Used for | What happens to the recording |
|---|---|---|
| **Bericht** (report) | You dictate alone. | Goes to the secretariat (writing team). |
| **Sitzung** (meeting) | Several people. Inform everyone involved before recording. | Private, never sent. |
| **Patientengespräch** (patient conversation) | Inform the patient before recording and obtain their consent. | Private, never sent. |
| **Persönliche Notizen** (personal notes) | Your own thoughts. No patient data. | Private, never sent. |

By default, **Automatisch in Text umwandeln?** (convert to text automatically?) is set to **Ja** (yes); you can select **Nein** (no) before starting. Speech recognition runs only on the clinic's own servers.

## Record in the browser

1. Choose **Neue Aufnahme**, pick a recording type and select **Aufnahme starten**. Allow microphone access for this clinic address when prompted. **Pausieren** interrupts capture and **Fortsetzen** continues it.
2. Select **Aufnahme beenden** (or **Beenden und senden** / **Beenden und speichern** when automatic routing applies). Use **Abspielen** to listen back before sending.
3. Check the confirmation (**Aufnahme gespeichert**). On a computer, a report can be kept as a draft or sent via **Ans Sekretariat senden**; wait for confirmation before leaving.
4. While local speech recognition runs, a loading spinner and the notice **Text wird erstellt … — Sie können die Seite verlassen – der Text wird im Hintergrund erstellt.** indicate background processing.

## Record on a phone

Open the clinic address in the phone browser. Smartphones are limited to recording; other pages show a notice that they are available on a computer only.

- **Aufnahmedauer** (recording length). After stopping, the receipt shows the length, for example «Aufnahmedauer 2:15». Elapsed time follows real wall-clock time even if the browser paused display updates briefly.
- **Send status.** A report goes automatically to your default secretariat (**Ans Sekretariat gesendet**). If no default secretariat is stored (**Noch nicht gesendet: kein Sekretariat hinterlegt.**), the report stays a draft and nothing is sent.
- **Browser interruption.** Keep the screen on while recording. On iOS the screen can still lock («Unter iOS kann sich der Bildschirm sperren. Lassen Sie ihn während der Aufnahme an.»). An unsent take stays in memory only; do not close or reload the page before saving is confirmed.
- A running recording counts as activity and prevents sign-out after 15 minutes of inactivity. You still have to sign in again at the latest 8 hours after sign-in ([Account](settings.md)).

## Upload audio files (single or multiple)

Under **Neue Aufnahme**, choose **Datei hochladen**:

- **Single file:** Use **Datei auswählen** to pick a non-empty audio file (including `.dss` and `.ds2`).
- **Multiple audio files (desktop only):** Choose **Dateien auswählen** to open the **Mehrere Audiodateien** dialog. Up to 50 audio files (`.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus`, `.flac`, `.dss`, `.ds2`, `.amr`) can be uploaded in one batch. Documents and images are rejected. Results appear per file, and rejected files remain selected for retry.

Keep source files until upload confirmation arrives. In **Aufnahmen**, loading spinners and status badges show local recognition progress.

## Live dictation with wait notice

From the profile menu (**Diktat und Ausgabe → Live-Diktat**, `/#/live`), start live dictation on a permitted draft:

1. Choose **Starten** (or **Zum Diktieren binden**) and speak into your browser microphone.
2. Pause briefly **after each sentence**. Text appears **sentence by sentence with delay**; expect roughly **15 to 30 seconds** of wait time per sentence.
3. While sentences are being recognised or saved, a spinner and notices such as **1 Satz wird noch erkannt …** or **1 Satz wird noch gespeichert …** show progress. The final sentence can also take a moment after stopping.
4. On supported desktop browsers, **Schwebendes Fenster öffnen** opens a compact floating control window above other applications (showing recording status and **Text kopieren** for released versions, without displaying clinical text).
5. If live recognition is unavailable, the page notifies you; try again later or record normally and [review the transcript afterwards](transcripts.md).

[Original Speakr guide](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/user-guide/recording.md)
