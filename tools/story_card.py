#!/usr/bin/env python3
"""Story cards (1080x1920) for Facebook and Instagram Stories, one per planned post.
usage: node tools/social_next.js plan > /tmp/plan.json\n       python3 tools/story_card.py /tmp/plan.json --ids    (YouTube ids to fetch thumbnails for)\n       python3 tools/story_card.py /tmp/plan.json > /tmp/stories.json
Uses site/social/thumbs/<youtube id>.jpg when present (the hourly run fetches those through the workbench),
otherwise the item's own local thumbnail, otherwise a branded background.
Prints [{media_id, page_id, at, file}] where file is relative to site/."""
import datetime as dt, json, os, re, sys
from PIL import Image, ImageDraw, ImageFilter, ImageOps
sys.path.insert(0, os.path.dirname(__file__))
from teaser import mont, anton, fit, logo, RED, CRIM, ORG, CREAM
W, H = 1080, 1920; ASH = (176, 176, 184)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); SITE = os.path.join(ROOT, 'site')
TZ = dt.timezone(dt.timedelta(hours=1))
KICK = {'Music': 'MUSIC VIDEO', 'Comedy': 'COMEDY', 'Faith': 'PLAYMODE GOSPEL', 'Movies': 'MOVIE', 'Sports': 'SPORTS',
        'Culture': 'HERITAGE', 'Talk': 'PODCAST', 'Throwback': 'THROWBACK', 'News': 'NEWS', 'Weather': 'WEATHER', 'Live': 'LIVE'}

def wrap(d, text, font, width, lines):
    out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= width: cur = t
        else:
            if cur: out.append(cur)
            cur = w
    if cur: out.append(cur)
    if len(out) > lines: out = out[:lines]; out[-1] = out[-1].rstrip('.,') + '…'
    return out

def clean(t):
    part = re.search(r'\(Part \d+ of \d+\)', t); t0 = t.replace(part.group(0), '') if part else t
    base = re.split(r'\s[\|•‣]\s?|\s[-–—]\s|\.?\s+STARRING\b|\s\(Full Movie\)|\s\(Official', t0, flags=re.I)[0].strip(' .,|-')
    base = re.sub(r'\s+', ' ', base) or t0.strip()
    return (base[:90] + (' ' + part.group(0) if part else '')).strip()

def thumb_for(m):
    vid = re.search(r'(?:youtu\.be/|v=|/vi/)([\w-]{11})', (m.get('src') or '') + ' ' + (m.get('thumb') or ''))
    if vid:
        p = os.path.join(SITE, 'social', 'thumbs', vid.group(1) + '.jpg')
        if os.path.exists(p): return p
    t = (m.get('thumb') or '').split('?')[0]
    p = os.path.join(SITE, t)
    return p if t and not t.startswith('http') and os.path.exists(p) else None

def card(m, at, out):
    im = Image.new('RGB', (W, H), (14, 10, 12)); d = ImageDraw.Draw(im)
    for y in range(H): d.line([(0, y), (W, y)], fill=(int(22 + 34 * y / H), int(9 + 3 * y / H), int(12 + 3 * y / H)))
    tp = thumb_for(m)
    if tp:
        th = Image.open(tp).convert('RGB')
        bg = ImageOps.fit(th, (W, 1100)).filter(ImageFilter.GaussianBlur(28))
        bg = Image.blend(bg, Image.new('RGB', bg.size, (14, 10, 12)), 0.55)
        mask = Image.new('L', bg.size, 0); md = ImageDraw.Draw(mask)
        for y in range(bg.size[1]): md.line([(0, y), (W, y)], fill=int(255 * min(1, y / 160, (bg.size[1] - y) / 420)))
        im.paste(bg, (0, 160), mask)
        fr = ImageOps.fit(th, (960, 540)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([54, 334, 1026, 886], 26, fill=RED); im.paste(fr, (60, 340))
    else:
        d.polygon([(W - 420, 0), (W, 0), (W, 700)], fill=CRIM); d.polygon([(W - 260, 0), (W - 190, 0), (W, 360), (W, 470)], fill=RED)
    d = ImageDraw.Draw(im)
    lg = logo(260); im.paste(lg, (60, 70), lg)
    live = m.get('live')
    tag = 'LIVE NOW' if live else 'COMING UP ON PLAYMODE 24'
    d.rounded_rectangle([60, 940, 60 + d.textlength(tag, font=mont(30, 'Bold')) + 60, 1006], 33, fill=RED)
    d.text((90, 973), tag, font=mont(30, 'Bold'), fill=(255, 255, 255), anchor='lm')
    when = at.astimezone(TZ).strftime('%-I:%M %p').replace('AM', 'AM').replace('PM', 'PM')
    kick = KICK.get(m.get('category'), 'ON PLAYMODE 24') + ('  ·  NEW' if m.get('isNew') else '')
    d.text((60, 1060), f"{when} WAT  ·  {kick}", font=mont(34, 'Bold'), fill=ORG)
    f = anton(96); y = 1120
    for ln in wrap(d, clean(m.get('title', '')), f, W - 120, 3):
        d.text((60, y), ln, font=f, fill=(255, 255, 255)); y += 112
    if m.get('artist'):
        d.text((60, y + 24), m['artist'][:60], font=fit(d, m['artist'][:60], lambda s: mont(s, 'SemiBold'), 40, W - 120, 24), fill=CREAM)
    d.rectangle([0, H - 210, W, H], fill=(10, 10, 12)); d.rectangle([0, H - 210, W, H - 204], fill=RED)
    d.text((W // 2, H - 150), 'WATCH FREE ON PLAYMODE TV', font=anton(52), fill=(255, 255, 255), anchor='mm')
    d.text((W // 2, H - 80), 'playmodeafrica-tv.streamguysng.workers.dev', font=mont(30, 'SemiBold'), fill=CREAM, anchor='mm')
    os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out, quality=88)

if __name__ == '__main__':
    plan = json.load(open(sys.argv[1]))
    st = json.load(open(os.path.join(SITE, 'station.json'))); lib = {m['id']: m for m in st['library']}
    if '--ids' in sys.argv:  # YouTube ids whose thumbnails the workbench should fetch into site/social/thumbs/
        ids = {re.search(r'([\w-]{11})$', lib[e['media_id']]['src']).group(1) for e in plan
               if e['media_id'] in lib and lib[e['media_id']].get('type') == 'youtube' and re.search(r'([\w-]{11})$', lib[e['media_id']].get('src', ''))}
        print(json.dumps(sorted(ids))); sys.exit()
    res, made = [], {}
    for e in plan:
        m = lib.get(e['media_id'])
        if not m: continue
        at = dt.datetime.fromisoformat(e['at'].replace('Z', '+00:00'))
        key = (e['media_id'], e['at'])
        if key not in made:
            rel = f"social/story-{re.sub(r'[^A-Za-z0-9]', '', e['media_id'])[-14:]}-{at.astimezone(TZ):%Y%m%d%H%M}.jpg"
            card(m, at, os.path.join(SITE, rel)); made[key] = rel
        res.append({'media_id': e['media_id'], 'page_id': e['page_id'], 'at': e['at'], 'file': made[key]})
    print(json.dumps(res, indent=1))
