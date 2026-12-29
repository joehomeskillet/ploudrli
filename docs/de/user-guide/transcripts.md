# Abhören, korrigieren, Dokumente bearbeiten und exportieren

[English](../../user-guide/transcripts.md) · Deutsch

Öffnen Sie in der **Arbeitsliste** ein Diktat zuerst lesend oder wählen Sie **Diktatdetails → Diktat anhören**. Starten Sie die Wiedergabe und springen Sie in der Wellenform zur gewünschten Stelle. Fehlen Wellendaten, bedienen Sie das Audio über die Browserelemente. Mit Abspielrecht können Sie auch zuhören, während eine andere Person die Bearbeitungssperre hält.

## Eine Passage im Schreibplatz korrigieren

1. Öffnen Sie **Im Schreibplatz öffnen** und übernehmen Sie die Bearbeitung (**Übernehmen und bearbeiten** beziehungsweise **Diktat übernehmen und schreiben**). Eine aktive Sperre einer anderen Person verhindert das gleichzeitige Überschreiben.
2. Läuft die Spracherkennung noch, zeigt die Statuszeile einen Lade-Spinner und den Hinweis zur Hintergrundverarbeitung. Sofern die eingestellte Wartezeit-Regel es zulässt, erscheint bei langer Wartezeit **Manuell schreiben**, um direkt mit dem Tippen zu beginnen.
3. Vergleichen Sie den Text mit dem Audio. Bei vorhandenen Wortzeiten hebt der Player das gesprochene Wort hervor. Die Wiedergabeleiste lässt sich verschieben (**Player verschieben**) und auf Geschwindigkeiten von 0,5× bis 2× sowie Lautstärkeausgleich einstellen.
4. Über **Vollbild öffnen** (`Strg/Cmd+Umschalt+F`) wechseln Sie in die Vollbildansicht des Transkripts. Über **Textbausteine** fügen Sie hinterlegte Textbausteine ein, über **Wort merken** schlagen Sie Begriffe für den Wortschatz vor.
5. Korrigieren Sie den Text, wählen Sie **Speichern** und warten Sie auf die Bestätigung. Bei einem Versionskonflikt vergleichen Sie Ihren Text mit dem Serverstand.
6. Unter **Verlauf** sehen Sie alle Fassungen. Bei entsprechender Berechtigung erzeugen nicht destruktive Audioschnitte (Einfügen, Überschreiben, Ausschneiden, Kürzen) mit mindestens 16 Rückgängig-Schritten eine neue Audiofassung. Original und menschliche Korrekturen bleiben immer getrennt erhalten.
7. Über **Diktatdateien** lassen sich `.sdict`-, `.rtf`- oder `.txt`-Dateien sichern oder wieder in die Sitzung laden (je nach Berechtigung und Geräteprofil).

**Prüfen und Freigeben** ist eine eigene fachliche Entscheidung. Prüfen Sie dort aktuellen Text, Audio und Fallkontext. Eine Freigabe bindet genau diese geprüften Versionen.

## Dokument im Vollbild bearbeiten (Markdown-Editor)

Auf der Karte **Word-Dokument** eines Diktats öffnet **Dokument bearbeiten** (oder **Ausfüllen**) einen **Vollbild-Dialog** mit zweispaltigem Arbeitsbereich: links der **Markdown-Editor**, rechts die laufende **Vorschau**.

- **Werkzeugleiste:** Überschriften (H1–H3), **Fett** (`Strg/Cmd+B`), *Kursiv* (`Strg/Cmd+I`), ~~Durchgestrichen~~ (`Strg/Cmd+Umschalt+X`), Aufzählung (`Strg/Cmd+Umschalt+8`), Nummerierte Liste (`Strg/Cmd+Umschalt+7`), Checkliste (`Strg/Cmd+Umschalt+9`), Zitat, Trennlinie sowie **Rückgängig** (`Strg/Cmd+Z`) und **Wiederholen** (`Strg/Cmd+Y`).
- **Eingabegrenzen:** Rohes HTML, Links, Tabellen und Codeblöcke werden beim Speichern abgewiesen.
- **Direkte Exporte auf der Dokumentkarte:** **Word herunterladen** (`.docx`), **OneNote (.mht)** (Hinweis: *In OneNote: Einfügen › Dateiausdruck*), **In OpenCloud speichern …** sowie unter **Weitere Formate** der Export als **Markdown (.md)**.

## Freigegebene Dokumente exportieren (DOCX, ODT, OneNote, RTF, TXT)

Nach der Freigabe stehen unter **Ausgabe** je nach Berechtigung folgende Wege bereit:

- **Zwischenablage:** Kopiert den aktuellen oder freigegebenen Text (mit Formatierungsunterstützung je nach Browser).
- **Dateiformate:** **Textdatei (TXT)**, **Word-Dokument (DOCX)**, **Rich-Text-Dokument (RTF)**, **OpenDocument-Text (ODT)** und **OneNote (.mht)**.
- **Vorlagen für DOCX und ODT:** Wählen Sie **Ohne Vorlage** oder eine gespeicherte Vorlage mit Versionsnummer und prüfen Sie die angezeigte **Textstelle in der Vorlage**. Unter **Ausgabemodus** wählen Sie **Mit Formatierung** oder **Nur Text**.
- **Zielort:** Direkt im Browser herunterladen/auf dem Gerät speichern oder an ein eingerichtetes Ziel (etwa **OpenCloud**) mit Dateinamen oder Muster (`%A - %T`) und Kollisionsregel ablegen. Das Einfügen direkt in bereits geöffnete lokale Word- oder Writer-Fenster bleibt als offene Weblücke (`WG-EXP-004`, `WG-EXP-005`) bestehen; eine direkte KIS-Ausgabebox gibt es nicht.

## KI-Zusammenfassung lesen

**KI-Zusammenfassung** steht im Schreibplatz und in den Diktatdetails. Sie ist vom Diktattext getrennt und ändert ihn nicht. Unter dem Text steht: «Automatisch erstellt vom lokalen Sprachmodell der Klinik. Ihr Diktattext bleibt unverändert.»

Leere Rubriken werden in der Anzeige als **Nicht erwähnt:** zusammengefasst (oder «In der Aufnahme wurden zu diesen Rubriken keine Angaben erkannt.»). Gespeicherter Text, Audio und heruntergeladene Dokumente bleiben unverändert. «Nicht erwähnt» heisst nur, dass die Erkennung dazu nichts gefunden hat – kein klinischer Ausschluss. Nach Textänderungen erstellen Sie die Zusammenfassung über **Zusammenfassung neu erstellen** neu (Dauer ca. 1 bis 3 Minuten).

## Ein gespeichertes Dokument in OpenCloud ablegen

Öffnen Sie auf der Dokumentkarte **In OpenCloud speichern …** (Dialog **Kopie in OpenCloud speichern**). Bei der ersten Verwendung wählen Sie **Persönliches Konto verbinden**.

1. **Ziel wählen:** **Persönliche Ablage**, **Gemeinsame Ablage** oder **Freigegeben**. **Zurück**, **Eine Ebene nach oben** und **Arbeitsbereiche** wechseln die Ebene. Bei **Nur lesen** wählen Sie einen beschreibbaren Ordner.
2. **Format und Dateiname:** **Markdown (.md)** oder **Word (.docx)** wählen. Existiert der Name bereits, verhindert Ploudrli das Überschreiben, bis Sie Name oder Ordner anpassen.
3. **Speichern und Status prüfen:** Erst **Kopie speichern** überträgt die Datei. Bei **Speicherstatus unklar** nutzen Sie **Status prüfen** und erst bei bestätigtem Fehlen **Gleichen Speicherversuch wiederholen**.

[Handbuch der Originalversion](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/user-guide/transcripts.md)
