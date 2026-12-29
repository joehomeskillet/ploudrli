# Clinic administration

[Deutsch](../de/admin-guide/index.md)

This guide describes Ploudrli, the standalone clinic dictation app. The clinic behaviour is the only behaviour; there is no mode switch, and a leftover `CLINIC_MODE` variable changes nothing. Recording, playback, correction and dictation management run in the web client. The only local application under `apps/windows-import` holds the import agent (files from approved devices and folders) and the device service (`Ploudrli.DeviceService`); neither is a native dictation, playback or Office-automation client.

The shipped `local-web-parity-lab` contract is for synthetic data and sets `allow_real_data` and `production_approved` to `false`. A feature described as available here is present in the code; that is not clinical approval, proof of real-device operation or a claim of complete legacy parity.

## Open administration

An account with **Administrationsrolle** (site administration) opens **Administration** at `/admin` (landing page: **Benutzer**, `/admin#/benutzer`). Authorised team leads use `/group-management` (**Team verwalten**) with the same unified shell showing their permitted views. Administration covers **22 pages in six collapsible groups** plus direct search via **Seite suchen**:

| Navigation group | Pages and direct addresses | Guidance |
| --- | --- | --- |
| **Personen & Zugriff** | **Benutzer** (`/admin#/benutzer`), **Sekretariate** (`/admin#/schreibkraefte-pools`), **Diktierende** (`/admin#/diktierende`), **Verzeichnisabgleich** (`/admin#/verzeichnis`) | [Accounts](user-management.md), [pools](group-management.md), [identity providers](sso-setup.md) |
| **Diktat & Workflow** | **Kategorien** (`/admin#/kategorien`), **Regeln** (`/admin#/regeln`), **Spalten** (`/admin#/spalten`), **Abnahme je Diktat** (`/admin#/abnahme`) | Metadata, rules, columns and per-dictation acceptance policy ([Pools and permissions](group-management.md)) |
| **Sprache & Vorlagen** | **Wortschatz** (`/admin#/wortschatz`), **Befehle und Vorlagen** (`/admin#/befehle-vorlagen`: commands, text blocks, templates), **Diktatvorlagen** (`/admin#/system/diktatvorlagen`), **Sprachprofile** (`/admin#/sprachprofile`) | Vocabulary, text blocks, per-type templates, global summary prompt and [local ASR](whisperx-setup.md) |
| **System & Verarbeitung** | **Verarbeitung** (`/admin#/verarbeitung`), **Systemeinstellungen** (`/admin#/system/einstellungen`), **Modellwahl** (`/admin#/system/modelle`), **Vorgaben** (`/admin#/vorgaben`) | [Job health](statistics.md), [system settings](system-settings.md), [models](model-configuration.md), central workstation presets |
| **Integrationen** | **Import** (`/admin#/import`), **Diktiergeräte** (`/admin#/diktiergeraete`), **Andere Dienste** (`/admin#/system/andere-dienste`) | [Devices and Windows import](devices.md), [recording sessions](recording-sessions.md), OpenCloud/Keycloak ([sign-in](sso-setup.md)) |
| **Protokolle & Auswertungen** | **Systemstatistik** (`/admin#/system/statistik`), **Diktatverlauf** (`/admin#/diktatverlauf`; alias `/admin#/aktivitaet`), **Systemprotokoll** (`/admin#/system/audit`) | [Statistics and processing](statistics.md), [audit log](audit-log.md) |

- Each section saves independently; there is no global Save button across all pages.
- Lists and forms use unified loading, empty and error states (`Wird geladen …`, explicit error message instead of an empty list) as well as modal dialogs.
- Most panels probe their API permissions before display; a refused probe hides the page and shows **«…» ist für dieses Konto nicht freigegeben.** A visible page does not establish that every action is enabled. In particular, scoped statistics behind **Diktatverlauf** lack an application workflow for granting access; **Systemstatistik** remains available to site administration.
- The profile menu (initials in the header) includes **Einstellungen**, **Verbindungsstatus / Entwürfe**, **Konto**, **Ressourcen**, **Administration** (or **Team verwalten**) and **Diktat und Ausgabe** (**Live-Diktat**, **Archiv**, **Dateien und Geräteimport**).

## Choose the correct role

| Role or right | What it grants | What it does not grant |
| --- | --- | --- |
| **Administrationsrolle** | Access to administration; several clinic actions additionally require a clinic account with status **Aktiv** | Automatic permission to edit, export or release other people's dictations |
| Active site administrator | Audited access to view/play clinic dictations and read their corrections; pool and permission administration | A general exemption from edit, export, release or original-audio rights |
| **Identitätsadministration** | Together with site administration and recent local authentication: create/edit accounts, manage role flags, deactivate/reactivate and issue permitted one-time codes | Additional dictation rights from the identity flag itself |
| **Leitung** (pool lead) | Coordinates assignment within the routed staff pool, subject to the assignment policy | Site administration, account administration or unrestricted content access |
| **Fachrechte** | Explicit actions scoped to own dictations, a pool or all dictations | Permission outside the granted action/scope |
| **Freigeben** | The separate release permission used by acceptance and release workflow actions | Implicit permission from being an administrator or author |
| **Originalaudio exportieren** | The separate original-audio export permission | Permission implied by playback or text export |

Authors have safe defaults to view, play and edit their own dictations. Other actions require explicit rights. Matching denies normally win; active site administrators' view/play/correction-read access is an explicit policy exception and is audited. A read or playback grant never implies permission to change the dictation.

Local account administration requires both role flags, an active account and recent local authentication. One-time codes replace administrator-set passwords. Accounts are deactivated rather than deleted. See [user management](user-management.md) for account recovery, limits and the reauthentication conditions.

Author pools organise author resources and visibility. Staff pools organise responsibility for processing. They are distinct, with explicit routing between them. See [pools and permissions](group-management.md) for membership, leadership, validity and assignment rules.

**Abnahme je Diktat** configures whether a dictation requires acceptance and who may accept. Publishing the policy requires active site administration. Final release also depends on the workflow. The KIS integration is read-only: the KIS opens Ploudrli with a case (Fall) ID as URL context, and Ploudrli shows only dictations linked to that case that the user may already see. Nothing is delivered or written back to the KIS (tested only against a simulator so far).

## Clinic policy and processing

The clinic policy always applies. Its contract files come from `clinic-spec/config` or `CLINIC_CONFIG_DIR`. Features are denied by default; unknown routes are refused. Ordinary system settings cannot lift clinic policy ceilings. Generative summaries require a local text model.

Speech recognition uses local services. The OpenAI-compatible ASR path and optional GPU target check their endpoint's locality; the `asr_endpoint` connector does not, so operations must keep `ASR_BASE_URL` local. GPU-first processing is optional and falls back once to the CPU path for the documented failure cases. Hotwords and profile hints are not acoustic training. See [local ASR setup](whisperx-setup.md).

**Modellwahl** and revision-bound **KI-Zusammenfassung** are part of the current build. A local text model, permissions and summary preferences determine whether a summary can be generated. The transcript remains separate. See [models](model-configuration.md) and [prompts](prompts.md) for the remaining settings.

## Removed upstream features

Ploudrli does not offer recording chat, the assistant (Inquire) page and its semantic index, event/calendar extraction, public share links, internal shares, webhooks, the general API v1, incognito mode, cloud ASR connectors, folders, tags, transcript templates, self-registration, mail of any kind (no SMTP, no notification or processing mail, no EML download), Windows single sign-on (no IWA, Negotiate or Kerberos), PDF or image attachments, document import, Citrix/RDP/ICA sessions, the What's-New popup or hard automatic deletion. Machine tokens are reserved for the import agent and device service. Retention archives instead of deleting. See [in-app workflow notices](privacy.md#in-app-workflow-notices) and [retention](retention.md).

## Status and evidence limits

| Term | Meaning in this guide |
| --- | --- |
| Available | Implemented in the current clinic code, subject to its permissions and configuration |
| Default off | A documented configuration switch exists, but the function is off by default |
| Prepared, disabled | Code or a contract exists, but the application does not expose a supported active integration |
| Simulated | Uses fixtures or a mock; not evidence for a real device, directory or KIS |
| Upstream only | An upstream function is hidden, locked or unavailable in the clinic workflow |
| Open gap | A requirement remains unresolved; an available partial web alternative does not close it |

The web-parity register `clinic-spec/planning/web-parity-gaps.json` keeps 13 gaps open and sets `full_parity_claim_allowed=false`: WG-ADM-009, WG-LIVE-002, WG-LIVE-006, WG-LIVE-007, WG-IMP-009, WG-IMP-010, WG-EXP-004, WG-EXP-005, WG-EXP-007, WG-EXP-009, WG-EXP-010, WG-OPS-003 and WG-OPS-004. These include physical Philips devices, real KIS and Entra acceptance, global hotkeys, inserting into open Office windows and background-client behavior. Do not interpret the web workflow or import agent as closing them.

For an existing installation, start with the [migration guide](migration-guide.md). Plan [storage and recovery](storage.md), [archiving](retention.md) and [privacy](privacy.md) together; UI availability alone is not proof that backups, retention or clinical access are correctly operated.

[Original Speakr handbook at the archived revision](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/admin-guide/index.md)
