# AWP-04 – Nachweis der Verwaltungslisten

Getesteter Implementierungscommit `ba94999094ace18646157575a96a9b5fba2bfa79`.
Lokale Flask-Anwendung mit synthetischer Datenbank und Chromium. Der Design-Audit hat alle acht Seiten bei 1440 × 900 im hellen und dunklen Theme geprüft.

| Registerseite | Beobachtung und Nachweis |
|---|---|
| `users` | Konten sichtbar, eigene Arbeitsansicht für die Anlage. Anlage liefert HTTP 201 und die Liste zeigt das neue Konto. Die Admin-Shell zeigt bei einem simulierten 403 keinen Konteninhalt. |
| `admin-pools` | Sekretariate und Mitglieder sichtbar. Ein neues Sekretariat erscheint nach der Anlage. Die Suche ohne Treffer zeigt einen eigenen Zustand, «Filter zurücksetzen» bringt die Zeilen zurück. |
| `authors` | Diktierende, Autorenpools und Sekretariatszuordnung sichtbar. Die Admin-Shell blendet das Ziel bei einem simulierten 403 aus und zeigt beim Direktaufruf die Zugriffsverweigerung. |
| `categories` | Leerer Bestand sichtbar. Name und noch nicht hinzugefügte Kategorie bleiben beim Verlassen und Zurückgehen erhalten. Enter fügt die Kategorie dem Entwurf hinzu. Nach dem Speichern erscheint die Gruppe. Die Suche ohne Treffer ist getrennt. |
| `columns` | Leerer Bestand sichtbar. Ein Integer-Feld wird angelegt und geöffnet. Die separate Darstellung des XML-Pfads bleibt nach Speichern und vollständigem Neuladen erhalten. |
| `vocabulary` | Leere persönliche Liste, Wortanlage, langer Umbruchtest und gefilterte Nulltreffer sind belegt. Enter löst die Suche aus, Rücksprung erhält sie. Bei einem simulierten HTTP 503 zeigt die Seite einen Ladefehler. Wiederholen nutzt dieselbe Suche. Das echte Backend weist eine doppelte Schreibweise ab und die Eingabe bleibt im Dialog. |
| `commands-templates` | Der leere Befehlsbestand ist im gerenderten Zustand erkennbar, während der Erstellweg erreichbar bleibt. |
| `asr-profiles` | Der laufende Browser-Test zeigt die leere und die konfigurierte Profilansicht. Aufnahmegerät und Speicherregel werden tatsächlich gespeichert und in einer zweiten Anmeldung wieder geladen. Der Server verweigert der unberechtigten Rolle den direkten Aufruf mit HTTP 403. |

## Befehle und Ausgaben

```text
rtk venv/bin/python -m pytest tests/clinic/browser/test_admin_lists_blueprint.py tests/clinic/browser/test_v8_vocabulary_pool_selector.py tests/clinic/browser/test_adm_plain_admin_accounts.py -q -p no:cacheprovider --timeout=300
......                                                                   [100%]
6 passed in 34.83s

rtk venv/bin/python -m pytest tests/clinic/test_wp_v8_verwaltung_shell.py -q -p no:cacheprovider --timeout=300 -k 'pools_authors_users or withheld_page or asr_settings_persist'
...                                                                      [100%]
3 passed, 11 deselected in 41.05s

rtk npm run design:audit -- --views=admin-liste-wortschatz,admin-liste-benutzer,admin-liste-sekretariate,admin-liste-diktierende,admin-liste-kategorien,admin-liste-spalten,admin-liste-ressourcen,admin-liste-sprachprofile
> venv/bin/python scripts/design/design_audit.py --views=admin-liste-wortschatz,admin-liste-benutzer,admin-liste-sekretariate,admin-liste-diktierende,admin-liste-kategorien,admin-liste-spalten,admin-liste-ressourcen,admin-liste-sprachprofile
PASSED  admin-liste-wortschatz@desktop-1440/light targets=12 issues=0
PASSED  admin-liste-wortschatz@desktop-1440/dark targets=12 issues=0
PASSED  admin-liste-benutzer@desktop-1440/light targets=24 issues=0
PASSED  admin-liste-benutzer@desktop-1440/dark targets=24 issues=0
PASSED  admin-liste-sekretariate@desktop-1440/light targets=5 issues=0
PASSED  admin-liste-sekretariate@desktop-1440/dark targets=5 issues=0
PASSED  admin-liste-diktierende@desktop-1440/light targets=12 issues=0
PASSED  admin-liste-diktierende@desktop-1440/dark targets=12 issues=0
PASSED  admin-liste-kategorien@desktop-1440/light targets=2 issues=0
PASSED  admin-liste-kategorien@desktop-1440/dark targets=2 issues=0
PASSED  admin-liste-spalten@desktop-1440/light targets=2 issues=0
PASSED  admin-liste-spalten@desktop-1440/dark targets=2 issues=0
PASSED  admin-liste-ressourcen@desktop-1440/light targets=7 issues=0
PASSED  admin-liste-ressourcen@desktop-1440/dark targets=7 issues=0
PASSED  admin-liste-sprachprofile@desktop-1440/light targets=10 issues=0
PASSED  admin-liste-sprachprofile@desktop-1440/dark targets=10 issues=0
{"status": "passed", "expected": 16, "executed": 16, "passed": 16, "failed": 0, "blocked": 0, "report": "/nvmetank1/projects/speakr/.claude/worktrees/awp-04/scripts/design/out/audit/audit-report.json"}
```

Die Sichtprüfung umfasst 40 Aufnahmen plus eine Aufnahme der per Scrollen erreichten Aktion bei 390 × 844 und 200 % Schriftgrösse. Sie liegen lokal in `.wp/shots/`. Die schmalen und Touch-Ansichten zeigen den vorhandenen Desktop-Hinweis. Das Register führt weitere Domänenzustände mit dem Status `not_run`. Eine Abnahme an einem physischen iPhone bleibt offen.
