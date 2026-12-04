# Vorlage – Arbeitspaket für eine Admin-Seite

Diese Vorlage ist bei jeder neuen oder wesentlich geänderten Admin-Seite auszufüllen. Sie ergänzt die bestehende Agentencheckliste und das `WP-REPORT`-Verfahren.

## Auftrag

```text
Arbeitspaket / verantwortlicher Worker:
Ausgangscommit / lokaler Arbeitsbranch:
Manifestversion: 1.2 (DM-01 bis DM-22 erhalten)
Admin-Vertrag: docs/design/admin/ADMIN_BLUEPRINTS.md, Version 1.0
Registry: docs/design/admin/ADMIN_REGISTRY.json
Seiten-ID / kanonische Route / Aliase:
Bereich / genau ein Haupt-Blueprint:
Relevante ADM- und DM-Regeln:
Vorhandene Komponente / vorhandener API-Client:
Bestehender Lese- und Schreibrechtevertrag:
Erhaltene Unteransichten / Felder / Aktionen:
Getrennte Speichergrenzen und Versionsschutz:
Primäraktion oder begründetes none:
Aufgabe von 1–3 relevanten synthetischen Personas:
Erwartete Änderungen:
Ausdrücklich unveränderte Fachgrenzen:
Pflichtzustände und zusätzliche fachspezifische Zustände:
Prüfumgebung / reale Testkonten mit synthetischen Daten:
Prüfbefehle / benötigte Auditansichten:
Unabhängiger Reviewer:
```

## Fertigstellung

- [ ] Seite und Unterfunktionen gegen das unabhängige Quellinventar abgeglichen.
- [ ] Gemeinsame Shell und Haupt-Blueprint verwendet; keine lokalen Designkopien.
- [ ] Aktiver Ort, Objekt/Scope und Hauptaktion eindeutig.
- [ ] Speicher-, Konflikt-, Fehler-, Leer- und Nur-lesen-Zustände im tatsächlichen Umfang vorhanden.
- [ ] Alle vorhandenen Funktionen, Rechte und Legacy-Zugänge erhalten.
- [ ] Neue Quelle/Route im Inventaradapter erfasst; Register allein ist kein Vollständigkeitsbeweis.
- [ ] Reale Nachweise pro deklariertem Zustand auf den getesteten Commit bezogen.
- [ ] Unabhängige Reviewbefunde bearbeitet oder konkret als offen ausgewiesen.
- [ ] Bericht unterscheidet statisch, gerendert, interaktiv und am angebundenen System geprüft.

Ein Schemaeintrag und ein HTML-Beispiel setzen keinen Zustand auf `passed`. Neue Seiten ohne diesen vollständigen Vertrag sind vor der Integration zu vervollständigen.
