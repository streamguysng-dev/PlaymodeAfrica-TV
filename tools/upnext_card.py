#!/usr/bin/env python3
"""Hourly 'Coming up next' card (1080x1350) for Facebook/Instagram.
usage: node tools/social_next.js upnext > /tmp/u.json && python3 tools/upnext_card.py /tmp/u.json   (writes site/<file>)"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from teaser import mont, anton, fit, logo, RED, CRIM, ORG, CREAM
W, H = 1080, 1350; ASH = (176, 176, 184)
d0 = json.load(open(sys.argv[1]))
im = Image.new('RGB', (W, H), (14, 10, 12)); d = ImageDraw.Draw(im)
for y in range(H): d.line([(0, y), (W, y)], fill=(int(26 + 30 * y / H), int(10 + 2 * y / H), int(14 + 2 * y / H)))
d.polygon([(W - 360, 0), (W, 0), (W, 520)], fill=CRIM); d.polygon([(W - 230, 0), (W - 170, 0), (W, 260), (W, 350)], fill=RED)
im = im.filter(ImageFilter.GaussianBlur(0.6)); d = ImageDraw.Draw(im)
lg = logo(250); im.paste(lg, (60, 56), lg)
d.text((60, 210), 'COMING UP', font=anton(150), fill=(255, 255, 255))
d.text((60, 370), 'NEXT', font=anton(150), fill=RED)
d.rounded_rectangle([60, 560, 60 + 560, 616], 28, fill=RED)
d.text((90, 588), f"ON PLAYMODE 24  ·  FROM {d0['hour']} WAT", font=mont(26, 'Bold'), fill=(255, 255, 255), anchor='lm')
y = 660
for i, b in enumerate(d0['blocks'][:3]):
    first = i == 0
    d.rounded_rectangle([60, y, W - 60, y + 104], 18, fill=(36, 14, 18) if first else (26, 24, 28), outline=RED if first else (60, 56, 62), width=3 if first else 2)
    d.text((92, y + 52), b['time'], font=anton(56), fill=ORG if first else (255, 255, 255), anchor='lm')
    d.text((270, y + 36), b['show'], font=fit(d, b['show'], lambda s: mont(s, 'Bold'), 36, W - 360), fill=(255, 255, 255), anchor='lm')
    d.text((270, y + 76), b['genre'].upper(), font=mont(20, 'Bold'), fill=ASH, anchor='lm')
    y += 120
if d0['items']:
    d.text((60, y + 18), 'THIS HOUR', font=mont(24, 'Bold'), fill=ORG)
    y += 58
    for it in d0['items'][:3]:
        line = f"{it['time']}   {it['title']}" + (f"  ·  {it['artist']}" if it['artist'] else '')
        d.text((60, y), line, font=fit(d, line, lambda s: mont(s, 'SemiBold'), 28, W - 120, 18), fill=CREAM); y += 42
d.rectangle([0, H - 86, W, H], fill=(10, 10, 12)); d.rectangle([0, H - 86, 250, H], fill=RED)
d.text((125, H - 43), 'WATCH FREE', font=anton(34), fill=(255, 255, 255), anchor='mm')
d.text((280, H - 43), 'playmodeafrica-tv.streamguysng.workers.dev', font=mont(24, 'SemiBold'), fill=CREAM, anchor='lm')
out = os.path.join(os.path.dirname(__file__), '..', 'site', d0['file']); os.makedirs(os.path.dirname(out), exist_ok=True)
im.save(out, quality=88); print(out)
