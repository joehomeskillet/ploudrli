# UX-HANDY-A3 — Vergleich Vorlage / Transkript / Zusammenfassung

Synthetische Diktate, keine Patientendaten. M6 auf echtem iPhone bleibt offen.

## Fachentscheid Leeranzeige

Owner 04.12.2026 / CC-05e / DD-17: leere Rubriken als «In der Quelle nicht genannt»; kein eigener Zustand «kurze Quelle».

Die Anzeige falten leere Rubrikmarker nur für die Darstellung. Gespeicherte Zusammenfassung, Transkriptrevision, Audio und Dokumentdownload bleiben unverändert.

## Fälle

### empty

- wirksame Vorlage: gelieferte Sitzungsvorlage (`SUMMARY_TEMPLATES['sitzung']`), lässt unbelegte Abschnitte weg; SHA-256 `e616a725db2130f7f2341046a96a7f22e20a13c6a6a5327c7287f80dd8f7de1e`
- Transkriptrevision SHA-256 `3d020ff17ba161ed7f4364ebd3748b1aac9cfae60bbaf6e820afeb75cdd057f2`
- gespeicherte Zusammenfassung SHA-256 `6d671699225f383f8c30baeffd02f3ea397986fb3f5296e8da8c1691ce74bab9` (alle Rubriken «Nicht genannt»)
- Vorlage und Transkript stehen im Zusammenfassungs-Prompt; Anzeige-Sätze stehen nicht im Speicher

### partial

- wirksame Vorlage SHA-256 wie oben
- Transkriptrevision SHA-256 `df74ad3fdc435007a4143b20b56455babf665e4624d78446b6f281c472edca81`
- gespeicherte Zusammenfassung SHA-256 `ec6679edb003c996bd76f35a793b6de20529602457da90cad57f9deb6b8e967f`
- sichtbar erhalten im Speicher: Alkoholentzug, keine Suizidgedanken, unklar, fraglich
- Anzeige (Vitest): Verneinung und Unsicherheit bleiben; leere Rubriken werden zu «In der Quelle nicht genannt: …»

### long

- Transkriptrevision SHA-256 `ba9c8de15b2024f6f0a08a9a3f793db51860534cd88b180c08c7ecde99245e00`
- gespeicherte Zusammenfassung SHA-256 `ac4c6a874be9e67704074d702ac09404f887c07c9e98213282745eb9be35e944`
- langer Rubriktext bleibt vollständig; leere Rubriken werden nur in der Anzeige zusammengefasst

### empty_with_central_nicht_genannt_template

- wirksame zentrale Vorlage SHA-256 `9f97abf909eaed8ed17059e13baeaee2dc8067bf75be7e790fceccfe8b1b45c0`
- verlangt «Nicht genannt» für unbelegte Rubriken; Speicher und Word-Download behalten die Marker; Anzeige bleibt getrennt

## Tests

- `tests/clinic/test_ux_handy_a3_compare.py` — Vergleich Vorlage / Transkriptrevision / Zusammenfassung
- `static/js/clinic/dictation-summary-ui.test.js` — Anzeige: leer, teilweise, lang, Verneinung, Unsicherheit
- `tests/clinic/test_summary_placeholder_storage.py` — Speicher und Word-Download

## Offen

- M6 auf echtem iPhone (gemeinsam mit UX-HANDY-A4)
