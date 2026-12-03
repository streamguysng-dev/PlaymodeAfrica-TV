#!/usr/bin/env python3
"""Motion version of the hourly 'Coming up next' card: 1080x1350, 8 s, 30 fps MP4 with subtle slides and fades.
usage: python3 tools/upnext_motion.py /tmp/u.json [out.mp4]   (default: site/<file with .mp4>)"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from teaser import mont, anton, fit, logo, RED, CRIM, ORG, CREAM
W, H, FPS, DUR = 1080, 1350, 30, 8.0
ASH = (176, 176, 184)

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def prog(t, a, b): return ease((t - a) / (b - a))

def layer(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))

def build(d0):
    L = {}
    bg = Image.new('RGB', (W, H)); d = ImageDraw.Draw(bg)
    for y in range(H): d.line([(0, y), (W, y)], fill=(int(26 + 30 * y / H), int(10 + 2 * y / H), int(14 + 2 * y / H)))
    L['bg'] = bg.convert('RGBA')
    bars = layer(); d = ImageDraw.Draw(bars)
    d.polygon([(W - 360, 0), (W, 0), (W, 520)], fill=CRIM); d.polygon([(W - 230, 0), (W - 170, 0), (W, 260), (W, 350)], fill=RED)
    L['bars'] = bars.filter(ImageFilter.GaussianBlur(0.6))
    lg = layer(); im = logo(250); lg.paste(im, (60, 56), im); L['logo'] = lg
    a = layer(); ImageDraw.Draw(a).text((60, 210), 'COMING UP', font=anton(150), fill=(255, 255, 255)); L['coming'] = a
    b = layer(); ImageDraw.Draw(b).text((60, 370), 'NEXT', font=anton(150), fill=RED); L['next'] = b
    p = layer(); d = ImageDraw.Draw(p)
    d.rounded_rectangle([60, 560, 620, 616], 28, fill=RED)
    d.text((90, 588), f"ON PLAYMODE 24  ·  FROM {d0['hour']} WAT", font=mont(26, 'Bold'), fill=(255, 255, 255), anchor='lm'); L['pill'] = p
    y = 660; L['rows'] = []
    for i, bl in enumerate(d0['blocks'][:3]):
        r = layer(); d = ImageDraw.Draw(r); first = i == 0
        d.rounded_rectangle([60, y, W - 60, y + 104], 18, fill=(36, 14, 18) if first else (26, 24, 28), outline=RED if first else (60, 56, 62), width=3 if first else 2)
        d.text((92, y + 52), bl['time'], font=anton(56), fill=ORG if first else (255, 255, 255), anchor='lm')
        d.text((270, y + 36), bl['show'], font=fit(d, bl['show'], lambda s: mont(s, 'Bold'), 36, W - 360), fill=(255, 255, 255), anchor='lm')
        d.text((270, y + 76), bl['genre'].upper(), font=mont(20, 'Bold'), fill=ASH, anchor='lm')
        L['rows'].append((r, y)); y += 120
    L['hour'] = []
    if d0.get('items'):
        h = layer(); ImageDraw.Draw(h).text((60, y + 18), 'THIS HOUR', font=mont(24, 'Bold'), fill=ORG); L['hour'].append(h); y += 58
        for it in d0['items'][:3]:
            line = f"{it['time']}   {it['title']}" + (f"  ·  {it['artist']}" if it.get('artist') else '')
            h = layer(); d = ImageDraw.Draw(h)
            d.text((60, y), line, font=fit(d, line, lambda s: mont(s, 'SemiBold'), 28, W - 120, 18), fill=CREAM); L['hour'].append(h); y += 42
    f = layer(); d = ImageDraw.Draw(f)
    d.rectangle([0, H - 86, W, H], fill=(10, 10, 12)); d.rectangle([0, H - 86, 250, H], fill=RED)
    d.text((125, H - 43), 'WATCH FREE', font=anton(34), fill=(255, 255, 255), anchor='mm')
    d.text((280, H - 43), 'playmodeafrica-tv.streamguysng.workers.dev', font=mont(24, 'SemiBold'), fill=CREAM, anchor='lm'); L['foot'] = f
    sw = Image.new('L', (220, H), 0); sd = ImageDraw.Draw(sw)
    for x in range(220): sd.line([(x, 0), (x, H)], fill=int(70 * math.sin(math.pi * x / 220)))
    L['sweep'] = sw
    from PIL import ImageChops
    L['masks'] = {'head': ImageChops.lighter(L['coming'].getchannel('A'), L['next'].getchannel('A')), 'cta': L['foot'].getchannel('A').point(lambda v: v if v else 0)}
    if L['rows']:
        r0 = L['rows'][0][0].getchannel('A'); L['masks']['row0'] = r0
    # glint only on the lettering of the CTA bar, not the whole bar
    cta = layer(); d = ImageDraw.Draw(cta); d.text((125, H - 43), 'WATCH FREE', font=anton(34), fill=(255, 255, 255), anchor='mm'); L['masks']['cta'] = cta.getchannel('A')
    return L

def put(base, lay, dx=0, dy=0, alpha=1.0):
    if alpha <= 0: return
    if alpha < 1:
        lay = lay.copy(); lay.putalpha(lay.getchannel('A').point(lambda v: int(v * alpha)))
    base.alpha_composite(lay, (int(dx), int(dy)))

def frame(L, t):
    im = L['bg'].copy()
    k = prog(t, 0.0, 0.7); drift = 6 * math.sin(t * 0.9)
    put(im, L['bars'], (1 - k) * 380 + drift, -(1 - k) * 200, k)
    k = prog(t, 0.2, 0.8); put(im, L['logo'], 0, (1 - k) * -30, k)
    k = prog(t, 0.3, 0.95); put(im, L['coming'], (1 - k) * -520, 0, k)
    k = prog(t, 0.45, 1.1); put(im, L['next'], (1 - k) * -520, 0, k)
    k = prog(t, 0.85, 1.35); put(im, L['pill'], 0, (1 - k) * 24, k)
    for i, (r, _) in enumerate(L['rows']):
        k = prog(t, 1.05 + 0.16 * i, 1.6 + 0.16 * i); put(im, r, (1 - k) * 160, 0, k)
    for i, h in enumerate(L['hour']):
        k = prog(t, 1.75 + 0.12 * i, 2.25 + 0.12 * i); put(im, h, 0, (1 - k) * 14, k)
    k = prog(t, 0.5, 1.0); put(im, L['foot'], 0, (1 - k) * 90, 1)
    # a soft light sweep across the headline, then across the first row, then the CTA
    for start, key in ((2.6, 'head'), (4.0, 'cta')):
        if start <= t <= start + 0.9 and key in L['masks']:
            x = int(-220 + (W + 220) * (t - start) / 0.9)
            strip = Image.new('L', (W, H), 0); strip.paste(L['sweep'], (x, 0))
            from PIL import ImageChops
            a = ImageChops.multiply(strip, L['masks'][key]).point(lambda v: min(255, v * 2))
            glow = Image.new('RGBA', (W, H), (255, 255, 255, 0)); glow.putalpha(a); im.alpha_composite(glow)
    # gentle pulse on the first row's border
    if t > 1.6:
        a = 0.5 + 0.5 * math.sin((t - 1.6) * 3.2)
        d = ImageDraw.Draw(im); y = L['rows'][0][1] if L['rows'] else 660
        d.rounded_rectangle([58, y - 2, W - 58, y + 106], 20, outline=(255, int(60 + 80 * a), int(40 + 40 * a)), width=2)
    # fade to black over the last 0.4 s so the loop is clean
    if t > DUR - 0.4: im = Image.blend(im, Image.new('RGBA', (W, H), (0, 0, 0, 255)), (t - (DUR - 0.4)) / 0.4)
    return im.convert('RGB')

if __name__ == '__main__':
    d0 = json.load(open(sys.argv[1]))
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '..', 'site', d0['file'][:-4] + '.mp4')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    L = build(d0); tmp = out[:-4] + '.part.mp4'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-map', '0:v', '-map', '1:a', '-shortest',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)): p.stdin.write(frame(L, n / FPS).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit('ffmpeg failed')
    os.replace(tmp, out); print(out)
