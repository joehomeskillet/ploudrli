# Use Ploudrli as a browser app

English · [Deutsch](../de/user-guide/pwa.md)

Open the clinic's HTTPS address in a supported browser. If the browser offers **Install app** or **Add to Home Screen**, you may use it according to workstation policy. Launching that icon opens the same clinic site with the usual sign-in. Microphone access is granted per site.

In clinic mode, supported browsers offer quick shortcuts on the installed app icon for **Neue Aufnahme**, **Aufnahmen** and **Arbeitsliste**, or you can bookmark `/#/neu`, `/#/aufnahmen` or `/#/arbeitsliste`. If your session expired, sign in first and reopen the shortcut if needed.

## Windows sign-in launch and app badge

On managed clinic workstations, IT can configure Microsoft Edge to launch the installed Ploudrli app at Windows sign-in. Sign in to Ploudrli as needed; Edge opens the app window without a separate system tray process.

A supported browser shows the count of open entries created by or assigned to you on the installed Ploudrli icon, without displaying names or dictation content. When no open entries remain or after sign-out, the badge clears.

Select **Verbindungsstatus / Entwürfe** in the header if a transfer or save is interrupted. The service worker caches static interface files; clinical audio, dictations, API responses and account pages bypass that cache. An installed icon does not provide an offline copy of a dictation.

The standard clinic screen does not currently provide persistent managed audio-draft recovery. When connectivity returns, check the server-confirmed status before resubmitting. Keep an original upload file until its receipt arrives, sign out on shared workstations, and reload the tab normally if an outdated UI appears after a release.

[Original Speakr guide](https://github.com/murtaza-nasir/speakr/blob/039a19b1f1c7f0ddaeac0a49b806845626f48a6c/docs/user-guide/pwa.md)
