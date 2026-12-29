# Dictation devices and Windows import

English · [Deutsch](../de/admin-guide/devices.md)

Ploudrli supports approved dictation hardware through two dedicated local Windows services in `apps/windows-import` and two pages in the web interface: **Import** (`/admin#/import`) and **Diktiergeräte** (`/admin#/diktiergeraete`).

> [!NOTE]
> **Lab gap:** Acceptance testing with physical Philips devices (SpeechMike and Pocket Memo LFH9600/LFH9620) and access to the Philips developer SDK are still pending. The device service (`Ploudrli.DeviceService`) currently runs only with its simulator (`SYNTH-07`); automatic transfer to physical hardware has not been verified (`WG-IMP-009`, `WG-IMP-010`).

## Device management in administration

Open **Administration → Integrationen → Diktiergeräte** (`/admin#/diktiergeraete`). The page lists devices reported by a connected device service, filters by search text or **Nur Abweichungen** (deviations only), and opens a detail view for each device.

- **Label:** Choose **Bezeichnung ändern** to set a friendly name for the device.
- **Assignment:** Assign a device as **persönlich** (personal, one user selected by name) or **geteilt** (shared, zero or at least two users). Assigning a device grants **no additional dictation permissions**. If the author code reported by the device differs from the assigned user, the view shows a mismatch notice.
- **Desired settings profile (Vorgabe):** Save the profile name, **Autorenliste** (author list, with a default code when several codes are listed) and **Energiesparen** (standby after 5, 10, 15 or 30 minutes). Recording encryption always stays disabled (`false`); there is no PIN function.
- **No direct push from the browser:** Saving a profile does not start a transfer from the web UI. An existing job is transferred by the device service when an approved device connects to a bound Windows workstation. A UI flow to bind a workstation (`bind_station`) is not wired yet.
- **Firmware status:** The detail view compares the reported firmware version against the stored package (**aktuell**, **älter**, **neuer als vorgesehen**, **unbekannt**). On the **Import** page (`/admin#/import`), a notice counts devices running older firmware.

## Files and device import

For an approved dictation recorder or shared folder, authorised users open **Dateien und Geräteimport** (`/#/import`) from the profile menu or **Integrationen → Import** (`/admin#/import`) in administration.

Under **Dateien auf Geräten** (files on devices):

- **Separate instructions.** Spoken instructions beside the dictation are not taken over. If you see «Separate Instruktionen (gesprochene Anweisungen neben dem Diktat): nicht unterstützt.», pass instructions another way, for example in the title or to the writing team.
- **Follow-up dictation.** When an already imported file has changed, the row names the earlier dictation: «Geänderte Datei. Es gibt ein früheres Diktat vom …». **Früheres Diktat öffnen** opens that predecessor. The new dictation does not replace the earlier one.
- **End of recording removed.** If the device had marked the end of the recording and that mark was removed, the row shows the timestamp and: «Das Aufnahmeende wurde wieder entfernt. Die Datei wird nicht mehr automatisch übernommen.» The file stays in the list and is no longer taken over automatically as a finished dictation.

An author code from a DS2 file or an import entry does not authenticate a speaker and grants no permissions. Unassigned imports appear in the clarification list (**Klärliste**).

## Windows import agent

Version `windows-import-v0.11.1-preview.1` is an unsigned Windows x64 preview for evaluation. It bundles its .NET 10 runtime and has no clinical production approval.

The import agent uploads files from approved devices and folders unchanged over HTTPS with a client certificate (mTLS). It does not record, play back, edit text or program devices. Download the [Windows x64 executable](https://github.com/joehomeskillet/ploudrli/releases/download/windows-import-v0.11.1-preview.1/Speakr-Import-win-x64-preview.exe) and its [SHA-256 checksum](https://github.com/joehomeskillet/ploudrli/releases/download/windows-import-v0.11.1-preview.1/SHA256SUMS.txt) from the same release.

1. In PowerShell, open your download folder and run `Get-FileHash -Algorithm SHA256 .\Speakr-Import-win-x64-preview.exe`. Compare all 64 characters under **Hash** with the checksum for that file.
2. Move the verified executable to a writable folder and double-click it. In the **Speakr Import-Agent** window, enter the clinic's address under **HTTPS-Serveradresse** (HTTPS server address) and choose **Speichern** (save).
3. If **Zielserver bestätigen** (confirm destination server) appears, check the address and workstation and confirm explicitly. Choosing **Nein** keeps the previous setting.

![HTTPS server address field in the Windows import agent](../images/clinic/windows-import-server.png)

![Saved HTTPS server address shown after reopening](../images/clinic/windows-import-gespeichert.png)

For a dialog-only test, a separate portable folder is enough. When running the agent as a service, restrict write access to the installation folder to authorised operators.

Saving the address does not open a connection; the service reads `import-server.json` beside the executable at its next start. To reopen the dialog from PowerShell, run `.\Speakr-Import-win-x64-preview.exe --configure`.

You can enter the address before registration; confirm the destination again if the workstation is assigned a new identity. Before a transfer can succeed, your operator must register the agent under **Import**, provide its client certificate and approve its source folders or devices.

The mobile companion apps of the original Speakr project are not used with Ploudrli; on phones and tablets, use the browser directly ([Recording audio](../user-guide/recording.md#record-on-a-phone)).
