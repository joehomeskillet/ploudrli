# AWP-08 – Regression und Übergabe der Verwaltung

Getesteter Arbeitsstand: Branch `test/ns08-admin-regression` (Commit-Hash im Worktree-Report `.wp/REPORT.md`).
Lokale Flask-Anwendung mit synthetischer Datenbank und Chromium (`--no-sandbox`).

## NS-13 (in diesem Lauf mit erledigt)

| Änderung | Nachweis |
|---|---|
| Audit-Ansicht `diktiergeraete` prüft die echte Geräteseite (App-Typ P12 → Panel `devices`), nicht mehr `scripts/design/fixtures/diktiergeraete.html` | `npm run design:audit -- --views=diktiergeraete` → PASSED light/dark @ desktop-1440 |
| Altes Fixture entfernt | Datei gelöscht; einzigige Referenz war `audit.config.json` |
| Fachrechte ohne gestapelte Karten (DM-07): eingebettet `grants-ui--embedded`, allein stehend `cadm-card--zones`; Fieldsets durch Formularabschnitte ersetzt | Vitest `grants-ui.test.js`, `compose-users.test.js`; Browser `test_v8_grants_revoke.py`; Sichtprüfung `.wp/shots/fachrechte-*.png` |

## Registerzustände mit Beleg

| Seite | Zustand | Beobachtung |
|---|---|---|
| `devices` | `data` | Geräteliste mit synthetischen Zeilen; Design-Audit und `test_devices_admin.py` |
| `devices` | `no-results` | Suche ohne Treffer zeigt `device-filter-empty`; Filter zurücksetzen stellt die Liste wieder her |
| `devices` | `empty` | Leerzustand-Baustein in der gerenderten Vorlage (`AdminListState`) |
| `devices` | `access-denied` | Typist erreicht keine Bedienaktionen der Geräteliste (Sichtprüfung typist-Shot) |
| `devices` | `loading` | Ladestatus der Liste vor der Antwort |
| `devices` | `device-assignment-dirty` / `device-assignment-saved` | Zuordnung ändern und Dialog bestätigen in `test_devices_admin.py` |
| `devices` | `device-label-clean` | Bezeichnung-Dialog öffnen ohne Speichern |
| `users` | `empty` | Leere Kontenliste bleibt erreichbar |
| `users` | `grants-clean` / `grants-saved` / `grant-revoke-confirmed` | Fachrechte laden und Entziehen im Browser (`test_v8_grants_revoke.py`) |

Weitere Registerzustände bleiben `not_run`. Geplante Seiten bleiben `planned`, bis eigene Implementierungsnachweise vorliegen. `--phase implementation` ist deshalb weiterhin fehlgeschlagen (erwartet).

## Befehle und Ausgaben

```text
rtk npx vitest run tests/clinic/ui/grants-ui.test.js tests/clinic/ui/compose-users.test.js tests/clinic/ui/admin-templates-compile.test.js
 Test Files  3 passed (3)
      Tests  37 passed (37)

rtk npm run design:audit -- --views=diktiergeraete
PASSED  diktiergeraete@desktop-1440/light targets=3 issues=0
PASSED  diktiergeraete@desktop-1440/dark targets=3 issues=0
{"status": "passed", "expected": 2, "executed": 2, "passed": 2, "failed": 0, "blocked": 0, ...}

rtk venv/bin/python -m pytest tests/clinic/browser/test_devices_admin.py tests/clinic/browser/test_v8_grants_revoke.py -q -p no:cacheprovider --timeout=300
..                                                                       [100%]
2 passed in 23.88s
```

## Sichtprüfung

Aufnahmen in `.wp/shots/` (untracked): `fachrechte-*`, `diktiergeraete-*` bei 1440×900, 390×844 (100 % und 200 %), 320×640. Kein horizontaler Überlauf. Fachrechte eingebettet ohne zweite Aussenkarte. Schmale Viewports zeigen den bestehenden Desktop-Hinweis der Verwaltung. iPhone-Abnahme bleibt offen.
