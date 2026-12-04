# Listen, correct and review

English · [Deutsch](../de/user-guide/transcripts.md)

Open the dictation’s details and select **Diktat anhören**. Start playback and seek in the waveform. When waveform data is unavailable, use the browser’s audio controls. Both play the current audio revision. Someone else can hold the editing lease while you listen with your own playback permission.

## Correct a passage

1. Open **Im Schreibplatz öffnen**. Check the title and the editing status before typing. An active lease held by another person prevents concurrent editing.
2. Compare the passage with its audio. Where word timing exists, the player highlights the corresponding text. Newly inserted words or widely rewritten passages may have no reliable timing.
3. Edit the text, choose **Speichern** and wait for confirmation. If the server reports a newer version, compare it with your changes before deciding which text to keep.
4. Use **Verlauf** to check the resulting version. If authorised to edit audio, a cut, insertion or overwrite creates a new audio revision. A subsequent recognition request operates on the current cut. The original and human corrections retain their revision history.

**Prüfen und Freigeben** records a separate workflow decision. Check the current text, audio and case context there. Completed recognition alone does not release a document.

## Read the summary

**KI-Zusammenfassung** is on the writing workspace and in the dictation details. It is separate from the dictation text and does not change it. Under the text: «Automatisch erstellt vom lokalen Sprachmodell der Klinik. Ihr Diktattext bleibt unverändert.»

Empty sections are folded in the display. Instead of each empty heading, one line starts with **Nicht erwähnt:** and lists those section names, for example «Nicht erwähnt: Medikation». If every section was empty, the line is: «In der Aufnahme wurden zu diesen Rubriken keine Angaben erkannt.» This is display only. Stored text, audio and downloaded documents stay as they were. «Nicht erwähnt» means recognition found nothing for that heading. It does not mean the topic is clinically ruled out.

## Save a stored document in OpenCloud

On the document card, open **In OpenCloud speichern …**. The dialog title is **Kopie in OpenCloud speichern** (Save a copy in OpenCloud). If the editor still has unsaved changes, save the version you want in Ploudrli first. The first time, choose **Persönliches Konto verbinden** (Connect personal account).

### Choose a destination

Pick a location: **Persönliche Ablage** (personal), **Gemeinsame Ablage** (shared workspace) or **Freigegeben** (shared with you). Open the folders you need, or stay in the top folder. **Zurück** and **Eine Ebene nach oben** move up. **Arbeitsbereiche** returns to the top list. Check the path that is shown. If a folder is marked **Nur lesen** (read only), choose a folder you can write to. The copy follows the access rights of the chosen folder. In a team or clinic area, people who may use that folder can see the copy.

### Format and file name

Under **Dateiformat** (file format), choose **Markdown (.md)** or **Word (.docx)**. Adjust the file name. The name must match the chosen format.

### Name already in use

If this folder already has a file with that name, Ploudrli does not overwrite it. The message is: «In diesem Ordner gibt es bereits eine Datei mit diesem Namen. Ändern Sie den Dateinamen oder wählen Sie einen anderen Ordner.» **Kopie speichern** stays disabled until you change the name or the folder.

### Save and check the status

Only **Kopie speichern** (Save copy) sends the document. **Abbrechen** before saving creates no file. While the copy is sent, the title is **Kopie wird gespeichert …**. After a confirmed success, the title is **Kopie gespeichert**. **In OpenCloud öffnen** opens the saved file.

If the result is unclear, the title is **Speicherstatus unklar**. Choose **Status prüfen** (Check status). Ploudrli looks up whether the file arrived. If the status stays unclear and the button is available, choose **Gleichen Speicherversuch wiederholen** (Repeat the same save). **Schliessen** closes the dialog. It does not delete a copy that was already confirmed.

[Original Speakr guide](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/user-guide/transcripts.md)
