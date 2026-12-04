# Verbindliche Designkorrektur – zurück zur ersten Polish-Richtung

**Stand:** 4. Dezember 2026 · **Paketrevision:** 2.1 · **Manifest:** 1.1

## Aktuelle Entscheidung des Auftraggebers

«Lieber so flach wie früher, aber mit durchdachterem Design» und «wie bei der ersten Runde Polish-Lauf» bestimmen den aktuellen Auftrag. Das danach eingerahmte Logo und die kastenförmigen Reiter der zweiten Fassung wurden ausdrücklich abgelehnt. Der zuerst nachgereichte Headerausschnitt zeigt diesen abgelehnten Assistentenentwurf; er ist keine positive Stilreferenz.

**Positive Referenz:** `REFERENZEN/B1_Ziel_Flach.webp` – die vom Nutzer zuletzt gezeigte flache Aufnahmenansicht.  
**Negativbeispiel:** `REFERENZEN/B2_Verworfen_Kastenheader.webp` – der abgelehnte Header aus der zweiten Fassung.  
**Frühere Entwurfsrichtung:** erste Polish-Runde im erhaltenen Baseline-Paket.

## Gewünschte Formensprache

Ploudrli bleibt eine flache, ruhige Arbeitsoberfläche. Qualität entsteht durch klare Reihenfolge, gute Ausrichtung, passende Abstände, lesbare Inhalte und verständliche Zustände. Die Darstellung wird gezielt verbessert, ohne jedes Element in eine eigene Schaltflächenbox umzubauen.

| Bereich | Verbindliche Darstellung |
|---|---|
| Marke | Originales Logo freistehend im Header. Kein zusätzlicher Rahmen, keine Hintergrundkachel, kein Schatten um den Logocontainer. |
| Hauptnavigation | «Aufnahmen» und «Arbeitsliste» als flache Textreiter. Aktiver Reiter mit Bordeaux-Unterlinie und erkennbarem Textzustand. Keine umlaufenden Rahmen, abgerundeten Kacheln, dauerhaften Füllungen oder grauen verstärkten Unterkanten bei inaktiven Reitern. |
| Konto | Erkennbarer Avatar mit Kontozugang, ohne äusseren Rechteckkasten. Name oder zugängliche Bezeichnung bleiben vorhanden. |
| Aufnahmetitel | Lesbarer Titel als Navigation in der Tabellenzeile. Kein eigener umrandeter Minibutton um jeden Titel. Hover und Fokus machen die Bedienbarkeit nachvollziehbar. |
| Operative Aktionen | Aufnahme starten, Speichern, Zuordnen, Filtern und Löschen bleiben klar erkennbare Buttons. Ihre Darstellung folgt der tatsächlichen Funktion und Hierarchie. |
| Listen und Dokument | Breite, ruhig gegliederte Arbeitsflächen mit sinnvoller Dichte, stabilen Spalten, klaren Textstufen und begrenzter Lesebreite für längere Texte. |

## Bedienbarkeit bleibt verbindlich

Eine sichtbare Rahmenfläche und eine Trefferfläche sind unterschiedliche Eigenschaften. Flache Navigation benötigt weiterhin ausreichend grosse Ziele, zugängliche Namen, einen sichtbaren Tastaturfokus und eine eindeutige Aktivkennzeichnung. Mindestens 44 px auf Desktop und 48 px bei Touch gelten auch für Navigation und Konto. Operative Texte bleiben mindestens 14 px, längerer Text 16 px.

Das HTML-Element allein bestimmt nicht das Erscheinungsbild: Ein nativer Button kann einen flachen Ansichtswechsel auslösen; ein Link kann eine Aufnahme öffnen. Das Komponenten-Inventar unterscheidet operative Aktion, Navigation, Branding, Konto und Eingabefeld. Die Prüfvorlage darf daraus nicht wieder eine pauschale Pflicht zu rechteckigen Controlrahmen machen.

## Anweisung an Claude Code und weitere Agenten

1. Manifest 1.1 und diese aktuelle Nutzerentscheidung lesen; die flache Referenz als Richtung verwenden.
2. Die zurückgenommenen Kästen an Logo, Navigation, Konto und Aufnahmetiteln nicht erneut einführen.
3. Den ersten Polish-Lauf in Anordnung, Abständen, Ausrichtung, Hierarchie und Zuständen weiterentwickeln.
4. Die bisherigen Verbesserungen an Originalassets, lesbaren Texten, 44/48-px-Zielen, Tokens, Fokus und Funktionsumfang erhalten.
5. Die Gate-Klassifizierung nach tatsächlicher Komponentenrolle einrichten. Navigation wird nicht wegen eines nativen Button-Tags als operative Schaltfläche behandelt.
6. Die frühere komplette HTML-Datei nicht blind zurückkopieren: ihre kleinen Labels, teils kleineren Trefferflächen und nachgezeichnete Marke sind durch die bereinigten Varianten ersetzt.

Diese Korrektur ist in Manifest, Claude-Auftrag, SDD-/WP-Delta, Checkliste und Governance eingearbeitet. Sie ist keine zusätzliche konkurrierende Tokenquelle. Die Screenshots belegen die gestalterische Referenz; sie beweisen keine Produktfunktion oder Browserabnahme des korrigierten Mockups.
