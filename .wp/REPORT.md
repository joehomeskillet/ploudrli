# SB-03 · Private Aufnahmen lesen und herunterladen

Worktree `/nvmetank1/projects/speakr/.claude/worktrees/sb-03`  
Branch `clinic/sb-03-private-readonly`  
Basis `fork/dev` bei `d0f58613b55a6c95472016890477522185dc1426` mit SB-01

## Umsetzung

- Sitzung, Patientengespräch und Persönliche Notizen öffnen nach der Aufnahme am Desktop und Tablet sowie aus «Aufnahmen» in derselben schreibgeschützten Ansicht. Das Telefon erreicht sie über die eigenen Aufnahmen. Die Ansicht prüft Typ und Autorschaft am Server, bevor sie Audio oder Transkript abruft.
- Die Ansicht zeigt Titel, Aufnahmeart mit Piktogramm, «Nur für mich», Zeitpunkt, Dauer, Audioplayer und den auswählbaren Text. Sie lädt während ausstehender oder laufender Spracherkennung nach. «Text jetzt erstellen» verwendet die vorhandene Neuverarbeitung und gibt die dafür erforderliche Bearbeitungssperre anschliessend frei.
- «Text herunterladen» erstellt eine lokale UTF-8-Datei mit dem Dateinamen `<Art> <TT.MM.JJJJ HH-MM>.txt`. Die serverseitigen Ausgaben verweigern private Aufnahmen. Der bestehende Detailendpunkt liefert den Titel eigener privater Aufnahmen. Der bestehende Status unterscheidet bei ihnen eine leere Warteschlange von einem tatsächlich wartenden Auftrag.
- Ein Bericht öffnet über den bestehenden Editorpfad und behält das Versandziel Sekretariat. Die beiden Recorder-Dateien brauchten keine Routing-Änderung. Der bestehende Telefon-Hinweis nach dem Speichern einer privaten Aufnahme verweist weiterhin auf den Computer.

## Prüfnachweise

Alle folgenden Aufrufe endeten mit Exitcode 0 und leerer Ausgabe.

```text
rtk node --check static/js/app.modular.js
rtk node --check static/js/clinic/compose-correction.js
rtk node --check static/js/clinic/private-recording-view.js
rtk node --check static/js/clinic/recorder-only.js
rtk node --check static/js/clinic/recordings-ui.js
rtk node --check static/js/clinic/repeat-transcription-ui.js
rtk node --check tests/clinic/ui/compose-correction.test.js
rtk node --check tests/clinic/ui/par-open-dispatch.test.js
rtk node --check tests/clinic/ui/recorder-only.test.js
```

`rtk npx vitest run tests/clinic/ui` endete in beiden Läufen mit Exitcode 1. Die neuen Prüfungen für Routing, Autorschaft, Transkriptionsauftrag, automatische Aktualisierung und UTF-8-Download bestanden. Zwei Suiten fanden die bereitgestellte Vue-Datei nicht. Drei vorhandene Assertions scheiterten bereits vor der Implementierung am selben Befund.

Erster Lauf, wörtlicher Auszug. Vollständige Ausgabe unter `/tmp/ploudrli-sb-03-ui-first.log`.

```text
 Test Files  5 failed | 140 passed (145)
      Tests  3 failed | 2004 passed (2007)
```

Identische Wiederholung, wörtlicher Auszug. Vollständige Ausgabe unter `/tmp/ploudrli-sb-03-ui.log`.

```text
 Test Files  5 failed | 140 passed (145)
      Tests  3 failed | 2004 passed (2007)
```

Wörtliche Auszüge der in beiden Läufen reproduzierten Fehler.

```text
 FAIL  tests/clinic/ui/session-transport-ui.test.js [ tests/clinic/ui/session-transport-ui.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/sb-03/static/vendor/js/vue.global.js'
 FAIL  tests/clinic/ui/worklist-load-states.test.js [ tests/clinic/ui/worklist-load-states.test.js ]
Error: ENOENT: no such file or directory, open '/nvmetank1/projects/speakr/.claude/worktrees/sb-03/static/vendor/js/vue.global.js'
 FAIL  tests/clinic/ui/par-open-dispatch.test.js > PAR-WF-001 open dispatch > marks the player and the editor on the correction view and wires the shell
     76|         expect(app).toContain("currentView.value = 'clinic-detail'");
 FAIL  tests/clinic/ui/par-open-lease.test.js > PAR-WF-007 edit lease lifecycle > acquires on writable open, excludes another writer, and saves before releasing and closing
AssertionError: expected 1 to be null
 FAIL  tests/clinic/ui/recorder-phases-ui.test.js > recorder phases > uploads the successfully started type across retries without changing VOX options
-       "recording_type": "sitzung",
+       "recordingType": "sitzung",
```

Der Brief begrenzt die Prüfungen auf JavaScript-Syntax und den Clinic-UI-Lauf. Paketinstallation, CSS-Build, Python-Gates, Spec-Verifier, vollständiges `npm test`, OCR, Persona-Panel sowie Browser- und Staging-Prüfungen wurden nicht ausgeführt.

WP-REPORT: BLOCKED — Clinic-UI-Gate reproduziert fünf vorhandene Fehler
