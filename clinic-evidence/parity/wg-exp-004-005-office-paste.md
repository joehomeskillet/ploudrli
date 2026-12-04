# Laborprotokoll WG-WP-04 — Einfügen an der Textmarke (WG-EXP-004, WG-EXP-005)

Ergänzende Ziel-Evidenz für die Webalternative «Mit Formatierung kopieren», danach selbst einfügen. Kein Paritätsnachweis und keine 1:1-Behauptung.

| Prüfung | Status |
| --- | --- |
| BT-EXP-004 | `not_run` (unverändert) |
| BT-EXP-005 | `not_run` (unverändert) |
| WG-EXP-004, WG-EXP-005 | offen, unverändert |
| Microsoft Word | `not_run` |
| LibreOffice Writer | ausgeführt, siehe unten |

Katalogdateien (`parity-matrix.json`, `web-parity-gaps.json`, `backlog.json`, `acceptance.json`) sind nicht geändert. Dieser Beleg ergänzt nur die Ziel-Evidenz.

## Was geprüft wurde

Synthetische Fassung, erzeugt mit `to_html` aus `src/clinic/rich_text_doc.py`. Das ist dieselbe HTML-Form, die «Mit Formatierung kopieren» als `text/html` auf die Zwischenablage legt. Kein Patiententext.

```html
<h1>Synthetische Überschrift</h1><p>Ein <strong>fetter</strong> Satz im Absatz.</p><ul><li>Erster Listenpunkt</li><li>Zweiter Listenpunkt</li></ul><p>Weiterer Absatz nach der Liste.</p>
```

Vorlage mit Kopfzeile «Synthetische Kopfzeile Labor», Fusszeile «Synthetische Fusszeile Labor», Punkt-Textmarke `DIKTAT_TEXT` zwischen «Text vor der Marke.» und «Text nach der Marke.»

| Datei | SHA-256 |
| --- | --- |
| `wg-exp-004-005-office-paste/template.odt` | `5852819361cd9d21d91c45be27b8e5c38626d01b806163b92e8164d7a42f1ce4` |
| `wg-exp-004-005-office-paste/template.docx` | `1d47c514532ebea6e9a8950d03a96cbd9abdbbfb4a6ce56e530025a68e4bfa53` |
| `wg-exp-004-005-office-paste/paste-fragment.html` | `2fbaff60e3067c0e36c1a4d4945088858617ea9120121184491854bfc03716f3` |

## Writer — ausgeführt

LibreOffice 26.2.7.3 620(Build:3), Anzeige Xvfb, VCL-Plugin `gen`. Ablauf: HTML-Fragment als `text/html` auf die System-Zwischenablage, Writer-Makro springt auf `DIKTAT_TEXT` und löst `.uno:Paste` aus. Danach speichert Writer ODT und PDF. Das ist ein Einfügen in Writer, keine vom Browser ferngesteuerte Instanz und kein Nachbau der ODT-Datei von Hand.

Bilder:

- Vor dem Einfügen: [writer-window-before.png](wg-exp-004-005-office-paste/writer-window-before.png)
- Nach dem Einfügen, Fenster: [writer-window-fragment.png](wg-exp-004-005-office-paste/writer-window-fragment.png)
- Nach dem Einfügen, PDF-Seite: [writer-page-1.png](wg-exp-004-005-office-paste/writer-page-1.png)
- Dateien: [writer-after.odt](wg-exp-004-005-office-paste/writer-after.odt), [writer-after.pdf](wg-exp-004-005-office-paste/writer-after.pdf)
- Rohlog: [observations.json](wg-exp-004-005-office-paste/observations.json)

`content.xml` nach dem Einfügen:

- Überschrift: `<text:h text:style-name="Heading_20_1" text:outline-level="1">Synthetische Überschrift</text:h>`
- Fett: `<text:span text:style-name="Strong_20_Emphasis">fetter</text:span>`. Die Zeichenvorlage setzt `fo:font-weight="bold"`.
- Liste: `<text:list>` mit Aufzählungszeichen.
- Absatz «Weiterer Absatz nach der Liste.» bleibt ein eigener Absatz.
- «Text vor der Marke.» und «Text nach der Marke.» bleiben.
- Kopf- und Fusszeile bleiben in der Seitenfolge. Die PDF-Seite zeigt beide. Die Fensterfotos zeigen den Seitenanfang; die Fusszeile liegt unterhalb des sichtbaren Fensters und ist auf der PDF-Seite lesbar.

Abweichungen, nicht geglättet:

- Die Textmarke bleibt erhalten, in einem eigenen Absatz nach dem eingefügten Block. Im Fenster ist das eine Leerzeile vor «Text nach der Marke.» Ein zweites Einfügen träfe wieder diese Marke, nicht den Anfang des ersten Blocks.
- `<strong>` wird zur benannten Vorlage «Strong Emphasis», nicht zu einem direkten Schriftgewicht am Lauf. Sichtbar ist der Text fett.
- `<h1>` wird zu Überschrift 1. Sichtbar ist sie grösser und fett.
- Im Bearbeitungsfenster unterstreicht die Rechtschreibung fast jeden Satz rot. Die PDF-Seite hat diese Unterstreichungen nicht. Sie gehören nicht zum eingefügten Text.
- Die Writer-Oberfläche lief auf Englisch. Der Dokumenttext blieb deutsch.

## Word — nicht ausgeführt

Auf diesem Rechner gibt es kein `WINWORD.EXE`. Wine ist installiert, enthält aber kein Word. Ein Writer-Lauf an der DOCX-Vorlage wäre kein Word-Nachweis und wurde nicht gemacht.

Checkliste für einen späteren Lauf mit Microsoft Word, Status bleibt `not_run`, bis Fensterfotos und die gespeicherte Datei vorliegen:

1. `template.docx` in Word öffnen. Kopfzeile, Fusszeile und Textmarke `DIKTAT_TEXT` prüfen und fotografieren.
2. Den Inhalt von `paste-fragment.html` als `text/html` einfügen (aus der Anwendung: «Mit Formatierung kopieren», dann an der Textmarke Strg+V). Nicht den HTML-Quelltext als Nur-Text einfügen.
3. Speichern, neu öffnen und fotografieren. Notieren, ob Überschrift, Fett, Liste, Absatz, Kopfzeile und Fusszeile erhalten sind und wo die Textmarke danach steht.
4. Abweichungen zu diesem Writer-Protokoll eintragen. Nichts angleichen.
5. BT-EXP-004 nicht auf `passed` setzen. Zwei offene Dokumente und der Fehler ohne geöffnetes Dokument sind damit nicht geprüft.

## Was dieser Lauf nicht zeigt

Kein Export aus Ploudrli in ein geöffnetes Dokument. Keine Wahl unter mehreren offenen Dokumenten. Kein Fehler, wenn keines offen ist. Deshalb bleiben BT-EXP-004 und BT-EXP-005 `not_run`. Die gesperrte Teilanforderung (Einfügen ohne Nutzeraktion) bleibt offen.
