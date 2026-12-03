#!/usr/bin/env python3
"""Motion version of the hourly 'Coming up next' card: 1080x1350, 10 s, 30 fps MP4: entrance, hold, outro, loop.
usage: python3 tools/upnext_motion.py /tmp/u.json [out.mp4]   (default: site/<file with .mp4>)"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from teaser import mont, anton, fit, logo, RED, CRIM, ORG, CREAM
W, H, FPS, DUR = 1080, 1350, 30, 10.0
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

if __name__ == '__main__':
    d0 = json.load(open(sys.argv[1]))
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '..', 'site', d0['file'][:-4] + '.mp4')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    L = build(d0)
    from motion import Layer, render
    lay = [Layer(L['bars'], 0.0, 380, -200, 0.7), Layer(L['foot'], 0.3, 0, 90, 0.5), Layer(L['logo'], 0.2, 0, -30),
           Layer(L['coming'], 0.3, -520, 0, 0.65), Layer(L['next'], 0.45, -520, 0, 0.65), Layer(L['pill'], 0.85, 0, 24, 0.5)]
    lay += [Layer(r, 1.05 + 0.16 * i, 160, 0, 0.55) for i, (r, _) in enumerate(L['rows'])]
    lay += [Layer(h, 1.75 + 0.12 * i, 0, 14, 0.5) for i, h in enumerate(L['hour'])]
    y0 = L['rows'][0][1] if L['rows'] else 660
    render((W, H), L['bg'], lay, out, dur=DUR, out_at=DUR - 1.3, glints=[(3.0, L['masks']['head']), (5.2, L['masks']['cta'])],
           pulse=([58, y0 - 2, W - 58, y0 + 106], 20))
    print(out); raise SystemExit
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-map', '0:v', '-map', '1:a', '-shortest',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(int(DUR * FPS)): p.stdin.write(frame(L, n / FPS).tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit('ffmpeg failed')
    os.replace(tmp, out); print(out)
