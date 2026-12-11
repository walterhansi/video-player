#!/usr/bin/env bash
# Richtet das Hilfsprogramm des Video-Players unter Linux ein (z. B. Linux auf dem Chromebook).
# Nochmal ausfuehren = Update auf die neueste Version.
set -euo pipefail

REPO="https://raw.githubusercontent.com/walterhansi/video-player/main"
DIR="$HOME/.video-player"
SERVICE="$HOME/.config/systemd/user/video-player-helfer.service"

echo "== Video-Player: Hilfsprogramm wird eingerichtet =="

if ! python3 -c "import venv" 2>/dev/null || ! command -v curl >/dev/null; then
  echo "-- Python-Werkzeuge installieren (einmalig, braucht kurz das Passwort bzw. geht ohne auf dem Chromebook)"
  sudo apt-get update -qq
  sudo apt-get install -y -qq python3-venv curl
fi
# Debian/Ubuntu trennen venv und ensurepip manchmal
python3 -m venv --help >/dev/null 2>&1 || sudo apt-get install -y -qq python3-venv

mkdir -p "$DIR"
echo "-- Dateien laden"
for f in helfer.py index.html sw.js manifest.json icon-192.png icon-512.png icon-v2-192.png icon-v2-512.png; do
  curl -fsSL "$REPO/$f" -o "$DIR/$f"
done
mkdir -p "$DIR/sprache"
for f in jsQR.js sprache/vosk.js sprache/modell-de-0.15.tar.gz; do
  [ -s "$DIR/$f" ] || curl -fsSL "$REPO/$f" -o "$DIR/$f"
done

echo "-- yt-dlp installieren"
[ -x "$DIR/venv/bin/python" ] || python3 -m venv "$DIR/venv"
"$DIR/venv/bin/python" -m pip install -q -U pip yt-dlp

echo "-- Automatischen Start einrichten"
mkdir -p "$(dirname "$SERVICE")"
cat > "$SERVICE" <<EOF
[Unit]
Description=Video-Player Hilfsprogramm (Suche, Abos, Kanal, Playlists, Ueberraschung)

[Service]
WorkingDirectory=$DIR
ExecStart=$DIR/venv/bin/python $DIR/helfer.py --host 0.0.0.0
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF
systemctl --user daemon-reload
systemctl --user enable video-player-helfer.service >/dev/null 2>&1
systemctl --user restart video-player-helfer.service

for i in 1 2 3 4 5 6 7 8 9 10; do
  if curl -fs http://localhost:8777/api/ping >/dev/null 2>&1; then
    echo
    echo "== Fertig! Das Hilfsprogramm laeuft. =="
    echo "Jetzt in Chrome  http://localhost:8777  oeffnen und die App installieren"
    echo "(Adresszeile rechts: Installieren-Symbol)."
    echo "Es startet kuenftig von selbst, sobald Linux laeuft."
    exit 0
  fi
  sleep 1
done
echo "Das Hilfsprogramm antwortet nicht. Nachsehen mit:  journalctl --user -u video-player-helfer -n 30"
exit 1
