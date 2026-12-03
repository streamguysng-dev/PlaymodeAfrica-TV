#!/usr/bin/env node
// PlayMode social: what to post next, and a log of what was posted.
//   node tools/social_next.js plan [--from-min 12] [--to-min 72]  -> JSON: paced Facebook posts (up to 5 items per Page per hour, 9+ min apart;
//                                                                    bumpers and montages never posted)
//   node tools/social_next.js upnext [--from-min 12]               -> JSON for the hourly "Coming up" card (feed to upnext_card.py)
//   node tools/social_next.js log --media ID --at ISO --page PAGEID --post POSTID [--status posted|failed]
// The log lives in tools/social-log.json (not station.json) so staff publishes never erase it.
const fs = require('fs'), path = require('path');
global.window = global; require('../site/playout.js'); require('../site/social.js');
const E = global.PlayoutEngine;
const ST = path.join(__dirname, '..', 'site', 'station.json'), LOG = path.join(__dirname, 'social-log.json');
const st = JSON.parse(fs.readFileSync(ST, 'utf8'));
let log = []; try { log = JSON.parse(fs.readFileSync(LOG, 'utf8')); } catch (e) {}
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const base = st.settings.siteUrl.replace(/\/$/, '');
const pages = (st.social && st.social.facebookPages) || {};
const cmd = process.argv[2];
if (cmd === 'plan') {
  // Paced posting: at most one item post per Page per clock hour (plus the hourly card on PlayMode Africa).
  // Each hour we pick, in order: a programme starting that hour, PlayMode's own bulletins, else the item airing nearest half past.
  const now = Date.now(), from = now + (+arg('from-min', 12)) * 60000, to = now + (+arg('to-min', 72)) * 60000, H = 3600e3;
  const so = st.social || {}, rules = so.rules || {}, cap = +((so.caps || {}).perPagePerDay || 14);
  const shows = st.shows || [], showName = id => (shows.find(x => x.id === id) || {}).title || '';
  const lagosDay = ms => new Date(ms + H).toISOString().slice(0, 10);
  const air = E.airings(st, Math.floor(from / H) * H - H, to).filter(a => a.media.category !== 'Promo' && a.media.category !== 'Ad' && (rules[a.media.category] || 'off') !== 'off' && a.media.social !== 'never' && !PlayModeSocial.inQuiet(a.at, so.quiet));
  const posted = log.filter(l => l.status === 'posted' && l.mediaId !== 'upnext');
  const out = [];
  for (const t of [pages.main, pages.gospel].filter(Boolean)) {
    const mine = air.filter(a => t === pages.main || (t.sections || []).includes(a.media.section) || (t.categories || []).includes(a.media.category));
    for (let h = Math.floor(from / H) * H; h < to; h += H) {
      const perHour = +((so.caps || {}).perPagePerHour || 5), gap = +((so.caps || {}).minGapMinutes || 9) * 60000;
      const already = posted.filter(l => l.page === t.id && Date.parse(l.at) >= h && Date.parse(l.at) < h + H).map(l => Date.parse(l.at));
      let room = perHour - already.length;
      if (room <= 0) continue;
      const inHour = mine.filter(a => a.at >= Math.max(h, from) && a.at < Math.min(h + H, to));
      const recent = id => posted.some(l => l.page === t.id && l.mediaId === id && Math.abs(Date.parse(l.at) - h) < 4 * H) || out.some(o => o.page_id === t.id && o.media_id === id);
      const fresh = inHour.filter(a => !recent(a.media.id));
      if (!fresh.length) continue;
      const okShow = a => t === pages.main || /gospel/i.test((shows.find(x => x.id === a.block.showId) || {}).genre || '');
      const isStart = a => a.block && a.block.showId && okShow(a) && Math.abs(a.at - Date.parse(a.block.start)) < 15 * 60000 && !air.some(x => x.block === a.block && x.at < a.at);
      // priority: live events, programme starts, PlayMode's own bulletins, then the rest spread through the hour
      const rank = a => a.media.live ? 0 : isStart(a) ? 1 : a.media.source === 'claude' ? 2 : 3;
      const chosen = [], taken = posted.filter(l => l.page === t.id).map(l => Date.parse(l.at)).concat(out.filter(o => o.page_id === t.id).map(o => Date.parse(o.at)));
      for (const a of fresh.slice().sort((x, y) => rank(x) - rank(y) || x.at - y.at)) {
        if (room <= 0) break;
        if (rank(a) > 1 && taken.some(t0 => Math.abs(t0 - a.at) < gap)) continue;
        chosen.push(a); taken.push(a.at); room--;
      }
      for (const pick of chosen) {
        const m = pick.media, link = PlayModeSocial.watchLink(st, m, pick.at);
        let message;
        if (isStart(pick) && !m.live) message = `📺 Now on PlayMode 24: ${showName(pick.block.showId)}\nStarting with ${m.title}${m.artist ? ' by ' + m.artist : ''}\nWATCH NOW 👉 ${link}\n${so.hashtags || ''}`;
        else message = PlayModeSocial.caption(st, m, pick.at);
        if (t === pages.gospel && !/#PlayModeGospel/.test(message)) message += ' #PlayModeGospel';
        out.push({ page_id: t.id, page: t.name, at: new Date(pick.at).toISOString(), scheduled_publish_time: Math.floor(pick.at / 1000), media_id: m.id, message, link });
      }
    }
  }
  console.log(JSON.stringify(out.sort((x, y) => x.scheduled_publish_time - y.scheduled_publish_time), null, 1));
} else if (cmd === 'upnext') {
  // the hour starting at the next top of the hour (at least from-min away)
  const H = 3600e3, start = Math.ceil((Date.now() + (+arg('from-min', 12)) * 60000) / H) * H, end = start + H;
  const shows = st.shows || [], S = id => (shows.find(s => s.id === id) || {}).title || '';
  const blocks = (st.schedule || []).filter(b => b.showId && b.end && Date.parse(b.end) > start).sort((a, b) => Date.parse(a.start) - Date.parse(b.start)).slice(0, 4)
    .map(b => ({ time: E.lagosTime(Math.max(Date.parse(b.start), start)), show: S(b.showId), genre: (shows.find(s => s.id === b.showId) || {}).genre || '' }));
  const items = E.airings(st, start, end).filter(a => a.media.category !== 'Promo').slice(0, 6).map(a => ({ time: E.lagosTime(a.at), title: a.media.title, artist: a.media.artist || '' }));
  const hh = E.lagosTime(start);
  console.log(JSON.stringify({ hour: hh, at: new Date(start).toISOString(), scheduled_publish_time: Math.floor(start / 1000), file: `social/upnext-${new Date(start + H / 1).toISOString().slice(0, 13).replace(/[-T]/g, '')}.jpg`,
    blocks, items, link: base + '/#live', page_id: pages.main && pages.main.id,
    message: `⏭ Coming up on PlayMode 24 from ${hh} WAT\n` + blocks.slice(0, 3).map(b => `${b.time}  ${b.show}`).join('\n') + `\nWatch free, live 👉 ${base}/#live\n${st.social.hashtags || ''}` }, null, 1));
} else if (cmd === 'log') {
  log.unshift({ mediaId: arg('media'), at: arg('at'), page: arg('page'), postId: arg('post'), status: arg('status', 'posted') });
  fs.writeFileSync(LOG, JSON.stringify(log.slice(0, 3000), null, 1));
  console.log('logged');
} else { console.log('usage: plan | upnext | log'); process.exit(1); }
