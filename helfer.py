"""Hilfsprogramm fuer den Video-Player (aktualisiert sich selbst von GitHub).

Liefert die App-Dateien aus (http://localhost:8777) und beantwortet:
  /api/search?q=...        YouTube-Suche
  /api/channel?url=...     Kanal aus Link/@Name/Video ermitteln
  /api/feed?ids=a,b,c      neueste Videos der eingetragenen Kanaele
Laeuft unsichtbar (pythonw) und startet mit Windows.
"""
import base64
import itertools
import json
import os
import shutil
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import yt_dlp

PORT = 8777
HOST = "127.0.0.1"
# Diese Webseiten duerfen das Hilfsprogramm fragen (die App auf GitHub Pages)
ALLOWED_ORIGINS = {"https://walterhansi.github.io", "http://localhost:8777", "http://127.0.0.1:8777"}
ROOT = os.path.dirname(os.path.abspath(__file__))
YDL_OPTS = {"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": "in_playlist", "noprogress": True}
_cache = {}


def cached(key, ttl, fn):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    val = fn()
    _cache[key] = (time.time(), val)
    return val


# YouTube-Suchfilter "Upload-Datum" (so wie in der YouTube-Suche)
WHEN_SP = {"day": "EgIIAg%3D%3D", "week": "EgIIAw%3D%3D", "month": "EgIIBA%3D%3D", "year": "EgIIBQ%3D%3D"}


WHEN_NO = {"day": 2, "week": 3, "month": 4, "year": 5}
SEARCH_WANT, SEARCH_SCAN = 25, 300  # mit Laengenfilter: so viele passende suchen, hoechstens so viele ansehen


def search_sp(when, dur):
    """Suchfilter wie in der YouTube-Suche: nur Videos, Upload-Datum, Dauer (1 = unter 4 Min, 2 = ueber 20 Min)."""
    f = bytes([0x10, 1]) + (bytes([0x08, WHEN_NO[when]]) if when in WHEN_NO else b"") + (bytes([0x18, dur]) if dur else b"")
    return base64.b64encode(bytes([0x12, len(f)]) + f).decode()


def search(q, when="", min_s=0, max_s=0):
    """Ohne Laengenfilter die ersten 25 Treffer. Mit Filter (min_s/max_s in Sekunden) Seite fuer Seite
    weitersuchen, bis genug passende Videos gefunden sind."""
    filt = bool(min_s or max_s)
    with yt_dlp.YoutubeDL(dict(YDL_OPTS, playlistend=SEARCH_SCAN if filt else 25)) as ydl:
        if filt:
            dur = 2 if min_s >= 20 * 60 else (1 if max_s and max_s <= 3 * 60 else 0)
            info = ydl.extract_info("https://www.youtube.com/results?search_query=%s&sp=%s"
                                    % (urllib.parse.quote_plus(q), urllib.parse.quote(search_sp(when, dur))),
                                    download=False, process=False)
        elif when in WHEN_SP:
            info = ydl.extract_info("https://www.youtube.com/results?search_query=%s&sp=%s"
                                    % (urllib.parse.quote_plus(q), WHEN_SP[when]), download=False)
        else:
            info = ydl.extract_info("ytsearch25:" + q, download=False)
        out, seen = [], set()
        for e in itertools.islice(info.get("entries") or [], SEARCH_SCAN if filt else 25):
            if not e or not e.get("id") or len(e["id"]) != 11 or e["id"] in seen:
                continue
            seen.add(e["id"])
            d = e.get("duration")
            if filt and (d is None or (min_s and d <= min_s) or (max_s and d > max_s)):
                continue
            out.append({"v": e["id"], "title": e.get("title") or "", "channel": e.get("channel") or e.get("uploader") or "",
                        "channelId": e.get("channel_id") or "", "dur": d, "views": e.get("view_count")})
            if filt and len(out) >= SEARCH_WANT:
                break
    return out


def resolve_channel(text):
    text = text.strip()
    if text.startswith("@"):
        url = "https://www.youtube.com/" + text
    elif text.startswith("UC") and len(text) == 24:
        url = "https://www.youtube.com/channel/" + text
    elif "://" not in text and "youtube" not in text and "youtu.be" not in text and len(text) == 11:
        url = "https://www.youtube.com/watch?v=" + text
    else:
        url = text if "://" in text else "https://" + text
    is_video = "watch?v=" in url or "youtu.be/" in url or "/shorts/" in url
    opts = dict(YDL_OPTS, playlistend=1)
    if not is_video:
        url = url.rstrip("/")
        if not url.endswith(("/videos", "/streams", "/shorts")):
            url += "/videos"
    else:
        opts["extract_flat"] = True
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    cid = info.get("channel_id") or info.get("uploader_id")
    name = info.get("channel") or info.get("uploader") or info.get("title") or cid
    if not cid or not cid.startswith("UC"):
        raise ValueError("Kanal nicht erkannt")
    return {"id": cid, "name": name}


NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015", "m": "http://search.yahoo.com/mrss/"}


def channel_feed(cid):
    def load():
        req = urllib.request.Request("https://www.youtube.com/feeds/videos.xml?channel_id=" + cid,
                                     headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            root = ET.fromstring(r.read())
        name = root.findtext("a:title", "", NS)
        items = []
        for e in root.findall("a:entry", NS):
            v = e.findtext("yt:videoId", "", NS)
            link = (e.find("a:link", NS).get("href") if e.find("a:link", NS) is not None else "")
            items.append({"v": v, "title": e.findtext("a:title", "", NS), "channel": name, "channelId": cid,
                          "date": e.findtext("a:published", "", NS), "short": "/shorts/" in link})
        return items
    return cached("feed:" + cid, 600, load)


def feed(ids):
    ids = [i for i in ids if i.startswith("UC") and len(i) == 24][:200]
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(lambda c: _safe(channel_feed, c), ids))
        # Der Feed kennt keine Laengen -> aus der Videoliste des Kanals ergaenzen (fuer den Laengenfilter)
        lists = list(pool.map(lambda c: _safe(channel_videos, c), ids))
    durs = {x["v"]: x.get("dur") for l in lists if l for x in l["videos"]}
    items = [dict(it, dur=durs.get(it["v"])) for r in results if r for it in r]
    items.sort(key=lambda x: x["date"], reverse=True)
    return items[:150]


LANG_DE = {"de": "Deutsch", "en": "Englisch", "fr": "Französisch", "es": "Spanisch", "it": "Italienisch", "pt": "Portugiesisch",
           "nl": "Niederländisch", "pl": "Polnisch", "ru": "Russisch", "uk": "Ukrainisch", "tr": "Türkisch", "ja": "Japanisch",
           "ko": "Koreanisch", "zh": "Chinesisch", "ar": "Arabisch", "hi": "Hindi", "sv": "Schwedisch", "da": "Dänisch",
           "no": "Norwegisch", "fi": "Finnisch", "cs": "Tschechisch", "hu": "Ungarisch", "el": "Griechisch", "id": "Indonesisch",
           "iw": "Hebräisch", "he": "Hebräisch", "bn": "Bengalisch", "ta": "Tamil", "te": "Telugu", "ml": "Malayalam",
           "pa": "Punjabi", "mr": "Marathi", "th": "Thailändisch", "vi": "Vietnamesisch", "ro": "Rumänisch"}


def lang_name(code, fallback=""):
    base = (code or "").split("-")[0]
    return LANG_DE.get(base) or fallback or code


def video_info(v):
    def load():
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True}) as ydl:
            i = ydl.extract_info("https://www.youtube.com/watch?v=" + v, download=False)
        subs = [{"code": k, "name": lang_name(k, (lst[0].get("name") if lst else ""))}
                for k, lst in (i.get("subtitles") or {}).items() if k != "live_chat"]
        orig = [k[:-5] for k in (i.get("automatic_captions") or {}) if k.endswith("-orig")]
        audio = {}
        for f in i.get("formats") or []:
            if f.get("acodec") not in (None, "none") and f.get("vcodec") in (None, "none") and f.get("language"):
                note = f.get("format_note") or ""
                audio[f["language"]] = {"code": f["language"], "name": lang_name(f["language"]), "original": "original" in note}
        # Bei synchronisierten Videos gibt es mehrere "-orig"-Spuren: die der Original-Tonspur nehmen
        orig_audio = next((a["code"].split("-")[0] for a in audio.values() if a["original"]), None)
        auto = None
        if orig:
            auto = next((o for o in orig if o.split("-")[0] == orig_audio), None) or (orig[0] if len(orig) == 1 else None) \
                or next((o for o in orig if o.startswith("en")), orig[0])
        return {"channelId": i.get("channel_id"), "channel": i.get("channel") or i.get("uploader"),
                "title": i.get("title") or "", "tags": (i.get("tags") or [])[:30],
                "subs": sorted(subs, key=lambda s: s["name"]), "autoOrig": auto,
                "audio": sorted(audio.values(), key=lambda a: (not a["original"], a["name"])) if len(audio) > 1 else []}
    return cached("info:" + v, 6 * 3600, load)


def audio_url(v, lang):
    """Direkte Adresse einer Tonspur (z. B. deutsche Synchronfassung). Gilt einige Stunden."""
    def load():
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True}) as ydl:
            i = ydl.extract_info("https://www.youtube.com/watch?v=" + v, download=False)
        cands = [f for f in i.get("formats") or []
                 if f.get("acodec") not in (None, "none") and f.get("vcodec") in (None, "none")
                 and f.get("language") == lang and f.get("protocol") == "https" and f.get("url")]
        if not cands:
            raise ValueError("Tonspur nicht gefunden")
        # m4a bevorzugen (spielt in jedem Browser), dann beste Qualitaet
        f = sorted(cands, key=lambda a: (a.get("ext") == "m4a", a.get("abr") or 0))[-1]
        return {"url": f["url"], "lang": lang, "dur": i.get("duration")}
    return cached("au:%s:%s" % (v, lang), 3 * 3600, load)


def _iso(ts):
    if not ts:
        return None
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime(ts))


_AGO = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800, "month": 2592000, "year": 31536000}


def _ago_to_iso(text):
    """'3 years ago' / 'Streamed 2 weeks ago' -> ungefaehres Datum."""
    import re
    m = re.search(r"(\d+)\s+(second|minute|hour|day|week|month|year)s?\s+ago", text or "")
    return _iso(time.time() - int(m.group(1)) * _AGO[m.group(2)]) if m else None


def channel_videos(cid):
    def load():
        with yt_dlp.YoutubeDL(dict(YDL_OPTS, playlistend=60)) as ydl:
            i = ydl.extract_info("https://www.youtube.com/channel/%s/videos" % cid, download=False)
        vids = [{"v": e["id"], "title": e.get("title") or "", "dur": e.get("duration"), "views": e.get("view_count"),
                 "date": _iso(e.get("timestamp"))}
                for e in i.get("entries") or [] if e and e.get("id")]
        # Datum: genau aus dem Kanal-Feed (neueste 15); aeltere Videos sind hoechstens so alt wie das letzte bekannte
        feed_dates = {x["v"]: x["date"] for x in (_safe(channel_feed, cid) or [])}
        last = None
        for x in vids:
            x["date"] = feed_dates.get(x["v"]) or x["date"] or last
            last = x["date"] or last
        return {"id": cid, "name": i.get("channel") or i.get("uploader") or i.get("title"), "videos": vids}
    return cached("cv:" + cid, 600, load)


def playlist_ids(pid):
    def load():
        with yt_dlp.YoutubeDL(YDL_OPTS) as ydl:
            j = ydl.extract_info("https://www.youtube.com/playlist?list=" + pid, download=False)
        return [e["id"] for e in j.get("entries") or [] if e and e.get("id")]
    return cached("pl:" + pid, 6 * 3600, load)


def playlist_content(pid):
    def load():
        with yt_dlp.YoutubeDL(YDL_OPTS) as ydl:
            j = ydl.extract_info("https://www.youtube.com/playlist?list=" + pid, download=False)
        items = [{"v": e["id"], "title": e.get("title") or "", "dur": e.get("duration"),
                  "channel": e.get("channel") or e.get("uploader") or ""}
                 for e in j.get("entries") or [] if e and e.get("id")]
        _cache["pl:" + pid] = (time.time(), [i["v"] for i in items])
        return {"id": pid, "title": j.get("title") or "", "channel": j.get("channel") or j.get("uploader") or "", "items": items}
    return cached("plc:" + pid, 3600, load)


UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"


def _walk_lockups(o):
    if isinstance(o, dict):
        if "lockupViewModel" in o:
            yield o["lockupViewModel"]
        for v in o.values():
            yield from _walk_lockups(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk_lockups(v)


def related(v):
    """Die 'Ähnliche Videos'-Spalte, die YouTube neben dem Video zeigt."""
    def load():
        import re
        req = urllib.request.Request("https://www.youtube.com/watch?v=%s&hl=en" % v,
                                     headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
        with urllib.request.urlopen(req, timeout=15) as r:
            h = r.read().decode("utf-8", "replace")
        m = re.search(r"var ytInitialData = (\{.*?\});</script>", h)
        if not m:
            return []
        d = json.loads(m.group(1))
        sec = d.get("contents", {}).get("twoColumnWatchNextResults", {}).get("secondaryResults", {})
        out = []
        for l in _walk_lockups(sec):
            if l.get("contentType") != "LOCKUP_CONTENT_TYPE_VIDEO" or not l.get("contentId"):
                continue
            meta = l.get("metadata", {}).get("lockupMetadataViewModel", {})
            s = json.dumps(meta)
            cm = re.search(r'"browseId": "(UC[\w-]{22})"', s)
            rows = meta.get("metadata", {}).get("contentMetadataViewModel", {}).get("metadataRows", [])
            name = ""
            try:
                name = rows[0]["metadataParts"][0]["text"]["content"]
            except (IndexError, KeyError, TypeError):
                pass
            dm = re.search(r'"text": "(\d+(?::\d+){1,2})"', json.dumps(l.get("contentImage", {})))
            dur = None
            if dm:
                dur = 0
                for part in dm.group(1).split(":"):
                    dur = dur * 60 + int(part)
            out.append({"v": l["contentId"], "title": meta.get("title", {}).get("content", ""), "channel": name,
                        "channelId": cm.group(1) if cm else "", "dur": dur, "date": _ago_to_iso(s)})
        return out
    return cached("rel:" + v, 3600, load)


STOP = set("the a an and or of to in on for with your you how this that is are be my me i it at by from vs do does "
           "der die das und oder ein eine mit für von zu im in ist wie du dein deine so".split())


def _words(text):
    import re
    return {w for w in re.findall(r"[a-zäöüß0-9]+", (text or "").lower()) if len(w) > 2 and w not in STOP}


def similar(v):
    info = video_info(v)
    cid, tags = info.get("channelId"), info.get("tags") or []
    # Suchbegriffe: Schlagwörter des Videos, sonst der Titel
    queries = []
    if tags:
        queries.append(" ".join(tags[:3]))
        if len(tags) > 4:
            queries.append(" ".join(tags[3:6]))
    queries.append(" ".join(sorted(_words(info.get("title")), key=len, reverse=True)[:6]) or info.get("title", ""))
    with ThreadPoolExecutor(4) as pool:
        rel_f = pool.submit(_safe, related, v)
        found = list(pool.map(lambda q: _safe(lambda: cached("s:" + q.lower(), 1800, lambda: search(q))) or [], queries))
        rel = rel_f.result() or []
    topic = _words(info.get("title")) | {w for t in tags for w in _words(t)}
    pool_ = {}
    for src, items in [("rel", rel)] + [("search", f) for f in found]:
        for it in items:
            if not it.get("v") or it["v"] == v or (cid and it.get("channelId") == cid):
                continue
            if not cid and info.get("channel") and it.get("channel") == info.get("channel"):
                continue
            if it.get("dur") is not None and it["dur"] < 60:
                continue  # keine Shorts
            e = pool_.setdefault(it["v"], dict(it, score=0.0, src=set()))
            e["src"].add(src)
    for e in pool_.values():
        overlap = len(topic & _words(e.get("title")))
        e["score"] = overlap * 2 + (3 if len(e["src"]) > 1 else 0) + (1 if "search" in e["src"] else 0)
    ranked = sorted(pool_.values(), key=lambda e: e["score"], reverse=True)
    # Abwechslung: höchstens 2 Videos pro Kanal, Themenfremdes (kein gemeinsames Wort) ans Ende
    per, out, rest = {}, [], []
    for e in ranked:
        k = e.get("channelId") or e.get("channel")
        if per.get(k, 0) >= 2:
            continue
        per[k] = per.get(k, 0) + 1
        (out if e["score"] >= 2 else rest).append({x: e.get(x) for x in ("v", "title", "channel", "channelId", "dur", "views", "score", "date")})
    return {"channel": info.get("channel"), "items": (out + rest)[:40]}


def in_playlists(v, cid):
    def lists():
        with yt_dlp.YoutubeDL(YDL_OPTS) as ydl:
            i = ydl.extract_info("https://www.youtube.com/channel/%s/playlists" % cid, download=False)
        return [{"id": e["id"], "title": e.get("title") or ""} for e in i.get("entries") or [] if e and e.get("id")][:80]
    pls = cached("pls:" + cid, 6 * 3600, lists)
    with ThreadPoolExecutor(12) as pool:
        ids = list(pool.map(lambda p: _safe(playlist_ids, p["id"]) or [], pls))
    out = []
    for p, members in zip(pls, ids):
        if v in members:
            out.append({"id": p["id"], "title": p["title"], "count": len(members), "index": members.index(v)})
    return {"checked": len(pls), "found": out}


def _safe(fn, *a):
    try:
        return fn(*a)
    except Exception:
        return None


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass

    def end_headers(self):
        if self.path.startswith(("/index.html", "/sw.js", "/manifest.json")) or self.path == "/" or self.path.startswith("/?"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def cors(self):
        origin = self.headers.get("Origin")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Private-Network", "true")

    def do_OPTIONS(self):
        self.send_response(204)
        self.cors()
        self.send_header("Access-Control-Allow-Methods", "GET, POST")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.cors()
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        """Aktionen mit Wirkung (Download starten, Ordner oeffnen) nur per POST mit JSON:
        fremde Webseiten koennen das nicht unbemerkt ausloesen (Browser fragt vorher nach, nur unsere Seiten sind erlaubt)."""
        u = urllib.parse.urlparse(self.path)
        if self.headers.get("Origin") not in ALLOWED_ORIGINS or "json" not in (self.headers.get("Content-Type") or ""):
            return self.send_json({"error": "nicht erlaubt"}, 403)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(min(n, 10000)) or b"{}")
            if u.path == "/api/download":
                self.send_json(start_download(body))
            elif u.path == "/api/open":
                self.send_json(open_download(body.get("id")))
            elif u.path == "/api/dlremove":
                DOWNLOADS.pop(body.get("id"), None)
                self.send_json({"ok": True})
            else:
                self.send_json({"error": "unbekannt"}, 404)
        except Exception as e:
            self.send_json({"error": str(e).replace("ERROR: ", "")[:300]}, 500)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if not u.path.startswith("/api/"):
            # Nur die App-Dateien ausliefern, sonst nichts aus dem Ordner
            if u.path not in ("/", "/index.html", "/sw.js", "/manifest.json", "/icon-192.png", "/icon-512.png", "/icon-v2-192.png", "/icon-v2-512.png", "/jsQR.js", "/sprache/vosk.js", "/sprache/modell-de-0.15.tar.gz"):
                self.send_error(404)
                return
            if u.path == "/manifest.json":
                # Hier (localhost:8777) liegt die App ganz oben: Kennung "/" wie bei der Installation,
                # auf GitHub dagegen "/video-player/" (dort teilen sich mehrere Apps eine Adresse)
                with open(os.path.join(ROOT, "manifest.json"), encoding="utf-8") as f:
                    m = json.load(f)
                m["id"] = "/"
                body = json.dumps(m, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/manifest+json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            return super().do_GET()
        q = urllib.parse.parse_qs(u.query)
        try:
            if u.path == "/api/ping":
                self.send_json({"ok": True, "ytdlp": yt_dlp.version.__version__})
            elif u.path == "/api/search":
                term = (q.get("q") or [""])[0].strip()
                when = (q.get("when") or [""])[0]
                if not term:
                    return self.send_json([])
                num = lambda k: int((q.get(k) or ["0"])[0]) if (q.get(k) or ["0"])[0].isdigit() else 0
                mn, mx = num("min"), num("max")
                self.send_json(cached("s:%s:%s:%s:%s" % (when, mn, mx, term.lower()), 1800, lambda: search(term, when, mn, mx)))
            elif u.path == "/api/channel":
                self.send_json(resolve_channel((q.get("url") or [""])[0]))
            elif u.path == "/api/info":
                self.send_json(video_info((q.get("v") or [""])[0][:11]))
            elif u.path == "/api/chanvideos":
                self.send_json(channel_videos((q.get("id") or [""])[0][:24]))
            elif u.path == "/api/downloads":
                self.send_json({"dir": DOWNLOAD_DIR, "jobs": sorted(DOWNLOADS.values(), key=lambda j: -j["started"])})
            elif u.path == "/api/audio":
                self.send_json(audio_url((q.get("v") or [""])[0][:11], (q.get("lang") or [""])[0][:12]))
            elif u.path == "/api/similar":
                self.send_json(similar((q.get("v") or [""])[0][:11]))
            elif u.path == "/api/playlist":
                self.send_json(playlist_content((q.get("id") or [""])[0][:64]))
            elif u.path == "/api/inplaylists":
                self.send_json(in_playlists((q.get("v") or [""])[0][:11], (q.get("ch") or [""])[0][:24]))
            elif u.path == "/api/feed":
                self.send_json(feed((q.get("ids") or [""])[0].split(",")))
            else:
                self.send_json({"error": "unbekannt"}, 404)
        except Exception as e:
            self.send_json({"error": str(e).replace("ERROR: ", "")[:300]}, 500)


def weekly_update():
    """Haelt yt-dlp aktuell (YouTube aendert oft etwas). Wirkt ab dem naechsten Start."""
    stamp = os.path.join(ROOT, ".letztes-update")
    try:
        if os.path.exists(stamp) and time.time() - os.path.getmtime(stamp) < 7 * 86400:
            return
        import subprocess
        exe = sys.executable.replace("pythonw.exe", "python.exe")
        subprocess.run([exe, "-m", "pip", "install", "-q", "-U", "yt-dlp"], timeout=300,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        open(stamp, "w").close()
    except Exception:
        pass


# ---------- Herunterladen (privat, nur am Geraet mit Hilfsprogramm) ----------
def _download_dir():
    for d in (r"D:\Videos", os.path.expanduser("~/Videos"), os.path.expanduser("~")):
        if os.path.isdir(d):
            return os.path.join(d, "Video-Player")
    return os.path.join(ROOT, "downloads")


DOWNLOAD_DIR = _download_dir()
DOWNLOADS = {}
QUALITY = {
    "best": "bv*[height<=1080][ext=mp4]+ba[ext=m4a]{lang}/bv*[height<=1080]+ba{lang}/b[height<=1080]/b",
    "720": "bv*[height<=720][ext=mp4]+ba[ext=m4a]{lang}/bv*[height<=720]+ba{lang}/b[height<=720]/b",
    "audio": "ba[ext=m4a]{lang}/ba{lang}/ba",
}


def _fmt_time(t):
    t = int(t)
    return "%d-%02d" % (t // 60, t % 60)


def start_download(o):
    import threading
    v = str(o.get("v") or "")[:11]
    if len(v) != 11:
        raise ValueError("Kein Video")
    q = o.get("quality") if o.get("quality") in QUALITY else "best"
    lang = str(o.get("audioLang") or "")[:12]
    start, end = o.get("start"), o.get("end")
    job_id = "%s-%d" % (v, int(time.time() * 1000))
    job = {"id": job_id, "v": v, "title": o.get("title") or v, "quality": q, "status": "wartet", "percent": 0,
           "speed": "", "eta": "", "file": None, "error": None, "started": time.time(),
           "section": [start, end] if (start is not None or end is not None) else None, "lang": lang}
    DOWNLOADS[job_id] = job
    threading.Thread(target=_run_download, args=(job, lang, start, end), daemon=True).start()
    return job


def _run_download(job, lang, start, end):
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)
    fmt = QUALITY[job["quality"]].format(lang="[language=%s]" % lang if lang else "")
    suffix = ""
    if job["section"]:
        suffix = " (%s bis %s)" % (_fmt_time(start or 0), _fmt_time(end) if end is not None else "Ende")
    if lang:
        suffix += " [%s]" % lang
    opts = {
        "quiet": True, "no_warnings": True, "noprogress": True, "format": fmt,
        "outtmpl": os.path.join(DOWNLOAD_DIR, "%(title).120B" + suffix + " [%(id)s].%(ext)s"),
        "windowsfilenames": True, "overwrites": False, "continuedl": True,
        "progress_hooks": [lambda d: _progress(job, d)],
        "postprocessor_hooks": [lambda d: _post(job, d)],
    }
    if job["quality"] != "audio":
        opts["merge_output_format"] = "mp4"
    if job["section"]:
        opts["download_ranges"] = yt_dlp.utils.download_range_func(None, [(float(start or 0), float(end) if end is not None else float("inf"))])
        opts["force_keyframes_at_cuts"] = True
    job["status"] = "lädt"
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info("https://www.youtube.com/watch?v=" + job["v"], download=True)
            files = [d.get("filepath") for d in (info.get("requested_downloads") or []) if d.get("filepath")]
            job["file"] = files[0] if files else None
            job["title"] = info.get("title") or job["title"]
        job["status"], job["percent"] = "fertig", 100
    except Exception as e:
        job["status"], job["error"] = "fehler", str(e).replace("ERROR: ", "")[:300]


def _progress(job, d):
    if d.get("status") == "downloading":
        total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        if total:
            job["percent"] = round(100 * (d.get("downloaded_bytes") or 0) / total, 1)
        sp, eta = d.get("speed"), d.get("eta")
        job["speed"] = "%.1f MB/s" % (sp / 1e6) if sp else ""
        job["eta"] = "%d s" % eta if eta else ""
    elif d.get("status") == "finished":
        job["percent"] = 100


def _post(job, d):
    if d.get("status") == "started":
        job["status"] = "fügt zusammen"


def open_download(job_id):
    import subprocess
    job = DOWNLOADS.get(job_id)
    path = job and job.get("file")
    if sys.platform.startswith("win"):
        if path and os.path.exists(path):
            subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
        else:
            os.makedirs(DOWNLOAD_DIR, exist_ok=True)
            os.startfile(DOWNLOAD_DIR)
    else:
        subprocess.Popen(["xdg-open", os.path.dirname(path) if path else DOWNLOAD_DIR])
    return {"ok": True}


RAW = "https://raw.githubusercontent.com/walterhansi/video-player/main/"
APP_FILES = ["helfer.py", "index.html", "sw.js", "manifest.json", "icon-192.png", "icon-512.png", "icon-v2-192.png", "icon-v2-512.png"]  # neue Symbol-Namen: zwingt Browser, das Symbol neu zu holen; alte bleiben für ältere Hilfsprogramme
# Unveraenderliche Zusatzdateien (Version steckt im Namen): nur laden, wenn sie fehlen
EXTRA_FILES = ["jsQR.js", "sprache/vosk.js", "sprache/modell-de-0.15.tar.gz"]
_restart = False


def _file_hash(name):
    import hashlib
    try:
        with open(os.path.join(ROOT, name), "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()
    except OSError:
        return None


def github_update():
    """Holt den neuesten Stand der App von GitHub (GitHub ist die Quelle fuer alle Geraete).
    Mit git-Ordner: git pull; sonst (z. B. Linux-Installation) die Dateien direkt laden.
    Hat sich helfer.py geaendert, startet das Hilfsprogramm neu."""
    global _restart
    import subprocess
    before = _file_hash("helfer.py")
    try:
        if os.path.isdir(os.path.join(ROOT, ".git")):
            subprocess.run(["git", "-C", ROOT, "pull", "--ff-only", "-q"], timeout=120, capture_output=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            for name in APP_FILES:
                req = urllib.request.Request(RAW + name, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = r.read()
                if data:
                    tmp = os.path.join(ROOT, name + ".neu")
                    with open(tmp, "wb") as f:
                        f.write(data)
                    os.replace(tmp, os.path.join(ROOT, name))
            for name in EXTRA_FILES:
                dest = os.path.join(ROOT, *name.split("/"))
                if os.path.exists(dest):
                    continue
                try:
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    req = urllib.request.Request(RAW + name, headers={"User-Agent": UA})
                    tmp = dest + ".neu"
                    with urllib.request.urlopen(req, timeout=300) as r, open(tmp, "wb") as f:
                        shutil.copyfileobj(r, f)
                    os.replace(tmp, dest)
                except Exception:
                    pass  # naechstes Mal wieder versuchen; die App holt die Sprachdateien notfalls von GitHub
    except Exception:
        return
    if before and _file_hash("helfer.py") != before:
        _restart = True
        _server.shutdown()


def updater():
    weekly_update()
    while True:
        github_update()
        time.sleep(24 * 3600)


_server = None


def main():
    global _server
    host = HOST
    if "--host" in sys.argv:
        host = sys.argv[sys.argv.index("--host") + 1]
    try:
        srv = ThreadingHTTPServer((host, PORT), Handler)
    except OSError:
        sys.exit(0)  # laeuft schon
    _server = srv
    import threading
    threading.Thread(target=updater, daemon=True).start()
    srv.serve_forever()
    srv.server_close()
    if _restart:  # neue Version von helfer.py: sich selbst neu starten
        if os.environ.get("INVOCATION_ID"):
            sys.exit(3)  # unter systemd (Linux/Chromebook): systemd startet neu (Restart=on-failure)
        import subprocess
        subprocess.Popen([sys.executable] + sys.argv, cwd=ROOT,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0))


if __name__ == "__main__":
    main()
