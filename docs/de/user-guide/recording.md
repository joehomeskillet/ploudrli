# Aufnehmen, hochladen und live diktieren

[English](../../user-guide/recording.md) · Deutsch

## Aufnahmearten unter «Neue Aufnahme»

Unter **Neue Aufnahme** (`/#/neu`) wählen Sie zuerst die Aufnahmeart:

| Aufnahmeart | Wofür | Was mit der Aufnahme geschieht |
|---|---|---|
| **Bericht** | Sie diktieren allein. | Geht ans Sekretariat (Schreibdienst). |
| **Sitzung** | Mehrere Personen. Informieren Sie alle Beteiligten vor der Aufnahme. | Nur für Sie, wird nicht gesendet. |
| **Patientengespräch** | Informieren Sie die Patientin oder den Patienten vor der Aufnahme und holen Sie die Einwilligung ein. | Nur für Sie, wird nicht gesendet. |
| **Persönliche Notizen** | Für Ihre eigenen Gedanken. Bitte keine Patientendaten. | Nur für Sie, wird nicht gesendet. |

Standardmässig ist **Automatisch in Text umwandeln?** auf **Ja** gesetzt; vor dem Start lässt sich **Nein** wählen. Die Spracherkennung läuft ausschliesslich auf den Servern der Klinik.

## Im Browser aufnehmen

1. Wählen Sie **Neue Aufnahme**, Aufnahmeart und **Aufnahme starten**. Erlauben Sie beim ersten Mal den Mikrofonzugriff für diese Klinikadresse. Mit **Pausieren** unterbrechen Sie die Aufnahme, mit **Fortsetzen** nehmen Sie weiter auf.
2. Wählen Sie **Aufnahme beenden** (oder bei automatischem Versand direkt **Beenden und senden** / **Beenden und speichern**). Über **Abspielen** können Sie vor der Übertragung probehören.
3. Prüfen Sie die Quittung (**Aufnahme gespeichert**). Ein Bericht lässt sich am Computer als Entwurf sichern oder über **Ans Sekretariat senden** übergeben; warten Sie auf die Bestätigung, bevor Sie die Seite verlassen.
4. Während die lokale Spracherkennung läuft, zeigen Ladeanzeige (Spinner) und der Hinweis **Text wird erstellt … — Sie können die Seite verlassen – der Text wird im Hintergrund erstellt.**, dass die Erkennung im Hintergrund weiterläuft.

## Auf dem Handy aufnehmen

Öffnen Sie die Klinikadresse im Browser des Handys. Smartphones sind auf das Aufnehmen beschränkt; andere Seiten zeigen den Hinweis, dass sie nur am Computer verfügbar sind.

- **Aufnahmedauer.** Nach dem Beenden zeigt die Quittung die Dauer, zum Beispiel «Aufnahmedauer 2:15». Die Dauer zählt die echte vergangene Zeit, auch wenn der Browser die Anzeige kurz angehalten hat.
- **Versandstatus.** Ein Bericht geht nach dem Speichern automatisch an Ihr Standard-Sekretariat (**Ans Sekretariat gesendet**). Ist kein Standard-Sekretariat hinterlegt (**Noch nicht gesendet: kein Sekretariat hinterlegt.**), bleibt der Bericht als Entwurf erhalten, und nichts wird gesendet.
- **Unterbrechung durch den Browser.** Lassen Sie den Bildschirm während der Aufnahme an. Unter iOS kann sich der Bildschirm trotzdem sperren («Unter iOS kann sich der Bildschirm sperren. Lassen Sie ihn während der Aufnahme an.»). Eine ungesendete Aufnahme liegt nur im Arbeitsspeicher; schliessen oder laden Sie die Seite nicht neu, bevor das Speichern bestätigt ist.
- Eine laufende Aufnahme zählt als Aktivität und verhindert die Abmeldung nach 15 Minuten Inaktivität. Spätestens nach 8 Stunden seit der Anmeldung müssen Sie sich neu anmelden ([Konto](settings.md)).

## Audiodateien hochladen (einzeln oder mehrere)

Wählen Sie unter **Neue Aufnahme** **Datei hochladen**:

- **Einzelne Datei:** Wählen Sie über **Datei auswählen** eine nicht leere Audiodatei (einschliesslich `.dss` und `.ds2`).
- **Mehrere Audiodateien (nur am Computer):** Wählen Sie **Dateien auswählen**, um den Dialog **Mehrere Audiodateien** zu öffnen. Es lassen sich bis zu 50 Audiodateien (`.wav`, `.mp3`, `.m4a`, `.ogg`, `.opus`, `.flac`, `.dss`, `.ds2`, `.amr`) in einem Stapel hochladen. Dokumente und Bilder werden abgewiesen. Zu jeder Datei erscheint das Ergebnis; nicht übernommene Dateien bleiben für einen erneuten Versuch ausgewählt.

Behalten Sie Quelldateien bis zur Uploadbestätigung. Unter **Aufnahmen** zeigen Lade-Spinner und Statusmarken den Fortschritt der lokalen Spracherkennung.

## Live-Diktat mit Wartehinweis

Über das Profilmenü (**Diktat und Ausgabe → Live-Diktat**, `/#/live`) starten Sie ein Live-Diktat auf einem berechtigten Entwurf:

1. Wählen Sie **Starten** (oder **Zum Diktieren binden**) und sprechen Sie in Ihr Browsermikrofon.
2. Machen Sie **nach jedem Satz eine kurze Pause**. Der Text erscheint **Satz für Satz und verzögert**; rechnen Sie pro Satz mit ungefähr **15 bis 30 Sekunden** Wartezeit.
3. Während ein Satz erkannt oder gespeichert wird, zeigen ein Spinner und Hinweise wie **1 Satz wird noch erkannt …** oder **1 Satz wird noch gespeichert …** den laufenden Vorgang. Auch nach dem Beenden kann der letzte Satz etwas auf sich warten lassen.
4. Auf unterstützten Desktop-Browsern öffnet **Schwebendes Fenster öffnen** eine kompakte Steuerung über anderen Fenstern (ohne klinischen Text anzuzeigen) mit Aufnahmestatus und **Text kopieren** für freigegebene Fassungen.
5. Ist die Live-Erkennung nicht erreichbar, erscheint ein Hinweis; versuchen Sie es später erneut oder nehmen Sie regulär auf und [prüfen die Abschrift danach](transcripts.md).

[Handbuch der Originalversion](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/user-guide/recording.md)
