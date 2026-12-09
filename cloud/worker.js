// Cloud-Helfer des Video-Players (Cloudflare Worker).
// Beantwortet dieselben Fragen wie helfer.py – fuer Geraete ohne eigenes Hilfsprogramm (Handy).
//   /api/ping  /api/search  /api/channel  /api/feed  /api/chanvideos  /api/playlist  /api/inplaylists  /api/similar
// Nicht hier (brauchen das volle yt-dlp): /api/info (Sprachenliste) und /api/audio (Tonspuren).

const ALLOWED_ORIGINS = ['https://walterhansi.github.io', 'http://localhost:8777', 'http://127.0.0.1:8777', 'http://localhost:8787'];
const YT = 'https://www.youtube.com';
const CLIENT = { clientName: 'WEB', clientVersion: '2.20251120.01.00', hl: 'en', gl: 'DE' };
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36';
// Suchfilter "Upload-Datum" wie in der YouTube-Suche
const WHEN = { day: 'EgIIAg==', week: 'EgIIAw==', month: 'EgIIBA==', year: 'EgIIBQ==' };
const TAB_VIDEOS = 'EgZ2aWRlb3PyBgQKAjoA', TAB_PLAYLISTS = 'EglwbGF5bGlzdHPyBgQKAkIA';

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    const origin = request.headers.get('Origin') || '';
    const cors = ALLOWED_ORIGINS.includes(origin) ? { 'Access-Control-Allow-Origin': origin, 'Vary': 'Origin' } : {};
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...cors, 'Access-Control-Allow-Methods': 'GET', 'Access-Control-Max-Age': '86400' } });
    const json = (obj, status = 200, maxAge = 0) => new Response(JSON.stringify(obj), {
      status, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': maxAge ? `public, max-age=${maxAge}` : 'no-store', ...cors } });
    if (!url.pathname.startsWith('/api/')) return new Response('Video-Player Cloud-Helfer', { headers: cors });

    // Ergebnisse im Cloudflare-Zwischenspeicher halten (schnell, schont YouTube)
    const ttl = { search: 1800, channel: 86400, feed: 600, chanvideos: 600, playlist: 3600, inplaylists: 21600, similar: 3600 }[url.pathname.slice(5)];
    const cacheKey = new Request(url.toString(), { method: 'GET' });
    if (ttl) {
      const hit = await caches.default.match(cacheKey);
      if (hit) { const r = new Response(hit.body, hit); Object.entries(cors).forEach(([k, v]) => r.headers.set(k, v)); return r; }
    }
    const q = k => (url.searchParams.get(k) || '').trim();
    try {
      let data;
      switch (url.pathname) {
        case '/api/ping': return json({ ok: true, cloud: true });
        case '/api/search': data = q('q') ? await search(q('q'), q('when'), parseInt(q('min'), 10) || 0, parseInt(q('max'), 10) || 0) : []; break;
        case '/api/channel': data = await resolveChannel(q('url')); break;
        case '/api/feed': data = await feed(q('ids').split(',').filter(Boolean)); break;
        case '/api/chanvideos': data = await channelVideos(q('id').slice(0, 24)); break;
        case '/api/playlist': data = await playlist(q('id').slice(0, 64)); break;
        case '/api/inplaylists': data = await inPlaylists(q('v').slice(0, 11), q('ch').slice(0, 24)); break;
        case '/api/similar': data = await similar(q('v').slice(0, 11)); break;
        default: return json({ error: 'gibt es nur im Hilfsprogramm auf PC/Chromebook' }, 404);
      }
      const res = json(data, 200, ttl || 0);
      if (ttl) ctx.waitUntil(caches.default.put(cacheKey, res.clone()));
      return res;
    } catch (e) {
      return json({ error: String(e && e.message || e).slice(0, 300) }, 500);
    }
  }
};

// ---------- YouTube intern fragen (dieselbe Schnittstelle, die youtube.com selbst benutzt) ----------
async function yti(endpoint, body) {
  const r = await fetch(`${YT}/youtubei/v1/${endpoint}?prettyPrint=false`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9', 'Origin': YT, 'X-YouTube-Client-Name': '1', 'X-YouTube-Client-Version': CLIENT.clientVersion },
    body: JSON.stringify({ context: { client: CLIENT }, ...body })
  });
  if (!r.ok) throw new Error('YouTube antwortet mit ' + r.status);
  return r.json();
}
const txt = t => !t ? '' : t.simpleText || t.content || (t.runs || []).map(r => r.text).join('') || '';
function walk(o, fn) {
  if (!o || typeof o !== 'object') return;
  if (Array.isArray(o)) { for (const x of o) walk(x, fn); return; }
  if (fn(o) === false) return;
  for (const k in o) walk(o[k], fn);
}
const durSec = s => { if (!s) return null; const p = String(s).trim().split(':').map(Number); return p.some(isNaN) ? null : p.reduce((a, b) => a * 60 + b, 0); };
function views(s) {
  if (!s) return null; s = String(s).replace(/,/g, '');
  const m = s.match(/([\d.]+)\s*([KMB])?/i); if (!m) return null;
  return Math.round(parseFloat(m[1]) * ({ K: 1e3, M: 1e6, B: 1e9 }[(m[2] || '').toUpperCase()] || 1));
}
const AGO = { second: 1, minute: 60, hour: 3600, day: 86400, week: 604800, month: 2592000, year: 31536000 };
function agoIso(s) {
  const m = String(s || '').match(/(\d+)\s+(second|minute|hour|day|week|month|year)s?\s+ago/);
  return m ? new Date(Date.now() - m[1] * AGO[m[2]] * 1000).toISOString() : null;
}
// Ein Video aus den verschiedenen Darstellungen von YouTube herauslesen
function videoFrom(o) {
  const r = o.videoRenderer || o.compactVideoRenderer || o.gridVideoRenderer || o.playlistVideoRenderer;
  if (r && r.videoId) {
    const owner = r.ownerText || r.longBylineText || r.shortBylineText;
    let cid = '';
    walk(owner, x => { const b = x.browseEndpoint; if (b && /^UC/.test(b.browseId || '')) { cid = b.browseId; return false; } });
    let lengthText = txt(r.lengthText);
    if (!lengthText) walk(r.thumbnailOverlays, x => { if (x.thumbnailOverlayTimeStatusRenderer) { lengthText = txt(x.thumbnailOverlayTimeStatusRenderer.text); return false; } });
    return { v: r.videoId, title: txt(r.title), channel: txt(owner), channelId: cid,
      dur: r.lengthSeconds ? Number(r.lengthSeconds) : durSec(lengthText), views: views(txt(r.viewCountText)), date: agoIso(txt(r.publishedTimeText)) };
  }
  const l = o.lockupViewModel;
  if (l && l.contentId && /VIDEO/.test(l.contentType || '')) {
    const meta = (l.metadata || {}).lockupMetadataViewModel || {};
    const s = JSON.stringify(meta), img = JSON.stringify(l.contentImage || {});
    const rows = (((meta.metadata || {}).contentMetadataViewModel || {}).metadataRows || []);
    const parts = rows.flatMap(r => (r.metadataParts || []).map(p => txt(p.text)));
    const cm = s.match(/"browseId":"(UC[\w-]{22})"/), dm = img.match(/"text":"(\d+(?::\d+){1,2})"/);
    const chanPart = parts.find(p => p && !/views?|ago|watching|Streamed|Premiere/i.test(p)) || '';
    return { v: l.contentId, title: txt(meta.title), channel: chanPart, channelId: cm ? cm[1] : '',
      dur: dm ? durSec(dm[1]) : null, views: views(parts.find(p => /view/.test(p))), date: agoIso(s) };
  }
  return null;
}
function collectVideos(root, limit = 200) {
  const out = [], seen = new Set();
  walk(root, o => {
    const v = videoFrom(o);
    if (v) { if (!seen.has(v.v) && out.length < limit) { seen.add(v.v); out.push(v); } return false; }
  });
  return out;
}
function continuation(root) {
  let tok = null;
  walk(root, o => { if (o.continuationCommand && o.continuationCommand.token) { tok = o.continuationCommand.token; return false; } });
  return tok;
}

// ---------- Funktionen ----------
// Suchfilter wie in der YouTube-Suche: nur Videos, Upload-Datum, Dauer (1 = unter 4 Min, 2 = ueber 20 Min)
const WHEN_NO = { day: 2, week: 3, month: 4, year: 5 };
function searchParams(when, dur) {
  const f = [0x10, 1, ...(WHEN_NO[when] ? [0x08, WHEN_NO[when]] : []), ...(dur ? [0x18, dur] : [])];
  return btoa(String.fromCharCode(0x12, f.length, ...f));
}
// Ohne Laengenfilter die ersten 25 Treffer. Mit Filter (min/max in Sekunden) Seite fuer Seite weitersuchen,
// bis genug passende Videos gefunden sind.
async function search(query, when, min = 0, max = 0) {
  if (!min && !max) {
    const d = await yti('search', { query, ...(WHEN[when] ? { params: WHEN[when] } : {}) });
    return collectVideos(d, 25);
  }
  const WANT = 25, MAX_PAGES = 12;
  const dur = min >= 20 * 60 ? 2 : (max && max <= 3 * 60 ? 1 : 0);
  let d = await yti('search', { query, params: searchParams(when, dur) });
  const out = [], seen = new Set();
  for (let page = 1; ; page++) {
    for (const v of collectVideos(d, 1000)) {
      if (seen.has(v.v)) continue; seen.add(v.v);
      if (v.dur == null || (min && v.dur <= min) || (max && v.dur > max)) continue;
      out.push(v);
    }
    // "Weiter" am Ende der Trefferliste (nicht die der Themen-Chips oben, die den Filter verlieren)
    let tok = null;
    walk(d, o => { const c = o.continuationItemRenderer; if (c) { walk(c, x => { if (x.continuationCommand && x.continuationCommand.token) { tok = x.continuationCommand.token; return false; } }); return false; } });
    if (out.length >= WANT || !tok || page >= MAX_PAGES) break;
    d = await yti('search', { continuation: tok });
  }
  return out.slice(0, WANT);
}

async function resolveChannel(text) {
  text = text.trim();
  let m;
  if (/^UC[\w-]{22}$/.test(text)) return channelName(text);
  const vid = (m = text.match(/(?:v=|youtu\.be\/|shorts\/|embed\/|live\/)([\w-]{11})/)) ? m[1] : (/^[\w-]{11}$/.test(text) ? text : null);
  if (vid) {
    const d = await yti('next', { videoId: vid });
    let id = '', name = '';
    walk(d, o => { if (o.videoOwnerRenderer) { name = txt(o.videoOwnerRenderer.title); walk(o.videoOwnerRenderer, x => { if (x.browseEndpoint && /^UC/.test(x.browseEndpoint.browseId)) { id = x.browseEndpoint.browseId; return false; } }); return false; } });
    if (!id) throw new Error('Kanal nicht erkannt');
    return { id, name };
  }
  const u = text.startsWith('@') ? `${YT}/${text}` : (/^https?:/.test(text) ? text : 'https://' + text);
  const r = await yti('navigation/resolve_url', { url: u });
  const id = r && r.endpoint && r.endpoint.browseEndpoint && r.endpoint.browseEndpoint.browseId;
  if (!id || !/^UC/.test(id)) throw new Error('Kanal nicht erkannt');
  return channelName(id);
}
async function channelName(id) {
  const d = await yti('browse', { browseId: id });
  const md = d.metadata && d.metadata.channelMetadataRenderer;
  return { id, name: md ? md.title : id };
}

async function rss(cid) {
  const r = await fetch(`${YT}/feeds/videos.xml?channel_id=${cid}`, { headers: { 'User-Agent': UA }, cf: { cacheTtl: 600, cacheEverything: true } });
  if (!r.ok) return [];
  const x = await r.text();
  const name = (x.match(/<title>([^<]*)<\/title>/) || [])[1] || '';
  return [...x.matchAll(/<entry>([\s\S]*?)<\/entry>/g)].map(m => {
    const e = m[1], g = re => (e.match(re) || [])[1] || '';
    return { v: g(/<yt:videoId>([^<]+)/), title: decode(g(/<title>([^<]*)<\/title>/)), channel: decode(name), channelId: cid,
      date: g(/<published>([^<]+)/), short: /\/shorts\//.test(g(/<link[^>]*href="([^"]+)"/)) };
  });
}
const decode = s => s.replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'");

async function feed(ids) {
  ids = ids.filter(i => /^UC[\w-]{22}$/.test(i)).slice(0, 45); // Cloudflare: hoechstens 50 Abrufe pro Anfrage
  const lists = await Promise.all(ids.map(c => rss(c).catch(() => [])));
  // Laengen fuer die Laengen-Filter: so viele Kanaele wie das Abruf-Limit erlaubt
  const extra = Math.max(0, 48 - ids.length);
  const durs = {};
  await Promise.all(ids.slice(0, extra).map(async c => { try { (await channelVideos(c, false)).videos.forEach(v => durs[v.v] = v.dur); } catch {} }));
  return lists.flat().map(it => ({ ...it, dur: durs[it.v] ?? null })).sort((a, b) => b.date.localeCompare(a.date)).slice(0, 150);
}

async function channelVideos(cid, withDates = true) {
  const d = await yti('browse', { browseId: cid, params: TAB_VIDEOS });
  const md = d.metadata && d.metadata.channelMetadataRenderer;
  const videos = collectVideos(d, 60).map(x => ({ ...x, channel: md ? md.title : x.channel, channelId: cid }));
  if (withDates) { // genaue Daten der neuesten 15 aus dem Feed; aeltere hoechstens so alt wie das letzte bekannte
    const f = Object.fromEntries((await rss(cid).catch(() => [])).map(x => [x.v, x.date]));
    let last = null;
    videos.forEach(x => { x.date = f[x.v] || x.date || last; last = x.date || last; });
  }
  return { id: cid, name: md ? md.title : cid, videos };
}

async function playlist(pid, maxPages = 5) {
  let d = await yti('browse', { browseId: 'VL' + pid });
  const head = d.header && (d.header.playlistHeaderRenderer || d.header.pageHeaderRenderer);
  let title = head ? txt(head.title || head.pageTitle) : '';
  if (!title) walk(d.metadata, o => { if (o.title && typeof o.title === 'string') { title = o.title; return false; } });
  let items = collectVideos(d, 1000), tok = continuation(d), pages = 1;
  while (tok && pages < maxPages) {
    const c = await yti('browse', { continuation: tok });
    const more = collectVideos(c, 1000).filter(v => !items.some(i => i.v === v.v));
    items = items.concat(more); tok = continuation(c); pages++;
    if (!more.length) break;
  }
  return { id: pid, title, channel: '', items };
}

async function inPlaylists(v, cid) {
  const d = await yti('browse', { browseId: cid, params: TAB_PLAYLISTS });
  const pls = [], seen = new Set();
  walk(d, o => {
    const l = o.lockupViewModel, g = o.gridPlaylistRenderer;
    if (l && /PLAYLIST/.test(l.contentType || '') && l.contentId && !seen.has(l.contentId)) { seen.add(l.contentId); pls.push({ id: l.contentId, title: txt(((l.metadata || {}).lockupMetadataViewModel || {}).title) }); return false; }
    if (g && g.playlistId && !seen.has(g.playlistId)) { seen.add(g.playlistId); pls.push({ id: g.playlistId, title: txt(g.title) }); return false; }
  });
  const check = pls.slice(0, 45);
  const found = [];
  await Promise.all(check.map(async p => {
    try { const c = await playlist(p.id, 1); const i = c.items.findIndex(x => x.v === v); if (i >= 0) found.push({ id: p.id, title: p.title || c.title, count: c.items.length, index: i }); } catch {}
  }));
  return { checked: check.length, found };
}

const STOP = new Set('the a an and or of to in on for with your you how this that is are be my me i it at by from vs do does der die das und oder ein eine mit für von zu im ist wie du dein deine so'.split(' '));
const words = s => new Set((String(s || '').toLowerCase().match(/[a-zäöüß0-9]+/g) || []).filter(w => w.length > 2 && !STOP.has(w)));

async function similar(v) {
  const d = await yti('next', { videoId: v });
  let title = '', cid = '', channel = '';
  walk(d, o => { if (o.videoPrimaryInfoRenderer) { title = txt(o.videoPrimaryInfoRenderer.title); return false; } });
  walk(d, o => { if (o.videoOwnerRenderer) { channel = txt(o.videoOwnerRenderer.title); walk(o.videoOwnerRenderer, x => { if (x.browseEndpoint && /^UC/.test(x.browseEndpoint.browseId)) { cid = x.browseEndpoint.browseId; return false; } }); return false; } });
  const sec = d.contents && d.contents.twoColumnWatchNextResults && d.contents.twoColumnWatchNextResults.secondaryResults;
  const rel = collectVideos(sec, 40);
  const topic = words(title);
  const queries = [[...topic].sort((a, b) => b.length - a.length).slice(0, 6).join(' ') || title];
  const found = await Promise.all(queries.map(qq => search(qq, '').catch(() => [])));
  const pool = new Map();
  [['rel', rel], ...found.map(f => ['search', f])].forEach(([src, items]) => items.forEach(it => {
    if (!it.v || it.v === v || (cid && it.channelId === cid) || (!cid && it.channel === channel)) return;
    if (it.dur != null && it.dur < 60) return; // keine Shorts
    const e = pool.get(it.v) || { ...it, src: new Set() }; e.src.add(src); pool.set(it.v, e);
  }));
  const ranked = [...pool.values()].map(e => {
    const ov = [...words(e.title)].filter(w => topic.has(w)).length;
    return { ...e, score: ov * 2 + (e.src.size > 1 ? 3 : 0) + (e.src.has('search') ? 1 : 0) };
  }).sort((a, b) => b.score - a.score);
  const per = {}, out = [], rest = [];
  for (const e of ranked) {
    const k = e.channelId || e.channel; if ((per[k] || 0) >= 2) continue; per[k] = (per[k] || 0) + 1;
    const { src, ...item } = e; (e.score >= 2 ? out : rest).push(item);
  }
  return { channel, items: out.concat(rest).slice(0, 40) };
}
