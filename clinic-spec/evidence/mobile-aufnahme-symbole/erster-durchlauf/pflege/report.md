# Persona panel: walkthrough - Eigene mobile Sprachnotiz

> Synthetic personas and synthetic staging data only. Suggestions for the owner, not decisions.

- model: grok-4.7 via http://127.0.0.1:8317/v1
- personas: pflege
- screenshots: `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/pflege/bild-01.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/pflege/bild-02.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/pflege/bild-03.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/pflege/bild-04.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/pflege/bild-05.png`, `/tmp/ploudrli-mobile-icon-panel-20261203/captures-final/pflege/bild-06.png`
- usage: 3 calls (0 cached), 22266 in / 8182 out / 30448 total tokens (cap 28000), 120s
- ABORTED: token cap 28000 reached

## Top findings

Only Nadine Roth (Pflege, limited technical experience) is in this panel. Severity is weighted by her blockers and by that limited experience. Affected count is 1 throughout. Scores are only those she gave.

1. **Critical · Nadine Roth · contradictory send state.** Evidence: screen 1 says locked tiles are «Nur für mich · wird nicht gesendet» and she leaves «Nein» on «Automatisch in Text umwandeln?»; screen 4 then says «Versand ans Sekretariat ausstehend» and «Noch nicht gesendet: kein Sekretariat hinterlegt.»; screen 5 still shows «Sekretariat» and «Senden». She would stop without one safe sentence that nothing goes out. **Change:** hide or grey «Senden» while «kein Sekretariat hinterlegt» is true, and show one sentence only (nothing is sent).

2. **High · Nadine Roth · no path from the save screen to the draft.** Evidence: after the green check she sees only «Weitere Aufnahme starten» and an unlabeled back arrow; she will not start a second dictation and does not know where the arrow goes. **Change:** on the save screen add «Entwurf ansehen», and label the back arrow «Zu meinen Aufnahmen».

3. **High · Nadine Roth · «Senden» fear.** Evidence: she fears the report goes to a secretariat that is not set, or to the wrong place. Same screens as finding 1. **Change:** same as finding 1; do not offer send until a secretariat exists.

4. **Medium · Nadine Roth · X may delete.** Evidence: on screen 5 she cannot tell whether X only closes the card. **Change:** label or confirm that X only collapses the card and deletes nothing.

5. **Medium · Nadine Roth · pause vs end.** Evidence: she expects the two-bar control to pause, not end; on the paused screen she fears tapping «Aufnahme beenden» instead of «Fortsetzen». Pause/resume itself was clear (screens 2–3, 8/10). **Change:** keep «Fortsetzen» primary and move «Aufnahme beenden» away from it so a miss-tap cannot end the note.

6. **Low · Nadine Roth · instruction with no action.** Evidence: «Sie diktieren allein.» does not say what to do; she also finds no phone control named for the draft «am Computer unter Aufnahmen». **Change:** replace that line with the next tap (start, or open this recording), and do not promise a desktop «Aufnahmen» place the phone does not show.

## Per-role highlights

Nadine Roth (Pflege): start, pause, and end are clear, but conflicting send copy plus no way to open the saved draft would make her stop on a late shift (overall 5/10; no technical sign-off).

## Disagreements

None. One persona only; nothing to weigh against her statements.

## Laienverstaendlichkeit

Averages equal her scores (n=1). Lowest-scoring persona is Nadine Roth on every row.

- Screen 1: 6/10 · Nadine Roth · not understood: «Klinikserver» ( «Spracherkennung» only roughly; «Sekretariat» known).
- Screen 2: 8/10 · Nadine Roth · not understood: «Handmikrofon koppeln»; «Aufnahmeeinstellungen» unclear.
- Screen 3: 8/10 · Nadine Roth · no unknown words stated.
- Screen 4: 5/10 · Nadine Roth · «Versand» clashes with «noch nicht gesendet»; lowest screen.
- Screen 5: 6/10 · Nadine Roth · no new unknown words; «Senden» / «Sekretariat» are the fear, not unknown terms.
- Screen 6: 7/10 · Nadine Roth · not understood: «OpenCloud», «p-pflege», «Vorlage Version 1» («Word-Dokument» only roughly).

## Unknown words

Counts are personas who did not understand the term (max 1).

- «Klinikserver» · 1 · plain: the clinic’s computer that stores the note.
- «Handmikrofon koppeln» · 1 · plain: connect a handheld microphone.
- «Aufnahmeeinstellungen» · 1 · plain: settings for this recording.
- «OpenCloud» · 1 · plain: online folder (she fears it stores the note somewhere else).
- «p-pflege» · 1 · plain: her care folder or account name — say whose folder it is.
- «Vorlage Version 1» · 1 · plain: form template, first version.
- Rough only, not counted as unknown: «Spracherkennung», «Word-Dokument». Known: «Sekretariat».

## Fears

- «Senden» sends the report with no secretariat set, or to the wrong place.
- «In OpenCloud speichern...» puts it somewhere else.
- X on screen 5 might delete, not only close.
- During pause, «Aufnahme beenden» is easy to hit instead of «Fortsetzen».

## Unsure moments

Screen 4, right after the checkmark: «Aufnahme gespeichert» and only «Weitere Aufnahme starten». She does not know where to open the draft or the list without starting a new recording. The top back arrow’s destination is only a guess; on screen 6 that top arrow is missing, and she expects the in-card back arrow to return to the list.

---
## Raw persona output

### Nadine Roth (pflege)

Ich sehe sechs Handybilder von ploudri. Ich tippe nichts an, ich sage nur, was ich tun würde.

1. WALKTHROUGH:
Bild 1: Oben «Neue Aufnahme». «Bericht» ist schon dunkel umrandet. Die anderen drei Kacheln haben ein Schloss und «Nur für mich · wird nicht gesendet». Das lasse ich so. Bei «Automatisch in Text umwandeln?» ist «Nein» grau. Das lasse ich auch, ich will nur kurz diktieren. Ich tippe den grossen weinroten Balken «Aufnahme starten» und erwarte, dass es läuft.
Bild 2: «Aufnahme läuft», roter Punkt, 00:01. Die Kollegin kommt. Ich tippe rechts neben «Aufnahme beenden» das kleine Quadrat mit den zwei Strichen. Ich erwarte Pause, nicht das Ende.
Bild 3: «Aufnahme pausiert». «Fortsetzen» ist gross und weinrot, darunter weiss «Aufnahme beenden». Nach dem Gespräch tippe ich «Fortsetzen» und erwarte wieder «Aufnahme läuft». Wenn der kurze Bericht fertig ist, tippe ich «Aufnahme beenden».
Bild 4: Grüner Haken, «Aufnahme gespeichert», Dauer 00:02. Daran sehe ich: die Aufnahme ist zu Ende. «Weitere Aufnahme starten» tippe ich nicht, ich will kein zweites Diktat. Zurück sehe ich nur den Pfeil oben links. Wohin der führt, steht nicht da.
Bild 5: Oben der weinrote Balken «Neue Aufnahme». Darunter meine offene Aufnahme, Donnerstag, 03.12.2026 um 18:12, mit «Weiter aufnehmen» und «Senden». Für das frühere Schriftstück tippe ich in der unteren Karte «TEST Gespeichertes Dokument».
Bild 6: Titel «TEST Gespeichertes Dokument», Text «TESTDATEN–synthetischer Mustertext». Zurück tippe ich den Pfeil links in der Karte und erwarte wieder die Liste von Bild 5. Zum Anfang käme ich danach über «Neue Aufnahme». Der Pfeil ganz oben fehlt hier. Ob der auf Bild 4 zum Anfang führt, ist nur eine Vermutung.

2. CONFUSION: Auf Bild 4 steht «Versand ans Sekretariat ausstehend» und gleich darunter «Noch nicht gesendet: kein Sekretariat hinterlegt.» Auf Bild 1 hiess es schon, nichts werde gesendet. Auf Bild 5 steht bei derselben Aufnahme trotzdem «Sekretariat» und «Senden». Ich weiss nicht, ob das schon rausgeht. «Sie diktieren allein.» auf Bild 1 sagt mir nicht, was ich tun soll. Der Entwurf soll «am Computer unter Aufnahmen» liegen. Auf dem Handy sehe ich keinen Knopf mit diesem Namen.

3. UNKNOWN WORDS:
Bild 1: «Klinikserver». «Spracherkennung» verstehe ich ungefähr, «Sekretariat» kenne ich.
Bild 2: «Handmikrofon koppeln». «Aufnahmeeinstellungen» ist mir unklar, was dahinter liegt.
Bild 4: «Versand ans Sekretariat ausstehend» – das Wort Versand zusammen mit «noch nicht gesendet» passt für mich nicht.
Bild 6: «OpenCloud», «p-pflege», «Vorlage Version 1». «Word-Dokument» kenne ich nur ungefähr.

4. UNSURE MOMENT: Bild 4, direkt nach dem Haken. Ich sehe «Aufnahme gespeichert» und nur «Weitere Aufnahme starten». Ich wüsste nicht, wo ich tippe, um den Entwurf anzusehen oder zur Liste zu kommen, ohne eine neue Aufnahme zu beginnen.

5. FEARS: «Senden» auf Bild 5. Ich fürchte, der Bericht geht an ein Sekretariat, obwohl keins hinterlegt ist, oder an die falsche Stelle. «In OpenCloud speichern...» könnte ihn woanders ablegen. Das X auf Bild 5 könnte die Karte nur schliessen – ob etwas gelöscht wird, sehe ich nicht. «Aufnahme beenden» während der Pause könnte ich aus Versehen statt «Fortsetzen» treffen.

6. BLOCKERS: Der Widerspruch zwischen «nichts wird gesendet», «Versand ausstehend» und dem Knopf «Senden». Kein klarer Weg vom Speicherbild zum Entwurf. Ohne einen sicheren Satz, dass nichts rausgeht, würde ich aufhören.

7. PROPOSALS:
- Auf dem Speicherbild einen Knopf «Entwurf ansehen», nicht nur «Weitere Aufnahme starten».
- «Senden» ausblenden oder grau machen, solange «kein Sekretariat hinterlegt» sichtbar ist. Ein Satz, nicht zwei, die sich widersprechen.
- Den Zurück-Pfeil beschriften, etwa «Zu meinen Aufnahmen», und schreiben, dass das X nur zuklappt und nichts löscht.

8. LAIEN: Screen 1: 6/10. Screen 2: 8/10. Screen 3: 8/10. Screen 4: 5/10. Screen 5: 6/10. Screen 6: 7/10.

9. SCORE: 5/10. Start, Pause und Ende sind klar, aber der unklare Versand und der fehlende Weg zum Entwurf würden mich in der Spätschicht zögern lassen. Keine technische Freigabe.
