# Synthetische OpenCloud-Dateien

Der Generator schreibt standardmässig drei ausschliesslich fiktive Fälle. Die Fallnummern sind Zeichenketten. Die Zuordnung zu Persona und erwartetem Zielbereich beschreibt eine Testannahme. OpenCloud vergibt die tatsächlichen Rechte.

Den Generator mit dem **System-Python** des Testhosts aus dem Worktree starten. Er benötigt PyYAML, Pillow, openpyxl, faster-whisper, CTranslate2, LibreOffice Writer, Poppler, Tesseract mit Deutsch, FFmpeg mit H.264/AAC, FFprobe und Piper. Die lokale Stimme ist `de_DE-thorsten-medium.onnx` mit gleichnamiger JSON-Konfiguration. Das lokale ASR-Modell ist `faster-whisper-small`. Der Befehl lädt keine Modelle aus dem Netz. Abweichende vorhandene Modellpfade lassen sich über `--voice` und `--asr-model` angeben.

```bash
rtk python3 scripts/generate_testdata.py --cases 3 --seed 42 --out /var/lib/ploudrli-oc-test/dataset --dry-run
rtk python3 scripts/generate_testdata.py --cases 3 --seed 42 --out /var/lib/ploudrli-oc-test/dataset
rtk python3 scripts/generate_testdata.py --verify /var/lib/ploudrli-oc-test/dataset
rtk python3 scripts/generate_testdata.py --package /var/lib/ploudrli-oc-test/dataset
```

Die Vorschau zeigt jeden geplanten relativen Dateipfad und prüft die lokal benötigten Python-Module, Programme, Schriften und Sprachmodelle. Fehlende Voraussetzungen erscheinen mit Namen oder Pfad und führen zu einem Fehlerstatus. Das Ziel bleibt bei der Vorschau unverändert. Die synthetische AD-Matrix liegt standardmässig unter `/var/lib/ploudrli-oc-test/ad-matrix.json`. Für Offline-Prüfungen an einem anderen Ort kann `--ad-matrix` auf dieselbe synthetische Matrix zeigen.

Die erste Erzeugung benötigt ein neues Ziel. Ein erneuter Aufruf mit identischer Fallauswahl prüft die vorhandenen Dateien, den Prüfbericht und den ZIP-Inhalt lesend. Ein fremdes, unvollständiges oder abweichendes Ziel führt zu einem Fehler. `--verify` wiederholt zusätzlich die Medienprüfungen einschliesslich Spracherkennung. Beide Manifestgenerationen sind lesbar. Der Standard verwendet `00004201`, `00142` und `142` in dieser Reihenfolge. `--cases 5 --seed 42` ergänzt `00004204` und `00004205` und verwendet dafür die bestehenden fiktiven Falltexte zyklisch. Bei Verifikation und Paketierung dieselben Optionen angeben.

Pro Fall entstehen ein Word-Dokument, eine Excel-Datei, ein Text-PDF, ein bildbasiertes Scan-PDF, Markdown mit YAML-Metadaten, ein gesprochenes WAV mit Referenztranskript und ein vertontes MP4 mit zwei PNG-Quellbildern. Alle Fälle und Begleittexte sind durch ihren Testdatenhinweis erkennbar. Das MP4 zeigt zuerst die Fallkarte und anschliessend die Zusammenfassung. Die Werte stammen aus `cases.yaml`.

`manifest.json` nennt pro Datei Format, erwarteten Fallinhalt, Persona-ID, AD-Testkonto, direkte Gruppen und den konkreten Zielordner. Das WAV verweist auf sein Solltranskript. Das MP4 verweist auf die geordnete PNG-Folge und die WAV-Tonspur. Relative Pfade, Byteanzahl und SHA-256 dienen der Integritätsprüfung. Die AD-Gruppen geben den Stand der Testmatrix wieder. Sie erteilen keine Berechtigungen. `checks.json` enthält Formatprüfungen, Spieldauer und tatsächliche Offline-ASR-Ergebnisse. Der Prüfer liest OOXML, extrahiert den Text des PDFs, führt deutsche OCR am gerenderten Scan und an zwei dekodierten Videobildern aus und prüft die gesprochene Ziffernfolge gegen die vollständige FID. Das ZIP enthält die 30 Dateien und beide JSON-Dateien. Bereitstellung und Tests benötigen weder Ploudrli- noch OpenCloud-Zugangsdaten. Das Paket lässt sich lokal öffnen oder vom getrennten Staging-Seeder einlesen.
