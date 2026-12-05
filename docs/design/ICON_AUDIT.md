# Icon-Bestandsaufnahme (ICON-00)

**Stand:** 4. Dezember 2026, Branch `docs/icon-00-doppelbelegungen`. **Keine Produktänderung.**

Fotografiert mit synthetischen Konten der Klinik-Browserumgebung (Autor `author-v860`, Schreibkraft `typist-v860`, Administration `admin-v860`) bei 1440×900, heller Darstellung, `de-CH`. Zusätzlich eine private Notiz «Persönliche Notiz» und der bestehende Bericht «Synthetisch». Bilder liegen unversioniert unter `.wp/shots/`. Kein horizontaler Überlauf (`scrollWidth` gleich Fensterbreite). Knöpfe sind als Knöpfe erkennbar (Rahmen oder Füllung, mindestens 44 px).

Im Projekt gibt es kein Lucide-Paket. Sichtbare Zeichen kommen aus zwei Quellen, die schon im Bau sind:

- Font Awesome (`fas` / `fa-solid` / `fa-regular`) in Listen, Menü und Konto.
- Ein festes Strich-Set, 24×24, in `static/js/clinic/compose-correction.js` (`ICON_PATHS`, `UiIcon`) und auf der neuen Aufnahme (`compose-recording.js`).

Vorschläge nutzen nur diese Zeichen. Keine neue Bibliothek. Lieber eine Bedeutung streichen als ein drittes Symbol ergänzen.

## Querschnitt

| ID | Befund | Vorschlag |
|---|---|---|
| Q1 | «Neue Aufnahme» hat zwei Zeichen: Mikrofon auf der Aufnahmen-Seite und am Knopf «Aufnahme starten», Plus im Kopf. Im Benutzermenü steht derselbe Eintrag noch einmal, ohne Zeichen. Auf Aufnahmen ist er gleichzeitig mit dem Seitenknopf sichtbar (`.wp/shots/01c-aufnahmen-menu.png`). | Menüeintrag entfernen. Im Kopf das Plus durch dasselbe Mikrofon ersetzen. Mikrofon bedeutet nur «aufnehmen». |
| Q2 | Der Schieber steht für drei Dinge: «Weitere Filter» (Aufnahmen), «Erweiterte Filter» (Arbeitsliste), «Einstellungen» im Menü (`fa-sliders`). Der Konto-Reiter «Einstellungen» nutzt eine zweite Schieber-Zeichnung (`fa-sliders-h`). Auf dem Schreibplatz bedeutet der Strich-Schieber «Diktatdetails». | Schieber nur für Einstellungen, eine Zeichnung (`fa-sliders`). Filter behalten den Text und verlieren das Symbol; die Beschriftung wird überall «Weitere Filter». Den Schreibplatz-Knopf «Diktatdetails» entfernen, der Reiter bleibt. |
| Q3 | Aktualisieren ist in den Listen `fa-arrows-rotate`, auf dem Schreibplatz das Strich-Symbol «Neu laden». Dasselbe Strich-Symbol hat «Playerposition zurücksetzen». Der Reset-Knopf ist versteckt, solange der Player nicht verschoben ist (`compose-correction.js`, `.player-reset`), Pos1 am Knopf «Player verschieben» setzt die Position schon zurück. | Ein Aktualisieren-Pfeil: der Listen-Pfeil auch für «Neu laden». Den Reset-Knopf entfernen. |
| Q4 | Die Fahne (`marker`) sitzt auf «Prüfmarken» (Bereich öffnen) und auf «Prüfmarke einfügen» (Zeichen in den Text). | Die Fahne nur beim Einfügen lassen. «Prüfmarken» behält den Text, ohne Symbol. |
| Q5 | Speichern: Strich-Diskette auf dem Schreibplatz, `fa-save` auf dem Konto. | Eine Diskette, das Strich-Zeichen. `fa-save` entfällt. |
| Q6 | Zurück ist meist `fa-arrow-left` plus Text. Auf `#/diktat/privat` steht nur das Zeichen «←» im Text. | Überall der Pfeil `fa-arrow-left` plus Text. |
| Q7 | Tastatur: `fa-keyboard` bei «Tastenkürzel» im Menü, Strich-Tastatur bei «Tastaturhilfe» auf dem Schreibplatz. | Eine Tastatur, das Strich-Zeichen des Schreibplatzes. |

Schon einheitlich, so lassen:

- Schloss = «Nur für mich» (Liste, Art-Karte, private Aufnahme).
- Umschlag = Sekretariat («Ans Sekretariat», «Sekretariat» in der Zeile).
- Uhr = offener Arbeitsstand «Zu schreiben» (Aufnahmen und Arbeitsliste).
- Blatt mit Zeilen = «Text erstellt».
- Lupe = Suche (Feld und «Im Text suchen»).
- Art-Bilder auf «Neue Aufnahme» und in der Aufnahmen-Zeile: Dokument = Bericht, Personen = Sitzung, Sprechblasen = Patientengespräch, Stift auf Blatt = Persönliche Notizen.

Der Marker am Player («Wortmarkierung») ist ein zweiter Stift. Er bleibt, weil er eine andere Form hat und die Wortmarkierung nur als Symbol-Knopf existiert. Keinen dritten Stift einführen.

Navigation (Aufnahmen, Arbeitsliste, Verwaltungsbereiche, Diktat-Reiter) bleibt ohne Symbol. Das sind Wege, keine Handlungen.

## Kopf, auf allen fotografierten Seiten

| Aktion | Text | Icon | Ort | Vorschlag |
|---|---|---|---|---|
| Zur Startseite | Ploudrli | Wortmarke | links oben | behalten |
| Aufnahmen | Aufnahmen | keins, aktive Unterlinie | Kopf | behalten, kein Icon |
| Arbeitsliste | Arbeitsliste | keins | Kopf | behalten, kein Icon |
| Neue Aufnahme | Neue Aufnahme | Plus | rechts, fehlt auf Aufnahmen und auf Neue Aufnahme | Q1: Mikrofon; auf Konto und Einstellungen nur Rahmen, nicht die gefüllte Hauptaktion |
| Menü | Initialen | keins | rechts | behalten |

Auf Einstellungen und Konto ist «Neue Aufnahme» gefüllt und wirkt als Hauptaktion, obwohl die Seite eine andere Aufgabe hat. Auf der Verwaltung ist der Knopf bereits nur umrandet, «Konto anlegen» ist dort die Hauptaktion. Vorschlag: auf Konto und Einstellungen ebenfalls nur umranden. Speichern bleibt auf dem Konto die eine gefüllte Aktion.

## Aufnahmen (`#/aufnahmen`, Autor)

Foto: `.wp/shots/01-aufnahmen.png`, Filter offen `.wp/shots/01b-aufnahmen-filter.png`, Menü `.wp/shots/01c-aufnahmen-menu.png`.

| Aktion | Text | Icon | Ort | Vorschlag |
|---|---|---|---|---|
| Neue Aufnahme | Neue Aufnahme | Mikrofon, gefüllt | oben rechts | behalten, das ist die Hauptaktion |
| Suche | Titel, Person, Fall-ID | Lupe im Feld | Filterleiste | behalten |
| Status | Alle Status | keins (Auswahl) | Filterleiste | kein Icon |
| Weitere Filter | Weitere Filter | Schieber | rechts der Statuswahl | Q2: Schieber weg |
| Zeitraum, Art, Sekretariat, Diktiert von | Beschriftung am Feld | keins | unter Weitere Filter | kein Icon |
| Aktualisieren | Aktualisieren | Pfeil im Kreis | neben der Sortierung | behalten (Q3, das Referenzzeichen) |
| Zeile öffnen | Titel, Art, Stand | Art-Bild, Umschlag oder Schloss, Blatt, Uhr | Liste | behalten |
| Papierkorb | Papierkorb | keins | unter der Liste rechts | kein Icon, der Text reicht |

Menü, nur hier fotografiert, gilt für die anderen Seiten mit:

| Aktion | Text | Icon | Vorschlag |
|---|---|---|---|
| Benachrichtigungen | Benachrichtigungen | Glocke | behalten |
| Einstellungen | Einstellungen | Schieber | behalten (Q2, einzige Schieber-Bedeutung) |
| Verbindungsstatus / Entwürfe | Verbindungsstatus / Entwürfe | Stecker | behalten |
| Konto | Konto | Person mit Zahnrad | behalten |
| Ressourcen | Ressourcen | Buch | behalten |
| Neue Aufnahme | Neue Aufnahme | keins | entfernen (Q1) |
| Live-Diktat, Archiv, Dateien und Geräteimport | Text | keins | behalten, kein Icon |
| Tastenkürzel | Tastenkürzel | Tastatur und «?» | Q7 |
| Farbschema | Farbschema | Palette | behalten |
| Hell/dunkel | Dunkler Modus | Sonne und Mond | behalten |
| Abmelden | Abmelden | Tür | behalten |

Das offene Menü liegt über der Filterzeile. Das ist die übliche Abdeckung eines Menüs, kein zweites Layout.

## Neue Aufnahme (`#/neu`, Autor)

Foto: `.wp/shots/02-neue-aufnahme.png`. Der Kopf zeigt hier kein «Neue Aufnahme».

| Aktion | Text | Icon | Ort | Vorschlag |
|---|---|---|---|---|
| Zurück | Zur Übersicht | Pfeil links | über der Überschrift | behalten (Q6) |
| Art | Bericht, Sitzung, Patientengespräch, Persönliche Notizen | Dokument, Personen, Sprechblasen, Stift; Schloss oder Umschlag in der Zeile darunter | Karten | behalten |
| Spracherkennung | Ja / Nein | keins | unter den Karten | kein Icon, die Wahl ist der Text |
| Aufnahme starten | Aufnahme starten | Mikrofon, gefüllt | Mitte | behalten, Hauptaktion |
| Handmikrofon koppeln | Handmikrofon koppeln | keins | unten links | kein Icon |
| Weitere Einstellungen | Weitere Einstellungen, Stimmsteuerung aus | Dreieck | rechte Spalte | kein zusätzliches Icon |
| Mikrofon | Standardmikrofon | keins (Auswahl) | rechte Spalte | kein Icon |
| Datei hochladen | Datei hochladen | Pfeil nach oben | rechte Spalte | behalten, nur hier |

## Aufnahme-Detail (`#/diktat/details`, Autor)

Foto: `.wp/shots/03-aufnahme-detail.png`. Der Rahmen endet bei 900 px. «Übernehmen und bearbeiten» beginnt bei y=867 und ist unten angeschnitten. Die Seite scrollt, nichts liegt übereinander.

| Aktion | Text | Icon | Ort | Vorschlag |
|---|---|---|---|---|
| Zurück | Zurück zum Editor | Pfeil links | unter dem Kopf | behalten |
| Reiter | Diktatdetails, Prüfen und Freigeben, Ausgabe, Verarbeitung, Verlauf | keins, aktive Unterlinie | dieselbe Zeile | kein Icon |
| Arbeitsliste | In Arbeitsliste anzeigen | keins, wirkt als Text | rechts in der Reiterzeile | behalten, kein Icon. Eine Stelle, nicht doppelt |
| Stand | Zu schreiben | nur ein Punkt, in der Liste eine Uhr | rechts am Titel | dieselbe Uhr wie in der Liste. Die übrigen Statuschips (Erkennung, Abnahme, Ausgabe) bleiben Text |
| Zusammenfassung | Zusammenfassung | Dreieck | Karte | kein zusätzliches Icon |
| Übernehmen | Übernehmen und bearbeiten | keins | unten, am Falz | behalten, kein Icon. Dieselbe Beschriftung steht auf dem Schreibplatz, das ist eine Handlung an zwei Orten, nicht zweimal auf diesem Bildschirm |

## Private Aufnahme (`#/diktat/privat`, Autor)

Foto: `.wp/shots/04-diktat-privat.png`.

| Aktion | Text | Icon | Ort | Vorschlag |
|---|---|---|---|---|
| Zurück | ← Zurück zu Aufnahmen | nur das Zeichen im Text | oben links | Q6: `fa-arrow-left` |
| Art und Zugriff | Persönliche Notizen, Nur für mich | Stift, Schloss | unter dem Titel | behalten |
| Zugriff | Wer hat Zugriff? | Dreieck | daneben | kein zusätzliches Icon |
| Text speichern | Text herunterladen | keins, gefüllt | Textkarte | kein Icon. Nicht gleichzeitig mit «Ausfüllen» füllen: Ausfüllen bleibt der eine gefüllte Knopf, Herunterladen wird umrandet |
| Zusammenfassung | Zusammenfassung | Dreieck | darunter | kein zusätzliches Icon |
| Dokument | Ausfüllen | keins, gefüllt | rechte Karte | behalten, Hauptaktion, kein Icon |
| Löschen | Aufnahme löschen | keins | unten links | kein Icon |

«Neue Aufnahme» im Kopf ist hier umrandet. Das bleibt so.

## Arbeitsliste (`#/arbeitsliste`, Schreibkraft)

Foto: `.wp/shots/05-arbeitsliste.png`. Die Schreibkraft sieht im Kopf kein «Neue Aufnahme».

| Aktion | Text | Icon | Ort | Vorschlag |
|---|---|---|---|---|
| Suche | Name, Team oder Fallnummer | Lupe | Filterleiste | behalten |
| Status, gespeicherte Filter | Auswahl | keins | Filterleiste | kein Icon |
| Weitere Filter | Erweiterte Filter | Schieber | rechts | Q2: Text «Weitere Filter», Schieber weg |
| Ansicht | Tabellenansicht | keins | unter der Suche | kein Icon |
| Sortierung | Neueste zuerst | Pfeil neben der Auswahl | rechts | behalten, das ist die Sortierung, nicht Aktualisieren |
| Aktualisieren | Aktualisieren | Pfeil im Kreis | daneben | behalten (Q3) |
| Zeile öffnen | Synthetisch, Text erstellt, Zu schreiben | Blatt, Uhr | Liste | behalten. Die Art nicht noch einmal als Icon in die Zeile setzen |
| Seiten | Vorherige Seite, Nächste Seite | Winkel | unten rechts | behalten |

## Schreibplatz (`#/diktat/<Kennung>`, Schreibkraft)

Foto: `.wp/shots/06-schreibplatz.png`. Die sichtbare Überschrift ist «Wiedergabe».

| Aktion | Text | Icon | Ort | Vorschlag |
|---|---|---|---|---|
| Zurück | Zurück zur Arbeitsliste | Pfeil links | oben | behalten |
| Reiter | wie im Detail | keins | daneben | kein Icon |
| Zusammenfassung, Diktatdateien | Text | Dreieck | Karten | kein zusätzliches Icon |
| Zuständigkeit | Zuständigkeit und Übernahme | Personen | Werkzeugleiste der Karte | behalten |
| Prüfmarken | Prüfmarken und Hinweise | Fahne | daneben | Q4: Symbol weg |
| Details | Diktatdetails und Wiedergabeoptionen | Schieber | daneben | entfernen (Q2), der Reiter bleibt |
| Neu laden | Neu laden | Strich-Pfeil im Kreis | daneben | Q3: der Listen-Pfeil |
| Übernehmen | Übernehmen und bearbeiten | keins, gefüllt | unter den Stammdaten | behalten, Hauptaktion, kein Icon |
| Diktatdateien | Diktatdatei, formatierter Text, reiner Text speichern; Datei laden | keins | im Abschnitt | kein Icon. Abschnitt zu lassen, die Knöpfe nicht in die Player-Zeile legen |
| Player verschieben | nur Symbol, Beschriftung im Hinweis | Kreuz aus Pfeilen | Player | behalten |
| Position zurück | Playerposition zurücksetzen | derselbe Pfeil wie Neu laden | nur nach dem Verschieben | entfernen (Q3) |
| Abspielen, Zurück, Vor | Text oder Hinweis | Dreieck, Rücklauf, Vorlauf | Player | behalten |
| Wortmarkierung | nur Symbol | Marker | rechts am Player | behalten, nicht für die Notiz-Art verwenden |
| Wort mitverfolgen | nur Symbol | Zeilen mit Pfeil | daneben | behalten |
| Rückgängig, Wiederholen | Text bzw. Hinweis | gebogene Pfeile | Textleiste | behalten |
| Absatz, Vorlage | Hinweis bzw. «Vorlage einfügen» | Absatzzeichen, Blatt | Textleiste | behalten |
| Prüfmarke einfügen | nur Symbol | Fahne | Textleiste | behalten (Q4, einzige Fahne) |
| Suchen, Ersetzen | nur Symbol | Lupe, Doppelpfeil | Textleiste | behalten. Lupe bleibt Suche |
| Gross, klein, kleiner, grösser | nur Symbol | A mit Pfeil | Textleiste | behalten |
| Vollbild | Vollbild öffnen | Ecken | rechts | behalten |
| Tastaturhilfe | nur Symbol | Tastatur | rechts | behalten (Q7) |
| Speichern | Speichern | Diskette | rechts, grau solange nichts offen ist | behalten (Q5, das Referenzzeichen) |

Im DOM liegen bei x>1500 weitere Marken-Knöpfe («Kontext schliessen», Abschnittsmarke, Indexmarke, Textstelle markieren, Marken neu laden, erneut transkribieren). Auf dem Foto sind sie nicht zu sehen. Dafür gibt es hier keinen Icon-Vorschlag.

Die vier Datei-Knöpfe im Abschnitt «Diktatdateien» haben im Messprotokoll Kästen ab y=526, der Player beginnt bei y=535. `.session-file-actions { display:flex }` kann die Browser-Regel für einen geschlossenen Abschnitt übersteuern (`compose-correction.js`). Im Foto ist der Player lesbar, die vier Beschriftungen nicht. Vorschlag: die Knöpfe nur bei offenem Abschnitt zeigen. Keine Icons darauf.

## Einstellungen (`#/einstellungen`, Autor)

Foto: `.wp/shots/07-einstellungen.png`.

| Aktion | Text | Icon | Ort | Vorschlag |
|---|---|---|---|---|
| Brotkrumen | Ploudrli, Konto | keins | über der Überschrift | behalten, kein Icon |
| Berichte | Ändern | keins | erste Karte | kein Icon |
| Zusammenfassungen | Anpassen | keins | zweite Karte | kein Icon |
| Hinweise und Stimme | Ändern | keins | dritte Karte | kein Icon. Zweites «Ändern», aber andere Karte, kein Doppel |
| Geräte | Einrichten | keins | vierte Karte | kein Icon |
| Tastenkürzel | Ansehen und ändern | keins | fünfte Karte | kein Icon |
| Darstellung | Schreibplatz-Darstellung | keins | darunter | kein Icon |

Die Zeilentitel tragen die Bedeutung. Ein Symbol an jedem «Ändern» würde dieselbe Handlung nur lauter machen.

## Konto (`/account`, Autor)

Foto: `.wp/shots/08-konto.png`. Sichtbare Überschrift «Mein Konto». Ein Hinweis für das Telefon liegt im DOM (`desktop-only.html`) und ist auf diesem Bild nicht zu sehen.

| Aktion | Text | Icon | Ort | Vorschlag |
|---|---|---|---|---|
| Reiter Konto | Konto | Person im Kreis | oben | behalten |
| Reiter Einstellungen | Einstellungen | zweiter Schieber | oben | Q2: `fa-sliders` wie im Menü |
| Reiter Über | Über | Info | oben | behalten |
| Passwort | Passwort ändern | Schlüssel | Karte | behalten |
| Sekretariat | Auswahl | keins | Karte | kein Icon |
| Speichern | Speichern | `fa-save`, gefüllt | unten rechts | Q5: Strich-Diskette. Das bleibt die Hauptaktion |

«Einstellungen» im Menü öffnet `#/einstellungen`. Der Reiter «Einstellungen» auf dem Konto ist eine andere Seite mit demselben Wort. Das ist keine zweite Kopie derselben Knöpfe auf einem Bildschirm. Die beiden Orte sollten nicht dasselbe Schieber-Bild für verschiedene Inhalte tragen, solange der Reiter einen anderen Inhalt hat als `#/einstellungen`. Vorschlag für das Symbol: Q2. Ob die beiden Seiten zusammengelegt werden, ist hier nicht entschieden.

## Verwaltung, Start (`/admin`, Administration)

Foto: `.wp/shots/09-verwaltung.png`. Die Startseite ist «Benutzer und Rollen». Die anderen Bereiche sind die linke Liste, nicht jede Innenseite.

| Aktion | Text | Icon | Ort | Vorschlag |
|---|---|---|---|---|
| Bereiche | Benutzer, Sekretariate, Diktierende, Verzeichnis, Kategorien, Regeln, Spalten, Wortschatz, Befehle und Vorlagen, Diktatvorlagen, Abnahme, Sprachprofile, Import, Verarbeitung, Andere Dienste, Weitere Einstellungen, Protokolle | keins | links | kein Icon |
| Konto anlegen | Konto anlegen | keins, gefüllt | oben rechts | behalten, Hauptaktion, kein Icon. Nicht das Plus aus Q1 |
| Unterreiter | Konten, Zuordnung zu Sekretariaten, Fachrechte, Statistik | keins | unter der Überschrift | kein Icon |
| Suche, Rolle, Status, Richtlinie, Sortierung | Auswahl | keins | über der Tabelle | kein Icon |
| Je Konto | Bearbeiten, Deaktivieren, Neues Passwort | keins | Zeile | kein Icon. Je Zeile einmal, das ist kein Doppel |
| Richtlinie | Anmelderichtlinie öffnen | keins | unter der Tabelle | kein Icon |

## Nicht in dieser Runde

Keine neuen Handlungen, keine neue Bibliothek, keine Icons an Navigation, Filtern mit klarem Text oder an «Ändern»/«Anpassen». Die M-Prüfungen auf einem echten iPhone bleiben offen.
