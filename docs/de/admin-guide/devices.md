# Diktiergeräte und Windows-Import

[English](../../admin-guide/devices.md) · Deutsch

Ploudrli unterstützt zugelassene Diktiergeräte über zwei getrennte lokale Windows-Dienste unter `apps/windows-import` sowie zwei Seiten in der Web-Oberfläche: **Import** (`/admin#/import`) und **Diktiergeräte** (`/admin#/diktiergeraete`).

> [!NOTE]
> **Laborlücke:** Die Abnahme mit physischen Philips-Geräten (SpeechMike sowie Pocket Memo LFH9600/LFH9620) und der Zugang zum Philips-Entwicklerpaket (SDK) stehen noch aus. Der Gerätedienst (`Ploudrli.DeviceService`) läuft bislang nur mit dem Simulator (`SYNTH-07`); die automatische Übertragung auf ein echtes Gerät ist nicht nachgewiesen (`WG-IMP-009`, `WG-IMP-010`).

## Geräteverwaltung in der Administration

Öffnen Sie als berechtigte Administration **Administration → Integrationen → Diktiergeräte** (`/admin#/diktiergeraete`). Die Seite zeigt Geräte, die ein angeschlossener Gerätedienst gemeldet hat, lässt nach Suchtext oder **Nur Abweichungen** filtern und öffnet zu jedem Gerät die Detailansicht.

- **Bezeichnung:** Über **Bezeichnung ändern** geben Sie einem Gerät einen sprechenden Namen.
- **Zuordnung:** Ein Gerät lässt sich **persönlich** (genau eine Person, Suche nach Namen) oder **geteilt** (keine oder mindestens zwei Personen) zuordnen. Eine Gerätezuordnung erteilt **keine zusätzlichen Diktatrechte**. Weicht das vom Gerät gemeldete Autorenkürzel von der zugeordneten Person ab, zeigt die Ansicht einen Hinweis.
- **Vorgabe (Einstellungen):** Unter **Vorgabe** speichern Sie Name, **Autorenliste** (mit Standardkürzel bei mehreren Einträgen) und **Energiesparen** (5, 10, 15 oder 30 Minuten). Die Aufnahmeverschlüsselung bleibt immer ausgeschaltet (`false`); eine PIN-Funktion gibt es nicht.
- **Keine direkte Übertragung im Browser:** Das Speichern einer Vorgabe startet keinen Geräteauftrag im Browser. Ein vorhandener Auftrag wird erst über den Gerätedienst übertragen, sobald ein freigegebenes Gerät an einem gebundenen Windows-Arbeitsplatz angeschlossen wird. Eine Oberfläche zum Binden eines Arbeitsplatzes (`bind_station`) fehlt derzeit noch.
- **Gerätesoftware (Firmware):** Die Detailansicht vergleicht den gemeldeten Softwarestand mit dem hinterlegten Paket (**aktuell**, **älter**, **neuer als vorgesehen**, **unbekannt**). Auf der Seite **Import** (`/admin#/import`) weist ein Hinweis mit Zähler auf Geräte mit älterer Software hin.

## Dateien und Geräteimport

Für ein zugelassenes Diktiergerät oder einen freigegebenen Ordner öffnen berechtigte Personen im Profilmenü **Dateien und Geräteimport** (`/#/import`) beziehungsweise in der Administration **Integrationen → Import** (`/admin#/import`).

Unter **Dateien auf Geräten** gilt:

- **Separate Instruktionen.** Gesprochene Anweisungen neben dem Diktat übernimmt Ploudrli nicht. Steht die Meldung «Separate Instruktionen (gesprochene Anweisungen neben dem Diktat): nicht unterstützt.», geben Sie Anweisungen auf anderem Weg weiter, zum Beispiel im Titel oder an den Schreibdienst.
- **Folgediktat.** Hat sich eine bereits übernommene Datei geändert, nennt die Zeile das frühere Diktat: «Geänderte Datei. Es gibt ein früheres Diktat vom …». **Früheres Diktat öffnen** führt zu diesem Vorgänger. Das neue Diktat ersetzt das frühere nicht.
- **Aufnahmeende entfernt.** War das Ende der Aufnahme am Gerät gesetzt und wurde es wieder entfernt, steht der Zeitpunkt und: «Das Aufnahmeende wurde wieder entfernt. Die Datei wird nicht mehr automatisch übernommen.» Die Datei bleibt in der Liste. Sie wird nicht mehr von selbst als fertiges Diktat übernommen.

Ein Autorencode aus einer DS2-Datei oder ein Importeintrag begründet keine Sprecheridentität und erteilt keine Berechtigung. Ungeklärte Importe erscheinen in der Klärliste.

## Windows-Importagent

Version `windows-import-v0.11.1-preview.1` ist eine unsignierte Testversion für Windows x64. Die EXE enthält die benötigte .NET-10-Laufzeit. Sie ist für die Erprobung vorgesehen und hat keine klinische Produktivfreigabe.

Der Importagent überträgt Dateien von freigegebenen Geräten und Ordnern unverändert über HTTPS mit Client-Zertifikat (mTLS) an Ihre Klinik. Er nimmt nicht auf, spielt nicht ab, bearbeitet keinen Text und programmiert keine Geräte. Laden Sie die [Windows-x64-EXE](https://github.com/joehomeskillet/ploudrli/releases/download/windows-import-v0.11.1-preview.1/Speakr-Import-win-x64-preview.exe) und die [zugehörige SHA-256-Prüfsumme](https://github.com/joehomeskillet/ploudrli/releases/download/windows-import-v0.11.1-preview.1/SHA256SUMS.txt) aus derselben Version herunter.

1. Öffnen Sie PowerShell im Downloadordner und führen Sie `Get-FileHash -Algorithm SHA256 .\Speakr-Import-win-x64-preview.exe` aus. Vergleichen Sie alle 64 Stellen unter **Hash** mit der Prüfsumme für diese Datei.
2. Legen Sie die geprüfte EXE in einen beschreibbaren Ordner und öffnen Sie sie per Doppelklick. Im Fenster **Speakr Import-Agent** tragen Sie unter **HTTPS-Serveradresse** die von Ihrer Klinik mitgeteilte Adresse ein und wählen **Speichern**.
3. Falls **Zielserver bestätigen** erscheint, prüfen Sie Adresse und Station. Bestätigen Sie den vorgesehenen Wechsel ausdrücklich. Bei **Nein** bleibt die bisherige Einstellung in Kraft.

![Eingabefeld für die HTTPS-Serveradresse im Windows-Importagenten](../../images/clinic/windows-import-server.png)

![Gespeicherte HTTPS-Serveradresse nach erneutem Öffnen](../../images/clinic/windows-import-gespeichert.png)

Für den reinen Dialogtest genügt ein eigener Ordner. Wird der Agent als Dienst betrieben, dürfen nur berechtigte Betreiber in den Installationsordner schreiben.

Beim Speichern wird keine Verbindung aufgebaut. Der Importdienst übernimmt die Adresse bei seinem nächsten Start. Die Einstellung wird als `import-server.json` neben der EXE gespeichert. Zum erneuten Öffnen des Dialogs können Sie in PowerShell `.\Speakr-Import-win-x64-preview.exe --configure` aufrufen.

Die Adresse lässt sich auch vor der Registrierung eingeben. Nach einer neuen Stationszuordnung muss das Ziel erneut bestätigt werden. Die zuständige Stelle muss den Agenten unter **Import** registrieren, sein Client-Zertifikat bereitstellen und die vorgesehenen Quellen freigeben.

Eigenständige mobile Begleit-Apps der ursprünglichen Speakr-Reihe werden für Ploudrli nicht verwendet; für Mobilgeräte genügt der Browser ([Aufnehmen](../user-guide/recording.md#auf-dem-handy-aufnehmen)).
