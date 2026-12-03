#!/usr/bin/env python3
"""Builds PlayMode 24's week: library, playlists, shows and the day-by-day schedule.
usage: build_week.py --start 2026-12-03 --days 7 [--from-hour 12]
Writes site/station.json (keeps settings, ads, social, relay, requests and log)."""
import argparse, datetime as dt, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import content_week1 as C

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
    }
    big = lambda m: m['thumb'].replace('mqdefault', 'maxresdefault') if m['type'] == 'youtube' else m['thumb']
    SH = [{'id': k, 'title': v[0], 'genre': v[1], 'desc': v[2], 'img': v[3]['thumb'], 'big': big(v[3]),
           'featured': k in ('exp21', 'nsppd', 'hits', 'laugh-break', 'hallelujah', 'zero-conditions')} for k, v in shows.items()]

    blocks = []
    def at(d, hm): h, m = map(int, hm.split(':')); return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=TZ) if h < 24 else dt.datetime(d.year, d.month, d.day, tzinfo=TZ) + dt.timedelta(days=1)
    def add(d, a, b, show, pid, order='shuffle', seed=None):
        s, e = at(d, a), at(d, b)
        if e <= start_dt: return
        blocks.append({'id': f'b-{d:%m%d}-{a.replace(":", "")}-{show}', 'showId': show, 'playlistId': pid, 'start': s.isoformat(), 'end': e.isoformat(),
                       'order': order, 'loop': True, 'seed': seed or int(f'{d:%m%d}{a.replace(":", "")}'), 'note': shows[show][0], 'gen': True})
    start_dt = dt.datetime(start.year, start.month, start.day, from_hour, tzinfo=TZ)
    for k in range(days):
        d = start + dt.timedelta(days=k); dow = d.weekday()  # Mon=0
        one = lambda name, arr: pl(f'p-{name}-{d:%m%d}', shows[name][0], [arr[k % len(arr)]])
        if not (dow == 5):  # Saturday 00-06 belongs to The Experience (from Friday night)
            add(d, '00:00', '02:00', 'hallelujah', one('hallelujah', hc[:5]), 'listed')
            add(d, '02:00', '06:00', 'gospel-night', 'p-gospel')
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
        if dow == 5:
            add(d, '10:00', '12:00', 'vibe', 'p-vibe')
            add(d, '12:30', '14:00', 'vibe', 'p-vibe')
            add(d, '14:00', '18:00', 'exp-classics', 'p-exp-classic', 'listed')
        elif dow != 6:
            add(d, '10:00', '12:00', 'hits', 'p-hits')
        add(d, '12:00', '12:30', 'news-noon', jol, 'listed')
        if dow != 5:
            add(d, '12:30', '14:00', 'laugh-break', 'p-comedy')
            add(d, '14:00', '16:00', 'gospel-afternoon', 'p-gospel')
            add(d, '16:00', '18:00', 'vibe', 'p-vibe')
        if d == dt.date(2026, 12, 4):
            add(d, '18:00', '24:00', 'exp21', 'p-exp21', 'listed')
            add(d + dt.timedelta(days=1), '00:00', '06:00', 'exp21', 'p-exp21', 'listed')
            blocks[-1]['start'] = at(d, '18:00').isoformat()  # one continuous broadcast
            blocks.pop(-2)
            continue
        add(d, '18:00', '19:00', 'news-six', 'p-news', 'listed')
        add(d, '19:00', '21:00', 'word-worship', one('word-worship', sermons[:4] + nsppd_r), 'listed')
        add(d, '21:00', '23:00', 'zero-conditions', one('zero-conditions', pods), 'listed')
        add(d, '23:00', '24:00', 'late-vibes', 'p-hits')
    # fallback underneath everything, so the channel never goes dark after the week
    blocks.insert(0, {'id': 'b-mix', 'showId': 'mix', 'playlistId': 'p-mix', 'start': (start_dt - dt.timedelta(hours=12)).isoformat(), 'end': None, 'order': 'shuffle', 'loop': True, 'seed': 777, 'note': 'Fallback when nothing else is scheduled', 'gen': True})
    blocks.sort(key=lambda b: (b['start'] if b['id'] != 'b-mix' else ''))

    for m in lib: m['gen'] = True
    st['library'] = lib + daily + keep_lib; st['playlists'] = list(P.values()) + keep_pl; st['schedule'] = blocks + keep_sched; st['shows'] = SH
    st.setdefault('interrupts', [])
    s = st['settings']; s['youtube'] = {'channelId': 'UCbsUC9yk1uepbRvpggknkog', 'mode': 'uploads', 'liveVideoId': ''}
    for cat in ('Faith', 'Comedy', 'Live', 'Weather'):
        if cat not in s['autoAir']: s['autoAir'].append(cat)
    st['social']['rules'].update({'Music': 'first', 'Faith': 'first', 'Comedy': 'first', 'News': 'off', 'Weather': 'daily', 'Talk': 'off', 'Live': 'first', 'Culture': 'first'})
    st['ticker'] = ['LIVE TOMORROW: The Experience 21, Friday from 6pm, only on PlayMode 24',
                    'NSPPD with Pastor Jerry Eze, live every weekday at 7am',
                    'Hallelujah Challenge Encore every night at midnight',
                    'The Vibe HQ: Mark Angel, Taaooma, Brain Jotter and Sabinus, daily at 12:30',
                    'PlayMode News at 9am and 6pm, News Jollof in Pidgin at 12 noon',
                    'Pick your own show any time on PlayMode On Demand',
                    'Switch to your PlayMode']
    st['updated'] = NOW; st['updatedBy'] = 'Claude'
    st.setdefault('log', []).insert(0, {'t': NOW, 'who': 'Claude', 'action': f'Built the week of {start:%-d %b}: {len(blocks) - 1} programmes, {len(lib)} library items'})
    json.dump(st, open(ST, 'w'), indent=2, ensure_ascii=False)
    print(len(lib), 'items', len(P), 'playlists', len(blocks), 'blocks')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--start', required=True); ap.add_argument('--days', type=int, default=7); ap.add_argument('--from-hour', type=int, default=0)
    a = ap.parse_args(); build(dt.date.fromisoformat(a.start), a.days, a.from_hour)
