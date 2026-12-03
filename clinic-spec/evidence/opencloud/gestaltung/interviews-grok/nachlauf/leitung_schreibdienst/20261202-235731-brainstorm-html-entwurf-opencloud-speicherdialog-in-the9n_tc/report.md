# Persona panel: brainstorm - HTML-Entwurf OpenCloud-Speicherdialog in Ploudrli – zwölf Rollen wählen ihren eigenen Ablageort

> Synthetic personas and synthetic staging data only. Suggestions for the owner, not decisions.

- model: grok-4.7 via http://127.0.0.1:8317/v1
- personas: leitung_schreibdienst
- usage: 2 calls (0 cached), 11890 in / 4942 out / 16832 total tokens (cap 15000), 84s
- ABORTED: token cap 15000 reached

Only one persona statement is in evidence (Petra Zimmermann). Ranking is by her stated priority and harm, each × 1 supporter. No scores. Non-technical secretarial use is weighted up: labels, visibility, and a definite saved/not-saved state outrank format sophistication.

## Top findings
1. **Split local Word download from OpenCloud save.** Severity: Must. Personas: Petra Zimmermann (1). Evidence: «Word herunterladen» and «In OpenCloud speichern…» must stay distinct, each with one line — «auf diesen Computer» vs «in die gewählte Ablage» — or an Austrittsbericht lands private instead of with the team, or the reverse. Proposed change: two separate actions with those destination sentences.
2. **Show path, filename, format, and write vs read before save; do not auto-pick.** Severity: Must. Personas: Petra (1). Evidence: «00142» and neighbour folder «142» are different cases; «Schreiben erlaubt» or «nur lesen» must stay visible; «was nicht sichtbar ist, kann ich nicht führen». Proposed change: a pre-save summary of path, name, format, and permission, with location left unselected.
3. **Always state the outcome, including double-click, interruption, and same name.** Severity: Must. Personas: Petra (1). Evidence: «Gespeichert» or «Nicht gespeichert, bitte prüfen»; same name must ask, not overwrite quietly; an uncertain status is an open deadline. Proposed change: one of those two results every time, and a confirm step before overwrite.
4. **A read-only folder looks writable.** Severity: risk that defeats finding 2. Personas: Petra (1). Evidence: a Leserecht folder opens, looks savable, and does not save. Proposed change: show «nur lesen» before save and do not treat that folder as a successful write.
5. **Personal, clinic, team, and a shared foreign folder look the same.** Severity: risk of the wrong copy. Personas: Petra (1). Evidence: without «Persönlich / Team Hauptklinik / nur lesen» the file lands in the wrong place. Proposed change: those labels on every location.
6. **Default to Word; warn on Markdown.** Severity: Should. Personas: Petra (1). Evidence: Word (.docx) as Vorgabe; Markdown only with «nicht für Hausarzt oder Versicherung»; GP, insurer, and Gutachten use Word; she would not touch «Markdown». Proposed change: .docx as the offered default; if Markdown appears, show that warning.
7. **Do not say «Vault».** Severity: stumbling block. Personas: Petra (1). Evidence: she expects «Ablage». Proposed change: label the place «Ablage».

## Per-role highlights
Petra Zimmermann (leitung_schreibdienst): separate «auf diesen Computer» from «in die gewählte Ablage», keep path, name, format, and «Schreiben erlaubt» / «nur lesen» visible, and always end with «Gespeichert» or «Nicht gespeichert, bitte prüfen».

## Disagreements
No cross-role disagreements: only this statement was provided. Internal tension: nothing may be chosen automatically, yet Word (.docx) should be the Vorgabe. Treat the Word default as her stated Should exception; leave location, path, and permission unselected.

---
## Raw persona output

### Petra Zimmermann (leitung_schreibdienst)

Aus der Leitung Schreibdienst, vier Anforderungen.

1. Muss — «Word herunterladen» und «In OpenCloud speichern…» deutlich trennen, je mit einem Satz: «auf diesen Computer» beziehungsweise «in die gewählte Ablage». Grund: Sonst liegt ein Austrittsbericht privat statt im Team, oder umgekehrt.
2. Muss — Vor dem Speichern Pfad, Dateiname, Format und «Schreiben erlaubt» oder «nur lesen» sichtbar halten; nichts automatisch wählen. Grund: 00142 und der Nachbarordner 142 sind zwei Fälle, und was nicht sichtbar ist, kann ich nicht führen.
3. Muss — Nach Speichern klar «Gespeichert» oder «Nicht gespeichert, bitte prüfen», auch bei Doppelklick, Unterbruch oder gleichem Namen; gleicher Name fragt nach, statt still zu überschreiben. Grund: Ein ungewisser Status ist für uns eine offene Frist.
4. Soll — Word (.docx) als Vorgabe, Markdown nur mit dem Hinweis «nicht für Hausarzt oder Versicherung». Grund: GP, Kasse und Gutachten arbeiten mit Word; «Markdown» würde ich nicht antasten.

Zwei Risiken: Ein Ordner nur mit Leserecht lässt sich öffnen und wirkt beschreibbar, speichert aber nicht. Persönliche Ablage, Klinik, Teams und ein freigegebener fremder Ordner sehen gleich aus; ohne die Beschriftung «Persönlich / Team Hauptklinik / nur lesen» landet die Kopie am falschen Ort. Stolperstein: das Wort «Vault» — ich erwarte «Ablage».
