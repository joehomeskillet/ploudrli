# Fehlerdiagnose

[English](../troubleshooting.md)

Beginnen Sie mit einem synthetischen Diktat. Notieren Sie App-Commit, Browser, Zeitpunkt, Kennung und Bedienhandlung. Fehlende Audiospeicherung, abgebrochene Erkennung, Versionskonflikt und fehlende Ausgabe benötigen unterschiedliche Schritte.

| Symptom | Prüfen | Nächster Schritt |
|---|---|---|
| Nach dem Start erscheint eine ältere Oberfläche oder Version | Image-Tag oder Digest und Quellcommit mit dem vorgesehenen Kandidaten vergleichen. Prüfen, ob der Browser die statischen Dateien desselben Builds lädt. | Das vorgesehene Ploudrli-Image starten und die Seite ohne Cache neu laden. Änderungen an der Umgebungsdatei werden mit einem neu erzeugten Container wirksam. `CLINIC_MODE` wirkt nicht mehr. |
| Anmeldung scheitert nach der Installation | Prüfen, ob der einmalige Klinik-Bootstrap dieselbe Datenbank verwendet hat und das Konto eine aktive Anmelderichtlinie hat. | Mit dem gewählten Namen anmelden, Serverzeit und HTTPS prüfen. Für Wiederherstellung die Identitätsverwaltung verwenden. Erneuter Bootstrap setzt kein Passwort zurück. |
| Mikrofon fehlt oder Aufnahme ist stumm | Websitefreigabe, sicheren Ursprung, Eingabegerät und Mikrofonrecht im Betriebssystem prüfen. Auf dem Handy den Bildschirm während der Aufnahme anlassen. | Einen Satz aufnehmen und abhören. Die **Aufnahmedauer** auf der Quittung mit der gesprochenen Zeit vergleichen. Der Upload einer bekannten WAV-Datei trennt Mikrofon- und Serverwiedergabepfad. |
| Nach dem Sichern steht «Noch nicht gesendet: kein Sekretariat hinterlegt.» | Prüfen, ob für das Konto ein Sekretariat hinterlegt ist. | Administration um die Zuordnung bitten. Der Entwurf bleibt erhalten. Danach erneut senden. |
| OpenCloud: «Speicherstatus unklar» | Ordner, Dateiname und Format prüfen. Nicht sofort einen zweiten Namen wählen. | **Status prüfen** wählen. Erst wenn die Datei fehlt, **Gleichen Speicherversuch wiederholen**. |
| Ploudrli startet mit «unresolved image and ASR model pins» nicht | Profil `production` und die Sperrdatei prüfen. | Digests und Modell-Hashes eintragen und einen abgeschlossenen Status setzen. Ohne das startet `production` nicht. |
| Wiedergabe ist stumm oder bricht ab | Zeitfortschritt, Ausgabegerät, Lautstärke und vorhandene Samples in der Quelle prüfen. | Mit einer bekannten Aufnahme vergleichen. Bei DSS/DS2 Decoder und Quelldauer kontrollieren und das Original erhalten. |
| **Verarbeitung** zeigt festhängende oder fehlgeschlagene Aufträge | **Administration → System & Verarbeitung → Verarbeitung** öffnen. Wartestand, zugelassene Dienstadresse, angebotene Modellkennung und Fehlerklasse prüfen. | Lokalen Dienst oder Modellbindung korrigieren, danach den vorgesehenen Wiederholschritt am betroffenen Testauftrag auslösen. Ein erneutes Einreichen des Diktats erzeugt unnötige Doppelvorgänge. |
| Eintrag fehlt im Pool oder ist schreibgeschützt | Filter zurücksetzen, Kennung vergleichen und Autor, Pool, Arbeitsstand und Bearbeitung prüfen. | Zuweisung und Sichtbereich durch eine berechtigte Person kontrollieren lassen. Bei einem Konflikt die aktuelle Fassung erneut öffnen. |
| Wortmarkierung fehlt | Prüfen, ob für diese Audiofassung Wortzeiten aus der Erkennung vorliegen. | Die normale Wiedergabe getrennt testen. Ein Transkript mit Satzzeiten liefert noch keine Wortausrichtung. |
| Freigegebenes Dokument fehlt | Freigabe-ID, Dokumentrevision und Auftragsstand vergleichen. | Die heruntergeladene oder kopierte Datei getrennt prüfen. Ploudrli liefert nichts an das KIS; das KIS öffnet Ploudrli nur mit einer Fall-ID, um verknüpfte Diktate anzuzeigen. |

Vergleichen Sie bei langsamer Darstellung einen kurzen und einen langen synthetischen Text im selben Browser. Bei Uploadabbrüchen oder Zeitüberschreitungen prüfen Sie Proxygrenzen, freien Volumespeicher und Verarbeitungsstand. Notieren Sie Kennungen, Zeiten und bereinigte Fehlerklassen. Weitere Hinweise liefern [Installation](getting-started/installation.md) und [Auftragswarteschlange](advanced/job-queue-system.md).

Originalreferenz zu Upstream-Speakr: [archivierte Upstream-Seite](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/troubleshooting.md).
