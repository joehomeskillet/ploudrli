# Klinikadministration

[English](../../admin-guide/index.md)

Dieses Handbuch beschreibt Ploudrli, die eigenständige Diktat-App der Klinik. Das Klinikverhalten ist das einzige Verhalten; es gibt keinen Modusschalter, und eine verbliebene Variable `CLINIC_MODE` ändert nichts. Aufnahme, Wiedergabe, Korrektur und Diktatverwaltung laufen im Webclient. Die einzige lokale Anwendung unter `apps/windows-import` umfasst den Import-Agenten (Dateien aus freigegebenen Geräten und Ordnern) sowie den Gerätedienst (`Ploudrli.DeviceService`); beide sind keine nativen Diktier-, Wiedergabe- oder Office-Automationsclients.

Der ausgelieferte Vertrag `local-web-parity-lab` gilt für synthetische Daten und setzt `allow_real_data` sowie `production_approved` auf `false`. Eine hier als verfügbar beschriebene Funktion ist im Code vorhanden; dies ist weder klinische Freigabe noch Nachweis eines Echtgerätebetriebs oder vollständiger Altproduktparität.

## Verwaltung öffnen

Ein Konto mit **Administrationsrolle** öffnet **Administration** unter `/admin` (Startseite: **Benutzer**, `/admin#/benutzer`). Poolleitungen mit Berechtigung nutzen unter `/group-management` (**Team verwalten**) dieselbe vereinheitlichte Shell mit ihren freigegebenen Ansichten. Die Verwaltung umfasst **22 Seiten in sechs aufklappbaren Gruppen** sowie eine Direktsuche über **Seite suchen**:

| Navigationsgruppe | Seiten und Direktadressen | Anleitung |
| --- | --- | --- |
| **Personen & Zugriff** | **Benutzer** (`/admin#/benutzer`), **Sekretariate** (`/admin#/schreibkraefte-pools`), **Diktierende** (`/admin#/diktierende`), **Verzeichnisabgleich** (`/admin#/verzeichnis`) | [Konten](user-management.md), [Pools](group-management.md), [Identitätsanbieter](sso-setup.md) |
| **Diktat & Workflow** | **Kategorien** (`/admin#/kategorien`), **Regeln** (`/admin#/regeln`), **Spalten** (`/admin#/spalten`), **Abnahme je Diktat** (`/admin#/abnahme`) | Metadaten, Regeln, Spalten und Abnahmerichtlinie je Diktat ([Pools und Fachrechte](group-management.md)) |
| **Sprache & Vorlagen** | **Wortschatz** (`/admin#/wortschatz`), **Befehle und Vorlagen** (`/admin#/befehle-vorlagen`: Befehle, Bausteine, Vorlagen), **Diktatvorlagen** (`/admin#/system/diktatvorlagen`), **Sprachprofile** (`/admin#/sprachprofile`) | Wortschatz, Textbausteine, Vorlagen je Aufnahmeart, globale Zusammenfassungsanweisung und [lokale ASR](whisperx-setup.md) |
| **System & Verarbeitung** | **Verarbeitung** (`/admin#/verarbeitung`), **Systemeinstellungen** (`/admin#/system/einstellungen`), **Modellwahl** (`/admin#/system/modelle`), **Vorgaben** (`/admin#/vorgaben`) | [Auftragsstatus](statistics.md), [Systemeinstellungen](system-settings.md), [Modellwahl](model-configuration.md), zentrale Arbeitsplatzvorgaben |
| **Integrationen** | **Import** (`/admin#/import`), **Diktiergeräte** (`/admin#/diktiergeraete`), **Andere Dienste** (`/admin#/system/andere-dienste`) | [Diktiergeräte und Windows-Import](devices.md), [Aufnahmesitzungen](recording-sessions.md), OpenCloud/Keycloak ([Anmeldung](sso-setup.md)) |
| **Protokolle & Auswertungen** | **Systemstatistik** (`/admin#/system/statistik`), **Diktatverlauf** (`/admin#/diktatverlauf`; Alias `/admin#/aktivitaet`), **Systemprotokoll** (`/admin#/system/audit`) | [Statistik und Verarbeitung](statistics.md), [Auditprotokoll](audit-log.md) |

- Jeder Abschnitt speichert für sich; es gibt keinen Knopf, der alle Seiten auf einmal speichert.
- Listen und Formulare verwenden einheitliche Lade-, Leer- und Fehlerzustände (`Wird geladen …`, Fehlermeldung statt leerer Liste) sowie modale Dialoge.
- Die meisten Bereiche prüfen vor der Anzeige ihre API-Berechtigungen; eine abgewiesene Prüfung blendet die Seite aus und meldet **«…» ist für dieses Konto nicht freigegeben.** Eine sichtbare Seite belegt nicht, dass jede Aktion aktiviert ist. Insbesondere fehlt für die bereichsgebundene Statistik hinter **Diktatverlauf** ein Anwendungsablauf zur Rechtevergabe; **Systemstatistik** bleibt für die Standortadministration verfügbar.
- Das Profilmenü (Initialen in der Kopfzeile) enthält **Einstellungen**, **Verbindungsstatus / Entwürfe**, **Konto**, **Ressourcen**, **Administration** (bzw. **Team verwalten**) sowie **Diktat und Ausgabe** (**Live-Diktat**, **Archiv**, **Dateien und Geräteimport**).

## Die richtige Rolle wählen

| Rolle oder Recht | Gewährt | Gewährt nicht |
| --- | --- | --- |
| **Administrationsrolle** | Verwaltungszugriff; mehrere Klinikaktionen verlangen zusätzlich ein Klinikkonto mit Status **Aktiv** | Automatisches Recht, fremde Diktate zu bearbeiten, zu exportieren oder freizugeben |
| Aktive Standortadministration | Auditierter Zugriff zum Ansehen/Abspielen von Klinikdiktaten und Lesen ihrer Korrekturen; Pool- und Rechteverwaltung | Allgemeine Ausnahme von Bearbeitungs-, Export-, Freigabe- oder Originalaudio-Rechten |
| **Identitätsadministration** | Zusammen mit Standortadministration und frischer lokaler Anmeldung: Konten anlegen/bearbeiten, Rollenflags verwalten, deaktivieren/reaktivieren und zulässige Einmalcodes ausstellen | Zusätzliche Diktatrechte allein durch das Identitätsflag |
| **Leitung** | Koordination der Zuweisung im zugeordneten Schreibkräfte-Pool gemäss Zuweisungsrichtlinie | Standortadministration, Kontoverwaltung oder unbeschränkten Inhaltszugriff |
| **Fachrechte** | Explizite Aktionen mit Geltungsbereich eigene Diktate, ein Pool oder alle Diktate | Erlaubnis ausserhalb der gewährten Aktion und ihres Geltungsbereichs |
| **Freigeben** | Eigenständiges Freigaberecht für Abnahme- und Freigabeaktionen | Implizites Recht durch Administrator- oder Autorenstatus |
| **Originalaudio exportieren** | Eigenständiges Recht zum Originalaudio-Export | Durch Wiedergabe oder Textexport implizierte Erlaubnis |

Autoren haben sichere Standards zum Ansehen, Abspielen und Bearbeiten eigener Diktate. Andere Aktionen brauchen explizite Rechte. Passende Verbote gewinnen normalerweise; der Zugriff aktiver Standortadministratoren auf Ansicht, Wiedergabe und Korrekturlesen ist eine explizite, auditierte Richtlinienausnahme. Ein Lese- oder Wiedergaberecht erlaubt nie automatisch eine Diktatänderung.

Lokale Kontoverwaltung verlangt beide Rollenflags, ein aktives Konto und eine frische lokale Anmeldung. Einmalcodes ersetzen von Administratoren gesetzte Passwörter. Konten werden deaktiviert statt gelöscht. Die [Benutzerverwaltung](user-management.md) beschreibt Kontowiederherstellung, Grenzen und Bedingungen der erneuten Anmeldung.

Autorenpools organisieren Autorenressourcen und Sichtbarkeit. Schreibkräfte-Pools organisieren die Bearbeitungszuständigkeit. Beide sind getrennt und explizit miteinander verbunden. Die [Pools und Fachrechte](group-management.md) beschreiben Mitgliedschaft, Leitung, Gültigkeit und Zuweisungsregeln.

**Abnahme je Diktat** legt fest, ob ein Diktat eine Abnahme braucht und wer abnehmen darf. Die Veröffentlichung der Richtlinie verlangt aktive Standortadministration. Die endgültige Freigabe hängt zusätzlich vom Workflow ab. Die KIS-Anbindung ist rein lesend: Das KIS öffnet Ploudrli mit einer Fall-ID als URL-Kontext, und Ploudrli zeigt nur Diktate, die mit diesem Fall verknüpft sind und die die Person ohnehin sehen darf. Nichts wird an das KIS geliefert oder zurückgeschrieben (getestet bisher nur gegen einen Simulator).

## Klinikrichtlinie und Verarbeitung

Die Klinikrichtlinie gilt immer. Ihre Vertragsdateien stammen aus `clinic-spec/config` oder `CLINIC_CONFIG_DIR`. Funktionen sind standardmässig gesperrt; unbekannte Routen werden abgewiesen. Gewöhnliche Systemeinstellungen können Klinikrichtliniengrenzen nicht aufheben. Generative Zusammenfassungen erfordern ein lokales Textmodell.

Spracherkennung nutzt lokale Dienste. Der OpenAI-kompatible ASR-Pfad und das optionale GPU-Ziel prüfen die Lokalität ihres Endpunkts; der Konnektor `asr_endpoint` tut dies nicht, weshalb der Betrieb `ASR_BASE_URL` lokal halten muss. GPU-zuerst-Verarbeitung ist optional und fällt bei den dokumentierten Fehlerfällen einmal auf den CPU-Pfad zurück. Hotwords und Profilhinweise sind kein akustisches Training. Siehe [lokale ASR einrichten](whisperx-setup.md).

**Modellwahl** und revisionsgebundene **KI-Zusammenfassung** gehören zum aktuellen Build. Ein lokales Textmodell, Rechte und Zusammenfassungspräferenzen bestimmen, ob eine Zusammenfassung erzeugt werden kann. Das Transkript bleibt getrennt. Weitere Einstellungen finden Sie unter [Modellwahl](model-configuration.md) und [Prompts](prompts.md).

## Entfernte Upstream-Funktionen

Ploudrli bietet keinen Aufnahmechat, keine Assistentenseite (Inquire) mit ihrem semantischen Index, keine Ereignis-/Kalenderextraktion, öffentlichen Freigabelinks, internen Freigaben, Webhooks, allgemeine API v1, Inkognito-Funktion, Cloud-ASR-Konnektoren, Ordner, Tags, Transkriptvorlagen, Selbstregistrierung, E-Mail jeder Art (kein SMTP, keine Benachrichtigungs- oder Verarbeitungsmails, kein EML-Download), Windows-Einmalanmeldung (kein IWA, Negotiate oder Kerberos), PDF- oder Bildanhänge, Dokumentimport, Citrix-/RDP-/ICA-Sitzungen, What's-New-Popups oder harte automatische Löschung. Maschinen-Tokens sind dem Import-Agenten und Gerätedienst vorbehalten. Die Aufbewahrung archiviert statt zu löschen. Siehe [Interne Workflow-Hinweise](privacy.md#interne-workflow-hinweise) und [Aufbewahrung](retention.md).

## Status und Nachweisgrenzen

| Begriff | Bedeutung in diesem Handbuch |
| --- | --- |
| Verfügbar | Im aktuellen Klinikcode implementiert, vorbehaltlich seiner Rechte und Konfiguration |
| Standardmässig aus | Ein dokumentierter Konfigurationsschalter existiert, die Funktion ist aber standardmässig ausgeschaltet |
| Vorbereitet, deaktiviert | Code oder Vertrag existiert, aber die Anwendung stellt keine unterstützte aktive Integration bereit |
| Simuliert | Nutzt Fixtures oder einen Mock; kein Nachweis für echtes Gerät, Verzeichnis oder KIS |
| Nur Upstream | Eine Upstream-Funktion ist im Klinikablauf ausgeblendet, gesperrt oder nicht verfügbar |
| Offene Lücke | Eine Anforderung bleibt ungelöst; eine verfügbare Web-Teilalternative schliesst sie nicht |

Das Web-Paritätsregister `clinic-spec/planning/web-parity-gaps.json` hält 13 Lücken offen und setzt `full_parity_claim_allowed=false`: WG-ADM-009, WG-LIVE-002, WG-LIVE-006, WG-LIVE-007, WG-IMP-009, WG-IMP-010, WG-EXP-004, WG-EXP-005, WG-EXP-007, WG-EXP-009, WG-EXP-010, WG-OPS-003 und WG-OPS-004. Dazu gehören physische Philips-Geräte, reale KIS- und Entra-Abnahmen, globale Tastenkürzel, Einfügen in geöffnete Office-Fenster und Hintergrundclientverhalten. Der Webablauf oder Import-Agent schliesst diese Lücken nicht automatisch.

Beginnen Sie bei einer bestehenden Installation mit dem [Migrationsleitfaden](migration-guide.md). Planen Sie [Speicher und Wiederherstellung](storage.md), [Archivierung](retention.md) und [Datenschutz](privacy.md) gemeinsam; UI-Verfügbarkeit allein belegt keinen korrekten Betrieb von Sicherungen, Aufbewahrung oder klinischem Zugriff.

[Originalhandbuch von Speakr in der archivierten Fassung](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/admin-guide/index.md)
