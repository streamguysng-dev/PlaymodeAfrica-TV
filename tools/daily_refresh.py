#!/usr/bin/env python3
"""PlayMode daily refresh (runs every morning before 6am WAT).
usage: daily_refresh.py --brief tools/daily/2026-12-04.json
The brief (written by Claude each morning) holds:
  date, weather {city: [[code today, tomorrow], [max], [min], [rain %]]},
  news_clips [[youtube_id, seconds, channel, title], ...],
  headlines / gospel_gist / vibe_gist: bulletin specs (cards with kicker, title, when, body, cta, source),
  sports_clips [[youtube_id, seconds, official channel, title], ...] fresh football highlights from official league/club/UEFA channels,
  sports: PlayMode Sports bulletin spec (fixtures, results, transfer news), airs right after the weather,
  live_events: [{video_id or channel_id, title, channel, start, end (ISO, +01:00), airs, category, section}] official free live streams,
  news_jollof: Pidgin bulletin spec for News Jollof at 12,
  weather_say: [intro, today, tomorrow, outro] lines; any spec may carry say_intro, say_outro and a say per card,
  ticker [lines]
Voice lines are read by tools/voice_gen.py in the cloud and committed to tools/daily/voice/<date>/<key>/NN.mp3;
when those files are there the bulletins are cut to fit them, otherwise they render with music only.
It renders the four bulletins, swaps in today's news clips, rebuilds the next 7 days of the
schedule (keeping anything staff added in the controller) and updates the ticker."""
import argparse, datetime as dt, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..'); SITE = os.path.join(ROOT, 'site')
sys.path.insert(0, HERE)

def render(kind, out, **kw):
    args = [sys.executable, os.path.join(HERE, 'bulletin.py'), kind, '--out', out] + [x for k, v in kw.items() for x in ('--' + k, v)]
    r = subprocess.run(args, capture_output=True, text=True, cwd=HERE)
    if r.returncode: raise SystemExit(f'{kind} failed: {r.stderr[-400:]}')
    return float(r.stdout.strip().split()[-1])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--brief', required=True); a = ap.parse_args()
    b = json.load(open(a.brief)); day = dt.date.fromisoformat(b['date']); tag = day.strftime('%Y%m%d')
    tmp = os.path.join(HERE, 'daily', '.tmp'); os.makedirs(tmp, exist_ok=True)
    TZ = dt.timezone(dt.timedelta(hours=1)); now = dt.datetime.now(TZ).isoformat(timespec='seconds')
    json.dump(b['weather'], open(os.path.join(tmp, 'wx.json'), 'w'))
    VD = os.path.join(HERE, 'daily', 'voice', b['date'])
    def vd(key):
        d = os.path.join(VD, key); return {'voicedir': d} if os.path.isdir(d) else {}
    durs = {'weather': render('weather', os.path.join(SITE, 'media', 'weather-today.mp4'), date=b['date'], data=os.path.join(tmp, 'wx.json'), **vd('weather'))}
    for key, fname in (('headlines', 'headlines-today'), ('sports', 'sports-today'), ('gospel_gist', 'gospel-gist'), ('vibe_gist', 'vibe-gist'), ('news_jollof', 'news-jollof')):
        if b.get(key):
            sp = os.path.join(tmp, key + '.json'); json.dump(b[key], open(sp, 'w'))
            durs[key] = render('gist', os.path.join(SITE, 'media', fname + '.mp4'), spec=sp, **vd(key))
    voiced = sorted(k for k in durs if vd(k))

    ST = os.path.join(SITE, 'station.json'); st = json.load(open(ST))
    lib = {m['id']: m for m in st['library']}
    def own(mid, **f):
        m = lib.get(mid, {'id': mid, 'type': 'mp4', 'source': 'claude', 'status': 'ready', 'rights': 'own', 'social': 'auto'}); m.update(f); lib[mid] = m
    own('m-weather-today', title=f"PlayMode Weather: {day:%A %-d %B}", artist='PlayMode Weather', src=f'media/weather-today.mp4?d={tag}', thumb=f'media/weather-today.jpg?d={tag}',
        dur=durs['weather'], category='Weather', section='news', added=now, refresh='daily')
    if 'gospel_gist' in durs:
        own('m-gospel-gist', title=f"PlayMode Gospel Gist: {day:%-d %B}", artist='PlayMode Gospel', src=f'media/gospel-gist.mp4?d={tag}', thumb=f'media/gospel-gist.jpg?d={tag}',
            dur=durs['gospel_gist'], category='Faith', section='gospel', added=now, refresh='daily')
    # daily-only items are replaced every morning
    for mid in [k for k, m in lib.items() if m.get('daily')]: del lib[mid]
    if 'headlines' in durs:
        own('m-headlines-today', title=f"PlayMode Headlines: {day:%A %-d %B}", artist='PlayMode News', src=f'media/headlines-today.mp4?d={tag}', thumb=f'media/headlines-today.jpg?d={tag}',
            dur=durs['headlines'], category='News', section='news', added=now, daily=True, social='auto')
    if 'vibe_gist' in durs:
        own('m-vibe-gist', title=f"The Vibe HQ Gist: {day:%-d %B}", artist='The Vibe HQ', src=f'media/vibe-gist.mp4?d={tag}', thumb=f'media/vibe-gist.jpg?d={tag}',
            dur=durs['vibe_gist'], category='Talk', section='vibe', added=now, daily=True, social='auto')
    if 'sports' in durs:
        own('m-sports-today', title=f"PlayMode Sports: {day:%A %-d %B}", artist='PlayMode Sports', src=f'media/sports-today.mp4?d={tag}', thumb=f'media/sports-today.jpg?d={tag}',
            dur=durs['sports'], category='Sports', section='sports', added=now, daily=True, social='auto')
    # live events: official free streams found this morning, each gets its own slot on PlayMode 24
    for ev in b.get('live_events', []):
        vid, ch = ev.get('video_id'), ev.get('channel_id')
        eid = 'live-ev-' + (vid or ch[-11:])
        lib[eid] = {'id': eid, 'title': ev['title'], 'artist': ev.get('channel', ''), 'type': 'youtube', 'live': True,
            'src': ('https://youtu.be/' + vid) if vid else f'https://www.youtube.com/channel/{ch}/live', **({'channelId': ch} if ch and not vid else {}),
            'thumb': f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg' if vid else 'assets/live-poster.jpg', 'dur': 7200,
            'category': ev.get('category', 'Live'), 'section': ev.get('section', 'live'), 'source': 'youtube', 'channel': ev.get('channel', ''),
            'status': 'ready', 'added': now, 'rights': 'link', 'social': 'always', 'airs': ev.get('airs', ''),
            'event': {'start': ev['start'], 'end': ev['end']}, 'expires': ev['end']}
    if 'news_jollof' in durs:
        own('m-news-jollof', title=f"News Jollof at 12: {day:%A %-d %B}", artist='PlayMode News', src=f'media/news-jollof.mp4?d={tag}', thumb=f'media/news-jollof.jpg?d={tag}',
            dur=durs['news_jollof'], category='News', section='news', added=now, daily=True, social='auto')
    exp = (day + dt.timedelta(days=2)).isoformat()
    for vid, secs, chan, title in b.get('news_clips', []):
        lib['yt-' + vid] = {'id': 'yt-' + vid, 'title': title, 'artist': chan, 'type': 'youtube', 'src': 'https://youtu.be/' + vid,
            'thumb': f'https://i.ytimg.com/vi/{vid}/mqdefault.jpg', 'dur': secs, 'category': 'News', 'section': 'news', 'source': 'youtube',
            'channel': chan, 'status': 'ready', 'added': now, 'rights': 'link', 'social': 'auto', 'expires': exp, 'daily': True}
    for vid, secs, chan, title in b.get('sports_clips', []):
        lib['yt-' + vid] = {'id': 'yt-' + vid, 'title': title, 'artist': chan, 'type': 'youtube', 'src': 'https://youtu.be/' + vid,
            'thumb': f'https://i.ytimg.com/vi/{vid}/mqdefault.jpg', 'dur': secs, 'category': 'Sports', 'section': 'sports', 'source': 'youtube',
            'channel': chan, 'status': 'ready', 'added': now, 'rights': 'link', 'social': 'auto', 'expires': (day + dt.timedelta(days=4)).isoformat(), 'daily': True}
    st['library'] = list(lib.values()); json.dump(st, open(ST, 'w'), indent=2, ensure_ascii=False)

    import build_week
    build_week.build(day, 7, 0)
    st = json.load(open(ST))
    if b.get('ticker'): st['ticker'] = b['ticker'] + ['Switch to your PlayMode']
    st['log'].insert(0, {'t': now, 'who': 'Claude', 'action': f"Daily refresh {day:%-d %b}: weather, headlines, Gospel Gist, Vibe HQ Gist, News Jollof, {len(b.get('news_clips', []))} news clips; voiced: {', '.join(voiced) or 'none'}"})
    json.dump(st, open(ST, 'w'), indent=2, ensure_ascii=False)
    print('done', durs)

if __name__ == '__main__': main()
