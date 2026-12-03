#!/usr/bin/env node
// PlayMode social: what to post next, and a log of what was posted.
//   node tools/social_next.js plan [--from-min 12] [--to-min 72]  -> JSON: one Facebook post per new item airing in the window
//                                                                    (bumpers and montages excluded by the Promo rule)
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
  const now = Date.now(), from = now + (+arg('from-min', 12)) * 60000, to = now + (+arg('to-min', 72)) * 60000;
  const done = new Set(log.filter(l => l.status === 'posted').map(l => `${l.mediaId}|${l.page}|${l.at}`));
  const out = [];
  for (const p of PlayModeSocial.plan(st, from, to)) {
    const m = p.media; if (!m) continue;
    const targets = [pages.main], g = pages.gospel;
    if (g && ((g.sections || []).includes(m.section) || (g.categories || []).includes(m.category))) targets.push(g);
    const at = new Date(p.at).toISOString();
    for (const t of targets.filter(Boolean)) {
      if (done.has(`${m.id}|${t.id}|${at}`)) continue;
      out.push({ page_id: t.id, page: t.name, at, scheduled_publish_time: Math.floor(p.at / 1000), media_id: m.id, message: p.caption, link: p.link });
    }
  }
  console.log(JSON.stringify(out, null, 1));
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
