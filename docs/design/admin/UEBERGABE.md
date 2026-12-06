# Übergabe Verwaltung (AWP-08 / NS-08, NS-13)

Stand: Arbeitspaket auf Branch `test/ns08-admin-regression` (Commit-Hash im Worktree-Report `.wp/REPORT.md`). Kein Push, kein Merge, kein Produktivdeploy durch dieses Paket.

## Was geliefert ist

1. **NS-13**
   - Design-Audit `diktiergeraete` prüft die echte Admin-Seite (App-Navigation über P12 → Panel `devices`).
   - Statisches Fixture `scripts/design/fixtures/diktiergeraete.html` entfernt.
   - Fachrechte folgen dem Kartenmuster (DM-07): eingebettet ohne zweite Umrandung, allein stehend als `cadm-card--zones`; umrandete Fieldsets durch Formularabschnitte ersetzt.
2. **AWP-08 Teilnachweis**
   - Evidenzdatei `evidence/AWP-08.md` mit Browser-, Vitest- und Design-Audit-Belegen.
   - Register: `devices` auf `implemented` mit belegten Zuständen; zusätzliche Fachrechte-Zustände auf `users` belegt.
   - Sichtprüfungsfotos unter `.wp/shots/` (lokal, untracked).

## Registerstand (ehrlich)

| Grösse | Wert |
|---|---|
| Quellseiten / Registerseiten | 22 / 22 |
| `implemented` | 9 (bisher 8 + `devices`) |
| `planned` | 13 |
| Zustände `passed` | 40 |
| Zustände `not_run` | 687 |
| `npm run design:admin -- --phase contract` | bestanden |
| `npm run design:admin -- --phase implementation` | **nicht bestanden** (geplante Seiten und `not_run`-Zustände) |

Die Bindung der Evidenzdateien an den getesteten Commit ist weiterhin Review-Pflicht (Gate prüft nur vorhandene nichtleere Dateien).

## Rollenprobe (kurz)

| Rolle | Beobachtung |
|---|---|
| admin | Alle Admin-Ziele der Shell erreichbar; Geräte und Fachrechte bedienbar |
| typist | Geräteliste ohne Bedienaktionen / keine Admin-Freigabe (Shot `diktiergeraete-typist-1440x900.png`) |
| lead / author | Bestehende Shell-Tests (`test_wp_v8_verwaltung_shell.py`: Withheld-Seiten, Teamseite) unverändert massgeblich; in diesem Paket nicht neu durch alle 22 Ziele gefahren |

Teamleitungs-Ansicht (`/group-management`): Fachrechte-Host lädt weiterhin `createGrantsComponent` (jetzt Kartenmuster ohne Fieldset-Rahmen).

## Offene Anschlüsse

- Alle `planned`-Seiten und die übrigen `not_run`-Zustände brauchen eigene commitbezogene Belege, bevor `--phase implementation` grün werden kann.
- Automatische Bindung Evidenz ↔ Git-Commit fehlt weiterhin.
- M-Prüfungen auf echtem iPhone bleiben offen; `backlog.json` nicht auf `passed` gesetzt.
- Bekannter Wackeltest `test_audit_log_coverage` (parallel) bleibt unangetastet.

## Nächster sinnvoller Schritt

Weitere AWP-Wellen: je Blueprint-Gruppe Zustände mit echten Browserläufen belegen und Register aktualisieren; erst dann `--phase implementation` erneut fahren.
