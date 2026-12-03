# Persona panel: walkthrough - Eigene mobile Sprachnotiz

> Synthetic personas and synthetic staging data only. Suggestions for the owner, not decisions.

- model: grok-4.7 via http://127.0.0.1:8317/v1
- personas: arzt_ambulant
- screenshots: `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/arzt_ambulant/bild-01.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/arzt_ambulant/bild-02.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/arzt_ambulant/bild-03.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/arzt_ambulant/bild-04.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/arzt_ambulant/bild-05.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/arzt_ambulant/bild-06.png`
- usage: 3 calls (0 cached), 22441 in / 11455 out / 33896 total tokens (cap 27552), 175s
- ABORTED: token cap 27552 reached

Only one persona is in this panel: Dr. med. Daniel Wyss (arzt_ambulant), a clinician with limited technical comfort. Every finding affects 1/1, so rank follows his blockers, then fears, then confusion. Scores below are only the ones he gave. No other raters, so each screen “average” is his score.

## Top findings

1. **High — contradictory send status (blocker).** Persona: Dr. Wyss. Evidence: Screen 4 says both «Versand ans Sekretariat ausstehend» and «Noch nicht gesendet: kein Sekretariat hinterlegt.» He reads the first as a send already started. He would stop and dictate as before. Change: one sentence after save — Entwurf, nichts gesendet — and remove the second, conflicting line.
2. **High — «Senden» with no question and no recipient (blocker).** Persona: Dr. Wyss. Evidence: Screen 5 places «Senden» next to «Weiter aufnehmen» with no question; beside it only «Sekretariat», no name. Fear: it could send the report to some secretariat he cannot see. Change: «Senden» only after a confirm that names the secretariat.
3. **High — no path from the phone to his own draft (blocker).** Persona: Dr. Wyss. Evidence: After the checkmark he only sees «Weitere Aufnahme starten» and a back arrow whose destination he cannot see. He expects the draft under «Aufnahmen» on the computer and cannot find it on the phone. Change: add a bar «Entwurf ansehen» on the saved screen.
4. **High — delete risk never stated.** Persona: Dr. Wyss. Evidence: Fear that «Aufnahme beenden» or the unlabeled cross deletes something; “steht nirgends.” Change: label the cross, and state on those controls that the Aufnahme is kept.
5. **Medium — pause/end controls are icons only, and pause copy is stale.** Persona: Dr. Wyss. Evidence: He must guess the white box with two bars is pause and the white bar with a black square is end. On Screens 2 and 3 the sentence about the bars remains in pause “obwohl die Balken weg sind.” Change: write «Pause» and «Beenden» on the buttons; hide bar-instructions while paused.
6. **Medium — «In OpenCloud speichern...».** Persona: Dr. Wyss. Evidence: He fears this “könnte eine Kopie irgendwohin legen.” «OpenCloud» is an unknown word (Screen 6). Change: say where the file stays, in plain words (on this phone / under «Aufnahmen»); do not show «OpenCloud» alone.
7. **Low — Screen 5 list is hard to trust.** Persona: Dr. Wyss. Evidence: Date twice in one line; cross over «TEST Gespeichertes Dokument…» has no word; he taps the row, not the cross, expecting the content. Change: one date, label the cross, keep the row as the open action.
8. **Low — open Aufnahme may or may not survive «Neue Aufnahme».** Persona: Dr. Wyss. Evidence: Screen 6, “Ob die offene Aufnahme dann liegen bleibt, steht nicht da.” Change: one line on «Neue Aufnahme»: the open Aufnahme stays in the list, or it does not — whichever is true.

## Per-role highlights

Dr. med. Daniel Wyss (arzt_ambulant): Aufnahme, pause, and end are clear (Screens 2–3: 8/10), but after save he does not know if Bern already has the report or if he is about to send it; overall 4/10, and he would go back to dictating as before.

## Disagreements

None. Single persona.

## Laienverstaendlichkeit

| Screen | Average | Lowest-scoring persona | Words nobody understood |
| --- | --- | --- | --- |
| 1 | 7/10 | Dr. Wyss | «ploudri.» |
| 2 | 8/10 | Dr. Wyss | «ploudri.», «Handmikrofon koppeln» |
| 3 | 8/10 | Dr. Wyss | «ploudri.» |
| 4 | 4/10 | Dr. Wyss | «ploudri.» |
| 5 | 4/10 | Dr. Wyss | «ploudri.» |
| 6 | 6/10 | Dr. Wyss | «ploudri.», «p-arzt-ambulant», «Vorlage Version 1», «OpenCloud» |

## Unknown words

Counts are screen mentions he listed. Replacements are suggested plain labels, not his wording.

| Word | Count | Plain-language replacement |
| --- | --- | --- |
| «ploudri.» | 6 (Screens 1–6) | Drop the name, or gloss it once as the Sprachnotiz app |
| «Handmikrofon koppeln» | 1 (Screen 2) | «Weiteres Mikrofon verbinden» |
| «p-arzt-ambulant» | 1 (Screen 6) | Hide the code |
| «Vorlage Version 1» | 1 (Screen 6) | «Mustertext» |
| «OpenCloud» | 1 (Screen 6; also in Fears) | «Auf diesem Handy speichern» and name the place («Aufnahmen») |

## Fears

- «Senden» on Screen 5 could send the report to some secretariat without him seeing the recipient.
- «Versand ans Sekretariat ausstehend» sounds like a send already started.
- «In OpenCloud speichern...» could put a copy somewhere else.
- Nowhere does it say whether «Aufnahme beenden» or the cross deletes anything.

## Unsure moments

- Screen 4, right after the checkmark: only «Weitere Aufnahme starten» and the top arrow. He does not know where the Aufnahme just saved is on the phone, or whether anything is already going to a secretariat.
- Screen 6 (walkthrough): tapping «Neue Aufnahme» does not say whether the open Aufnahme remains.

---
## Raw persona output

### Dr. med. Daniel Wyss (arzt_ambulant)

Ich sehe sechs Momentaufnahmen, ich kann nichts antippen. Keine Freigabe.

1. WALKTHROUGH
Screen 1: «Bericht» ist schon dunkel umrandet, das nehme ich fuer den kurzen Bericht. Die drei anderen Kacheln haben ein Schloss und «wird nicht gesendet», die lasse ich. Darunter «Sie diktieren allein.» Bei «Automatisch in Text umwandeln?» ist «Nein» grau, «Ja» weiss. Ich lasse «Nein»: ich will nur diktieren, nicht dass der Klinikserver mir einen Text macht. Dann ein Tipp auf den breiten weinroten Balken «Aufnahme starten». Danach erwarte ich eine laufende Zeit.
Screen 2: «Aufnahme laeuft», roter Punkt, «Mikrofon zeichnet auf», «00:01», ein paar kurze Balken. Die Kollegin: ich tippe den kleinen weissen Kasten rechts neben «Aufnahme beenden», zwei senkrechte Striche. Nicht den weinroten Balken. Ich erwarte Pause, die Zeit bleibt stehen.
Screen 3: «Aufnahme pausiert», grauer Punkt, «Die Aufnahme ist unterbrochen.», Zeit noch «00:01», Balken nur noch gestrichelt. Nach dem Gespraech der weinrote Balken «Fortsetzen» mit Dreieck. Zum Schluss der weisse Balken «Aufnahme beenden» mit schwarzem Viereck. Ich erwarte: gespeichert, nichts weg.
Screen 4: Grosser Haken, «Aufnahme gespeichert», «Dauer 00:02». Damit waere der Bericht fuer mich fertig. Ich lese aber auch «Versand ans Sekretariat ausstehend» und gleich danach «Noch nicht gesendet». Den weinroten Balken «Weitere Aufnahme starten» tippe ich nicht. Zurueck nur der Pfeil oben links; wohin, sehe ich nicht. Der Entwurf soll am Computer unter «Aufnahmen» liegen, auf dem Handy sehe ich ihn hier nicht.
Screen 5: Oben «Neue Aufnahme». Darunter die offene Aufnahme, «Weiter aufnehmen» und «Senden». «Senden» fasse ich nicht an. Fuer das fruehere Schriftstueck tippe ich die Zeile «TEST Gespeichertes Dokument…», nicht das Kreuz darueber, das hat kein Wort. Ich erwarte den Inhalt.
Screen 6: Titel «TEST Gespeichertes Dokument», darunter der Mustertext. Zurueck zur Liste: Pfeil links in dieser Karte. Zum Anfang: oben «Neue Aufnahme». Ob die offene Aufnahme dann liegen bleibt, steht nicht da.

2. CONFUSION
Screen 4 sagt gleichzeitig «Versand ans Sekretariat ausstehend» und «Noch nicht gesendet: kein Sekretariat hinterlegt.» Das gibt's doch nicht. Auf Screen 2 und 3 steht der Satz zu den Balken auch in der Pause, obwohl die Balken weg sind. Auf Screen 5 steht das Datum zweimal in einer Zeile, daneben nur «Sekretariat» ohne Namen, und «Senden» direkt neben «Weiter aufnehmen», ohne Frage. Das Kreuz hat keine Beschriftung.

3. UNKNOWN WORDS
Screen 1: «ploudri.»
Screen 2: «ploudri.», «Handmikrofon koppeln»
Screen 3: «ploudri.»
Screen 4: «ploudri.»
Screen 5: «ploudri.»
Screen 6: «ploudri.», «p-arzt-ambulant», «Vorlage Version 1», «OpenCloud»

4. UNSURE MOMENT
Screen 4, direkt nach dem Haken. Ich sehe nur «Weitere Aufnahme starten» und den Pfeil oben. Ich wuesste nicht, wo die eben gespeicherte Aufnahme auf dem Handy liegt, und ob schon etwas an ein Sekretariat geht.

5. FEARS
«Senden» auf Screen 5 koennte den Bericht an irgendein Sekretariat schicken, ohne dass ich den Empfaenger sehe. «Versand ans Sekretariat ausstehend» klingt wie ein bereits angestossener Versand. «In OpenCloud speichern...» koennte eine Kopie irgendwohin legen. Ob «Aufnahme beenden» oder das Kreuz etwas loescht, steht nirgends.

6. BLOCKERS
Zwei Saetze, die sich widersprechen, kein Weg vom Handy zum eigenen Entwurf, und «Senden» ohne Nachfrage. Dann hoere ich auf und diktiere wie bisher.

7. PROPOSALS
Nach dem Speichern ein Satz: Entwurf, nichts gesendet, plus ein Balken «Entwurf ansehen». «Senden» erst nach einer Frage mit dem Namen des Sekretariats. Auf Screen 2 und 3 die Worte «Pause» und «Beenden» auf die Knoepfe schreiben, nicht nur Striche und ein Viereck.

8. LAIEN
Screen 1: 7/10. Screen 2: 8/10. Screen 3: 8/10. Screen 4: 4/10. Screen 5: 4/10. Screen 6: 6/10.

9. SCORE
4/10. Der Ablauf Aufnahme, Pause, Ende ist klar, aber ich wuesste zwischen zwei Konsultationen nicht, ob Bern den Bericht hat oder ob ich ihn gerade verschicke.
