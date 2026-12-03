/* PlayMode social planner — shared by the Station Controller (preview) and Claude's posting runs (actual posts).
   From the schedule it works out which airings get posted where, with captions, caps, quiet hours and rights. */
(function (root) {
  'use strict';
  const E = root.PlayoutEngine;
  const PRIORITY = { Live: 0, News: 0, Weather: 0, Sports: 0, Movies: 1, Talk: 1, Faith: 1, Culture: 2, Comedy: 3, Music: 3, Promo: 9, Ad: 9 };
  const VIDEO_ONLY = ['tiktok', 'youtube'];

  function minutesOfDay(ms) { const s = E.lagosTime(ms); const [h, m] = s.split(':').map(Number); return h * 60 + m; }
  function inQuiet(ms, q) {
    if (!q || !q.from || !q.to) return false;
    const [fh, fm] = q.from.split(':').map(Number), [th, tm] = q.to.split(':').map(Number);
    const a = fh * 60 + fm, b = th * 60 + tm, x = minutesOfDay(ms);
    return a <= b ? x >= a && x < b : x >= a || x < b;
  }
  function watchLink(station, m, at) {
    const base = (station.settings.siteUrl || '').replace(/\/$/, '');
    return `${base}/watch.html?v=${encodeURIComponent(m.id)}`;
  }
  function caption(station, m, at, kind) {
    const so = station.social || {}, t = so.templates || {};
    const tpl = kind === 'roundup' ? (t.roundup || 'This hour on PlayMode 24:\n{list}\nWatch live now: {live}\n{hashtags}') : (t[m.category] || t.default || '{title} {link}');
    const base = (station.settings.siteUrl || '').replace(/\/$/, '');
    return tpl
      .replace(/\{title\}/g, m ? m.title : '')
      .replace(/\{artist\}/g, m && m.artist ? m.artist : '')
      .replace(/\{artistline\}/g, m && m.artist ? ` by ${m.artist}` : '')
      .replace(/\{category\}/g, m ? (m.category || '') : '')
      .replace(/\{time\}/g, E.lagosTime(at))
      .replace(/\{link\}/g, m ? watchLink(station, m, at) : base)
      .replace(/\{live\}/g, base + '/#live')
      .replace(/\{hashtags\}/g, so.hashtags || '')
      .trim();
  }

  // returns [{id, at, media, kind:'clip'|'card'|'roundup', platforms:[...], caption, list?}]
  function plan(station, from, to) {
    const so = station.social || {};
    if (!so.enabled) return [];
    const accounts = (so.accounts || []).filter(a => a.on).map(a => a.id);
    if (!accounts.length) return [];
    const rules = so.rules || {}, caps = so.caps || {}, gap = (caps.minGapMinutes || 0) * 60000, perDay = caps.perPlatformPerDay || 999;
    const posted = new Set((so.log || []).filter(l => l.status !== 'failed').map(l => l.mediaId));
    const air = E.airings(station, from, to);
    const seen = new Map(), cands = [];
    for (const a of air) {
      const m = a.media, mode = m.social === 'never' ? 'off' : m.social === 'always' ? 'every' : (rules[m.category] || 'off');
      if (mode === 'off' || inQuiet(a.at, so.quiet)) continue;
      const lastSeen = seen.get(m.id);
      if (mode === 'first' && posted.has(m.id)) continue;
      if (mode === 'daily' && lastSeen !== undefined && a.at - lastSeen < 20 * 3600e3) continue;
      if (mode === 'every' && lastSeen !== undefined && a.at - lastSeen < 6 * 3600e3) continue;
      if (mode === 'each' && m.live && lastSeen !== undefined) continue;
      seen.set(m.id, a.at);
      const clipOk = (m.rights === 'own' || m.rights === 'licensed') && m.type === 'mp4';
      cands.push({ id: `${m.id}@${a.at}`, at: a.at, media: m, kind: clipOk ? 'clip' : 'card', pri: PRIORITY[m.category] ?? 5, group: mode === 'first' ? m.id : null });
    }
    // music round-up: one card per hour listing the songs coming up
    if (so.musicRoundup === 'hourly') {
      const H = 3600e3;
      for (let h = Math.ceil(from / H) * H; h < to; h += H) {
        if (inQuiet(h, so.quiet)) continue;
        const songs = air.filter(a => a.at >= h && a.at < h + H && a.media.category === 'Music');
        if (songs.length < 2) continue;
        const names = [...new Set(songs.map(s => s.media.title))].slice(0, 6);
        cands.push({ id: `roundup@${h}`, at: h, media: null, kind: 'roundup', pri: 4, list: names });
      }
    }
    // place posts: important categories first, then fill, respecting caps and spacing per platform
    const byPlat = Object.fromEntries(accounts.map(p => [p, []]));
    const dayKey = ms => E.lagosTime(ms, { year: 'numeric', month: '2-digit', day: '2-digit', hour: undefined, minute: undefined });
    const out = [], placed = new Set();
    for (const c of cands.sort((x, y) => x.pri - y.pri || x.at - y.at)) {
      if (c.group && placed.has(c.group)) continue;
      const plats = accounts.filter(p => {
        if (c.kind !== 'clip' && VIDEO_ONLY.includes(p)) return false;
        const list = byPlat[p];
        if (list.filter(t => dayKey(t) === dayKey(c.at)).length >= perDay) return false;
        return !list.some(t => Math.abs(t - c.at) < gap);
      });
      if (!plats.length) continue;
      if (c.group) placed.add(c.group);
      plats.forEach(p => byPlat[p].push(c.at));
      const cap = c.kind === 'roundup'
        ? caption(station, null, c.at, 'roundup').replace('{list}', c.list.map(n => '• ' + n).join('\n'))
        : caption(station, c.media, c.at);
      out.push({ id: c.id, at: c.at, media: c.media, kind: c.kind, platforms: plats, caption: cap, link: c.media ? watchLink(station, c.media, c.at) : null, list: c.list });
    }
    return out.sort((a, b) => a.at - b.at);
  }
  root.PlayModeSocial = { plan, caption, watchLink, inQuiet };
})(typeof window !== 'undefined' ? window : globalThis);
