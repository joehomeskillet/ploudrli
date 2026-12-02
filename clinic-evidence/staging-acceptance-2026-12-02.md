# Staging-Abnahme vom 2. Dezember 2026

Am 2. Dezember 2026 prüfte Chromium auf dem deployten Stand `826c1ef9554dea949da14d2c8e89e75b0873b828` die Ergebnisansicht einer synthetischen privaten Notiz und die Auswahl der Zusammenfassungsvorlage. Der Lauf verwendete die lokalen Sprachdienste der Staging-Umgebung.

## UX-PRIVAT-BREITE

Der Autor öffnete die neu erstellte Notiz in seinem eigenen Aufnahmebereich. Bei allen drei Messungen zeigte der Browser dieselbe Notiz.

| Fensterbreite | Arbeitsfläche | Textkarte | Word-Karte | Anordnung |
| ---: | ---: | ---: | ---: | --- |
| 1440 px | 1376 px | 680 px | 680 px | Text und Zusammenfassung links, Word-Dokument rechts |
| 820 px | 776 px | 776 px | 776 px | Text, Zusammenfassung und Word-Dokument untereinander |
| 390 px | 362 px | 362 px | 362 px | Text, Zusammenfassung und Word-Dokument untereinander |

Bei jeder Fenstergrösse entsprach die Scrollbreite des Browserdokuments der Fensterbreite. Auch die Arbeitsfläche hatte bei allen drei Messungen 0 px horizontalen Überlauf.

## SUM-03

In «Meine Zusammenfassungen» speicherte der Autor verschiedene persönliche Vorlagen für Notizen und Berichte. Für die Notiz lieferte das lokale Sprachmodell genau die gespeicherten Überschriften «C8 Ideenwerkstatt» und «C8 Aufgabenmappe».

Für denselben Autor wurde ein zweites synthetisches Diktat als Bericht versandt. Die Versandquittung bestätigte das zuvor in der Vorschau geprüfte synthetische Ziel. Die Zusammenfassung des gesendeten Berichts enthielt alle sieben Überschriften der Klinikvorlage in der vorgegebenen Reihenfolge, von «Anlass / Fragestellung» bis «Offene Punkte / Unklarheiten». Beide persönlichen Berichtsmarker fehlten im gesamten Text. Die eigenen Vorlagen waren bis zum Abschluss beider Zusammenfassungsaufträge gespeichert. Nach dem Zurücksetzen bestätigte eine neue Browsersitzung die ursprünglichen Klinikvorgaben für beide Aufnahmearten.

Das Laufprotokoll `C8-03/sum03-staging-20261202/run.jsonl` im externen C8-Abnahmeverzeichnis enthält die Messrechtecke, die Überschriften und den Statuswechsel beider Aufträge von `queued` zu `ready`. Sein SHA-256 lautet `1a3dfbfb37b18235210e48353f7144a1fb78beb3051b31617fee09feb65af094`.
