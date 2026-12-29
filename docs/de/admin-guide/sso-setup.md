# Lokale Anmeldung und Identitätsanbieter

[English](../../admin-guide/sso-setup.md)

Ploudrli unterstützt die lokale Anmeldung. In der Testumgebung bietet die Anmeldeseite zusätzlich Keycloak für die Klinik-AD-Konten an. Beide Anmeldewege verwenden dieselbe geprüfte interne Benutzer-ID. Microsoft Entra ID bleibt ein separat vorbereiteter Anbieter.

Windows-Einmalanmeldung wird in diesem Fork nicht angeboten: keine integrierte Windows-Authentifizierung (IWA), kein Negotiate und kein Kerberos. Der Browser meldet niemanden anhand des Windows-Kontos eines Arbeitsplatzes an.


## Test-AD, Keycloak und OpenCloud

Im Südhang-Testaufbau prüft Keycloak die AD-Anmeldung über LDAPS. Auf dem Testhost muss der AD-Name zum Test-Domänencontroller auflösen. Ploudrli vertraut der konfigurierten Keycloak-CA. Die OpenCloud-Testinstanz ist unter [opelcoud.joelduss.xyz](https://opelcoud.joelduss.xyz/) erreichbar.

Für die Ploudrli-Instanz gelten folgende Einstellungen. Dateipfade beziehen sich auf die Sicht des Flask-Prozesses. Der Betreiber stellt Schlüsseldateien mit eingeschränkten Rechten bereit und bindet sie in den Container ein.

| Einstellung | Wert im Test oder Bedeutung |
| --- | --- |
| `PLOUDRLI_PUBLIC_ORIGIN` | Registrierter HTTPS-Ursprung von Ploudrli ohne Pfad |
| `PLOUDRLI_KEYCLOAK_ISSUER` | `https://192.168.1.216:19443/realms/ploudrli-test` |
| `PLOUDRLI_KEYCLOAK_CA_FILE` | Lesbarer Pfad zur Test-CA für Keycloak |
| `PLOUDRLI_KEYCLOAK_CLIENT_ID` | `ploudrli`, vertraulicher Webclient |
| `PLOUDRLI_KEYCLOAK_CLIENT_SECRET_FILE` | Datei mit dem Secret des Webclients |
| `PLOUDRLI_KEYCLOAK_ENFORCE_ADMISSION` | Bei konfiguriertem Issuer ist die aktuelle Mitgliedschaft in `AP-Ploudrli` auch nach lokaler Passwortprüfung erforderlich. `1` verlangt die Prüfung bereits vor der Issuer-Konfiguration. |
| `OPENCLOUD_BASE_URL` | `https://opelcoud.joelduss.xyz` |
| `OPENCLOUD_CA_FILE` | Optionaler CA-Pfad für OpenCloud. Bei öffentlichem TLS gilt der Systemvertrauensspeicher. |
| `PLOUDRLI_OPENCLOUD_TOKEN_KEY_FILE` | Datei mit Fernet-Schlüsseln. Der erste Schlüssel verschlüsselt neue persönliche OpenCloud-Verbindungen und die getrennten Keycloak-Anmeldedaten je Browsersitzung. |
| `PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_ID` | `ploudrli-directory-reader`, lesender Dienstclient für Gruppen |
| `PLOUDRLI_KEYCLOAK_DIRECTORY_CLIENT_SECRET_FILE` | Separate Secretdatei dieses Dienstclients |

Bei aktiver Nutzung prüft Ploudrli die AD-Zulassung spätestens nach fünf Minuten erneut über Keycloak. Dafür braucht die Person keine OpenCloud-Verbindung. Entfällt die Zulassung, fordert Ploudrli zur neuen Anmeldung auf. Bei bereits vor dem Update eröffneten Sitzungen kann dies einmalig auch bei bestehender Zulassung erforderlich sein.

Im Webclient werden zwei Redirects am exakten Ploudrli-Ursprung registriert: `/api/clinic/v1/oidc/keycloak/callback` für die Anmeldung und `/api/clinic/v1/opencloud/connection/callback` für die persönliche Verbindung. Die persönliche Verbindung fordert den Scope `opencloud-api` an. Der Access-Token braucht die Audience `opencloud`. Das OpenCloud-Webinterface hat seinen eigenen Client.

Eine Person mit vorhandenem Ploudrli-Konto wird anhand der im Test-AD ausgelesenen Benutzer-`objectGUID` an ihre bisherige interne ID gebunden. Der Operator verwendet `flask --app src.app opencloud-bind --user-id <lokale-id> --object-guid <guid>`. Dafür benötigt er eine geprüfte Kontenmatrix. Bei der Anmeldung prüft Ploudrli die Signatur, den Issuer, die Audience und die individuelle Bindung.

Unter **Andere Dienste** lässt sich OpenCloud freigeben. Jede berechtigte Person verbindet danach ihr eigenes Konto. Im Speicherdialog wählt sie Zielordner, **Markdown (.md)** oder **Word (.docx)** und den Dateinamen. Ein belegter Name wird nicht überschrieben. Ist der Status unklar, prüft **Status prüfen** die Ablage. Der Ablauf für Mitarbeitende steht unter [Abhören, korrigieren und prüfen](../user-guide/transcripts.md#ein-gespeichertes-dokument-in-opencloud-ablegen). OpenCloud bestimmt die lesbaren Arbeitsbereiche und prüft das Schreibrecht am Ziel.

Der Dienstclient für den Gruppenkatalog besitzt im Testrealm `realm-management/view-users` mit den enthaltenen Leserechten `query-users` und `query-groups`. Der Client-Scope `kc-admin-api` ist für die Admin-REST-API aktiviert. Gruppen werden über den Realm und die stabile Keycloak-Gruppen-ID referenziert. Die AD-Benutzer-GUID, der OIDC-Subject einer Person und die Keycloak-ID einer Gruppe sind drei verschiedene Kennungen. [Keycloak Admin REST API](https://www.keycloak.org/docs-api/latest/rest-api/index.html)

### AD-Gruppen in Ploudrli zuordnen

1. Melden Sie sich mit einem zugelassenen Konto mit Standort- und Identitätsadministration an.
2. Öffnen Sie **Administration → Integrationen → Andere Dienste** (`/admin#/system/andere-dienste`). Prüfen Sie den angezeigten Issuer und den Verzeichnisstatus.
3. Wählen Sie eine AD-Gruppe und ein bestehendes Ploudrli-Ziel. Klicken Sie auf **Zuordnung hinzufügen** und danach auf **Zuordnungen speichern**.
4. Melden Sie eine berechtigte Testperson erneut an. Prüfen Sie ihren Zugriff im gewählten Pool oder in der gewählten Gruppe.
5. Eine Zuordnung lässt sich aus der Liste entfernen. Speichern Sie erneut und prüfen Sie den Entzug mit einer frischen Anmeldung. Schon vorher manuell vergebene Mitgliedschaften behalten ihre Herkunft.

Die Zugangsgruppe `AP-Ploudrli` ist Voraussetzung für die Anwendung. Die Zuordnung im Panel steuert die fachliche Arbeit innerhalb von Ploudrli. Datei- und Ordnerrechte vergibt OpenCloud. Die Einrichtung eines persönlichen Vaults erfordert die passende OpenCloud-Benutzerrolle.


## Lokaler Zugriff

Verwenden Sie Benutzername oder E-Mail-Adresse (Anmeldename des Kontos; es wird nie eine E-Mail versendet) und das lokale Passwort. Die Anmeldung benötigt eine aktive Klinik-Kontorichtlinie, einen gespeicherten unterstützten Passwort-Hash und die Richtlinie **Nur lokal** oder **Lokal und Entra**. Ein ausstehender Passwortwechsel oder eine Anmeldesperre verhindert den Zugriff. **Keine Anmelderichtlinie** bedeutet, dass ein Bestandskonto keine Klinik-Kontorichtlinie besitzt; es bezeichnet keinen externen Anbieter.

Die Klinikanmeldung verwendet kein **Angemeldet bleiben**. Sitzungen sind an die Sicherheitsversion des Kontos gebunden. Deaktivierung, das Ausstellen eines Rücksetzcodes und relevante Rollen- oder Anmelderichtlinienänderungen machen bestehende Sitzungen ungültig. Sensible Identitätsverwaltung benötigt zusätzlich eine lokale Anmeldung innerhalb der letzten fünf Minuten. Liegt die Anmeldung länger zurück, ist zuerst eine frische Anmeldung nötig.

Ohne Aktivität endet die Sitzung nach 15 Minuten. Eine laufende Aufnahme zählt als Aktivität. Spätestens nach 8 Stunden seit der Anmeldung endet sie in jedem Fall. **Abmelden** löscht die Sitzung in der Anwendungsdatenbank. Ein noch vorhandenes Browsercookie stellt sie nicht wieder her.

Neue Konten verwenden **Nur lokal**. Entra-Richtlinien im Kontoeditor aktivieren Entra nicht. **Nur Gerät** und **Nur Entra** erlauben keine lokale Passwortanmeldung. Das Deaktivieren eines externen Anbieters stellt den lokalen Passwortzugang eines Entra-only-Kontos nicht stillschweigend wieder her.

Der Klinik-Fork bietet keine Selbstregistrierung, E-Mail-Verifizierung oder Passwortwiederherstellung per E-Mail. Die Identitätsadministration legt Konten an und stellt lokale Einmalcodes aus. Der Anmeldeendpunkt unterstützt das Einlösen von Codes, die Anmeldeseite besitzt dafür derzeit aber kein Formular. [Benutzerverwaltung](user-management.md) beschreibt Bootstrap, Aktivierung, Entsperrung und Kontoübernahme.

## Kontoidentität und Berechtigungen

- Jeder Anmeldeweg muss zur vorhandenen internen `user.id` führen; Diktateigentümerschaft und Zuweisungen bleiben an diese ID gebunden.
- Es gibt keine Verknüpfung anhand übereinstimmender E-Mail-Adresse, UPN oder Anzeigenamen und keine Kontoanlage bei der ersten externen Anmeldung.
- Externe Rollen oder Gruppen-Claims erteilen nicht automatisch Klinikrollen, Poolmitgliedschaften oder Diktatrechte.
- Identitätsadministration und Fachrechte bleiben getrennt. Ein Identitätsadministrationskennzeichen allein erteilt keinen Diktatzugriff.

## Ursprüngliche Anmeldung und Tokens

Die ursprüngliche OIDC-Anmeldung und die Bedienelemente zur Kontoverknüpfung sind im Klinikmodus inaktiv. `ENABLE_SSO` und `SSO_*` aktivieren die Klinik-Identitätsadapter nicht. Der Klinik-Fork bietet auch keine allgemeine API v1 oder SSO-Tokenaustausch für beliebige Anwendungen; Tokens bleiben dem Importagenten vorbehalten. Die Systemobergrenzen halten `sso_api_tokens_enabled` und Tokenzugriff über URL-Abfrageparameter deaktiviert.

## Vorbereiteter Entra-Adapter

Der Entra-Code bereitet Authorization-Code-Anmeldung mit PKCE, State, Nonce, Issuer-/Mandantenprüfung und ausdrücklicher Verknüpfung zu einem vorhandenen Klinikkonto vor. Die Anwendung bindet ihn mit deaktivierter `EntraConfig` und verweigernder Austauschfunktion ein. Die Beispieldateien `auth.hybrid.example.json` und `auth.local.example.json` werden von dieser Anwendungseinbindung nicht geladen. Ihre Bearbeitung aktiviert keine Anmeldung.

Der vorbereitete Verknüpfungsablauf benötigt eine ausdrückliche Anfrage der Identitätsadministration und Bestätigung durch die Zielperson. Er ordnet Konten nicht über die E-Mail-Adresse zu. Ein bestätigter Übergang von ausschliesslich lokal zu ausschliesslich Entra erhält die interne Benutzer-ID, entfernt den lokalen Passwort-Hash, macht Wiederherstellungscodes ungültig und beendet Sitzungen. Er schützt die letzte lokal nutzbare Identitätsadministration. Dies sind vorbereitete Verhaltensweisen, keine Anleitung zur Aktivierung eines echten Verzeichnisses.

Die laufende Anwendungseinbindung hat keine Entra-Lebenszyklussynchronisierung. Das Sperren einer Person nur in Entra ersetzt nicht die Deaktivierung ihres Klinikkontos. Synthetische Anbietertests beweisen weder Mandantenanmeldung noch Conditional Access, MFA oder Offboarding gegen einen echten Anbieter.

## LDAP und Windows-Anmeldung

Das LDAP-Modul prüft ein deaktiviertes serverseitiges Föderationsprofil. Die Anwendung erstellt keine Verzeichnisverbindung und verarbeitet keine Verzeichnispasswörter von Endbenutzern. Das Profil bietet keine echte LDAP-Anmeldung oder Rollensynchronisierung.

Windows-Einmalanmeldung wird in diesem Fork nicht angeboten (siehe oben). Vom Client gelieferte Identitätsheader können keine Anmeldung erzeugen. Kein Browservorgang liest die lokalen Windows-Konten eines Arbeitsplatzes; WG-ADM-009 bleibt offen.

## Anbieter- und Verzeichnisstatus

`GET /api/clinic/v1/identity/providers` meldet in der aktuellen Anwendungseinbindung `entra`, `iwa` und `ldap` mit `enabled: false`. Der Eintrag `iwa` ist ein veralteter Platzhalter, der deaktiviert bleibt; er ist keine Anmeldemethode dieses Forks. Ein deaktivierter Anbietereinstieg antwortet mit `422 CAPABILITY_UNAVAILABLE` und **Anbieter nicht aktiviert**. Dies sind Klinik-Identitätsrouten, kein allgemeiner API-Tokenzugriff.

Unter **Administration → Personen & Zugriff → Verzeichnisabgleich** (`/admin#/verzeichnis`) sieht die Identitätsadministration, dass der Verzeichnisabgleich nicht aktiviert ist. **Lokale Konten verwalten** führt zur Kontoverwaltung zurück. Die Verzeichniskapazität meldet `directory_available: false`, `local_accounts: true`, `local_windows_accounts: "unavailable"` und die Lücke `WG-ADM-009`. Kein Verzeichnisanbieter ist registriert; Vorschau und Anwendung antworten mit `503 ldap_capability_unavailable`.

Der vorbereitete Verzeichnisabgleich verwendet unveränderliche externe Objekt-IDs und eine geprüfte Vorschau; er gleicht nicht anhand von Namen oder E-Mail-Adressen ab. Er ist kein nachgewiesener Verzeichnisimport oder Offboarding-Prozess. Behalten Sie die lokale Kontoverwaltung als Betriebsweg bei.

## Nachweisgrenzen

Die Aktivierung eines Anbieters benötigt vollständige Einbindung und echte Abnahmenachweise für den gewählten Mandanten oder das Verzeichnis. Lokale Fixtures und synthetische Schlüssel belegen keine Entra- oder LDAP-Abnahme. Die Sicherheitsabnahme lokaler Konten bleibt ebenfalls eine getrennte Bereitstellungsvoraussetzung; dieses Handbuch beschreibt Codeverhalten, keine Produktionsfreigabe.

Für lokale Anmeldung, Fehlversuche, Sperren und Passwortwechsel bestehen Audit-Ereignistypen. Vorbereitete Anbieterverknüpfungen haben getrennte SSO-Ereignistypen. [Auditprotokoll](audit-log.md) beschreibt Konfiguration und Abdeckung, [Benutzerverwaltung](user-management.md) die aktuellen Kontoverfahren.
