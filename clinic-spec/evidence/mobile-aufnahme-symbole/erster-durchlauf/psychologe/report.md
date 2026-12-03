# Persona panel: walkthrough - Eigene mobile Sprachnotiz

> Synthetic personas and synthetic staging data only. Suggestions for the owner, not decisions.

- model: grok-4.7 via http://127.0.0.1:8317/v1
- personas: psychologe
- screenshots: `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/psychologe/bild-01.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/psychologe/bild-02.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/psychologe/bild-03.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/psychologe/bild-04.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/psychologe/bild-05.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/psychologe/bild-06.png`
- usage: 3 calls (0 cached), 21270 in / 9153 out / 30423 total tokens (cap 28589), 135s
- ABORTED: token cap 28589 reached

## Top findings

Only one persona (limited technical experience). Rank is by severity; affected count is 1/1 throughout. Scores are only hers.

1. **Blocker — Judith Frei.** Bild 1 says «Nichts wird gesendet»; Bild 4 shows «Versand ans Sekretariat ausstehend» above «Noch nicht gesendet»; Bild 5 still offers «Senden» and «Sekretariat» with no secretariat set. She would stop and dictate as before rather than risk a patient report going to the wrong place. **Change:** hide «Senden» until a secretariat exists; on the save screen show only, large: «Entwurf gespeichert. Nichts wurde gesendet.»
2. **High — Judith Frei.** Unsure moment on Bild 4, right under the checkmark: saved, then the envelope «Versand ans Sekretariat ausstehend», and only lower «Noch nicht gesendet». She does not know whether to tap, whether something is already going out, or whether she may stop. Screen score 5/10. **Change:** remove the envelope from this screen; one status line, no second send hint.
3. **High — Judith Frei.** Arrow top-left on Bild 2 while the clock runs has no sentence about the recording. Fear: it could throw away «die zwei Minuten». **Change:** label the arrow with what happens, e.g. «Aufnahme behalten und zurück» or «Aufnahme verwerfen» — one explicit outcome, not a bare arrow.
4. **Medium — Judith Frei.** «Aufnahme beenden» can feel like delete, especially after a pause. She expects the recording to remain. **Change:** «Speichern und beenden»; after pause, add «Die Aufnahme bleibt erhalten.»
5. **Medium — Judith Frei.** «Weiter aufnehmen», «Weitere Aufnahme starten», and «Neue Aufnahme» sound too alike. **Change:** one label for “continue this draft”, another for “start a different note” (keep her words apart: continue vs new).
6. **Medium — Judith Frei.** Grey «Nein» and grey «Bericht» may be selected or only look grey; she wants the word «gewählt». **Change:** add «gewählt» on the active option.
7. **Medium — Judith Frei.** «In OpenCloud speichern...» and «Word herunterladen» might move the document out of the clinic with no visible destination. She left both untouched. **Change:** before either action, name the place in plain clinic language; do not lead with «OpenCloud».
8. **Low — Judith Frei.** Pause works for her (she would tap the small white square; overall score says Pause and Fortsetzen are readable) but the icon has no word. **Change:** label it «Pause».

## Per-role highlights

**lic. phil. Judith Frei (psychologe):** Can run record, pause, resume, and open a saved draft, but will not use this daily for reports while send-state contradicts the draft promise (overall 5/10).

## Disagreements

None. Single persona; nothing to reconcile.

## Laienverstaendlichkeit

Averages equal her scores (n=1). No scores invented.

- Screen 1: 7/10 — lowest: Judith Frei — nobody understood: «ploudri.»
- Screen 2: 8/10 — lowest: Judith Frei — nobody understood: «Handmikrofon koppeln»
- Screen 3: 8/10 — lowest: Judith Frei — nobody understood: «Handmikrofon koppeln»
- Screen 4: 5/10 — lowest: Judith Frei — nobody understood: none stated
- Screen 5: 6/10 — lowest: Judith Frei — nobody understood: none stated
- Screen 6: 7/10 — lowest: Judith Frei — nobody understood: «OpenCloud», «Vorlage Version 1», «p-psychologe»

## Unknown words

Counts are mentions by this persona. Replacements are proposed plain language, not her wording.

- «Handmikrofon koppeln» — 2 (Bild 2 and 3) — «Zusätzliches Mikrofon anschliessen»
- «ploudri.» — 1 (Bild 1) — keep the name, add a plain subtitle such as «Sprachnotiz»
- «OpenCloud» — 1 (Bild 6) — say the place in clinic words; drop the product name alone
- «Vorlage Version 1» — 1 (Bild 6) — «Muster, Stand 1»
- «p-psychologe» — 1 (Bild 6) — a full role word she already knows (she did not recognise this string)

## Fears

- «Senden» (Bild 5) sends the report to a secretariat even though none is set.
- «Aufnahme beenden» deletes, especially after pause.
- The arrow during recording discards the take.
- «In OpenCloud speichern...» and «Word herunterladen» take the document out of the clinic with no shown destination.

## Unsure moments

- Bild 4, immediately after the checkmark: «Aufnahme gespeichert», then «Versand ans Sekretariat ausstehend», and only further down «Noch nicht gesendet». She cannot tell if she must still tap, if something is already on its way, or if she may simply stop.

---
## Raw persona output

### lic. phil. Judith Frei (psychologe)

1. WALKTHROUGH:
Bild 1: Oben links steht «ploudri.», daneben ein Pfeil zurück und rechts ein Personenkästchen. «Bericht» ist schon grau hinterlegt, mit einem Blatt-Zeichen; die drei anderen Kästchen haben ein Schloss und den Satz «Nur für mich · wird nicht gesendet». Bei «Automatisch in Text umwandeln?» ist «Nein» ebenfalls grau, «Ja» weiss. Darunter lese ich: Spracherkennung auf dem Klinikserver, kein Sekretariat, nur Entwurf, nichts wird gesendet. Ich würde nur den dunkelroten Balken «Aufnahme starten» mit dem kleinen Mikrofon antippen. Danach erwarte ich eine laufende Aufnahme mit einer Uhr. Das graue «Nein» reicht mir als Zeichen, dass nichts umgewandelt wird; ein kurzes Wort «gewählt» daneben wäre mir lieber.
Bild 2: Überschrift «Aufnahme läuft», roter Punkt, «Mikrofon zeichnet auf», Zeit 00:01. Dieselben Sätze zum Entwurf. Die kleinen Balken sollen sich bewegen, wenn die Stimme ankommt. Wenn die Kollegin hereinkommt, tippe ich nicht den grossen dunkelroten Balken «Aufnahme beenden» (dunkles Viereck davor), sondern rechts das kleine weisse Quadrat mit zwei senkrechten Strichen. Ich erwarte eine Pause, die Zeit bleibt stehen, nichts wird gelöscht.
Bild 3: «Aufnahme pausiert», grauer Punkt, «Die Aufnahme ist unterbrochen.», Zeit noch 00:01. Danach der dunkelrote Balken «Fortsetzen» mit einem Dreieck. Ich diktiere weiter. Zum Schluss der weisse Balken «Aufnahme beenden». Ich erwarte, dass die Aufnahme dann liegt, nicht dass sie verschwindet.
Bild 4: Heller Kreis mit Haken, «Aufnahme gespeichert», Dauer 00:02, «Keine automatische Textumwandlung». Für mich wäre der Entwurf hier fertig, weil steht: «Noch nicht gesendet: kein Sekretariat hinterlegt» und «Sie finden den Entwurf am Computer unter «Aufnahmen».» Den dunkelroten Balken «Weitere Aufnahme starten» brauche ich nicht. Der Briefumschlag «Versand ans Sekretariat ausstehend» direkt unter dem Haken macht mich aber unsicher, ob ich doch noch etwas tun müsste.
Bild 5: Oben der dunkelrote Balken «Neue Aufnahme». Darunter «Meine offenen Aufnahmen», Donnerstag, 03.12.2026 um 18:13, ein Blatt «Bericht» und ein Brief «Sekretariat», dazu «Weiter aufnehmen» und «Senden». In der unteren Karte, neben einem Kreuz, «Dokument einer eigenen Aufnahme öffnen». Das ältere Schriftstück ist die Zeile «TEST Gespeichertes Dokument Donnerstag, 03.12.2026 · 18:12». Die würde ich antippen. Zurück zum Anfang: den Balken «Neue Aufnahme»; ich erwarte wieder Bild 1. Das Kreuz schliesst meiner Erwartung nach nur diese untere Karte, nicht die ganze Ansicht.
Bild 6: Dieselbe obere Leiste. In der Karte jetzt ein Pfeil nach links, Titel «TEST Gespeichertes Dokument», «Word-Dokument «Bericht»», Speicherzeit, «TESTDATEN–synthetischer Mustertext». Ich lese nur. Zurück erwarte ich über diesen Pfeil wieder Bild 5. «Word herunterladen» und «In OpenCloud speichern...» lasse ich unberührt.

2. CONFUSION:
Auf Bild 1 steht klar «Nichts wird gesendet». Auf Bild 4 steht gleichzeitig «Versand ans Sekretariat ausstehend» und «Noch nicht gesendet». Auf Bild 5 gibt es «Senden» und ein Briefzeichen «Sekretariat», obwohl kein Sekretariat hinterlegt ist. Ob «Nein» und «Bericht» wirklich gewählt sind oder nur grau aussehen, ist nicht mit einem Wort gesagt. «Weiter aufnehmen», «Weitere Aufnahme starten» und «Neue Aufnahme» klingen zu ähnlich. Der Pfeil oben links auf Bild 2, während die Uhr läuft, hat keinen Satz, was mit der Aufnahme geschieht.

3. UNKNOWN WORDS:
Bild 1: «ploudri.»
Bild 2: «Handmikrofon koppeln»
Bild 3: «Handmikrofon koppeln» (noch einmal, immer noch unklar)
Bild 6: «OpenCloud», «Vorlage Version 1», «p-psychologe»

4. UNSURE MOMENT:
Bild 4, direkt nach dem Haken. Ich sehe «Aufnahme gespeichert», darunter den Umschlag «Versand ans Sekretariat ausstehend» und erst weiter unten «Noch nicht gesendet». Ich wüsste nicht, ob ich noch tippen muss, ob etwas schon unterwegs ist, oder ob ich einfach aufhören darf.

5. FEARS:
«Senden» auf Bild 5 könnte den Bericht an ein Sekretariat schicken, obwohl keins hinterlegt ist. «Aufnahme beenden» könnte sich wie Löschen anfühlen, gerade nach einer Pause. Der Pfeil während der laufenden Aufnahme könnte die zwei Minuten wegwerfen. «In OpenCloud speichern...» und «Word herunterladen» könnten das Schriftstück aus der Klinik hinauslegen, ohne dass ich sehe, wohin.

6. BLOCKERS:
Der Widerspruch zwischen Entwurf und Versand, plus ein sichtbarer «Senden»-Knopf ohne klares Ziel. Dann höre ich auf. Lieber diktiere ich wie bisher, als dass ein Bericht über einen Patienten an die falsche Stelle geht.

7. PROPOSALS:
«Senden» ausblenden, solange kein Sekretariat hinterlegt ist. Auf der Speicherseite nur einen Satz, gross: «Entwurf gespeichert. Nichts wurde gesendet.» Das kleine Quadrat mit den zwei Strichen mit dem Wort «Pause» beschriften.

8. LAIEN:
Screen 1: 7/10. Screen 2: 8/10. Screen 3: 8/10. Screen 4: 5/10. Screen 5: 6/10. Screen 6: 7/10.

9. SCORE:
5/10, weil Pause und Fortsetzen für mich lesbar sind, der widersprüchliche Versandhinweis mich im Klinikalltag aber zu unsicher macht, um das täglich für Berichte zu brauchen.
