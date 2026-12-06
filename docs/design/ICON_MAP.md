# Icon-Karte der Klinik-UI

Jeder Schlüssel steht für eine Bedeutung. Die Spalte «Beispiel» zeigt einen möglichen sichtbaren Text. Bei einem bestehenden Symbolknopf bleibt der zugängliche Name am Knopf. Symbole neben Text sind für assistive Technik ausgeblendet.

Die Zuordnung liegt in `static/css/clinic-icons.css`. Vue und Jinja verwenden dieselben Schlüssel über `data-clinic-icon`. Dynamische Varianten wählen einen Schlüssel aus einer endlichen Menge. Die SVG-Masken stammen aus Lucide 0.468.0. Die Lizenz steht im Stylesheet. [Lucide-Quelldateien](https://github.com/lucide-icons/lucide/tree/0.468.0/icons)

## Aufgelöste Konflikte

- «Neue Aufnahme», «Aufnahme starten» und «Abspielen» erhalten eigene Symbole. Aufnahme und Wiedergabe haben jeweils eigene Pausensymbole.
- Uhrzeit, laufende Verarbeitung und offener Arbeitsstand sind getrennt. Speicherung, erfolgreicher technischer Abschluss und «Erledigt» verwenden eigene Symbole.
- Gemeinsame Ablagen verwenden für Klinik, Projekt und Team dasselbe Symbol. Bericht, Zugriff «Nur für mich» und Weiterleitung ans Sekretariat bleiben unterscheidbar.
- Die Fahne bedeutet nur «Prüfmarke einfügen». Der Knopf «Prüfmarken» öffnet einen Bereich und trägt nur Text (Owner-Entscheid F4, 5.12.2026).
- «Aktualisieren», «Erneut versuchen», «Filter zurücksetzen» und «Playerposition zurücksetzen» verwenden eigene Symbole. Schliessen, Entfernen und Löschen sind getrennt.

## Strukturzeichen und Marken

- Browserpfeile in Auswahlfeldern und Aufklappmarken in `details` zeigen den Zustand des jeweiligen Controls. Die eigenen Pfeile für solche Controls in `primitives.css`, `styles.css`, den Verwaltungstemplates und dem Schreibplatz gehören zu dessen Darstellung.
- Die Markdown-Toolbar zeichnet ihre Symbole in `markdown-toolbar-ui.js` aus den Lucide-Elementdaten; ihre Schlüssel sind die Bedeutungen dieser Karte.
- Wellenformen und ihre Legenden zeigen Audiodaten und Erkennungsmarkierungen. Die zwei SVG-Diagramme werden aus diesen Daten gezeichnet.
- Ploudrli und die Marken GitHub, macOS, Windows und Linux behalten ihre Originalsymbole. Lucide führt keine Markenlogos.
- `fa-spin` ist eine bestehende Animation. Die betreffenden Glyphen stammen aus der Icon-Karte.

## Zuordnung

| Bedeutung im Code | Lucide-Name | Beispiel |
| --- | --- | --- |
| `account` | `circle-user-round` | Konto |
| `add` | `plus` | Hinzufügen |
| `add-marker` | `flag-triangle-right` | Prüfmarke einfügen |
| `administration` | `shield-ellipsis` | Verwaltung |
| `align-left` | `align-left` | Text links ausrichten |
| `announcement` | `megaphone` | Mitteilung |
| `archive` | `archive` | Archiv |
| `assignment` | `users-round` | Zuständigkeit |
| `audio-file` | `file-audio` | Audiodatei |
| `back` | `arrow-left` | Zurück |
| `backstep` | `skip-back` | Zurückspringen |
| `block` | `ban` | Sperren |
| `bold` | `bold` | Fett |
| `breadcrumb` | `chevron-right` | Pfadtrennung |
| `cancel` | `circle-minus` | Abbrechen |
| `change-layout` | `columns-3` | Ansicht ändern |
| `choose-speaker` | `speech` | Sprecher auswählen |
| `clear` | `eraser` | Zurücksetzen |
| `clear-filter` | `filter-x` | Filter zurücksetzen |
| `close` | `x` | Schliessen |
| `cloud` | `cloud` | Cloud |
| `collapse-section` | `square-chevron-up` | Zuklappen |
| `colour-scheme` | `palette` | Farbschema |
| `completed` | `clipboard-check` | Erledigt |
| `connection` | `plug` | Verbindung |
| `conversation` | `messages-square` | Gespräch |
| `copy` | `copy` | Kopieren |
| `cost` | `coins` | Kosten |
| `dark` | `moon` | Dunkel |
| `database` | `database` | Datenbestand |
| `date` | `calendar-days` | Datum |
| `delete` | `trash-2` | Löschen |
| `desktop` | `monitor` | Desktop |
| `dismiss` | `bell-off` | Mitteilung ausblenden |
| `divider` | `separator-horizontal` | Trennlinie |
| `document` | `file-text` | Dokument |
| `download` | `download` | Herunterladen |
| `duplicates` | `files` | Doppelte Einträge |
| `edit` | `pencil` | Bearbeiten |
| `edit-person` | `user-round-pen` | Person bearbeiten |
| `empty` | `folder-open-dot` | Keine Einträge |
| `enter` | `log-in` | Anfang festlegen |
| `error` | `circle-alert` | Fehler |
| `exit-focus` | `minimize` | Fokus beenden |
| `expand-section` | `square-chevron-down` | Aufklappen |
| `expand-side` | `panel-left-open` | Aufklappen |
| `favourite` | `star` | Favorit |
| `filter` | `sliders-horizontal` | Filtern |
| `focus` | `maximize` | Fokus einschalten |
| `folder` | `folder` | Ordner |
| `follow-word` | `text-cursor-input` | Wort folgen |
| `font-down` | `a-arrow-down` | Kleinere Schrift |
| `font-up` | `a-arrow-up` | Grössere Schrift |
| `forwardstep` | `skip-forward` | Vorspringen |
| `generate` | `wand-sparkles` | Erstellen |
| `heading-1` | `heading-1` | Überschrift 1 |
| `heading-2` | `heading-2` | Überschrift 2 |
| `heading-3` | `heading-3` | Überschrift 3 |
| `help` | `circle-help` | Hilfe |
| `hide-password` | `eye-off` | Passwort verbergen |
| `hide-video` | `video-off` | Video ausblenden |
| `highlight` | `highlighter` | Wort hervorheben |
| `history` | `history` | Verlauf |
| `horizontal-resize` | `move-horizontal` | Breite anpassen |
| `inbox` | `inbox` | Eingang |
| `information` | `info` | Hinweis |
| `install` | `import` | App installieren |
| `interview` | `message-circle` | Patientengespräch |
| `italic` | `italic` | Kursiv |
| `jump-down` | `arrow-down` | Nach unten springen |
| `jump-up` | `arrow-up` | Nach oben springen |
| `keyboard` | `keyboard` | Tastenkürzel |
| `language` | `languages` | Sprache |
| `leave` | `move-right` | Ende festlegen |
| `light` | `sun` | Hell |
| `list` | `list` | Liste |
| `loading` | `loader-circle` | Wird geladen |
| `locate` | `crosshair` | Position finden |
| `logout` | `log-out` | Abmelden |
| `lower-case` | `case-lower` | Kleinbuchstaben |
| `manage-team` | `user-cog` | Team verwalten |
| `markdown` | `file-code` | Markdown-Datei |
| `meeting` | `presentation` | Sitzung |
| `menu` | `menu` | Menü öffnen |
| `merge` | `git-merge` | Zusammenführen |
| `merge-down` | `corner-left-down` | Mit nächstem Segment verbinden |
| `merge-up` | `corner-left-up` | Mit vorherigem Segment verbinden |
| `microphone` | `mic` | Mikrofon |
| `more` | `ellipsis` | Weitere Aktionen |
| `move` | `grip-vertical` | Verschieben |
| `move-down` | `arrow-down-to-line` | Nach unten verschieben |
| `move-left` | `arrow-left-to-line` | Nach links verschieben |
| `move-player` | `move` | Player verschieben |
| `move-right` | `arrow-right-to-line` | Nach rechts verschieben |
| `move-up` | `arrow-up-to-line` | Nach oben verschieben |
| `mute` | `volume-x` | Stumm |
| `new-recording` | `mic-vocal` | Neue Aufnahme |
| `next` | `arrow-right` | Weiterblättern |
| `no-match` | `search-x` | Keine Treffer |
| `no-text` | `file-x` | Noch kein Text |
| `note` | `sticky-note` | Notizen |
| `onenote` | `notebook-pen` | OneNote-Datei |
| `notifications` | `bell` | Mitteilungen |
| `open-external` | `external-link` | Extern öffnen |
| `open-folder` | `folder-open` | Offener Ordner |
| `options` | `sliders-vertical` | Optionen |
| `ordered-list` | `list-ordered` | Nummerierte Liste |
| `paragraph` | `pilcrow` | Absatz einfügen |
| `password` | `key-round` | Passwort ändern |
| `pause-playback` | `pause` | Wiedergabe pausieren |
| `pause-recording` | `circle-pause` | Aufnahme pausieren |
| `pending` | `clock-3` | Offen |
| `people` | `users` | Personen |
| `person` | `user-round` | Person |
| `personal-storage` | `folder-lock` | Persönliche Ablage |
| `play` | `play` | Abspielen |
| `previous` | `arrow-left-from-line` | Zurückblättern |
| `private` | `lock-keyhole` | Nur für mich |
| `processing` | `hourglass` | In Verarbeitung |
| `protected` | `shield` | Geschützt |
| `queue` | `list-todo` | Verarbeitungsliste |
| `quick-date` | `zap` | Schnellauswahl für Datum |
| `quote` | `quote` | Zitat |
| `read-only` | `book-open-check` | Nur lesen |
| `record` | `circle` | Aufnahme starten |
| `recording-saved` | `circle-check-big` | Aufnahme gespeichert |
| `redo` | `redo-2` | Wiederholen |
| `reload` | `refresh-cw` | Aktualisieren |
| `remove` | `minus` | Entfernen |
| `repeat` | `repeat` | Wiederholen |
| `replace` | `replace` | Ersetzen |
| `report` | `clipboard-pen` | Bericht |
| `reset-player` | `rotate-ccw` | Playerposition zurücksetzen |
| `resources` | `book-open` | Ressourcen |
| `resume-recording` | `circle-play` | Aufnahme fortsetzen |
| `retention` | `timer` | Aufbewahrungsdauer |
| `retry` | `rotate-cw` | Erneut versuchen |
| `save` | `save` | Speichern |
| `saved` | `badge-check` | Kopie gespeichert |
| `search` | `search` | Suchen |
| `selected` | `check` | Ausgewählt |
| `send-to-office` | `mail` | Ans Sekretariat |
| `sending` | `send` | Wird gesendet |
| `settings` | `settings` | Einstellungen |
| `share` | `share-2` | Teilen |
| `shared` | `folder-symlink` | Freigegeben |
| `shared-storage` | `folder-tree` | Gemeinsame Ablage |
| `show-account-menu` | `circle-user` | Kontomenü öffnen |
| `show-password` | `eye` | Passwort anzeigen |
| `show-video` | `video` | Video einblenden |
| `snippet` | `file-plus-2` | Textbaustein einfügen |
| `sort` | `arrow-down-wide-narrow` | Sortieren |
| `sort-down` | `arrow-down-narrow-wide` | Absteigend |
| `sort-idle` | `chevrons-up-down` | Sortierung wählen |
| `sort-up` | `arrow-up-narrow-wide` | Aufsteigend |
| `source-text` | `text` | Abschrift |
| `split` | `scissors` | Segment teilen |
| `statistics` | `chart-column` | Statistik |
| `stop-playback` | `square` | Wiedergabe beenden |
| `stop-recording` | `circle-stop` | Aufnahme beenden |
| `storage` | `hard-drive` | Speicher |
| `strikethrough` | `strikethrough` | Durchgestrichen |
| `success` | `circle-check` | Erfolgreich |
| `summarising` | `file-pen-line` | Zusammenfassung wird erstellt |
| `tag` | `tag` | Schlagwort |
| `tags` | `tags` | Schlagwörter |
| `tasks` | `list-checks` | Aufgaben |
| `templates` | `notebook-tabs` | Vorlagen |
| `time` | `clock` | Uhrzeit |
| `today` | `calendar-check` | Heute |
| `undo` | `undo-2` | Rückgängig |
| `unknown` | `circle-dashed` | Speicherung unklar |
| `unsaved` | `dot` | Ungespeichert |
| `upload` | `upload` | Datei hochladen |
| `upper-case` | `case-upper` | Grossbuchstaben |
| `vertical-resize` | `move-vertical` | Höhe anpassen |
| `video-file` | `file-video` | Videodatei |
| `volume-high` | `volume-2` | Laut |
| `volume-low` | `volume-1` | Leise |
| `warning` | `triangle-alert` | Warnung |
| `waveform` | `audio-waveform` | Tonspur |
| `word-file` | `file-type` | Word-Datei |
| `zoom-in` | `zoom-in` | Vergrössern |
| `zoom-out` | `zoom-out` | Verkleinern |
