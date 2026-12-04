# Qualität der Spracherkennung messen

Das Hilfsprogramm `scripts/clinic_asr_benchmark.py` rechnet einen Testsatz lokal aus.
Es braucht weder Netz noch Datenbank und ändert nichts am laufenden Betrieb.
Das Ergebnis ist eine Rechnung zu genau diesem Testsatz, kein klinischer Nachweis und keine Freigabe.

```bash
python scripts/clinic_asr_benchmark.py --corpus testsatz.json --thresholds grenzwerte.json --ledger ergebnisse/
```

Echte Aufnahmen und Referenztexte bleiben auf den freigegebenen Systemen der Klinik.
Die Ergebnisdateien enthalten Zahlen, Prüfsummen und die Fall-Kennungen, aber keinen diktierten Text.
Verwenden Sie darum neutrale Fall-Kennungen ohne Namen.

## Testsatz

Das folgende Beispiel ist frei erfunden.

```json
{
  "cases": [
    {
      "case_id": "SYN-1",
      "language_group": "Standarddeutsch",
      "original_sha256": null,
      "duration_seconds": 120,
      "reference_text": "Patient nimmt kein Testmittel.",
      "raw_text": "Patient nimmt Testmittel.",
      "corrected_text": "Patient nimmt kein Testmittel.",
      "final_text": "Patient nimmt kein Testmittel.",
      "raw_critical_errors": ["negation"],
      "corrected_critical_errors": [],
      "final_critical_errors": [],
      "active_correction_seconds": 60,
      "baseline_active_seconds": 100,
      "queue_seconds": 5,
      "asr_seconds": 10,
      "interruption_seconds": 0
    }
  ]
}
```

- Eine leere Liste bei den kritischen Fehlern heisst «geprüft, nichts gefunden». `null` heisst «nicht geprüft».
- Erlaubte Fehlerarten: `substanz`, `dosis`, `einheit`, `verabreichung`, `negation`, `zahl_zeit`, `auslassung`, `hinzufuegung`.
- Ein fehlender oder fehlerhafter Wert zählt nie als 0. Die betroffene Messgrösse ist «unvollstaendig» und nennt den Fall.

## Grenzwerte

```json
{
  "version": 1,
  "approved_by": null,
  "approved_at": null,
  "required_language_groups": null,
  "raw_wer_max_by_group": null,
  "raw_critical_errors_max": null,
  "final_critical_errors_max": 0,
  "correction_seconds_per_audio_minute_max": null
}
```

Die echten Werte sind noch offen und werden fachlich beschlossen. Solange ein Wert oder die Freigabe
(`approved_by` und `approved_at` mit Zeitzone, zum Beispiel `2027-01-15T09:00:00+01:00`) fehlt,
gibt es kein «bestanden».

## Grenzwerte ändern

Jede Auswertung wird mit Zeitpunkt und Prüfsumme der Grenzwertdatei im Ergebnisordner abgelegt.

- Eine geänderte Datei mit gleicher Version wird abgewiesen.
- Eine neue, höhere Version muss nach dem letzten Ergebnis neu freigegeben werden.
- Bereits ausgewertete Fälle können mit der neuen Version nicht mehr bestehen. Dafür braucht es neue Fälle.
  Als bereits ausgewertet gilt ein Fall mit gleicher Kennung, gleicher Audio-Prüfsumme oder gleichem Referenztext.
- Ältere Versionen werden abgewiesen.

Verwenden Sie für eine Messreihe immer denselben Ergebnisordner, schützen und sichern Sie ihn.
Veränderte oder mitten heraus gelöschte Ergebnisse erkennt das Programm.
Das Löschen der neuesten Ergebnisse oder des ganzen Ordners erkennt es nicht.

## Rückgabewerte

| Wert | Bedeutung |
|---|---|
| 0 | bestanden |
| 1 | nicht bestanden |
| 2 | Eingabe nicht lesbar oder ungültig |
| 3 | abgewiesen (Grenzwerte oder Ergebnisordner) |
| 4 | unvollständig |
| 5 | Ergebnis konnte nicht gespeichert werden |

Die Wortfehlerrate vergleicht Wörter ohne Gross- und Kleinschreibung und ohne Satzzeichen
(Normalisierung `wer-norm-1`). Zahlen, Einheiten und Verneinungen bleiben erhalten.
Sie ersetzt die fachliche Beurteilung der kritischen Fehler nicht.
