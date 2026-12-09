# Video-Player

Ein schlanker, schneller Player für YouTube-Videos als installierbare Web-App (PWA) – gemacht fürs Trainieren mit Videos:
Abschnitt mit Start/Ende und Schleife, Tempo, Untertitel mit Übersetzung, SponsorBlock, Merkliste, Verlauf, Suche, eigene Abos,
Kanal- und Playlist-Ansicht und „Überraschung“ (Ähnliches von anderen Kanälen).

**Web-App:** https://walterhansi.github.io/video-player/

## Zwei Teile

| Teil | Was er kann | Wo er läuft |
|---|---|---|
| **App** (`index.html`) | Abspielen, Abschnitt, Schleife, Tempo, Untertitel, SponsorBlock, Merkliste, Verlauf, Vor/Zurück | überall: GitHub Pages oder vom Hilfsprogramm |
| **Hilfsprogramm** (`helfer.py`, Python + yt-dlp) | Suche, Abos, Kanal, Playlists, Überraschung, Sprachen-Liste, Tonspuren | auf dem eigenen Gerät (Windows, Linux, Chromebook-Linux) |
| **Cloud-Helfer** (`cloud/worker.js`, Cloudflare Worker) | Suche, Abos, Kanal, Playlists, Überraschung | im Internet – für Geräte ohne Hilfsprogramm (Handy) |

**Eine Adresse für alle Geräte:** https://walterhansi.github.io/video-player/ – auf PC, Handy und Chromebook dieselbe App.
Die App fragt zuerst beim Hilfsprogramm auf demselben Gerät nach (`http://localhost:8777`), am Handy und wenn keins läuft beim
**Cloud-Helfer** `https://video-player-helfer.alfred-oder.workers.dev`. Nur Tonspuren und die volle Untertitel-Sprachliste gibt es
ausschließlich mit dem Hilfsprogramm.

## 🔄 Abgleich zwischen Geräten

Merkliste, Verlauf, Abos und Einstellungen (Untertitel, Tonspur, SponsorBlock, Filter) sind auf allen Geräten gleich –
gespeichert in einer **privaten Notiz (Gist) in deinem GitHub-Konto**. Ansicht-Einstellungen (Breitbild, Ruhige Ansicht, eingeklappte Kästen) bleiben pro Gerät.

1. Einmal einen Schlüssel erstellen: https://github.com/settings/tokens/new?scopes=gist&description=Video-Player
   (Ablauf z. B. „No expiration“, nur **gist** ankreuzen → *Generate token* → kopieren).
2. In der App: Tab *Hilfe* → **Abgleich zwischen Geräten** → Schlüssel einfügen → **Verbinden**. Auf jedem Gerät einmal.

Beim ersten Verbinden werden die Listen des Geräts mit denen in der Notiz **zusammengeführt**, nichts geht verloren.
Danach gleicht die App beim Öffnen, alle 2 Minuten und nach jeder Änderung ab. Der Schlüssel bleibt nur im Browser des Geräts.

## Installieren

### Windows-PC (Brave)

1. In Brave https://walterhansi.github.io/video-player/ öffnen → Adresszeile **Installieren**.
2. Für Suche, Abos, Kanal, Playlists, Überraschung und Tonspuren das Hilfsprogramm einrichten:
   Python 3 installieren, `py -m pip install yt-dlp`, Ordner ablegen, Doppelklick auf **`Helfer starten.cmd`**;
   Autostart: Verknüpfung auf `pythonw.exe helfer.py` in `shell:startup`.
3. Fragt Brave, ob die Seite auf **localhost / Geräte im lokalen Netzwerk** zugreifen darf: *Zulassen*.

### Handy (Android)

1. In **Chrome** https://walterhansi.github.io/video-player/ öffnen → Menü ⋮ → **App installieren**.
   (Chrome, weil nur dann „Teilen“ funktioniert; Werbung im Video blockt Chrome nicht – SponsorBlock hilft bei der eingebauten.)
2. **Teilen → Player**: In der YouTube-App bei einem Video *Teilen* → *Player* wählen – das Video öffnet sich in der App.
3. Unter dem Video gibt es große Knöpfe **⏪ 10 s · ⏯ · 10 s ⏩**; beim Scrollen der Listen bleibt das Video oben stehen.
4. Abgleich verbinden (siehe oben), dann sind Merkliste, Abos usw. vom PC da.
   Suche, Abos, Kanal, Playlists und Überraschung kommen am Handy vom Cloud-Helfer. Nur Tonspuren gibt es dort nicht.

### Chromebook

**Nur die App (ohne Suche/Abos):** In Chrome https://walterhansi.github.io/video-player/ öffnen → Adresszeile rechts **Installieren**.

**Voller Umfang:**
1. Linux einschalten: *Einstellungen → Info zu ChromeOS → Entwickler → Linux-Entwicklungsumgebung → Aktivieren* (dauert ein paar Minuten).
2. Das **Terminal** (Linux) öffnen und diese Zeile einfügen (Strg+Umschalt+V), Enter:
   ```
   curl -fsSL https://raw.githubusercontent.com/walterhansi/video-player/main/linux-install.sh | bash
   ```
3. In Chrome `http://localhost:8777` öffnen → **Installieren**. (Alternativ die GitHub-Seite nutzen; fragt Chrome nach
   „Geräten im lokalen Netzwerk“: *Zulassen*.)

Das Hilfsprogramm startet von selbst, sobald Linux läuft (nach einem Neustart des Chromebooks einmal das Terminal öffnen).
Update: dieselbe Zeile noch einmal ausführen.

## Hilfsprogramm

`helfer.py` läuft unsichtbar im Hintergrund, liefert die App unter `localhost:8777` aus und holt Suchergebnisse,
neue Videos der Abos, Kanal- und Playlist-Inhalte und Sprachen. Einmal pro Woche aktualisiert es yt-dlp selbst,
und **jeden Tag holt es den neuesten Stand der App von GitHub** (GitHub ist die Quelle für alle Geräte). Ändert sich dabei das
Hilfsprogramm selbst, startet es sich neu.
Abspielen, Merkliste und Verlauf gehen auch ohne.

## 📷 QR-Code scannen

- Knopf **📷** neben *Abspielen* (nur auf Geräten mit Kamera): Kamera öffnet sich, QR-Code in den Rahmen halten – ein YouTube-Link darin wird sofort abgespielt (mit Startzeit, falls der Link eine hat). *Abbrechen* oder Esc schließt.
- Erkennung zuerst mit der eingebauten Funktion des Browsers, sonst mit `jsQR.js` (jsQR 1.4.0, Apache-2.0). Das Kamerabild bleibt auf dem Gerät.
- Beim ersten Mal fragt der Browser, ob die App die Kamera benutzen darf.

## 🎤 Sprachsteuerung

- Knopf **🎤** unter dem Video (neben ⏪ ⏯ ⏩) oder Taste **V** schaltet sie an und aus. Ist sie an, ist der Knopf rot mit einem blinkenden Punkt.
- **„Jetzt Start“** sagen = abspielen, **„Jetzt Stopp“** sagen = anhalten (eine kurze Pause nach „Jetzt“ ist ok).
  Nur genau diese zwei Befehle zählen: „Start“ oder „Stopp“ allein, „Jetzt Pause“, „Und jetzt starten wir“ oder „Startposition“
  lösen absichtlich nichts aus, damit der Ton des Videos das Video nicht steuert.
- Beim ersten Einschalten fragt der Browser nach dem **Mikrofon** → *Zulassen*. Der Schalter bleibt pro Gerät gespeichert.
- Erkennung mit **Vosk** direkt im Browser (`sprache/vosk.js` = vosk-browser 0.0.8, Apache-2.0; `sprache/modell-de-0.15.tar.gz` =
  vosk-model-small-de-0.15 von Alpha Cephei, Apache-2.0). Kein Google-Dienst, deshalb geht es auch in Brave und ohne Internet.
  Das Modell (46 MB) wird einmal geladen und dann im Browser-Speicher behalten. Die Tonaufnahme bleibt auf dem Gerät.
- Wechselt man in eine andere App oder geht der Bildschirm aus, wird das Mikrofon freigegeben; beim Zurückkommen hört es wieder zu.

## Suche und Abos

- **Suche**: Suchbegriff einfach ins obere Feld tippen (dasselbe Feld wie für Links), Enter oder **🔍 Suchen**.
  Die Ergebnisse erscheinen im Tab *Ergebnisse* (er taucht erst nach der ersten Suche auf), der Begriff bleibt oben stehen und lässt sich verfeinern. Klick auf ein Ergebnis spielt es ab.
  Das Feld erkennt selbst, was gemeint ist: ein YouTube-Link oder eine Video-ID wird abgespielt (Knopf zeigt **▶ Abspielen**), alles andere wird gesucht.
- **Abos**: Tab *Abos* → *Kanäle verwalten*. Kanal-Link, `@Name` oder einen Video-Link des Kanals eintragen – oder beim laufenden Video „+ Kanal des laufenden Videos“.
  Darunter stehen die neuesten Videos aller eingetragenen Kanäle, neueste zuerst (Shorts lassen sich ausblenden).
- Diese Abos gehören nur dem Player, nicht deinem YouTube-Konto (bewusst ohne Login).

## ⏱ 📅 Filter: Länge und Zeitraum

Über den Listen in *Ergebnisse* und *Abos* (gilt auch für den Kanal und 🎁 Überraschung):
- **Länge**: **Alle** · **kürzer** · **länger** als [ 20 ] Min – die Minuten trägst du selbst ins Feld ein (wirkt sofort beim Tippen).
  Videos mit unbekannter Länge werden nie ausgeblendet.
  Bei der **Suche** sucht die App mit eingeschaltetem Längenfilter so lange weiter (Seite für Seite, bis zu ~300 Videos),
  bis 25 passende Videos gefunden sind – ab 20 Min nutzt sie dafür YouTubes eigenen Filter „über 20 Minuten“.
  Wer Länge oder Minuten ändert, bekommt die Suche automatisch neu.
- **Zeitraum** der Veröffentlichung: Alle · 24 Std · Woche · Monat · Jahr. Bei der Suche fragt die App YouTube direkt nach diesem
  Zeitraum (so wie der Filter in der YouTube-Suche); bei Abos, Kanal und Überraschung wird nach dem Datum gefiltert.

Die Wahl bleibt gespeichert; unten in der Liste steht, wie viele Videos ausgeblendet sind.

## Untertitel & Sprache

Kasten **Untertitel & Sprache** unter dem Abschnitt (wie der Abschnitt per Klick auf die Überschrift ein-/ausklappbar):

- Knöpfe **Aus**, deine Sprache (z. B. *Deutsch* oder *Deutsch (übersetzt)*), *Original (automatisch)* und *Englisch*.
- **Weitere Sprachen …**: alle vorhandenen Untertitel und automatische Übersetzung in viele Sprachen.
- **Größe** A− / A / A+ / A++.
- **immer einschalten**: bei jedem Video automatisch deine zuletzt gewählte Sprache – übersetzt, wenn es sie nicht gibt.
- Taste **C**: Untertitel an/aus.
- **🔊 Ton**: Hat ein Video synchronisierte Tonspuren, gibt es Knöpfe **YouTube** (Ton des Players), **Deutsch**, **Original** und
  „Weitere Tonspuren …“. Der YouTube-Player lässt die Tonspur nicht von außen umschalten – darum wird er stumm geschaltet und die
  gewählte Tonspur läuft synchron mit (Stelle, Tempo, Pause, Lautstärke). Die Wahl wird gemerkt: Wählst du Deutsch, kommt bei jedem
  Video mit deutscher Tonspur automatisch Deutsch. **YouTube** schaltet zurück. Braucht das Hilfsprogramm.

## Kanal und Playlists des laufenden Videos

Unter dem Videotitel stehen **👤 Kanal** und – wenn eine Playlist läuft – **📃 Playlist-Name (Position)**. Klick auf den Kanal zeigt
dessen Videos, Klick auf die Playlist öffnet ihren Inhalt im Tab *Playlist*.

- **👤 Kanalname** (unter dem Titel): zeigt die neuesten 60 Videos des Kanals im Tab *Ergebnisse*, mit Knopf **+ Abo**.
- **📃 In Playlists suchen** (Knopf): durchsucht die Playlists des Kanals nach dem laufenden Video (beim ersten Mal bis ca. 20 s, danach gemerkt). Klick auf eine Playlist spielt sie ab dieser Stelle weiter.
  Playlists anderer Leute lassen sich nicht ermitteln – das gibt YouTube nicht heraus.

## 🎁 Überraschung

Zeigt bis zu 30 Videos, die thematisch zum laufenden passen – **nie vom selben Kanal**, höchstens 2 je Kanal, keine Shorts.
Quelle: YouTubes „Ähnliche Videos“ plus eine Suche nach den Schlagwörtern des Videos; Themennahes steht vorn, schon Gesehenes (✓) hinten.
**🎲 neu mischen** würfelt die Reihenfolge neu. Beim ersten Mal dauert es einige Sekunden.

## ⬇ Download (nur am PC)

Knopf **⬇ Download** unter dem Video öffnet den Download-Bereich (braucht das Hilfsprogramm, also nur PC/Chromebook-Linux):
- **Qualität**: bis 1080p · 720p · nur Ton (m4a)
- **nur Abschnitt**: ist Start/Ende gesetzt, wird auf Wunsch nur dieses Stück gespeichert – genau geschnitten
- ist eine **Tonspur** gewählt (z. B. Deutsch), wird diese gespeichert
- Speicherort: `D:\Videos\Video-Player` (sonst `Videos\Video-Player` im Benutzerordner); Fortschrittsbalken, **📂 Zeigen** öffnet den Ordner mit der Datei markiert

Nur für private Zwecke. YouTubes Nutzungsbedingungen erlauben das Herunterladen nicht; die Verantwortung liegt beim Nutzer.

## SponsorBlock (eingebaute Werbung überspringen)

Viele Youtuber bauen selbst Werbung ins Video ein („Dieses Video wird gesponsert von …“). Dagegen hilft kein Werbeblocker.
SponsorBlock ist eine freie Datenbank, in der andere Zuschauer solche Stellen markieren. Der Player springt automatisch darüber.

- Kasten **SponsorBlock** unter *Tempo*: zeigt die gemeldeten Stellen des Videos. Klick auf eine Stelle springt hin.
- **An/Aus** schaltet das Überspringen ganz ab.
- **Was überspringen?** Häkchen setzen: Werbung, Eigenwerbung, „Abonniert!“-Bitte, Intro, Abspann sind vorbelegt; Vorschau/Rückblick, Abschweifung, Musik ohne Inhalt lassen sich dazunehmen.
- Taste **Z**: Sprung rückgängig – die Stelle wird dann angeschaut.
- Hast du einen Abschnitt **mit Ende** gesetzt, wird darin nichts übersprungen.
- Datenschutz: Geschickt werden nur die ersten 4 Zeichen eines Fingerabdrucks der Video-ID, nicht welches Video du schaust.

## Mit deinem YouTube-Konto verbinden

Der Player nutzt den offiziellen YouTube-Player. Ist Brave so eingestellt, dass er dein YouTube-Login mitgeben darf, dann zählt der Verlauf bei YouTube, „Später ansehen“ im Player funktioniert und Premium greift.

Brave blockiert das standardmäßig. Einmal freischalten:
Im Player auf das **Löwen-Symbol (Shields)** rechts in der Adresszeile → **Cookies**: *Alle Cookies erlauben* (nur für diese Seite). Werbeblocker („Tracker & Werbung“) bleibt dabei an.

## Werbung

Die App nutzt den offiziellen YouTube-Player – und der zeigt Werbung, wenn der Browser sie nicht blockt.

- **Brave** (PC): Shields filtert sie praktisch immer weg. Sollte doch mal ein Spot kommen: Shields für die Seite auf *Tracker & Werbung: Aggressiv*.
- **Chrome** (Chromebook, Handy): blockt keine Werbung. Abhilfe auf dem Chromebook: die Erweiterung **uBlock Origin Lite** aus dem
  Chrome Web Store installieren – oder Brave für Linux im Linux-Bereich des Chromebooks nutzen.
- Die Werbung, die Youtuber selbst ins Video einbauen, überspringt **SponsorBlock** (siehe oben) in jedem Browser.

## So geht's

- **◀ ▶ Vor/Zurück**: links neben dem Eingabefeld – wie im Browser zwischen den zuletzt gespielten Videos wechseln. Das Video geht an der Stelle weiter, an der du es verlassen hast (samt Abschnitt). Auch mit **Alt+←/→** oder den Seitentasten der Maus.
- **🤫 Ruhige Ansicht** (Schalter): keine YouTube-Leiste und keine Einblendungen beim Drüberfahren mit der Maus.
  Klick aufs Video = Pause/Weiter, Doppelklick = Vollbild; Spulen mit ⏪ ⏩ oder den Tasten. Tastenkürzel wirken immer, auch nach einem Klick ins Video.
  YouTubes eigene Menüs (z. B. Qualität) sind dann nicht erreichbar – kurz ausschalten. Beim Umschalten läuft das Video an derselben Stelle weiter.
  Die Einstellung gilt pro Gerät.
- **▭ Breit** (Taste **T**): Video über die ganze Fensterbreite, die Listen rutschen darunter. Nochmal drücken = zurück. Das Video wird nie höher als das Fenster.
- **Kästen einklappen**: *Abschnitt*, *Untertitel & Sprache* und *Tempo* per Klick auf die Überschrift; zugeklappt steht rechts der aktuelle Stand.
- **Link einfügen**: oben ins Feld – oder einfach irgendwo im Player **Strg+V**. Link aufs Fenster ziehen geht auch.
- **Von YouTube herschicken**: Tab *Hilfe* → Knopf „▶ Im Player“ in die Lesezeichenleiste ziehen. Auf YouTube draufklicken → Video geht im Player an derselben Stelle weiter.
- **Abschnitt**: Start und Ende eintippen (`1:23`, `83`, `1m23s`, auch `1:23.5`) oder mit „⟵ jetzt“ bzw. Taste **S**/**E** die aktuelle Stelle übernehmen. Am Ende stoppt das Video. **Schleife** wiederholt den Abschnitt.
- **🔗 Link kopieren** ergibt einen Link mit Abschnitt, z. B. `…/?v=…&start=30&end=45&loop=1` – ideal fürs Trainingsdokument. Links der GitHub-Seite funktionieren auf jedem Gerät.
- **Merkliste**: ☆ Merken speichert Video samt Abschnitt, Schleife und Tempo.
- **Verlauf**: merkt sich, wo du warst („weiter bei 4:12“).
- **Playlists**: Playlist-Link einfügen. Rechts erscheint der Tab **Playlist** mit allen Videos (Nummer, Bild, Titel, Länge); das laufende ist rot markiert, ein Klick spielt ein anderes. Dazu ⏮ ⏭ unter dem Video oder Taste **N**/**P**. Startest du ein einzelnes Video, verschwindet der Tab wieder.
- **Sichern**: Tab *Hilfe* → „Listen sichern“ speichert Merkliste und Verlauf als Datei.

**Version**: steht ganz unten im Tab *Hilfe* (z. B. „Version 40“). So siehst du, ob PC und Handy dieselbe Fassung haben.

Tastenkürzel stehen im Tab *Hilfe*. Hat man ins Video geklickt, gelten YouTubes eigene Tasten – einmal neben das Video klicken, dann wieder die des Players.

## Grenzen

- Suche, Abos usw. brauchen das Hilfsprogramm auf dem Gerät – auf dem Handy gibt es daher nur die App-Funktionen.
- Videos, deren Besitzer das Einbetten verbietet, laufen nicht – dann „YouTube ↗“ nehmen.
- Bild-in-Bild gibt es im eingebetteten YouTube-Player nicht.

## Cloud-Helfer aktualisieren

`cloud/worker.js` läuft als Cloudflare Worker im Konto von walterhansi (kostenloser Tarif, bis 100 000 Anfragen am Tag).
Nach Änderungen im Ordner `cloud`: `npx wrangler@4 deploy` (einmalig vorher `npx wrangler@4 login`).
