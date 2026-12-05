# NS-21 – Export und Rücklesen auf aktuellem Staging

## Ergebnis

**Bestätigt.** Am 5. Dezember 2026 führte `scripts/opencloud_test/verify_product_export.py` mit `--upstream staged --operator-write` den vollständigen Ablauf auf `speakr.joelduss.xyz` aus. Konto `p-sozialarbeit` (lokale ID 37, Anzeigename `qa-oidc-sozialarbeit`). Synthetisches Dokument `f115e8b9-9b1d-4868-b9c1-bfbdc219465c`, FID `00004201`, Marker `KEINE ECHTEN PATIENTENDATEN`.

Quittung: [run-ac7076458e/evidence.json](run-ac7076458e/evidence.json). Status `ok`, Exit 0. Staging-Dokumente und Freigaben wurden nicht geändert; neu entstanden nur die beiden OpenCloud-Kopien mit eindeutigen `Ploudrli-<run>`-Namen.

## Geprüfte Schritte

| Prüfung | Ergebnis |
| --- | --- |
| Anmeldung Keycloak → Ploudrli, Kontoabgleich | `exact_test_user` |
| Synthetisches Dokument inkl. FID und Marker | `synthetic_document_confirmed` |
| Persönliche OpenCloud-Verbindung | `own_opencloud_consent` |
| Desktop: Navigieren, Zurück, Abbrechen ohne Transfer | `browse_cancel_zero_writes` |
| Markdown nach `Klinik/Faelle/00142/Verlauf/Berichte`, HTTP 201 | `md_explicit_save_201` |
| Rücklesen in OpenCloud: FID sichtbar | `md_same_account_fid` |
| Word in persönliche Ablage `Test p-sozialarbeit`, HTTP 201 | `docx_explicit_save_201` |
| Rücklesen Word in OpenCloud | `docx_same_account` |
| Mobil 390×844: Ordnerwahl und Abbrechen ohne Transfer | `mobile_browse_cancel` |

## Dateien

- Markdown: `Ploudrli-ac7076458e.md` → Klinik / Faelle / 00142 / Verlauf / Berichte
- Word: `Ploudrli-ac7076458e.docx` → Test p-sozialarbeit

Fixture-Erklärung ohne Passwort: [source-staging.json](source-staging.json). Bildbelege im Laufverzeichnis: `targets.png`, `opencloud-md.png`, `opencloud-docx.png`, `mobile-folder.png`.

## Rollenkonten

Alle zwölf Originalrollen haben Staging-Zugangsdateien unter `/root/.config/speakr-staging/persona-*.txt` und OpenCloud-Kennwortdateien (Modus 600) unter `/var/lib/ploudrli-oc-test/secrets/personas/p-*.password`. Der Exportnachweis lief mit Sozialarbeit, dem dokumentierten Produktbeispiel. Zugangsdaten stehen nicht in dieser Evidenz.

## Operator-Skript

Der Speicherdialog seit `b71575de3` zeigt den Pfad in `data-testid="opencloud-path"` und einen Knopf «Zurück» statt Pfadnavigation und «Eine Ebene nach oben». `verify_product_export.py` und `tests/clinic/test_opencloud_proof_navigation.py` folgen dieser Oberfläche.

## Offen

- Rollen-Walkthrough OC-16c (zwölf Bildantworten auf aktuellem Dialog)
- Echtes iPhone / native Bildschirmtastatur
- `clinic-spec/planning/backlog.json` bleibt für M-Prüfungen unberührt
