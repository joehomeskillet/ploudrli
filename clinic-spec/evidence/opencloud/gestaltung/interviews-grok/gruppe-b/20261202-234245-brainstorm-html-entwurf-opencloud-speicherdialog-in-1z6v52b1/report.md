# Persona panel: brainstorm - HTML-Entwurf OpenCloud-Speicherdialog in Ploudrli – zwölf Rollen wählen ihren eigenen Ablageort

> Synthetic personas and synthetic staging data only. Suggestions for the owner, not decisions.

- model: grok-4.7 via http://127.0.0.1:8317/v1
- personas: arzt_ambulant, psychologe, schreibkraft_ambulant, sozialarbeit, klinik_it, leitung_schreibdienst
- usage: 5 calls (0 cached), 52193 in / 10684 out / 62877 total tokens (cap 60000), 176s
- ABORTED: token cap 60000 reached

_No synthesis available._

---
## Raw persona output

### Dr. med. Daniel Wyss (arzt_ambulant)

Vier Punkte aus der Ambulanz Burgdorf und Bern.

1. Must: «Word herunterladen» und «In OpenCloud speichern…» klar getrennt, je ein Klick, kein weiteres Menü. Grund: in den zehn Minuten zwischen zwei Konsultationen muss ich sehen, was auf dem Computer bleibt und was ins Team Ambulanz geht.
2. Must: Vor dem Speichern stehen Zielordner, Dateiname und Format in einem Satz, nichts wird automatisch gewählt. Grund: 00142 und der Nachbarordner 142 sind verschiedene Fälle; ein stiller Fehlklick darf nicht passieren.
3. Must: Bei abgelaufener Anmeldung, Doppelklick oder Abbruch eine ruhige Zeile: «Nichts ist verloren. Als Nächstes erneut auf Speichern.» Kein Fehlercode, kein rotes Bündel. Grund: sonst rufe ich den Schreibdienst an, bevor ich den Text lese.
4. Should: Word ist voreingestellt für Hausärzte und Zuweiser; Markdown nur, wenn ich es ausdrücklich wähle. Grund: die Zuweiser öffnen Word, .md brauche ich im Alltag nicht.

Risiken: Ist der Zielordner nur lesbar oder fallen die Schreibrechte weg, muss stehen «Nicht abgelegt, die Fassung hier bleibt» — sonst halte ich die Kopie für erledigt. «In OpenCloud öffnen» nur, wenn die Datei wirklich liegt und ich sie mit meinen Rechten sehe; sonst weiss ich nicht, ob Bern sie hat.

### lic. phil. Judith Frei (psychologe)

Ich antworte aus dem normalen Arbeitsalltag, als Psychotherapeutin, nicht als jemand, der das Programm einrichtet. Vier Anforderungen:

1. Muss — Auf der Karte brauche ich einen einzigen ruhigen Satz, der «Word herunterladen» und «In OpenCloud speichern…» trennt: «auf diesem Computer behalten» gegen «eine Kopie in einen Ordner legen, den ich selbst wähle». Grund: sonst weiss ich nicht, ob die Fassung bei mir bleibt oder irgendwohin weitergeht. Beim ersten Öffnen erwarte ich eine Anmeldung in gewöhnlichen Worten; ist sie abgelaufen, soll das Dokument liegen bleiben und ich danach genau an denselben Pfad zurückkommen.

2. Muss — Vor dem Speichern muss der ganze Zielpfad gross dastehen, zusammen mit dem Dateinamen, den ich ändern kann. Kein Fall und kein Ordner darf von selbst gewählt sein. Bei Faelle / 00142 / Verlauf / Dezember muss 00142 klar vom Nachbarordner 142 zu unterscheiden sein; zurück gehe ich über den angezeigten Pfad, eine Ebene nach oben. Grund: ein falscher Ordner ist ein fremdes Patientendossier.

3. Muss — Nach «Speichern» nur eine von zwei Meldungen: «Gespeichert unter …» oder «Nicht gespeichert. Es wurde nichts abgelegt.» Das gilt auch bei doppeltem Tippen, unterbrochener Verbindung oder einem Namen, der schon existiert. «In OpenCloud öffnen» erwarte ich erst nach der Bestätigung, und nur mit denselben Rechten, die ich schon hatte. Grund: ungewiss ist für mich kein Zustand, mit dem ich weiterarbeiten kann.

4. Soll — Für Schreibdienst und Ärztinnen wähle ich Word, nicht Markdown. «Markdown» ist für mich kein Wort, vor dem ich sicher klicke. Ungespeicherte Änderungen im Editor dürfen nicht still in die Kopie geraten; abgebrochene Navigation speichert nichts. Grund: weitergegeben wird nur die Fassung, die ich selbst bestätigt habe.

Zwei Einwände: Ein nur lesbarer Ordner, auch ein ausdrücklich freigegebener fremder, darf nicht wie ein Ablageort aussehen — Lesen ist nicht Schreiben. Und ich erwarte nirgends, dass eine Anmeldung als IT oder ein fremdes Team mir klinische Zielordner öffnet, die nicht die meinen sind.

### Monika Steiner (schreibkraft_ambulant)

Also, aus dem ambulanten Schreibdienst, nicht aus der IT. Ich tippe Arztberichte für Bern, Biel und Burgdorf und will am Abend wissen, wo jede Kopie liegt.

1. Muss: «Word herunterladen» und «In OpenCloud speichern…» in ganzen Sätzen trennen, zum Beispiel «Kopie auf meinen Computer» und «Kopie ins Team Ambulanz legen». Grund: Sonst weiss ich nicht, ob der Brief bei mir bleibt oder irgendwohin geht.
2. Muss: Vor dem Speichern den ganzen Weg in normaler Schrift zeigen: Bereich, Ordner, Dateiname, etwa Team Ambulanz / Fälle / 00142 / Verlauf / Dezember, und 142 daneben deutlich als anderen Fall. Grund: Ein falscher Ordner ist ein falscher Patient.
3. Muss: Bei abgelaufener Anmeldung oder weggefallener Leitung nur ein ruhiger Satz: «Nichts ist verloren. Der Brief ist noch hier. Bitte nochmals anmelden und dann speichern.» Grund: Ein roter Code, und ich denke, alles ist weg, bevor ich gelesen habe.
4. Soll: Word (.docx) vorauswählen; Markdown nur mit dem Hinweis «nicht für den Hausarzt». Grund: Wir und die zuweisenden Ärzte öffnen Word. .md schicke ich nicht.

Risiken: Ich lege aus Versehen in die persönliche Ablage oder in einen fremden freigegebenen Ordner statt ins Team Ambulanz — dann fehlt der Bericht der Kollegin, oder ihn sieht jemand, der ihn nicht sehen darf. Und wenn ich zweimal auf Speichern tippe oder die Leitung bricht: ohne den klaren Satz «einmal gespeichert» oder «noch nicht gespeichert, nichts doppelt angelegt» rufe ich sofort jemanden an.

### Reto Hofer (sozialarbeit)

Ich gehe das so durch, wie ich es zwischen zwei Telefonaten am Laptop bräuchte. Vier Punkte, dann zwei Einwände.

1. Muss: Vor «Speichern» in grosser Schrift Ziel, Pfad und Dateiname, und dass es nur eine Kopie der bereits gespeicherten Fassung ist. Grund: 00142 und der Nachbarordner 142 sind zwei Fälle; ohne Fallnummer will ich bewusst das Hauptverzeichnis meiner persönlichen Ablage, nicht einen still gewählten Fall.

2. Muss: «Word herunterladen» heisst für mich «auf meinem Computer behalten», «In OpenCloud speichern…» heisst «Kopie ins Team». Markdown brauche ich nicht. Grund: KESB, Sozialhilfe, IV, RAV und Arbeitgeber öffnen Word; ein unbekanntes Format kommt vor der Frist nicht an.

3. Muss: Nach dem Klick nur eine Meldung, entweder «Gespeichert in [Ort]. Sie können weiterarbeiten.» oder «Noch nicht gespeichert. Bitte nochmals auf Speichern.» Doppelklick, Mobilnetz und Abbruch dürfen nicht zwei Dateien erzeugen und nichts halb ablegen. Gleicher Name: fragen «Ersetzen oder neuen Namen?», nie still überschreiben. Grund: Unklar heisst für mich, die Verlaufsnotiz könnte weg sein.

4. Soll: Ordner nur zum Ansehen gar nicht als Ziel anbieten, Text: «Hier dürfen Sie nichts ablegen. Wählen Sie einen anderen Ordner.» Abgelaufene Anmeldung: «Bitte neu anmelden.» Danach wieder derselbe Ordner. Zurück eine Ebene oder über den angezeigten Pfad, immer sichtbar wo ich bin. Den Namen setze ich selbst, z.B. 00142_Nachsorge_Dezember.docx. Was eine Dokument-FID ist, verstehe ich nicht; sie soll den Fall nicht für mich wählen. Grund: Ich brauche einen nächsten Schritt und eine Bestätigung, sonst rufe ich jemanden an.

Einwände: Ein fremder, extra freigegebener Ordner darf nicht wie mein Ordner aussehen; nicht geteilte Bereiche erwarte ich unsichtbar. Sozialberichte enthalten mehr, als Klinik oder ein breites Team sehen sollen. Und solange nicht klar «Gespeichert» steht, arbeite ich nicht weiter, sonst liegt die Nachsorge am falschen Ort oder doppelt.

### Thomas Gerber (klinik_it)

Vier Punkte, bevor das in den Betrieb kommt. Gemessene Zeiten und gesehene Screens habe ich nicht.

1. Must: «Word herunterladen» und «Markdown herunterladen» sind lokale Kopien. «In OpenCloud speichern…» ist ein eigener Dialog, ohne vorausgewähltes Vault und ohne Fall. Grund: Sonst liegt die bestätigte Fassung im falschen Team, und der Support räumt auf.
2. Must: Vor «Speichern» steht in einem Satz Ziel, Name und Recht, z. B. «Ablage: Team Hauptklinik / Fälle / 00142 / Verlauf / Dezember — Schreiben». Ein nur lesbarer Ordner, auch eine freigegebene Lesemappe, hat keinen aktiven Speichern-Knopf. Fällt das Schreibrecht weg: Abbruch, Meldung «Keine Schreibberechtigung. Nichts abgelegt.» Grund: Navigation ist nicht Ablage; Least privilege.
3. Should: Abgelaufene Anmeldung speichert nichts. Nach dem Login liegen derselbe Pfad, Name und dasselbe Format wieder da. Doppelklick oder Retry erzeugt keine zweite Datei. Gleicher Name: «Datei existiert bereits», Voreinstellung «Nicht überschreiben». Grund: Mobilnetz und Schichtwechsel produzieren sonst Dubletten.
4. Should: Export ist nur die zuletzt bestätigte Fassung, nicht der ungespeicherte Editor. Übertragung erst beim bestätigten Speichern. Erfolg nur mit «Gespeichert» und «In OpenCloud öffnen» unter den Rechten des Zielordners. Unklar heisst «Nicht bestätigt — bitte in OpenCloud prüfen». Für Schreibdienst und Ärztinnen Word (.docx); Markdown nur, wenn die Empfänger damit arbeiten. Grund: Sonst korrigiert jemand die falsche Version. Abbrechen in der Navigation legt nichts ab.

Risiken: Die Dokument-FID darf den Ordner nicht selbst wählen. 00142 und 142 sind verschiedene Fälle — da zögere ich am Ordnernamen. klinik_it sieht zu Recht keine Klinik-Vaults. Sieht ein fremder freigegebener Ordner aus wie die eigene Ablage, ohne Besitzer und Recht, kommt der Anruf.
