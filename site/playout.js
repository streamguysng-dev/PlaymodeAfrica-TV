/* PlayMode playout engine — shared by playmodeafrica.tv (Player 2) and the Station Controller.
   Works fully static: given station.json and the clock, every viewer resolves the same item and offset.
   Later, a backend can serve the same station.json shape and nothing here changes. */
(function (root) {
  'use strict';
  const T = s => (s ? Date.parse(s) : NaN);

  // deterministic shuffle so every viewer gets the same "random" order
  function seeded(seed) { let s = (seed >>> 0) || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647; }
  function hash(str) { let h = 2166136261; for (const c of String(str)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; }

  function orderItems(station, block) {
    const pl = (station.playlists || []).find(p => p.id === block.playlistId);
    if (!pl) return [];
    const lib = new Map((station.library || []).map(m => [m.id, m]));
    let items = pl.items.map(id => lib.get(id)).filter(m => m && m.dur > 0 && m.status !== 'pending' && m.status !== 'rejected');
    const o = block.order || 'listed';
    if (o === 'shuffle') {
      const r = seeded(block.seed || hash(block.id));
      items = items.slice();
      for (let i = items.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [items[i], items[j]] = [items[j], items[i]]; }
    } else if (o === 'title') items = items.slice().sort((a, b) => a.title.localeCompare(b.title));
    else if (o === 'newest') items = items.slice().sort((a, b) => T(b.added) - T(a.added));
    else if (o === 'shortest') items = items.slice().sort((a, b) => a.dur - b.dur);
    else if (o === 'reverse') items = items.slice().reverse();
    return items;
  }

  function activeInterrupt(station, now) {
    return (station.interrupts || []).filter(i => !i.cancelled && T(i.start) <= now && (!i.end || now < T(i.end)))
      .sort((a, b) => T(b.start) - T(a.start))[0] || null;
  }

  // milliseconds of "shift" interrupts that overlap [from, to): the block clock pauses during them
  function pausedMs(station, from, to) {
    let ms = 0;
    for (const i of station.interrupts || []) {
      if (i.cancelled || i.resume !== 'shift') continue;
      const a = Math.max(from, T(i.start)), b = Math.min(to, i.end ? T(i.end) : to);
      if (b > a) ms += b - a;
    }
    return ms;
  }

  function activeBlock(station, now) {
    return (station.schedule || []).filter(b => !b.disabled && T(b.start) <= now && (!b.end || now < T(b.end)))
      .sort((a, b) => T(b.start) - T(a.start))[0] || null;
  }

  function resolve(station, now) {
    now = now || Date.now();
    const lib = new Map((station.library || []).map(m => [m.id, m]));
    const intr = activeInterrupt(station, now);
    if (intr) {
      const m = intr.mediaId ? lib.get(intr.mediaId) : null;
      if (m && m.dur > 0) {
        const el = (now - T(intr.start)) / 1000, off = el % m.dur;
        const itemEnd = now + (m.dur - off) * 1000;
        return { kind: 'media', interrupt: intr, media: m, offset: off, endsAt: intr.end ? Math.min(itemEnd, T(intr.end)) : itemEnd, next: [] };
      }
      return { kind: 'slate', interrupt: intr, text: intr.slate || 'We’ll be right back', endsAt: intr.end ? T(intr.end) : now + 30000, next: [] };
    }
    const block = activeBlock(station, now);
    if (!block) return { kind: 'idle', endsAt: nextChange(station, now), next: [] };
    const items = orderItems(station, block);
    const total = items.reduce((s, m) => s + m.dur, 0);
    if (!total) return { kind: 'idle', block, endsAt: now + 30000, next: [] };
    const start = T(block.start);
    let el = (now - start - pausedMs(station, start, now)) / 1000;
    if (block.loop === false && el >= total) return { kind: 'idle', block, endsAt: nextChange(station, now), next: [] };
    const cycle = Math.floor(el / total);
    let pos = el - cycle * total, idx = 0;
    while (pos >= items[idx].dur) { pos -= items[idx].dur; idx++; }
    const media = items[idx];
    let endsAt = now + (media.dur - pos) * 1000;
    if (block.end) endsAt = Math.min(endsAt, T(block.end));
    const nc = nextChange(station, now); if (nc) endsAt = Math.min(endsAt, nc);
    // upcoming items (ignores interrupts that haven't started yet)
    const next = []; let t = now + (media.dur - pos) * 1000, j = idx;
    for (let k = 0; k < 6; k++) {
      j++; if (j >= items.length) { if (block.loop === false) break; j = 0; }
      if (block.end && t >= T(block.end)) break;
      next.push({ media: items[j], at: t }); t += items[j].dur * 1000;
    }
    return { kind: 'media', block, media, offset: pos, endsAt, index: idx, cycle, total, next };
  }

  // the next moment something scheduled starts (block or interrupt), so players re-resolve on time
  function nextChange(station, now) {
    const ts = [];
    for (const b of station.schedule || []) if (!b.disabled) { ts.push(T(b.start)); if (b.end) ts.push(T(b.end)); }
    for (const i of station.interrupts || []) if (!i.cancelled) { ts.push(T(i.start)); if (i.end) ts.push(T(i.end)); }
    const f = ts.filter(t => t > now).sort((a, b) => a - b)[0];
    return f || null;
  }

  function ytId(url) {
    const m = String(url).match(/(?:youtu\.be\/|v=|embed\/|shorts\/|live\/)([A-Za-z0-9_-]{11})/);
    return m ? m[1] : (/^[A-Za-z0-9_-]{11}$/.test(url) ? url : null);
  }
  function fmtDur(s) {
    s = Math.round(s || 0); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
    return (h ? h + ':' + String(m).padStart(2, '0') : m) + ':' + String(x).padStart(2, '0');
  }
  function parseDur(v) {
    if (typeof v === 'number') return v;
    const p = String(v || '').trim().split(':').map(Number);
    if (p.some(isNaN) || !p.length) return 0;
    return p.reduce((a, b) => a * 60 + b, 0);
  }
  function lagosTime(ms, opts) {
    return new Intl.DateTimeFormat('en-GB', Object.assign({ timeZone: 'Africa/Lagos', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }, opts || {})).format(new Date(ms));
  }

  // every airing that starts in [from, to): [{media, at, block, interrupt}] — used to plan social posts
  function airings(station, from, to, max) {
    const out = []; let t = from, guard = 0; max = max || 30000;
    while (t < to && guard++ < max) {
      const r = resolve(station, t);
      if (r.kind === 'media') {
        const at = Math.round(t - r.offset * 1000);
        const last = out[out.length - 1];
        if (at >= from - 1000 && !(last && last.media.id === r.media.id && Math.abs(last.at - at) < 2000)) out.push({ media: r.media, at: Math.max(at, from), block: r.block || null, interrupt: r.interrupt || null });
      }
      const nt = r.endsAt || (t + 60000);
      t = nt > t ? nt + 5 : t + 60000;
    }
    return out.filter(a => a.at < to);
  }

  root.PlayoutEngine = { resolve, airings, orderItems, activeInterrupt, activeBlock, nextChange, ytId, fmtDur, parseDur, lagosTime, hash };
})(typeof window !== 'undefined' ? window : globalThis);
