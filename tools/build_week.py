#!/usr/bin/env python3
"""Builds PlayMode 24's week: library, playlists, shows and the day-by-day schedule.
usage: build_week.py --start 2026-12-03 --days 7 [--from-hour 12]
Writes site/station.json (keeps settings, ads, social, relay, requests and log)."""
import argparse, datetime as dt, json, os, re, sys, zlib
sys.path.insert(0, os.path.dirname(__file__))
import content_week1 as C
C2 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content_week2.json')))
OLD_CHANNEL, NEW_CHANNEL = 'UCbsUC9yk1uepbRvpggknkog', C2['new_channel']

ROOT = os.path.join(os.path.dirname(__file__), '..')
ST = os.path.join(ROOT, 'site', 'station.json')
TZ = dt.timezone(dt.timedelta(hours=1))
NOW = dt.datetime.now(TZ).isoformat(timespec='seconds')

def yt(v, cat, section, extra=None):
    vid, dur, artist, title = v
    m = {'id': 'yt-' + vid, 'title': title, 'artist': artist, 'type': 'youtube', 'src': 'https://youtu.be/' + vid,
         'thumb': f'https://i.ytimg.com/vi/{vid}/mqdefault.jpg', 'dur': dur, 'category': cat, 'section': section,
         'source': 'youtube', 'channel': artist, 'status': 'ready', 'added': NOW, 'rights': 'link', 'social': 'auto'}
    if extra: m.update(extra)
    return m

def build(start, days, from_hour):
    st = json.load(open(ST))
    keep_lib = [m for m in st['library'] if not m.get('gen') and m.get('type') != 'mp4' and not m['id'].startswith(('yt-', 'live-'))]
    GEN_PL = re.compile(r'^p-((gospel|hits|comedy|vibe|news|nsppd-live|exp21|exp-classic|mix|rotation|music)|[a-z-]+-\d{4})$')
    keep_pl = [p for p in st.get('playlists', []) if not p.get('gen') and not GEN_PL.match(p['id'])]
    keep_sched = [b for b in st.get('schedule', []) if not b.get('gen') and not re.match(r'^b-\d{4}-\d{4}-', b['id']) and b['id'] not in ('b-mix', 'b-rotation')]
    daily = [m for m in st['library'] if m.get('daily')]
    own = {m['id']: m for m in st['library'] if m.get('type') == 'mp4' and not m.get('daily')}
    for m in own.values(): m.setdefault('section', 'shows')
    own['m-weather-today'] = {'id': 'm-weather-today', 'title': 'PlayMode Weather: Nigeria today and tomorrow', 'artist': 'PlayMode Weather', 'type': 'mp4',
        'src': 'media/weather-today.mp4', 'thumb': 'media/weather-today.jpg', 'dur': 27.5, 'category': 'Weather', 'section': 'news',
        'source': 'claude', 'status': 'ready', 'added': NOW, 'rights': 'own', 'social': 'auto', 'refresh': 'daily'}
    own['m-gospel-gist'] = {'id': 'm-gospel-gist', 'title': 'PlayMode Gospel Gist', 'artist': 'PlayMode Gospel', 'type': 'mp4',
        'src': 'media/gospel-gist.mp4', 'thumb': 'media/gospel-gist.jpg', 'dur': 46.5, 'category': 'Faith', 'section': 'gospel',
        'source': 'claude', 'status': 'ready', 'added': NOW, 'rights': 'own', 'social': 'auto', 'refresh': 'daily'}

    prev = {m['id']: m for m in st['library']}
    for k in ('m-weather-today', 'm-gospel-gist'):
        if k in prev:
            for f in ('dur', 'src', 'thumb', 'title', 'added'): own[k][f] = prev[k].get(f, own[k][f])
    lib = list(own.values())
    gospel = [yt(v, 'Faith', 'gospel') for v in C.GOSPEL]
    afro = [yt(v, 'Music', 'music') for v in C.AFRO]
    comedy = [yt(v, 'Comedy', 'vibe') for v in C.COMEDY]
    news = [] if any(m.get('section') == 'news' and m['type'] == 'youtube' for m in daily) else [yt(v, 'News', 'news', {'expires': (start + dt.timedelta(days=2)).isoformat()}) for v in C.NEWS]
    sermons = [yt(v, 'Faith', 'gospel') for v in C.SERMONS]
    nsppd_r = [yt(v, 'Faith', 'gospel') for v in C.NSPPD_REPLAY]
    hc = [yt(v, 'Faith', 'gospel') for v in C.HALLELUJAH]
    exp = [yt(v, 'Faith', 'live') for v in C.EXPERIENCE]
    pods = [yt(v, 'Talk', 'vibe') for v in C.PODCASTS]
    lib += gospel + afro + comedy + news + sermons + nsppd_r + hc + exp + pods
    ch, t = C.LIVE['nsppd']
    nsppd_live = {'id': 'live-nsppd', 'title': t, 'artist': 'Pastor Jerry Eze', 'type': 'youtube', 'live': True, 'channelId': ch,
        'src': 'live:' + ch, 'thumb': nsppd_r[0]['thumb'], 'dur': 7200, 'category': 'Live', 'section': 'live', 'source': 'youtube',
        'status': 'ready', 'added': NOW, 'rights': 'link', 'airs': 'Weekdays 7am WAT'}
    vid, t = C.LIVE['experience21']
    exp21 = {'id': 'live-experience21', 'title': t, 'artist': 'The Experience', 'type': 'youtube', 'live': True,
        'src': 'https://youtu.be/' + vid, 'thumb': f'https://i.ytimg.com/vi/{vid}/mqdefault.jpg', 'dur': 43200, 'category': 'Live',
        'section': 'live', 'source': 'youtube', 'status': 'ready', 'added': NOW, 'rights': 'link', 'social': 'always', 'airs': 'Fri 4 Dec, 6pm till dawn', 'expires': '2026-12-05T08:00:00+01:00'}
    lib += [nsppd_live, exp21]

    # ---- week 2 sections (curated in content_week2.json) ----
    y2 = lambda r, cat, sec, extra=None: yt((r[0], r[1], r[2], r[3]), cat, sec, dict({'published': r[4]}, **(extra or {})))
    movies = [y2(r, 'Movies', 'movies') for r in C2['movies']]
    have = {m['id'] for m in movies}
    movies_new = [y2(r, 'Movies', 'movies', {'isNew': True}) for r in C2['movies_new'] if 'yt-' + r[0] not in have]
    for m in movies:
        if m['id'] in {'yt-' + r[0] for r in C2['movies_new']}: m['isNew'] = True
    gmovies = [y2(r, 'Movies', 'gospel', {'genre': 'Gospel movie'}) for r in C2['gospel_movies']]
    culture = [y2(r, 'Culture', 'culture') for r in C2['culture']]
    skits = [y2(r, 'Comedy', 'vibe') for r in C2['skits']]
    talks = [y2(r, 'Talk', 'podcasts', {'show': 'interviews'}) for r in C2['interviews']]
    s_news = [y2(r, 'Sports', 'sports', {'expires': (start + dt.timedelta(days=10)).isoformat()}) for r in C2['sports_news']]
    s_hl = [y2(r, 'Sports', 'sports') for r in C2['sports_hl']]
    football = [y2(r, 'Sports', 'sports', {'genre': 'Football'}) for r in C2.get('football', [])]
    tbt = [y2(r, 'Music', 'throwback') for r in C2['tbt_mv']] + [y2(r, 'Throwback', 'throwback') for r in C2['tbt_other']]
    pastor = [y2(r, 'Faith', 'gospel', {'artist': 'Pastor Sam Obiorah', 'channel': r[2]}) for r in C2['pastor']]
    pod_live, pod_eps = [], {}
    for pd in C2['podcasts']:
        if not pd['episodes']: continue
        pod_live.append({'id': 'live-pod-' + pd['key'], 'title': pd['name'] + ' (live when they go live)', 'artist': pd['name'], 'type': 'youtube', 'live': True,
            'channelId': pd['channelId'], 'src': 'https://www.youtube.com/channel/' + pd['channelId'] + '/live', 'thumb': 'https://i.ytimg.com/vi/' + pd['episodes'][0][0] + '/mqdefault.jpg',
            'dur': 7200, 'category': 'Talk', 'section': 'podcasts', 'source': 'youtube', 'channel': pd['name'], 'status': 'ready', 'added': NOW, 'rights': 'link', 'social': 'off',
            'airs': pd['genre'] + ' · ' + pd['country'], 'show': pd['key']})
        pod_eps[pd['key']] = [y2(r, 'Talk', 'podcasts', {'show': pd['key'], 'artist': pd['name']}) for r in pd['episodes']]
    # afternoon films in parts of about an hour, so a working audience can follow a film across the week
    parts = []
    afternoon = [x for pair in zip(gmovies, movies) for x in pair]
    for f in afternoon:
        k = -(-f['dur'] // 3600)
        if k <= 1: parts.append(f); continue
        L = f['dur'] / k
        for i in range(k):
            parts.append(dict(f, section='parts', id=f"{f['id']}-p{i + 1}", title=f"{f['title']} (Part {i + 1} of {k})", dur=round(L), clipStart=round(i * L), social='off' if i else f['social']))
    seen = {m['id'] for m in lib}
    for m in parts:
        if m['id'] not in seen: lib.append(m); seen.add(m['id'])
    for m in movies + movies_new + gmovies + culture + skits + talks + s_news + s_hl + football + tbt + pastor + pod_live + [e for v in pod_eps.values() for e in v]:
        if m['id'] not in seen: lib.append(m); seen.add(m['id'])
    # live events found by the morning run (official free streams only), each gets its own slot
    events = [m for m in st['library'] if m.get('event') and m['event'].get('end', '') > start.isoformat()]
    lib += [m for m in events if m['id'] not in seen]

    P = {}
    def pl(pid, name, items): P[pid] = {'id': pid, 'name': name, 'items': [m['id'] for m in items], 'gen': True}; return pid
    pl('p-gospel', 'PlayMode Gospel: songs back to back', [own['m-gospel-gist']] + gospel)
    pl('p-hits', 'PlayMode Hits: Afrobeats', [own['m-bumper-v1']] + afro)
    pl('p-comedy', 'The Vibe HQ: Laugh Break', comedy)
    vg = [m for m in daily if m['id'] == 'm-vibe-gist']
    pl('p-vibe', 'The Vibe HQ: music and comedy', vg + [x for pair in zip(afro, comedy + comedy) for x in pair])
    daily_ids = {m['id']: m for m in daily}
    lead = [daily_ids[i] for i in ('m-headlines-today', 'm-vibe-gist') if i in daily_ids]
    fresh = [m for m in daily if m.get('section') == 'news' and m['type'] == 'youtube']
    pl('p-news', 'PlayMode News', [own['m-weather-today']] + lead[:1] + [own['m-gospel-gist']] + (fresh or news))
    jol = pl('p-jollof', 'News Jollof at 12', [daily_ids['m-news-jollof'], own['m-weather-today']] + (fresh or news)) if 'm-news-jollof' in daily_ids else 'p-news'
    if 'm-vibe-gist' in daily_ids: lib_vibe_gist = daily_ids['m-vibe-gist']
    sp = [daily_ids[i] for i in ('m-sports-today',) if i in daily_ids]
    P['p-news']['items'] = P['p-news']['items'][:1] + [m['id'] for m in sp] + P['p-news']['items'][1:]
    if jol != 'p-news': P[jol]['items'] = P[jol]['items'][:2] + [m['id'] for m in sp] + P[jol]['items'][2:]
    pl('p-culture', 'Heritage: Africa\'s culture, history and stories', culture)
    pl('p-skits', 'The Vibe HQ: skits', skits + comedy)
    pl('p-talk', 'PlayMode Conversations', talks)
    fresh_sport = [m for m in daily if m.get('section') == 'sports' and m['type'] == 'youtube']
    SPORT = fresh_sport + football + [m for m in s_hl + s_news if m['dur'] <= 1500]
    pl('p-sports', 'PlayMode Sports Weekend', sp + fresh_sport + football + s_hl + s_news)
    pl('p-tbt', 'Throwback Thursday', [x for pair in zip(tbt[:len(C2['tbt_mv'])], tbt[len(C2['tbt_mv']):] + tbt[len(C2['tbt_mv']):]) for x in pair] + tbt[:len(C2['tbt_mv'])])
    pl('p-nsppd-live', 'NSPPD Live', [nsppd_live])
    pl('p-exp21', 'The Experience 21 Live', [exp21])
    pl('p-exp-classic', 'The Experience Classics', exp[::-1])
    pl('p-mix', 'PlayMode Mix (fallback)', [own['m-bumper-v2']] + gospel[:20] + afro[:20])

    shows = {
     'gospel-night': ('PlayMode Gospel All Night', 'PlayMode Gospel', 'Gospel songs back to back through the night.', gospel[0]),
     'hallelujah': ('Hallelujah Challenge Encore', 'PlayMode Gospel', 'Nathaniel Bassey\'s October 2026 Hallelujah Challenge, one session a night.', hc[0]),
     'morning-worship': ('Morning Worship', 'PlayMode Gospel', 'Start the day with praise from Mercy Chinwo, Moses Bliss, Limoblaze and more.', gospel[3]),
     'nsppd': ('NSPPD Live', 'PlayMode Gospel', 'New Season Prophetic Prayers and Declarations with Pastor Jerry Eze, live every weekday at 7am.', nsppd_r[0]),
     'news-hour': ('PlayMode News Hour', 'News', 'Weather across Nigeria, Gospel Gist and the day\'s stories from Channels, Arise and Al Jazeera.', own['m-weather-today']),
     'hits': ('PlayMode Hits', 'Music', 'Asake, Rema, Ayra Starr, Burna Boy, Tems and the hits of the moment.', afro[5]),
     'news-noon': ('News Jollof at 12', 'News', 'Midday news in Pidgin: the gist wey matter, weather and headlines.', own['m-weather-today']),
     'laugh-break': ('The Vibe HQ: Laugh Break', 'The Vibe HQ', 'Mark Angel, Taaooma, Brain Jotter and Sabinus.', comedy[0]),
     'gospel-afternoon': ('PlayMode Gospel Afternoon', 'PlayMode Gospel', 'Gospel hits and the Gospel Gist.', gospel[19]),
     'vibe': ('The Vibe HQ', 'The Vibe HQ', 'Music and comedy for the Gen Z crowd.', afro[10]),
     'news-six': ('News at Six', 'News', 'Weather, Gospel Gist and the evening\'s stories.', own['m-weather-today']),
     'word-worship': ('Word & Worship', 'PlayMode Gospel', 'Sermons and services from House On The Rock and Pastor Jerry Eze.', sermons[2]),
     'zero-conditions': ('The Vibe HQ: Zero Conditions', 'The Vibe HQ', 'The Zero Conditions podcast: music, culture and gist.', pods[0]),
     'late-vibes': ('Late Night Vibes', 'The Vibe HQ', 'Afrobeats into the night.', afro[20]),
     'exp21': ('The Experience 21: LIVE', 'Live event', 'Live from TBS and Onikan Stadium, Lagos, 6pm till dawn. Jesus, The Rock.', exp21),
     'exp-classics': ('The Experience Classics', 'PlayMode Gospel', 'Relive The Experience 20.', exp[1]),
     'sunday-service': ('Sunday Service', 'PlayMode Gospel', 'A full Sunday service from House On The Rock, Lagos.', sermons[4]),
     'gospel-gist-worship': ('Gist & Worship', 'PlayMode Gospel', 'Gospel Gist and worship songs.', gospel[7]),
     'mix': ('PlayMode Mix', 'Music', 'Gospel and Afrobeats non-stop.', gospel[1]),
     'gospel-cinema': ('PlayMode Gospel Cinema', 'PlayMode Gospel', 'Afternoon Christian films: Mount Zion classics, EVOM and the best new gospel movies.', gmovies[0]),
     'heritage': ('Heritage', 'Culture', 'Africa\'s culture, history, festivals, dance and stories.', culture[0]),
     'movie-night': ('PlayMode Movie Night', 'Movies', 'The very best African films, back to back on Movie Night.', movies[0]),
     'premiere-night': ('PlayMode Premiere', 'Movies', 'Brand new Nollywood and African films, fresh from release.', (movies_new or movies)[0]),
     'tbt': ('Throwback Thursday', 'Throwback', 'Old but gold: classic music videos, comedy, films and interviews. Every Thursday, 7pm.', tbt[0]),
     'podcast-night': ('PlayMode Podcasts', 'Talk', 'KaaTruths, With Chude and Africa\'s best podcasts, one full episode a night.', pod_eps.get('kaatruths', talks)[0]),
     'conversations': ('PlayMode Conversations', 'Talk', 'Interviews with Africa\'s stars and newsmakers.', talks[0]),
     'sports-weekend': ('PlayMode Sports Weekend', 'Sports', 'Fixtures, results and match highlights from Nigeria and across Africa.', (s_hl or s_news)[0]),
     'afternoon-movie': ('Afternoon Movie, in parts', 'Movies', 'Family films with good lessons, faith-based or contemporary, one part each weekday afternoon.', parts[0]),
     'afternoon-podcast': ('With Chude', 'Talk', 'Inspiring conversations with Chude Jideonwo, every weekday at 2:30pm.', pod_eps.get('withchude', talks)[0]),
     'prime': ('PlayMode Prime', 'PlayMode', 'The best of PlayMode in one fast-moving mix: music, skits, football, gospel, heritage and conversations.', afro[2]),
     'tbt-prime': ('Throwback Thursday Prime', 'Throwback', 'Old but gold mixed with today\'s best: classic videos, comedy, football and more.', tbt[0]),
     'daytime': ('PlayMode Daytime', 'PlayMode', 'Music, skits, sport, gospel and heritage, always switching.', afro[4]),
     'sports-desk': ('PlayMode Sports Desk', 'Sports', 'Every day at 4pm: today\'s sports bulletin, Champions League and league highlights, Super Eagles and Nigerians abroad.', (football or s_hl)[0]),
     'podcast-noon': ('Podcast at 12:30', 'Talk', 'Half an hour with KaaTruths, With Chude and Africa\'s best podcasts.', pod_eps.get('withchude', talks)[0]),
     'pastor-sam': ('Sunday Word with Pastor Sam Obiorah', 'PlayMode Gospel', 'Pastor Sam Obiorah of Life of Faith Gospel Assembly. Every Sunday at 5pm.', pastor[0]),
     'pastor-premiere': ('Pastor Sam Obiorah: Finishing Well', 'PlayMode Gospel', 'The first sermon ever aired on PlayMode TV: Pastor Sam Obiorah of Life of Faith Gospel Assembly.', pastor[0]),
    }
    for ev in events:
        shows['ev-' + ev['id']] = (ev['title'], 'Live event', ev.get('airs', 'Live on PlayMode 24'), ev)
    big = lambda m: m['thumb'].replace('mqdefault', 'maxresdefault') if m['type'] == 'youtube' else m['thumb']
    SH = [{'id': k, 'title': v[0], 'genre': v[1], 'desc': v[2], 'img': v[3]['thumb'], 'big': big(v[3]),
           'featured': k in ('exp21', 'pastor-sam', 'prime', 'movie-night', 'sports-desk', 'tbt-prime', 'podcast-night', 'gospel-cinema', 'nsppd')} for k, v in shows.items()]

    blocks = []
    def at(d, hm): h, m = map(int, hm.split(':')); return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=TZ) if h < 24 else dt.datetime(d.year, d.month, d.day, tzinfo=TZ) + dt.timedelta(days=1)
    def add(d, a, b, show, pid, order='shuffle', seed=None):
        s, e = at(d, a), at(d, b)
        if e <= start_dt: return
        blocks.append({'id': f'b-{d:%m%d}-{a.replace(":", "")}-{show}', 'showId': show, 'playlistId': pid, 'start': s.isoformat(), 'end': e.isoformat(),
                       'order': order, 'loop': True, 'seed': seed or int(f'{d:%m%d}{a.replace(":", "")}'), 'note': shows[show][0], 'gen': True})
    start_dt = dt.datetime(start.year, start.month, start.day, from_hour, tzinfo=TZ)
    SPECIAL_EXP = dt.date(2026, 12, 4)
    short = lambda arr, mx: [m for m in arr if 0 < m['dur'] <= mx] or arr
    POOLS = {'M': afro, 'G': gospel, 'K': skits + comedy, 'C': short(culture, 1500), 'S': short(SPORT, 1500) or short(s_hl, 1500),
             'T': short(talks, 1500), 'B': tbt}
    def weave(d, a, name, pattern, minutes, lead=()):
        seed = d.toordinal() * 31 + int(a[:2]); out = list(lead); total = sum(m['dur'] for m in out); cnt = {}; used = {m['id'] for m in out}; i = 0
        while total < minutes * 60 * 1.15 and i < 400:
            k = pattern[i % len(pattern)]; arr = POOLS[k]; i += 1
            if not arr: continue
            j = cnt.get(k, 0); cnt[k] = j + 1; m = arr[(seed * 7 + j) % len(arr)]
            if m['id'] in used: continue
            used.add(m['id']); out.append(m); total += m['dur']
        return pl(f'p-{name}-{d:%m%d}-{a[:2]}', shows[name][0], out)
    PRIME = ['M', 'K', 'S', 'M', 'C', 'G', 'S', 'T', 'M', 'K', 'S', 'B']
    TBTP = ['B', 'M', 'B', 'K', 'S', 'B', 'G', 'B', 'C', 'S']
    DAY = ['M', 'M', 'K', 'C', 'M', 'G', 'S', 'M', 'T']
    DESK = ['S', 'S', 'S', 'M', 'S', 'S', 'K']
    HERI = ['C', 'C', 'M', 'C', 'G', 'C']
    for k in range(days):
        d = start + dt.timedelta(days=k); dow = d.weekday(); n = d.toordinal()  # Mon=0
        one = lambda name, arr, fill=(): pl(f'p-{name}-{d:%m%d}', shows[name][0], [arr[n % len(arr)]] + list(fill))
        fit = lambda arr, mx: [m for m in arr if m['dur'] <= mx] or arr
        if d != SPECIAL_EXP + dt.timedelta(days=1):  # Sat 5 Dec 00-06 belongs to The Experience
            add(d, '00:00', '02:00', 'hallelujah', one('hallelujah', hc[:5]), 'listed')
            add(d, '02:00', '04:00', 'gospel-night', 'p-gospel')
            add(d, '04:00', '06:00', 'word-worship', one('word-worship', sermons[:4] + nsppd_r, gospel[:12]), 'listed')
        if dow < 5:
            add(d, '06:00', '07:00', 'morning-worship', 'p-gospel')
            add(d, '07:00', '09:00', 'nsppd', 'p-nsppd-live', 'listed')
        elif dow == 5:
            add(d, '06:00', '09:00', 'morning-worship', 'p-gospel')
        else:
            add(d, '06:00', '07:00', 'morning-worship', 'p-gospel')
            add(d, '07:00', '10:15', 'sunday-service', one('sunday-service', [sermons[4], sermons[5]]), 'listed')
            add(d, '10:15', '12:00', 'gospel-gist-worship', 'p-gospel')
        if dow != 6:
            add(d, '09:00', '10:00', 'news-hour', 'p-news', 'listed')
            add(d, '10:00', '12:00', 'daytime', weave(d, '10:00', 'daytime', DAY, 120), 'listed')
        add(d, '12:00', '12:30', 'news-noon', jol, 'listed')
        noon = [e for k_, v in pod_eps.items() if k_ != 'withchude' for e in v] + talks
        add(d, '12:30', '13:00', 'podcast-noon', one('podcast-noon', fit(noon, 2700) and sorted(fit(noon, 2700), key=lambda e: zlib.crc32(e['id'].encode()))), 'listed')
        if dow < 5:
            add(d, '13:00', '13:30', 'daytime', weave(d, '13:00', 'daytime', DAY, 30), 'listed')
            wd = sum(1 for x in range((d - dt.date(2026, 12, 4)).days) if (dt.date(2026, 12, 4) + dt.timedelta(days=x)).weekday() < 5)
            add(d, '13:30', '14:30', 'afternoon-movie', pl(f'p-afternoon-movie-{d:%m%d}', shows['afternoon-movie'][0], [parts[wd % len(parts)]] + gospel[:3]), 'listed')
            ch = pod_eps.get('withchude') or talks
            add(d, '14:30', '15:15', 'afternoon-podcast', pl(f'p-afternoon-podcast-{d:%m%d}', 'With Chude', [ch[(n * 2 + i) % len(ch)] for i in range(4)]), 'listed')
            add(d, '15:15', '16:00', 'daytime', weave(d, '15:15', 'daytime', DAY, 45), 'listed')
            add(d, '16:00', '17:00', 'sports-desk', weave(d, '16:00', 'sports-desk', DESK, 60, sp), 'listed')
        elif dow == 5:
            if d == SPECIAL_EXP + dt.timedelta(days=1):
                add(d, '13:00', '14:00', 'exp-classics', 'p-exp-classic', 'listed')
            else:
                add(d, '13:00', '14:00', 'daytime', weave(d, '13:00', 'daytime', DAY, 60), 'listed')
            add(d, '14:00', '17:00', 'sports-weekend', weave(d, '14:00', 'sports-weekend', DESK, 180, sp), 'listed')
        else:
            add(d, '13:00', '14:00', 'daytime', weave(d, '13:00', 'daytime', DAY, 60), 'listed')
            add(d, '14:00', '16:00', 'sports-weekend', weave(d, '14:00', 'sports-weekend', DESK, 120, sp), 'listed')
            add(d, '16:00', '17:00', 'heritage', weave(d, '16:00', 'heritage', HERI, 60), 'listed')
        P5 = TBTP if dow == 3 else PRIME; p5 = 'tbt-prime' if dow == 3 else 'prime'
        if dow == 6:
            ps = fit(pastor, 3700); add(d, '17:00', '18:00', 'pastor-sam', pl(f'p-pastor-sam-{d:%m%d}', shows['pastor-sam'][0], [ps[(n // 7 + 1) % len(ps)]] + gospel[:6]), 'listed')
        else:
            add(d, '17:00', '18:00', p5, weave(d, '17:00', p5, P5, 60), 'listed')
        if d == SPECIAL_EXP:
            add(d, '18:00', '24:00', 'exp21', 'p-exp21', 'listed')
            add(d + dt.timedelta(days=1), '00:00', '06:00', 'exp21', 'p-exp21', 'listed')
            blocks[-1]['start'] = at(d, '18:00').isoformat()  # one continuous broadcast
            blocks.pop(-2)
            continue
        add(d, '18:00', '18:30', 'news-six', 'p-news', 'listed')
        eps = [e for v in pod_eps.values() for e in v[:6]]
        eps = sorted(eps, key=lambda e: (e['published'] < '2026-11-01', zlib.crc32(e['id'].encode()) % 97))
        prem = dow in (1, 4, 6)
        film = one('premiere-night' if prem else 'movie-night', fit((movies_new or movies) if prem else movies, 9000), afro[:4])
        if d == dt.date(2026, 12, 3):  # tonight: Throwback mix, then PlayMode's first sermon, an honour for Pastor Sam Obiorah
            add(d, '18:30', '21:00', 'tbt-prime', weave(d, '18:30', 'tbt-prime', TBTP, 150), 'listed')
            add(d, '21:00', '22:00', 'pastor-premiere', pl('p-pastor-premiere', shows['pastor-premiere'][0], [pastor[0]] + gospel[:4]), 'listed')
            add(d, '22:00', '24:00', 'movie-night', film, 'listed')
            continue
        add(d, '18:30', '20:00', p5, weave(d, '18:30', p5, P5, 90), 'listed')
        add(d, '20:00', '22:30', 'premiere-night' if prem else 'movie-night', film, 'listed')
        add(d, '22:30', '24:00', 'podcast-night', one('podcast-night', eps, talks[:4]), 'listed')
    for ev in events:  # live events sit on top of whatever is scheduled
        s_, e_ = dt.datetime.fromisoformat(ev['event']['start']), dt.datetime.fromisoformat(ev['event']['end'])
        if e_ <= start_dt: continue
        blocks.append({'id': f"b-{s_:%m%d-%H%M}-ev-{ev['id'][-11:]}", 'showId': 'ev-' + ev['id'], 'playlistId': pl('p-ev-' + ev['id'][-11:], ev['title'], [ev]),
                       'start': s_.isoformat(), 'end': e_.isoformat(), 'order': 'listed', 'loop': True, 'seed': 1, 'note': ev['title'], 'gen': True})
    # fallback underneath everything, so the channel never goes dark after the week
    blocks.insert(0, {'id': 'b-mix', 'showId': 'mix', 'playlistId': 'p-mix', 'start': (start_dt - dt.timedelta(hours=12)).isoformat(), 'end': None, 'order': 'shuffle', 'loop': True, 'seed': 777, 'note': 'Fallback when nothing else is scheduled', 'gen': True})
    blocks.sort(key=lambda b: (b['start'] if b['id'] != 'b-mix' else ''))

    for m in lib: m['gen'] = True
    st['library'] = lib + daily + keep_lib; st['playlists'] = list(P.values()) + keep_pl; st['schedule'] = blocks + keep_sched; st['shows'] = SH
    st.setdefault('interrupts', [])
    s = st['settings']; yo = s.get('youtube', {})
    s['youtube'] = {'channelId': NEW_CHANNEL, 'mode': 'uploads', 'liveVideoId': yo.get('liveVideoId', ''),
                    'uploadsChannelId': yo.get('uploadsChannelId', OLD_CHANNEL) if 'uploadsChannelId' in yo or yo.get('channelId') != NEW_CHANNEL else yo.get('uploadsChannelId', '')}
    for cat in ('Faith', 'Comedy', 'Live', 'Weather', 'Movies', 'Culture', 'Sports', 'Throwback'):
        if cat not in s['autoAir']: s['autoAir'].append(cat)
    R = st['social']['rules']
    for cat in ('Music', 'Culture', 'News', 'Weather', 'Sports', 'Movies', 'Talk', 'Faith', 'Comedy', 'Live', 'Throwback'): R.setdefault(cat, 'each')
    T = st['social'].setdefault('templates', {})
    T.setdefault('Movies', '🎬 Now showing on PlayMode 24: {title}\nWatch the full movie free: {link}\n#PlayModeMovies {hashtags}')
    T.setdefault('Culture', '🌍 Heritage on PlayMode 24: {title}\nWatch now: {link}\n#PlayModeHeritage {hashtags}')
    T.setdefault('Throwback', '⏪ Throwback Thursday on PlayMode 24: {title}\nOld but gold, watch now: {link}\n#ThrowbackThursday {hashtags}')
    T.setdefault('Talk', '🎙️ On PlayMode Podcasts: {title}\nWatch the full episode: {link}\n{hashtags}')
    st['ticker'] = ['LIVE TOMORROW: The Experience 21, Friday from 6pm, only on PlayMode 24',
                    'Tonight at 9pm: Pastor Sam Obiorah, Finishing Well. And every Sunday at 5pm',
                    'PlayMode Prime, 5pm to 8pm daily: music, skits, football, gospel and heritage',
                    'Sports Desk daily at 4pm: Champions League, Premier League and Super Eagles highlights',
                    'Movie Night and PlayMode Premiere, every night at 8pm',
                    'Throwback Thursday Prime, Thursdays from 5pm: old but gold',
                    'PlayMode Gospel Cinema, weekday afternoons from 1:30pm',
                    'KaaTruths and Africa\'s best podcasts, nightly on PlayMode Podcasts',
                    'NSPPD with Pastor Jerry Eze, live every weekday at 7am',
                    'Hallelujah Challenge Encore every night at midnight',
                    'The Vibe HQ: Mark Angel, Taaooma, Brain Jotter and Sabinus, daily at 12:30',
                    'PlayMode News at 9am and 6pm with weather and sports, News Jollof in Pidgin at 12 noon',
                    'Pick your own show any time on PlayMode On Demand',
                    'Switch to your PlayMode']
    st['updated'] = NOW; st['updatedBy'] = 'Claude'
    st.setdefault('log', []).insert(0, {'t': NOW, 'who': 'Claude', 'action': f'Built the week of {start:%-d %b}: {len(blocks) - 1} programmes, {len(lib)} library items'})
    json.dump(st, open(ST, 'w'), indent=2, ensure_ascii=False)
    print(len(lib), 'items', len(P), 'playlists', len(blocks), 'blocks')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--start', required=True); ap.add_argument('--days', type=int, default=7); ap.add_argument('--from-hour', type=int, default=0)
    a = ap.parse_args(); build(dt.date.fromisoformat(a.start), a.days, a.from_hour)
