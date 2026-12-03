# OpenCloud-Testumgebung und freiwilliger Dokumentexport

Stand 2. Dezember 2026, ergänzt am 3. Dezember 2026 um die geplante Zuordnung von Keycloak- und AD-Gruppen. Ploudrli entwickelt auf `fork/dev`. Der lokale Stand der Testumgebung und die Produkt-WPs sind im [Arbeitsplan](../planning/OpenCloud_Arbeitspakete.md) festgehalten. Der folgende Arbeitsplan beschreibt den damaligen Auftragsstand. Der lokale Produktkandidat enthält inzwischen Katalog, Zuordnung, Administration und Export. Ausgeführte Produktprüfungen sind im [gemeinsamen Betriebshandbuch](../../deployment/opencloud-test/README.md#umfang) dokumentiert. Im fachlichen Plan vom 2. Dezember steht **https://opencloud.joeluduss.xyz**. Der Resolver des Testhosts konnte diesen Namen bei der Prüfung nicht auflösen. Die bestätigte und betriebene Testinstanz ist **https://opelcoud.joelduss.xyz/**; ihr HTTPS-Statusendpunkt antwortete mit 200 und Produktversion 9.1.1. Die dokumentierte Planadresse ist kein konfigurierter Alias.

## Bestehender Stand

| Baustein | Bestehender Einstieg und Nachweis |
| --- | --- |
| Dokumentkarte | `static/js/clinic/document-ui.js`, `downloadMarkdown()`, `wordHref`, `dirty`; `static/js/app-dialog.js` liefert vorhandene Dialog- und Fokusmuster. Die Karte bedient die Dokumentversion neben dem Diktat. |
| Gespeicherte Version | `src/clinic/dictation_documents.py` schreibt eine unveränderliche Versionskette. `current`, `get_for_dictation`, `doc.id`, `body_markdown` und `body_hash` bilden den Exportvertrag. Die bestehenden Rechteprüfungen laufen über `document_job.may_use` und `_visible`. |
| Markdown und Word | Der derzeitige Markdown-Download erstellt aus `doc.markdown` einen UTF-8-Blob, der aus dem gespeicherten `body_markdown` stammt. Word läuft bereits serverseitig über `routes_dictation_documents.download_docx` und `render_document_docx`, mit Briefkopf, Entwurfskennzeichnung und Version. Ein gemeinsamer kleiner Renderer muss für lokale und entfernte Ausgabe dieselben Eingaben erhalten. |
| Benutzer | Flask-Login, bestehende lokale IDs, serverseitige Identitätsprofile und kontrollierte Bindungen in `src/clinic/identity.py`, `entra_link_intent.py`, `routes_identity_providers.py`. Eine Flask-Sitzung ist signiert und für Access- oder Refresh-Tokens ungeeignet. |
| Testinfrastruktur | Bestehender Samba-DC `INT.SUEDHANG.CH`, LAM, bestehender Caddy. Separate Test-OU, geprüfter DNS-SAN und LDAPS-Port 636, am Host über Loopback 1636 erreichbar. Keycloak 26.8.2, PostgreSQL 17.12 und OpenCloud 9.1.1 mit persistenten Volumes. Details und Neustartbefehle stehen im [Betriebshandbuch](../../deployment/opencloud-test/README.md). |

## Persönlicher Vault, Team-Vaults und Klinik-Vault

«Vault», «Workspace» und «Arbeitsbereich» bezeichnen hier den Bereich, in dem die Person ihre Datei speichert. Die OpenCloud-Ressource ist ein persönlicher Space oder ein gemeinsamer Space. Ein ausdrücklich freigegebener fremder Ordner kann als weiterer Einstieg erscheinen. Der Speicherdialog führt alle lesbaren Einstiege zusammen. Die drei Nutzungsarten dienen der Orientierung und begrenzen weder Anzahl noch Auswahl. [OpenCloud – Working in teams with Spaces](https://docs.opencloud.eu/docs/user/spaces/)

| Nutzung | Ressource und Anzahl | Typischer Inhalt | Berechtigte Personen |
| --- | --- | --- | --- |
| Persönlich | Ein eigener persönlicher Space je Testbenutzer mit Rolle User | `Notizen/Arbeitsnotiz.md`, `Entwürfe/Berichtsentwurf.docx`, `Unterlagen/Schulung.pdf` | Eigentümer und ausdrücklich freigegebene Empfänger im jeweiligen Teilbereich |
| Team | Ein organisationsgebundener gemeinsamer Space je benötigtem Team; eine Person kann mehreren angehören | Etwa `Team Pflege/Sitzungen/2026-12-02_Protokoll.md`, Vorlagen oder Konzepte | Die dem jeweiligen Space zugeordneten Gruppen oder Mitglieder, gemäss ihren Space- und Ordnerrechten |
| Klinik | Ein gemeinsamer Space mit gewöhnlichen Fallordnern, Vorlagen und allgemeinen Unterlagen | Etwa `Klinik/Fälle/00004201/Notizen/Verlauf.md` oder `Klinik/Fälle/00004201/Berichte/Berichtsentwurf.docx` | Die vorgesehene Klinikgruppe kann gemeinsam in den Fallordnern arbeiten |

OpenCloud stellt der Rolle User einen persönlichen Space bereit. Neu eingerichtete Konten mit User Light erhalten standardmässig keinen. Ein Team bleibt unabhängig von persönlichen Freigaben seiner Mitglieder. Die Namen «Team Pflege», «Team Ärztlicher Dienst» und «Team Therapien» sind fachliche Beispiele. Auf der laufenden Instanz heissen die beiden Team-Spaces «Team Hauptklinik» und «Team Ambulanz». `Fälle` im Beispiel und `Faelle` auf dem Testhost sind tatsächliche, unterschiedlich geschriebene Ordnernamen. Der Dialog übernimmt jeden Namen so, wie OpenCloud ihn liefert. [User-Rollen](https://docs.opencloud.eu/docs/user/roles/user-roles/) · [Why Spaces?](https://docs.opencloud.eu/docs/user/spaces/why-spaces/)

Die Kopie erhält die effektiven Zugriffsrechte ihres Zielorts in OpenCloud. Beispiel: Ein in Ploudrli persönlicher Bericht, bewusst in ein Teamverzeichnis gespeichert, ist dort für die entsprechend berechtigten Teammitglieder lesbar. Die Ploudrli-Rechte am Original gelten weiterhin. Der Dialog zeigt vor dem Speichern den vollständigen Pfad und den Hinweis «Für die Kopie gelten die Zugriffsrechte dieses Ordners.» Ein zusätzlicher Freigabeschritt entfällt. Lesbare Ziele ohne Schreibrecht tragen «Nur lesen». [OpenCloud – Space-Rollen](https://docs.opencloud.eu/docs/user/roles/space-roles/)

Für die klinische Zusammenarbeit ist die gemeinsame Ablage vorgesehen. Das Beispiel `Klinik/Fälle/00004201/Notizen/Verlauf.md` entsteht allein durch die manuelle Ordnerwahl. Auch andere Fallordner, das Klinik-Hauptverzeichnis, allgemeine Unterordner oder andere zugängliche Spaces sind zulässige Ziele. Es gibt keine Kopplung zwischen Ordnernamen und FID. Enthält die gespeicherte Quelle sowohl eine strukturierte bestätigte Fallzuordnung als auch eine strukturierte Export-FID, müssen die beiden Zeichenfolgen exakt übereinstimmen. Bei widersprüchlichen bestätigten Angaben den Export anhalten und die Person zum Dokument zurückführen. Bei nur einer Angabe diese unverändert erhalten. Ohne FID unmittelbar fortfahren. Das Ziel und frei formulierter Text lösen keine Fallprüfung aus.

Obsidian kann einen lokalen Ordner mit Markdown-Notizen als eigenen Vault öffnen. Open WebUI verwendet «Workspace» für seine Modelle, Wissenssammlungen, Prompts und Werkzeuge. Der Ploudrli-Dialog greift ausschliesslich auf die konfigurierte OpenCloud-Instanz zu. [Obsidian – Manage vaults](https://obsidian.md/help/manage-vaults) · [Open WebUI – Workspace](https://docs.openwebui.com/features/workspace/)

## Dialog aus Benutzersicht

Die Dokumentkarte bekommt neben den vorhandenen Aktionen **In OpenCloud speichern…**. Der modale Dialog zeigt zuerst alle lesbaren Ablagen. Einzelne fremde Ordnerfreigaben erscheinen unter ihrem in OpenCloud verwendeten Namen. Bei mehreren gleichnamigen Zielen ist der Herkunftsbereich erkennbar. Persönliche, Team- und Klinikablagen verhalten sich gleich.

Nach der Auswahl sieht die Person den Vault und seinen aktuellen Pfad, darunter die tatsächlichen Unterordner. «Zurück» folgt dem Besuchsverlauf, «Eine Ebene nach oben» dem tatsächlichen Elternordner. Jede Komponente des Pfads ist per Tastatur bedienbar. Unterordner werden bei Bedarf geladen, ohne feste Tiefengrenze. Auch das Hauptverzeichnis ist ein gültiges Ziel.

Formatwahl **Markdown (.md)** oder **Word (.docx)**, editierbarer vorgeschlagener Name, sichtbare Endung, aktueller Ordner und **Speichern** stehen zusammen. Keine Vorwahl eines Falls. Bei reinem Leserecht erklärt der Dialog «Du kannst diesen Ordner ansehen. Wähle zum Speichern einen beschreibbaren Ordner.» Lesbare Kinder mit eigenen Schreibrechten bleiben anwählbar. Bei ungespeicherten Änderungen ist der Transfer gesperrt; «Zur Bearbeitung» lässt die Person bewusst speichern und die neue Version bestätigen. Escape und **Abbrechen** schliessen den Dialog vor dem Absenden ohne Schreibzugriff. Während der Übertragung zeigt der Dialog den Status und sperrt einen zweiten Klick.

Erfolg zeigt Dateiname, Zielpfad und **In OpenCloud öffnen**. Scheitert die Anmeldung, bleibt die Ordnerwahl sichtbar und die Person kann ihre eigene Verbindung erneuern. Eine neue Anmeldung startet keinen Schreibversuch. Mobil gelten dieselben Entscheidungen und Inhalte mit mindestens 48 px grossen Aktionen, Fokus-Rückgabe an die Dokumentkarte und einer auch bei langen Pfaden bedienbaren Navigation.

## Identität, Rechte und Administration

1. Das bestehende Test-AD führt Benutzer und Gruppen. Keycloak und OpenCloud verwenden getrennte, lesende LDAPS-Konten. Der Name des Test-DC ist im isolierten Docker-Netz eindeutig. Der Dienstzugriff erfordert die Test-CA und den Hostnamen. LAM bleibt die AD-Verwaltung. Test- und Produktivdomäne gleichen Namens werden nicht über beliebige Resolver gesucht.
2. Keycloak stellt OIDC für die Clients `web` und `ploudrli` bereit. Der vertrauliche Ploudrli-Client fordert für eine bewusste Benutzerverbindung zusätzlich `opencloud-api` an. Code Flow mit PKCE S256, exakte Callback-URI, Einmal-State, Nonce, Issuer, Signatur, Ablauf und Audience prüfen. Der normale App-Login allein eröffnet keinen OpenCloud-Zugriff. Der Testbeleg bestätigt Positiv- und Negativfall.
3. Schlüssel für die Verbindung sind lokale Benutzer-ID, konfigurierter Issuer und geprüfte AD-`objectGUID` mit korrekter Binärdekodierung; `(iss,sub)` zusätzlich an die bestehende Bindung prüfen. Kein Verknüpfen über Name oder E-Mail. Nach Konto-/Verbindungswechsel neue Autorisierung, alte Tokens nicht weiterverwenden. Lokaler Ploudrli-Login bleibt eigenständig verfügbar.
4. **Administration → Andere Dienste → OpenCloud** verwaltet Freigabe der Integration, feste Basisadresse, Issuer/Clientreferenz und technischen Status für berechtigte Administratoren. Geheimnisse stammen aus separaten serverseitigen Dateien. Benutzerbezogene Tokens getrennt und verschlüsselt speichern, mit vom Flask-Signaturschlüssel getrenntem Schlüssel. Kein Admin-Sammelzugriff. Protokolle enthalten stabile Ergebniskennungen und Statuscodes, keine Tokens, FIDs, Inhalte oder vollständigen Pfade.
5. OpenCloud liefert Sichtbarkeit und effektive Rechte. Direkte und verschachtelte Klinikmitgliedschaften werden tatsächlich geprüft. Für diese Instanz ist die Pflege-Untergruppe zusätzlich direkt am selben Klinik-Space als Editor berechtigt. Raumverwaltung und globaler Administrator bleiben getrennt. Ploudrli verwaltet weder Gruppenkopien noch FID-Rechte. Allgemeine Dokumente ohne FID sind gleichberechtigt.
6. Eine vorhandene FID aus Inhalt oder Exportmetadaten bleibt exakt die vorhandene Zeichenfolge. `00004201`, `00142`, `142` und `FID-0007` sind gültige unterschiedliche Testwerte. Keine Konvertierung, keine Normalisierung und keine Ableitung aus dem Zielordner. Dieses Feature legt keine Fallordner an und versendet nichts an KIS oder Mayan.
7. **Administration → Andere Dienste → Keycloak** ordnet ausgewählte Realm-Gruppen bestehenden lokalen Ploudrli-Gruppen zu. Das Active Directory bleibt an der bestehenden Keycloak-Föderation. Ploudrli öffnet dafür kein zweites LDAP. Der Dienstclient `ploudrli-directory-reader` liest nur mit `realm-management/view-users`, darin `query-users` und `query-groups`, plus dem Scope `kc-admin-api`. Er ist kein reguläres Exporttoken. Zuordnungen verwenden stabile Kennungen. Sie vergeben keine globale Administratorrolle, legen keine Rolle und keine Gruppe an und lassen manuelle Mitgliedschaften bestehen. Wer nicht in AP-Ploudrli ist, erhält dadurch keinen Ploudrli-Zugang. OpenCloud entscheidet Datei- und Space-Rechte weiterhin selbst.

### Zugänge über AD-Anwendungsgruppen

| Gruppe im Südhang-Test-AD | Bestätigte Mitgliedschaft | Zugang und Abnahme |
| --- | --- | --- |
| AP-Ploudrli | Alle 17 Personas aus «Klinik – Versorgung und Patientendokumentation» | Reguläre Ploudrli-Nutzung setzt die Mitgliedschaft voraus. Die bestehende Fachrolle bestimmt, was die Person innerhalb von Ploudrli tun darf. Berechtigten und ausgeschlossenen Benutzer auch mit bestehender SSO-Sitzung prüfen. |
| AP-OpenCloud | Alle 33 Persona-Testkonten aus Klinik, Services und SAHAG | Benutzerbezogene OpenCloud-Anmeldung. Persönliche Ablagen, Teams und Klinik-Space haben weiterhin ihre jeweils in OpenCloud vergebenen Rechte. |

**Aktuelle Abnahme mit 33 Personen.** Alle 33 Persona-Konten und drei technische Konten authentifizierten sich über LDAPS. Die letzte Erweiterung legte nur Ramona Jakob (Patientenadministration) und Tobias Gasser (Küche) an. GUIDs, Kennwortzeitstempel und direkte Mitgliedschaften der 31 bestehenden Personen blieben erhalten. Beide neuen Personen erhielten ausschliesslich AP-OpenCloud. Die Pflegepersona deckt auch Abend- und Wochenendschichten ab. Ein erneuter Gruppen-Apply und der anschliessende Dry-run ergaben null Änderungen. [Konten und LDAPS](../evidence/opencloud/ad-personas-33.json) · [Mitgliedschaften](../evidence/opencloud/ad-appgruppen-33.json)

Am Ploudrli-Testclient erhielten alle 17 Klinikpersonen einschliesslich Lars Blaser und Mirjam Wenger einen gültigen Autorisierungscode. Alle 15 Services-Personen und die SAHAG-Person wurden mit neuer Anmeldung und bestehender OpenCloud-SSO abgewiesen. Alle 33 erreichten OpenCloud Graph im eigenen Benutzerkontext mit HTTP 200. Der technische Betreiber wurde separat geprüft. In Chromium öffneten Pflege und CEO jeweils ihren persönlichen Space. Mit derselben SSO-Sitzung erhielt die Pflegeperson den Ploudrli-Code und der CEO HTTP 401. Die Browserprüfung endete vor dem Produktcallback. Die vollständige Produktabnahme erfolgt in OC-12a und OC-16b. [Einzelergebnisse für 33 Personen](../evidence/opencloud/keycloak-appgruppen-33.json) · [Chromium-Gegenproben im ersten 27er-Lauf](../evidence/opencloud/keycloak-appgruppen.json)

Vor der Erweiterung um Patientenadministration und Küche war die Konfiguration bereits mit 31 Personen und denselben 17 Klinikzugängen geprüft. [31er-Kontenmatrix](../evidence/opencloud/ad-personas-31.json) · [31er-Gruppenabgleich](../evidence/opencloud/ad-appgruppen-31.json) · [31er-Anmeldeprüfung](../evidence/opencloud/keycloak-appgruppen-31.json)

Der bisherige lokale Ploudrli-Login und seine internen Benutzer-IDs bleiben als Anmeldeweg erhalten. Für reguläre Produktkonten prüft OC-12a dieselbe Zugangsvoraussetzung auch bei lokaler Anmeldung. Sitzungen und bereits ausgegebene Tokens nach Rechteentzug werden mit ihrer tatsächlichen Verzögerung gemessen.

Die Auswahl von Interviewthemen folgt der Aufgabe der Persona. Fragen zum Diktieren erhalten nur klinisch tätige Diktierende. Mitglieder der Klinik Services können zu ihren OpenCloud-Abläufen befragt werden.

## Keycloak-Gruppen auf lokale Ploudrli-Gruppen

Planung, die bereits geschriebene Leser-Quittung und die noch ausstehende Produktabnahme bleiben getrennt. OC-18 bis OC-21 setzen diese Ergänzung um. Die oben gemessenen 17 Ploudrli-Zugänge und 33 OpenCloud-Zugänge ändern sich durch die Planung nicht.

### Planung

Eine Zuordnung bindet den konfigurierten Issuer und eine Keycloak-Realm-Gruppen-ID an genau eine bereits vorhandene lokale Gruppe (`group.id`). Die automatisch angelegte Mitgliedschaft hat die Rolle `member`. Zulässige Ziele sind nur Gruppen, die in Ploudrli schon existieren. `user.is_admin`, `is_identity_admin`, `create_groups` und die Gruppenrolle `admin` sind keine Ziele. Die Zuordnung legt weder eine Ploudrli-Rolle noch eine Ploudrli-Gruppe an und ändert Autor-Pools, Staff-Pools und klinische Grants nicht. Eine manuell gesetzte Mitgliedschaft oder eine manuell gesetzte Gruppenrolle bleibt bestehen. Entfernt wird nur eine Mitgliedschaft, deren einzige Herkunft die betreffende Zuordnung ist.

Angewendet wird sie bei einer erfolgreichen Keycloak-Anmeldung eines bereits verknüpften lokalen Kontos, das die bestehende AP-Ploudrli-Prüfung erfüllt. Ein fehlgeschlagener Verzeichnisleser ändert nichts. Die lokale Anmeldung ohne neuen Verzeichnisstand ändert die Zuordnung nicht. Solange die Integration ausgeschaltet ist, kommen keine neuen Mitgliedschaften hinzu; bereits angelegte Mitgliedschaften bleiben, bis die Zuordnungszeile bei eingeschalteter Integration und erfolgreicher Lesung entfernt wird. Personen ausserhalb von AP-Ploudrli erhalten weder den regulären Ploudrli-Zugang noch eine Mitgliedschaft aus dieser Zuordnung. Die 16 Services- und SAHAG-Personen bleiben bei 17 von 33. Alle 33 behalten den OpenCloud-Zugang aus ihrer eigenen AP-OpenCloud-Mitgliedschaft. Die Zuordnung ruft OpenCloud nicht auf und verteilt keine Space-Rollen.

Der Katalogschlüssel ist die Realm-Gruppen-ID zusammen mit dem Issuer. AD-`objectGUID` und Keycloak-`sub` sind andere stabile Kennungen. Sie dienen der Prüfung der Föderation und der bestehenden Personenbindung. Sie ersetzen die Realm-Gruppen-ID nicht. Namen sind Anzeige, kein Schlüssel.

`GET /api/clinic/v1/admin/keycloak` und `PUT /api/clinic/v1/admin/keycloak` gelten für die aktive Site-Administration. GET liefert `enabled`, den serverseitig konfigurierten Issuer, `revision`, den Verzeichnisstatus, den Gruppenkatalog, die bestehenden lokalen Gruppen und die gespeicherten Zuordnungen. PUT ersetzt nur `enabled` und die Zuordnungen. Der Browser sendet `X-CSRF-Token` und `If-Match` mit der zuletzt gelesenen Revision. Ohne `If-Match` antwortet die Schnittstelle mit 428, bei unlesbarer Revision mit 400, bei veralteter Revision mit 409, ohne Adminrecht oder ohne gültiges CSRF mit 403 und bei unbekanntem oder administrativem Ziel mit 422. Die erste gespeicherte Revision ist 1. Antwort und Protokoll enthalten kein Token, kein Client-Secret und keinen Verzeichnispfad. Der persönliche OpenCloud-Export bleibt am eigenen Benutzertoken.

### Gemessen

Die Leser-Quittung stammt aus dem Geschwisterworktree `oc-directory-reader`, Commit `b71c43590`, Datei `deployment/opencloud-test/identity/evidence/directory-reader.json`, Zeitpunkt `2026-12-03T05:52:36.676048+00:00`, Realm `ploudrli-test`, Client `ploudrli-directory-reader`. Diese Planungssitzung hat den Live-Lauf nicht wiederholt. Die Quittung nennt als signierte Token-Rollen genau `query-groups`, `query-users` und `view-users`. `GET` auf `/components`, `/clients` und `/admin-events` erhielt jeweils 403. Gruppen wurden mit Seitengrösse 2 in vier Seiten gelesen und mit Seitengrösse 3 erneut; die Kennungen blieben gleich. Für `p-pflege` ist die indirekte Klinikmitgliedschaft bestätigt.

Die Einrichtung in demselben Commit setzt `view-users` und den Client-Scope `kc-admin-api`. Die Quittung selbst speichert den Scope-Namen nicht. Ein Refresh- oder Exporttoken steht nicht in der Quittung. Der zugehörige Prüfer weist ein Refresh-Token zurück. Das ist der Beleg für den lesenden Client, nicht für den Produktkatalog und nicht für die Administrationsoberfläche.

Dieselben Personen und Gruppen tragen in den bereits gespeicherten AD-Belegen andere Kennungen. [Konten](../evidence/opencloud/ad-personas-33.json) · [AD-Gruppen](../evidence/opencloud/ad-appgruppen-33.json)

| Gegenstand | AD-objectGUID | Keycloak-Kennung in der Leser-Quittung |
| --- | --- | --- |
| `p-pflege` | `82294f5e-a3b1-4d8c-80b2-8eba124bb3f3` | Benutzer-ID `f7df6bc7-cb35-45f3-b28a-086675f6ae9c` |
| AP-Ploudrli | `d58802b1-3f14-493b-9ce4-e6b1b2ca3b7e` | Realm-Gruppe `1776ea33-fb61-4d7a-9a41-b42cb960b939` |
| AP-OpenCloud | `5c086ba8-5817-4afd-af34-212d9c39cc6c` | Realm-Gruppe `efe5a927-4998-4ba8-8378-6faf9ce68378` |

### Offene Abnahme

OC-18 liefert den Produktkatalog über denselben lesenden Client. OC-19 wendet die Zuordnung bei der Anmeldung an und hält die Grenze 17/33 ein. OC-20 stellt GET und PUT mit CSRF und Revision sowie den Abschnitt unter Andere Dienste bereit. OC-21 prüft den Ablauf auf der Testumgebung, einschliesslich einer Klinikperson, einer Person ausserhalb von AP-Ploudrli und einer abgelehnten veralteten Revision. Bei der Erstellung dieser vier Aufträge lag die Leser-Quittung vor. Der integrierte Kandidat enthält inzwischen die produktseitigen Endpunkte und Zuordnungen. Eine spätere Live-Abnahme wird anhand ihrer eigenen Prüfquittung bewertet.

## HTTP-Vertrag für die Produkt-WPs

Die Namen sind für die Implementierung vereinbart. Die Tabelle hält den vereinbarten Vertrag der Produktaufträge fest. Alle Routen verwenden die bestehende Sitzung, die registrierte Klinik-Routenpolicy und bei mutierenden Methoden den bestehenden CSRF-Schutz.

| Methode und Route unter `/api/clinic/v1` | Anforderung und Antwort |
| --- | --- |
| `GET /opencloud/connection` | `{enabled, connected, needs_reauth}`, kein Token im Browser. |
| `POST /opencloud/connection`, `GET /opencloud/connection/callback`, `DELETE /opencloud/connection` | Bewusste Verbindung starten, einmaligen Auth-Code serverseitig einlösen oder die eigene Verbindung trennen. Die App verknüpft nur die geprüfte eigene Benutzeridentität. |
| `GET /opencloud/targets` | Server folgt den Seiten der Drives und der eingehenden Freigaben. Antwort `{items:[{id,label,kind,canWrite}],cursor}`; IDs und Cursor sind gebunden an Benutzer, Instanz und OpenCloud-Ressource. «Weitere laden» oder automatisches Nachladen bis zur vollständigen Liste. |
| `GET /opencloud/folders?parent=<id>&cursor=<opaque>` | `{here:{id,label,canWrite,reason}, trail:[{id,label}], items:[{id,label,canWrite}],cursor}`. Nur lesbare Ordner. Serveranfragen laufen ausschliesslich unter dem aktuellen Benutzer. |
| `POST /dictations/<did>/document/<version>/opencloud` | `{folder_id,filename,format,operation_id}`, `format=md\|docx`, `operation_id` vom Client einmal pro bestätigtem Inhalt/Ziel. Browser liefert weder Bytes noch URLs noch FID. `201 {state:"saved",filename,open_url}`; bei ungeklärtem Status `202 {state:"checking",operation_id}`. |
| `GET /opencloud/operations/<id>` | Nur der Eigentümer erhält `checking, saved, conflict` oder `failed`, einen verständlichen Grund sowie den bestätigten Öffnungslink bei Erfolg. Wiederholung derselben Anfrage benennt dieselbe Operation. |
| `GET/PATCH /admin/opencloud` | Bestehende Adminberechtigung; Felder für Aktivierung, registrierte Verbindung und Status. Keine Tokenwerte. Kunden- oder Browser-URLs werden nie direkt als DAV-Ziel verwendet. |
| `GET/PUT /admin/keycloak` | Aktive Site-Administration. GET liefert Aktivierung, konfigurierten Issuer, Realm-Gruppenkatalog, bestehende lokale Gruppen, explizite Zuordnungen und `revision`. PUT ersetzt Aktivierung und Zuordnungen. Pflicht bei PUT: `X-CSRF-Token` und `If-Match` der gelesenen Revision. Ohne If-Match 428, unlesbar 400, veraltet 409, ohne Adminrecht oder ohne gültiges CSRF 403, unbekanntes oder administratives Ziel 422. Keine Token, Secrets oder Verzeichnispfade. |

Graph `GET /graph/v1beta1/me/drives` liefert Space-IDs, `root.webDavUrl` und die persönliche Ablage. `GET /graph/v1beta1/me/drive/sharedWithMe` liefert zusätzliche Freigaben; bei fehlender `remoteItem.webDavUrl` funktioniert die serverseitig verifizierte Mount-ID des Benutzers auf `/dav/spaces/{id}/`. Folgeseiten nur am konfigurierten HTTPS-Origin mit zulässigem Pfad annehmen. Berechtigungen, IDs und Navigierbarkeit mit DAV `PROPFIND Depth: 0/1` und den tatsächlich zurückgegebenen `DAV:resourcetype`, `oc:fileid` und `oc:permissions` auflösen. Laufende Operationen bei verlorener Sichtbarkeit mit generischer Meldung beenden.

Beim Speichern Namensregeln der Instanz anwenden, insbesondere leeren Namen, Pfadtrenner, `.`/`..`, Steuerzeichen und widersprechende Endung zurückweisen. Quellrecht, aktuelle bestätigte Dokument-ID, Zielidentität und Schreibrecht erneut prüfen. Die übertragene Quellversion bleibt unveränderlich. Mit einem eindeutigen Schlüssel aus Benutzer und Operation lokal reservieren; dieselbe ID mit anderen Parametern ergibt 409. Der Klick darf nur einmal remote schreiben. Ein Timeout wird durch Lesen des konkreten Zielobjekts, dessen Identität und der erwarteten Bytes geklärt. Der gleiche Inhalt einer vorhandenen Fremddatei ist allein kein Beweis für den eigenen Erfolg. Bei weiter unklarem Ergebnis weder Erfolg noch automatischen neuen Upload melden. 401 verlangt persönliche Neuanmeldung; 403/404 bedeutet fehlende Rechte/Sichtbarkeit; 409 bedeutet Namenskonflikt oder veraltete Quelle. Quelle, Freigaben und Downloads bleiben erhalten.

**Speichern ohne Überschreiben.** OpenCloud 9.1.1 akzeptierte einen zweiten PUT trotz `If-None-Match: *` bei Markdown und Word jeweils mit 204. Die Testbefüllung hat einen geeigneten Ablauf mit einer exklusiven DAV-Schreibsperre direkt auf dem gewählten Namen belegt. Erst nach dem bewussten Speichern-Klick darf LOCK eine leere Datei reservieren. Nur bei 201 und gültigem Lock-Token erfasst Ploudrli die neue Remote-ID und sendet die Bytes unter der Sperre. Bei 200 existierte das Ziel bereits: sofort UNLOCK, Konflikt anzeigen. 423 bedeutet belegt. Nach dem PUT Remote-ID und Inhalt prüfen, Sperre freigeben. 30 neue Dateien wurden so geschrieben. Beim vorhandenen Namen zeigte das Protokoll ausschliesslich LOCK 200 und UNLOCK 204; ID und SHA-256 blieben erhalten. Der ebenfalls geprüfte MOVE mit Overwrite:F ergab sequenziell 201/412. Für die Produktimplementation ist LOCK vereinbart. [WebDAV-Schreibsperren gemäss RFC 4918](https://www.rfc-editor.org/rfc/rfc4918#section-9.10)

Bei Unterbruch ist nach einer erfolgreichen Reservierung vorübergehend eine leere Datei möglich. Reservierte Remote-ID und Ablauf der Sperre serverseitig an die Operation binden; Sperrtoken wie Zugangsdaten behandeln. Nur eine zweifelsfrei eigene leere Reservierung unter noch gültiger Sperre darf entfernt werden. Bei verlorener LOCK-Antwort oder unsicherer Zuordnung Status offen lassen und keine fremde Datei bearbeiten. Nachweis mit eigenen parallelen App-Aufträgen in der eigenen Persistenzschicht und nach einer unterbrochenen Übertragung gehört zur Produktabnahme.

## Testaufbau, Fälle und Evidenz

Die ursprüngliche Space-Abnahme umfasste zwölf Personen aus dem Originalpanel, einen separaten OpenCloud-Administrator, zwei AD-Lesekonten, zwölf persönliche Ablagen, zwei Teams mit verschiedenen Mitgliedschaften, Klinik und Lesemappe. Die später hinzugefügten Konten und die Anwendungszugänge sind oben separat nachgewiesen. Die fremde Teilfreigabe an `p-schreibkraft-ambi` ist ein eigener Test. Prüfdaten liegen in drei synthetischen Fallordnern. Der lokale CPU-Generator erzeugt und prüft DOCX, XLSX, Text- und Scan-PDF, WAV mit Referenztext, Markdown und MP4 mit PNG-Bildfolge. Excel, PDF und Video sind Testmaterial für die Ablage. Der manuelle Produktexport bietet Markdown und Word.

| Prüfbereich | Status und Nachweis |
| --- | --- |
| Trust und Identität | Echte LDAPS-Binds, GUID-Matrix, Personenzuordnung, Graph-Audience und zwölf getrennte persönliche Ablagen. |
| Navigation und ACL | Zugriff auf tiefe reale Ordner und fremde Freigabe, Lesen im Nur-Lese-Bereich und verweigerter PUT, direkter Ausschluss fremder Team-IDs. Test über Root, mehrere Ebenen und idempotentes Seed. |
| Persistenz und Inhalte | Nach Neustart der drei neuen Dienste zwölf identische persönliche und vier identische Projekt-IDs. 30 über HTTPS übertragene synthetische Nutzdateien mit **2 819 226 Bytes** bytegenau gelesen. Der zweite Datensatz mit Word-Tabellen, zwei Excel-Blättern und gerenderten Scan-Seiten liegt separat im Klinik-Vault. Bei wiederholter Testbefüllung waren die IDs und alle 3 036 501 Bytes der 30 Dateien identisch. Regulärer Chromium-Login öffnete die persönliche Markdown-Datei im Texteditor. Der DOCX-Link öffnete als dieselbe Person den gewählten Klinik-Unterordner mit Dateidetails und Download. |
| Entzug | Gruppenentzug bei der ersten Messung nach 0,3 s wirksam. Nach Kontosperre kein neuer Login bei 0,3 s, bestehender DAV-Zugriff noch 207, bei 10,4 s 401. Ausgangszustand anschliessend bestätigt. Gemessene Intervalle sind keine allgemeine Zusicherung. |
| Ausstehende Produkt-E2E | Beide Formate aus gespeichertem Ploudrli-Dokument, keine Schreibung beim Browsen/Abbrechen, Navigation/History/Breadcrumbs auf Desktop und Mobil, unsaubere lokale Version, Doppelklick, Serverkonflikt, Netzverlust und Wiederfinden als derselbe Nutzer. Synthetische Clips und reine API-Prüfungen ersetzen diese Schritte nicht. |

Die vorliegenden Betriebsbelege sind im Belegpaket und unter `/var/lib/ploudrli-oc-test/evidence` auf dem Testhost gespeichert. Zu den technischen Grundlagen siehe [offizielle Graph-Spaces-API](https://docs.opencloud.eu/docs/dev/server/apis/http/graph/spaces/), [WebDAV-API](https://docs.opencloud.eu/docs/dev/server/apis/http/webdav/), [OpenCloud mit Keycloak](https://docs.opencloud.eu/docs/admin/configuration/authentication-and-user-management/keycloak/) und [Keycloak LDAP-Föderation](https://www.keycloak.org/docs/latest/server_admin/index.html).

### Prüffälle mit zugeordnetem Testkonto

| Testperson | Empirische oder geforderte Handlung |
| --- | --- |
| `sozialarbeit` / `p-sozialarbeit` | Direktes Klinikmitglied. Fall `00004201` und allgemeinen Ordner ohne FID speichern, Ziel wechseln, FID beibehalten. |
| `pflege` / `p-pflege` | Klinikzugriff über Untergruppe. Klinikdatei lesen und tiefes beschreibbares Ziel prüfen. |
| `psychologe_ambulant` / `p-psychologin-biel` | Fall `00142` im Team Ambulanz oder persönlichen Bereich auswählen. Speicherung im Klinik-Vault verweigert. |
| `arzt_ambulant` / `p-arzt-ambi` | Getrennten Fall `142` im ambulanten Team verwenden und von `00142` unterscheiden. |
| `leitung_schreibdienst` / `p-leitung-sd` | Beide Team-Vaults und Klinik auffinden. Bei gleichen Ordnernamen aktuellen Vault erkennen. |
| `schreibkraft_ambulant` / `p-schreibkraft-ambi` | Eingehende Teilfreigabe wählen, bis zum freigegebenen Stamm nach oben navigieren. |
| `datenschutz` / `p-datenschutz` | Lesemappe ansehen, Speichern dort gesperrt. Schreibzugriff im persönlichen Bereich. |
| `klinik_it` / `p-klinik-it` | Persönlicher Bereich, keine Klinikberechtigung. Der direkte Zugriff auf eine bekannte Klinik-Ressource ist zu verweigern. |

Die übrigen vier Testkonten gehören zu Assistenzärztin, Chefarzt, Psychologie und Schreibkraft. Alle zwölf persönlichen Bereiche sind Bestandteil der Betriebsprüfung. Am zweiten Korpus wurden 17 Zugriffe mit echten Konten geprüft. Darunter waren ein persönliches DOCX, XLSX und MP4 im Team Ambulanz, ein lesbares Scan-PDF, ein indirekter Klinikzugriff und zwei verweigerte Klinikzugriffe. Für alle lesbaren Dateien stimmten Remote-ID und Bytes. Die vollständige Matrix mit tatsächlichen SAM-Namen, UPNs und AD-GUIDs liegt im Infrastrukturpaket unter `evidence/ad-matrix.json`.

## Simulierte Bedienprüfung

Die Originalpersonas Sozialarbeit (FID/Ordner), ambulante Psychologie (mobil/Netz), ambulanter Schreibdienst (Tastatur/Teams) und Leitung Schreibdienst (gemeinsame Klinikablage) wurden für den ersten Interviewversuch ausgewählt. Der Originalrunner erhielt beim konfigurierten Modell HTTP 429. Es entstanden keine Antworten und kein neuer `report.md` oder `raw.json`. [Laufbeleg](../evidence/opencloud/persona-interview.json)

Der frühere P16-Ausgabelauf mit zwölf Personas bemängelte den fehlenden Öffnen-Knopf, unklaren Zielort und die lange technische ID als Versionsanzeige. Im Dialog zeigen wir deshalb «In OpenCloud öffnen», den vollständigen Zielpfad und einen lesbaren Versionsstand. Originale beider Dateien auf dem Testhost: [P16-Bericht](/root/.local/share/tinytroupe/runs/20261128-005614-walkthrough-p16-ausgabe/report.md), [Rohantworten](/root/.local/share/tinytroupe/runs/20261128-005614-walkthrough-p16-ausgabe/raw.json).

Für die Gestaltungsvorlagen umfasst das Konzeptinterview alle zwölf Originalpersonas. Jede Rolle erhält eine eigene Aufgabe und später einen Desktop- und Mobil-Walkthrough. Später pro tatsächlicher Rolle nur eigene synthetische Staging-Ansicht und vorhandene Capture-Beschränkungen verwenden. Tastatur, Mobilansicht, Abbrechen, Fehlermeldung, eindeutige Zielwahl und Öffnen sind Aufgaben mit beobachtbarem Ergebnis. Eine simulierte Antwort wird im Bericht als solche gekennzeichnet.

## Verbindliche HTML-Vorlagen

Die [Dokumentkarte mit Speicherdialog](../../tests/fixtures/prototypes/opencloud-save/index.html) und die [Konto- und Administrationsansichten](../../tests/fixtures/prototypes/opencloud-connection/index.html) sind die Gestaltungsvorlage für OC-11, OC-12 und OC-15. Die [Aufgaben je Persona](../planning/OpenCloud_Gestaltungsvorlagen.md) und OC-16 regeln Konzeptinterview, lokale Browserprüfung und Abnahme auf Staging. Bei der Übernahme bleiben die Produktberechtigungen serverseitig. Die Testprofil- und Szenarioauswahl gehört ausschliesslich zur Offline-Vorschau.

Grok 4.7 prüfte die Vorlage unabhängig. Die daraus übernommenen Korrekturen und präzisierten Rollenaufgaben sind [mit Entscheidungen und Testfällen dokumentiert](../evidence/opencloud/gestaltung/grok-befund.md). Chromium bestätigte 28 Prüfgruppen für den Speicherdialog und vier für die Verbindungsansichten. Der [Lauf mit allen zwölf TinyTroupe-Rollen](../evidence/opencloud/gestaltung/blocker-evidence.json) wurde durch HTTP 429 vor der ersten Modellantwort blockiert.

Die beiden Originalrunner für die Konzeptbefragung starteten mit Grok am 2. Dezember 2026. Jeder erhielt sechs eindeutige Persona-IDs, denselben Kontext und 60 000 Tokens. [Startbeleg und Laufordner](../evidence/opencloud/gestaltung/interview-termin.json) sowie [Kommandos und Zusammenführung](../planning/OpenCloud_Gestaltungsvorlagen.md) sind dokumentiert.

Vera Aeschlimann ergänzt die zwölf klinischen Rollen als eigene Marketingperspektive für Corporate Identity, Corporate Design und Bedienbarkeit. OC-16c prüft mit ihr die synthetischen Staging-Aufnahmen separat. [Profil und Prüfauftrag](../planning/OpenCloud_Gestaltungsvorlagen.md)

Die Grok-Konzeptinterviews ergaben in den ersten zwei Gruppen zehn Originalantworten und 124 828 Tokens. Im genehmigten Nachlauf kamen die beiden fehlenden Stimmen hinzu (32 446 Tokens). Herkunft, Entscheidungen und Abnahmetests sind [pro Persona dokumentiert](../evidence/opencloud/gestaltung/interviews-grok/Auswertung.md).

Die [fachliche Persona-Matrix](../planning/Ploudrli-Personagruppen.md) enthält 17 Rollen in «Klinik – Versorgung und Patientendokumentation», 15 in «Klinik Services» und eine in der eigenständigen Südhang Arbeitsintegration & Handels AG (SAHAG). Die zwölf ursprünglichen Rollen gehören zum 2×6-Konzeptinterview. Zugehörigkeit zu einer Personagruppe verleiht keine Berechtigung.
