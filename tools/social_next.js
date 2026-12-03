#!/usr/bin/env node
// PlayMode social: what to post next, and a log of what was posted.
//   node tools/social_next.js plan [--from-min 12] [--to-min 72]   -> JSON list of Facebook posts to schedule
//   node tools/social_next.js log --media ID --at ISO --page PAGEID --post POSTID [--status posted|failed]
const fs = require('fs'), path = require('path');
global.window = global; require('../site/playout.js'); require('../site/social.js');
const ST = path.join(__dirname, '..', 'site', 'station.json');
const st = JSON.parse(fs.readFileSync(ST, 'utf8'));
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : d; };
const cmd = process.argv[2];
if (cmd === 'plan') {
  const now = Date.now(), from = now + (+arg('from-min', 12)) * 60000, to = now + (+arg('to-min', 72)) * 60000;
  const pages = (st.social && st.social.facebookPages) || {};
  const done = new Set((st.social.log || []).filter(l => l.status === 'posted').map(l => `${l.mediaId}|${l.page}`));
  const out = [];
  for (const p of PlayModeSocial.plan(st, from, to)) {
    if (!p.platforms.includes('facebook')) continue;
    const m = p.media, targets = [pages.main];
    const g = pages.gospel;
    if (g && m && ((g.sections || []).includes(m.section) || (g.categories || []).includes(m.category))) targets.push(g);
    for (const t of targets.filter(Boolean)) {
      if (m && done.has(`${m.id}|${t.id}`)) continue;
      out.push({ page_id: t.id, page: t.name, at: new Date(p.at).toISOString(), scheduled_publish_time: Math.floor(p.at / 1000),
        media_id: m ? m.id : 'roundup', kind: p.kind, message: p.caption, link: p.link || (st.settings.siteUrl.replace(/\/$/, '') + '/#live') });
    }
  }
  // pace it: at most one post per page per hourly run, and a daily cap per page
  const cap = +((st.social.caps || {}).perPagePerDay || 16), today = new Date(Date.now() + 3600e3).toISOString().slice(0, 10);
  const postedToday = id => (st.social.log || []).filter(l => l.page === id && l.status === 'posted' && new Date(Date.parse(l.at) + 3600e3).toISOString().slice(0, 10) === today).length;
  const pick = [], used = new Set();
  for (const o of out) { if (used.has(o.page_id) || postedToday(o.page_id) >= cap) continue; used.add(o.page_id); pick.push(o); }
  console.log(JSON.stringify(pick, null, 1));
} else if (cmd === 'log') {
  st.social.log = st.social.log || [];
  st.social.log.unshift({ mediaId: arg('media'), at: arg('at'), platform: 'facebook', page: arg('page'), postId: arg('post'), status: arg('status', 'posted') });
  st.social.log = st.social.log.slice(0, 500);
  fs.writeFileSync(ST, JSON.stringify(st, null, 2));
  console.log('logged');
} else { console.log('usage: plan | log'); process.exit(1); }
