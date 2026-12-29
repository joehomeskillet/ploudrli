# Listen, correct, edit documents and export

English · [Deutsch](../de/user-guide/transcripts.md)

In **Arbeitsliste**, open a dictation read-only first or choose **Diktatdetails → Diktat anhören**. Start playback and seek in the waveform. When waveform data is unavailable, use the browser’s audio controls. Someone else can hold the editing lease while you listen with your own playback permission.

## Correct a passage in the workspace

1. Open **Im Schreibplatz öffnen** and claim editing (**Übernehmen und bearbeiten** or **Diktat übernehmen und schreiben**). An active lease held by another person prevents concurrent editing.
2. While recognition is still running, the status line shows a loading spinner and background-processing notice. Where the ASR wait policy permits, **Manuell schreiben** lets you start typing manually.
3. Compare the text with the audio. Where word timing exists, the player highlights the spoken word. The player bar can be repositioned (**Player verschieben**) and set to speeds from 0.5× to 2× with volume leveling.
4. Choose **Vollbild öffnen** (`Ctrl/Cmd+Shift+F`) to toggle fullscreen transcript editing. Use **Textbausteine** to insert stored text blocks and **Wort merken** to propose terms for the vocabulary.
5. Edit the text, choose **Speichern** and wait for confirmation. On a version conflict, compare your text with the server revision.
6. Use **Verlauf** to inspect revisions. Non-destructive audio editing (insert, overwrite, cut, trim) with at least 16 undo steps creates a new audio revision where permitted. Original audio and human corrections remain separately preserved.
7. Under **Diktatdateien**, `.sdict`, `.rtf` or `.txt` files can be saved or loaded back into the session depending on permissions and device profile.

**Prüfen und Freigeben** records a separate decision. Check the current text, audio and case context there; approval binds those exact versions.

## Edit documents fullscreen (Markdown editor)

On a dictation's **Word-Dokument** card, **Dokument bearbeiten** (or **Ausfüllen**) opens a **fullscreen dialog** with a split workspace: the **Markdown editor** on the left and a live **Vorschau** (preview) on the right.

- **Toolbar:** Headings (H1–H3), **Bold** (`Ctrl/Cmd+B`), *Italic* (`Ctrl/Cmd+I`), ~~Strikethrough~~ (`Ctrl/Cmd+Shift+X`), Bullet list (`Ctrl/Cmd+Shift+8`), Numbered list (`Ctrl/Cmd+Shift+7`), Checklist (`Ctrl/Cmd+Shift+9`), Quote, Divider, plus **Undo** (`Ctrl/Cmd+Z`) and **Redo** (`Ctrl/Cmd+Y`).
- **Input restrictions:** Raw HTML, links, tables and code blocks are rejected on save.
- **Direct exports on the document card:** **Word herunterladen** (`.docx`), **OneNote (.mht)** (hint: *In OneNote: Einfügen › Dateiausdruck*), **In OpenCloud speichern …**, and under **Weitere Formate**, **Markdown herunterladen** (`.md`).

## Export released documents (DOCX, ODT, OneNote, RTF, TXT)

After approval, **Ausgabe** offers the following channels based on permissions:

- **Clipboard:** Copies the working or released text (with formatted RTF support where supported by the browser).
- **File formats:** **Textdatei (TXT)**, **Word-Dokument (DOCX)**, **Rich-Text-Dokument (RTF)**, **OpenDocument-Text (ODT)** and **OneNote (.mht)**.
- **Templates for DOCX and ODT:** Pick **Ohne Vorlage** or a saved template with version number and inspect the shown **Textstelle in der Vorlage** (insertion mark). Under **Ausgabemodus**, select **Mit Formatierung** or **Nur Text**.
- **Destination:** Save directly in the browser/on device or send to a configured target (such as **OpenCloud**) with filename or pattern (`%A - %T`) and collision rule. Inserting directly into already open local Word or Writer windows remains an open web gap (`WG-EXP-004`, `WG-EXP-005`); there is no direct KIS delivery box.

## Read the summary

**KI-Zusammenfassung** is on the writing workspace and in the dictation details. It is separate from the dictation text and does not change it. Under the text: «Automatisch erstellt vom lokalen Sprachmodell der Klinik. Ihr Diktattext bleibt unverändert.»

Empty sections are folded in the display under **Nicht erwähnt:** (or «In der Aufnahme wurden zu diesen Rubriken keine Angaben erkannt.»). Stored text, audio and downloaded documents stay unchanged. «Nicht erwähnt» means recognition found nothing for that heading; it is not a clinical exclusion. After text edits, use **Zusammenfassung neu erstellen** (typically 1 to 3 minutes).

## Save a stored document in OpenCloud

On the document card, open **In OpenCloud speichern …** (**Kopie in OpenCloud speichern**). The first time, choose **Persönliches Konto verbinden**.

1. **Choose a destination:** **Persönliche Ablage**, **Gemeinsame Ablage** or **Freigegeben**. Use **Zurück**, **Eine Ebene nach oben** and **Arbeitsbereiche** to navigate. Avoid folders marked **Nur lesen**.
2. **Format and file name:** Choose **Markdown (.md)** or **Word (.docx)**. Existing file names are never overwritten; change the name or folder if a collision is reported.
3. **Save and check status:** **Kopie speichern** transfers the file. If **Speicherstatus unklar** appears, choose **Status prüfen** first and only use **Gleichen Speicherversuch wiederholen** if missing.

[Original Speakr guide](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/user-guide/transcripts.md)
