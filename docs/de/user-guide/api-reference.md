# Klinik-API-Referenz für Benutzer

[English](../../user-guide/api-reference.md) · Deutsch

Der Webclient nutzt die angemeldete Browsersitzung und prüft die Rechte am jeweiligen Diktat. Diese Lesezugriffe erklären, was die Oberfläche anzeigt. Für die tägliche Arbeit öffnen Sie die genannte Seite.

| Seite | Klinik-Aufruf | Ergebnis |
|---|---|---|
| **Aufnahmen** | `GET /api/clinic/v1/recordings` | Begrenzte Liste sichtbarer Diktate mit Verarbeitungsstand. |
| **Arbeitsliste** | `GET /api/clinic/v1/worklist` | Arbeit und Zuweisungen, die das angemeldete Konto sehen darf. |
| **Diktatdetails** | `GET /api/clinic/v1/dictations/{id}/detail` | Erlaubte Metadaten und verfügbare Aktionen zu einem Diktat. |
| **Prüfen und Freigeben** | `GET /api/clinic/v1/dictations/{id}/review` | Prüfstand und Fassungen, an die eine Entscheidung gebunden wäre. |

Fachliche Änderungen sind eigene Schreibvorgänge. Beim Speichern einer Korrektur übermittelt der Schreibplatz die aktuelle Revision und die Bearbeitungssperre. Der Server prüft diese zusammen mit Sitzung, CSRF-Schutz und Fachrecht. Bei veraltetem Stand laden und vergleichen Sie die Fassungen. Die Sicht auf Metadaten erteilt kein Recht zur Wiedergabe oder zum Originalaudio-Export.

Der registrierte Importer verwendet seinen eigenen Maschinenkanal unter `/api/clinic/v1/agent` (und der Gerätedienst `/api/clinic/v1/device-service`). Die ursprüngliche Speakr-API unter `/api/v1` ist davon getrennt; persönliche API-Tokens sind im Klinikbetrieb deaktiviert. Für bestehende Upstream-Integrationen enthält der Anhang die unveränderten technischen Scope-Bezeichnungen. Sie schalten keine Klinik-Benutzertokens frei. Der zugelassene Geräteimport ist unter [Diktiergeräte und Windows-Import](../admin-guide/devices.md) beschrieben.

<details markdown="1">
<summary>Scope-Vertrag der ursprünglichen Speakr-API v1</summary>

```http
GET /api/v1/tokens/current
```

**Scope:** none (any valid token)

```http
POST /api/v1/tokens/exchange
```

**Scope:** none (any valid token passes the scope check, but only an SSO access token is accepted)

```http
GET /api/v1/sso/status?client_id=CLIENT_ID
```

**Scope:** none (no authentication; a token sent here is ignored). Requests are limited per IP address.

```http
DELETE /api/v1/tokens/current
```

**Scope:** none (any valid token, full or scoped)

```http
GET /api/v1/capabilities
```

**Scope:** none (any valid token or a signed-in session)

```http
GET /api/v1/stats
```

**Scope:** `read`

```http
GET /api/v1/users/me
```

**Scope:** `read`

```http
GET /api/v1/recordings
```

**Scope:** `read`

```http
GET /api/v1/recordings/changes
```

**Scope:** Browsersitzung erforderlich. Dieser Endpunkt ignoriert API-Tokens.

```http
GET /api/v1/recordings/{id}
```

**Scope:** `read`

```http
GET /api/v1/recordings/{id}/transcript
```

**Scope:** `read`

```http
GET /api/v1/recordings/{id}/summary
```

**Scope:** `read`

```http
GET /api/v1/recordings/{id}/notes
```

**Scope:** `read`

```http
GET /api/v1/recordings/{id}/status
```

**Scope:** `read`

```http
PATCH /api/v1/recordings/{id}
```

**Scope:** `write`

```http
PUT /api/v1/recordings/{id}/notes
```

**Scope:** `write`

```http
PUT /api/v1/recordings/{id}/summary
```

**Scope:** `write`

```http
POST /api/v1/recordings/{id}/delete-audio
```

**Scope:** `delete`

```http
DELETE /api/v1/recordings/{id}
```

**Scope:** `delete`

```http
GET /api/v1/search
```

**Scope:** `read`

```http
GET /api/v1/recordings/{id}/speakers
```

**Scope:** `read`

```http
POST /api/v1/recordings/{id}/transcribe
```

**Scope:** `process`

```http
POST /api/v1/recordings/{id}/summarize
```

**Scope:** `process`

```http
GET /api/v1/recordings/{id}/audio
```

**Scope:** `read`

```http
PATCH /api/v1/recordings/batch
```

**Scope:** `write`

```http
DELETE /api/v1/recordings/batch
```

**Scope:** `delete`

```http
POST /api/v1/recordings/batch/transcribe
```

**Scope:** `process`

</details>

[Handbuch der Originalversion](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/user-guide/api-reference.md)
