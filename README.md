# Video-Player

Ein schlanker, schneller Player für YouTube-Videos als installierbare Web-App (PWA) – gemacht fürs Trainieren mit Videos:
Abschnitt mit Start/Ende und Schleife, Tempo, Untertitel mit Übersetzung, SponsorBlock, Merkliste, Verlauf, Suche, eigene Abos,
Kanal- und Playlist-Ansicht und „Überraschung“ (Ähnliches von anderen Kanälen).

**Web-App:** https://walterhansi.github.io/video-player/

## Zwei Teile

| Teil | Was er kann | Wo er läuft |
|---|---|---|
| **App** (`index.html`) | Abspielen, Abschnitt, Schleife, Tempo, Untertitel, SponsorBlock, Merkliste, Verlauf, Vor/Zurück | überall: GitHub Pages oder vom Hilfsprogramm |
| **Hilfsprogramm** (`helfer.py`, Python + yt-dlp) | Suche, Abos, Kanal, Playlists, Überraschung, Sprachen-Liste | auf dem eigenen Gerät (Windows, Linux, Chromebook-Linux) |

Die App fragt beim Hilfsprogramm auf demselben Gerät nach (`http://localhost:8777`). Läuft keins, fehlen nur dessen Funktionen.
Merkliste, Verlauf und Abos liegen im Browser des jeweiligen Geräts („Listen sichern/laden“ im Tab *Hilfe* überträgt sie).

## Installieren

### Windows-PC (Brave)

1. Python 3 installieren, dann in der Eingabeaufforderung: `py -m pip install yt-dlp`
2. Ordner irgendwohin legen, Doppelklick auf **`Helfer starten.cmd`**. Für den Autostart eine Verknüpfung auf
   `pythonw.exe helfer.py` in den Autostart-Ordner legen (`Win+R` → `shell:startup`).
3. In Brave `localhost:8777` öffnen → in der Adresszeile auf **Installieren**.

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
neue Videos der Abos, Kanal- und Playlist-Inhalte und Sprachen. Einmal pro Woche aktualisiert es yt-dlp selbst.
Abspielen, Merkliste und Verlauf gehen auch ohne.

## Suche und Abos

- **Suche**: Tab *Suche*, Begriff eingeben, Enter. Klick auf ein Ergebnis spielt es ab.
- **Abos**: Tab *Abos* → *Kanäle verwalten*. Kanal-Link, `@Name` oder einen Video-Link des Kanals eintragen – oder beim laufenden Video „+ Kanal des laufenden Videos“.
  Darunter stehen die neuesten Videos aller eingetragenen Kanäle, neueste zuerst (Shorts lassen sich ausblenden).
- Diese Abos gehören nur dem Player, nicht deinem YouTube-Konto (bewusst ohne Login).

## ⏱ Längenfilter

Über den Listen in *Suche* und *Abos* (gilt auch für 👤 Kanal und 🎁 Überraschung): **Alle**, **bis 20 Min** oder **über 20 Min**.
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

- **👤 Kanal**: zeigt die neuesten 60 Videos des Kanals im Tab *Suche*, mit Knopf **+ Abo**.
- **📃 Playlists**: durchsucht die Playlists des Kanals nach dem laufenden Video (beim ersten Mal bis ca. 20 s, danach gemerkt). Klick auf eine Playlist spielt sie ab dieser Stelle weiter.
  Playlists anderer Leute lassen sich nicht ermitteln – das gibt YouTube nicht heraus.

## 🎁 Überraschung

Zeigt bis zu 30 Videos, die thematisch zum laufenden passen – **nie vom selben Kanal**, höchstens 2 je Kanal, keine Shorts.
Quelle: YouTubes „Ähnliche Videos“ plus eine Suche nach den Schlagwörtern des Videos; Themennahes steht vorn, schon Gesehenes (✓) hinten.
**🎲 neu mischen** würfelt die Reihenfolge neu. Beim ersten Mal dauert es einige Sekunden.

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

Tastenkürzel stehen im Tab *Hilfe*. Hat man ins Video geklickt, gelten YouTubes eigene Tasten – einmal neben das Video klicken, dann wieder die des Players.

## Grenzen

- Suche, Abos usw. brauchen das Hilfsprogramm auf dem Gerät – auf dem Handy gibt es daher nur die App-Funktionen.
- Videos, deren Besitzer das Einbetten verbietet, laufen nicht – dann „YouTube ↗“ nehmen.
- Bild-in-Bild gibt es im eingebetteten YouTube-Player nicht.
