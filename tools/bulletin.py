#!/usr/bin/env python3
"""PlayMode bulletins: short branded programme videos built from data.
usage: bulletin.py weather --date 2026-12-03 --out media/weather-today.mp4
       bulletin.py gist --spec gist.json --out media/gospel-gist.mp4
Weather data comes from content_week1.WEATHER (or --data file with the same shape).
Renders 1280x720 at 30 fps with a soft generated music bed. Voice-over is added later
(Edge TTS on the presenter PC) with --voice file.mp3."""
import argparse, json, math, os, subprocess, datetime
from PIL import Image, ImageDraw, ImageFilter
from teaser import mont, anton, fit, wrap, logo, RED, CRIM, ORG, CREAM

W, H, FPS = 1280, 720, 30
INK = (16, 16, 18); ASH = (176, 176, 184)

def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3

def background():
    im = Image.new('RGB', (W, H), INK); d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H; d.line([(0, y), (W, y)], fill=(int(22 + 18 * k), int(10 + 4 * k), int(14 + 4 * k)))
    d.polygon([(W - 420, 0), (W, 0), (W, H), (W - 120, H)], fill=(60, 10, 16))
    d.polygon([(W - 300, 0), (W - 250, 0), (W - 20, H), (W - 70, H)], fill=CRIM)
    return im.filter(ImageFilter.GaussianBlur(1))
BG = None

def header(d, im, title, sub, a=1.0):
    d.rectangle([0, 0, W, 92], fill=(10, 10, 12)); d.rectangle([0, 92, W, 96], fill=RED)
    lg = logo(150); im.paste(lg, (36, 46 - lg.height // 2), lg)
    d.text((210, 12), title, font=anton(36), fill=(255, 255, 255))
    d.text((210, 76), sub, font=mont(17, 'SemiBold'), fill=ORG, anchor='lm')

def footer(d, text):
    d.rectangle([0, H - 44, W, H], fill=(10, 10, 12)); d.rectangle([0, H - 44, 180, H], fill=RED)
    d.text((90, H - 22), 'PLAYMODE', font=anton(22), fill=(255, 255, 255), anchor='mm')
    d.text((200, H - 22), text, font=mont(18, 'SemiBold'), fill=CREAM, anchor='lm')

# ---------- weather ----------
def wx_kind(code):
    if code in (95, 96, 99): return 'storm', 'Thunderstorms'
    if code >= 80: return 'rain', 'Showers'
    if code >= 61: return 'rain', 'Rain'
    if code >= 51: return 'drizzle', 'Drizzle'
    if code in (45, 48): return 'fog', 'Hazy, fog'
    if code in (1, 2): return 'partly', 'Partly sunny'
    if code == 3: return 'cloud', 'Cloudy'
    return 'sun', 'Sunny'

def icon(d, cx, cy, kind, s=1.0):
    def cloud(x, y, c=(232, 232, 238)):
        d.ellipse([x - 34 * s, y - 10 * s, x + 2 * s, y + 22 * s], fill=c); d.ellipse([x - 14 * s, y - 26 * s, x + 26 * s, y + 14 * s], fill=c)
        d.ellipse([x + 8 * s, y - 8 * s, x + 40 * s, y + 22 * s], fill=c); d.rectangle([x - 18 * s, y + 4 * s, x + 24 * s, y + 22 * s], fill=c)
    if kind in ('sun', 'partly'):
        sx, sy = (cx, cy) if kind == 'sun' else (cx - 14 * s, cy - 12 * s)
        for i in range(8):
            a = i * math.pi / 4; d.line([(sx + math.cos(a) * 30 * s, sy + math.sin(a) * 30 * s), (sx + math.cos(a) * 42 * s, sy + math.sin(a) * 42 * s)], fill=ORG, width=int(5 * s))
        d.ellipse([sx - 22 * s, sy - 22 * s, sx + 22 * s, sy + 22 * s], fill=(255, 176, 32))
        if kind == 'partly': cloud(cx + 8 * s, cy + 10 * s)
    elif kind == 'fog':
        for i in range(3): d.rounded_rectangle([cx - 36 * s, cy - 18 * s + i * 16 * s, cx + 36 * s, cy - 10 * s + i * 16 * s], 4, fill=ASH)
    else:
        cloud(cx, cy - 8 * s, (210, 214, 224) if kind != 'storm' else (150, 150, 165))
        if kind in ('rain', 'drizzle'):
            n = 3 if kind == 'rain' else 2
            for i in range(n): x = cx - 18 * s + i * 18 * s; d.line([(x, cy + 22 * s), (x - 6 * s, cy + 38 * s)], fill=(90, 170, 255), width=int(4 * s))
        if kind == 'storm': d.polygon([(cx, cy + 16 * s), (cx - 12 * s, cy + 40 * s), (cx, cy + 36 * s), (cx - 6 * s, cy + 56 * s), (cx + 14 * s, cy + 28 * s), (cx + 2 * s, cy + 30 * s)], fill=(255, 210, 40))

def weather_scene(data, day_idx, label, t):
    im = BG.copy(); d = ImageDraw.Draw(im)
    header(d, im, 'PLAYMODE WEATHER', label)
    cities = list(data.items()); cw, ch = 290, 260; x0, y0 = 40, 120
    for i, (city, v) in enumerate(cities):
        r, c = divmod(i, 4); a = ease((t - 0.3 - i * 0.15) / 0.6)
        if a <= 0: continue
        x = x0 + c * (cw + 12); y = y0 + r * (ch + 12) + int((1 - a) * 40)
        card = Image.new('RGBA', (cw, ch), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([0, 0, cw - 1, ch - 1], 16, fill=(24, 24, 28, int(235 * a)), outline=(60, 60, 66, int(255 * a)))
        cd.rectangle([0, 0, cw, 6], fill=RED + (int(255 * a),))
        im.paste(card, (x, y), card); d = ImageDraw.Draw(im)
        kind, words = wx_kind(v[0][day_idx])
        d.text((x + 20, y + 34), city.upper(), font=fit(d, city.upper(), anton, 30, cw - 40), fill=(255, 255, 255))
        icon(d, x + 70, y + 130, kind, 1.0)
        d.text((x + cw - 22, y + 120), f"{round(v[1][day_idx])}°", font=anton(64), fill=(255, 255, 255), anchor='rm')
        d.text((x + cw - 22, y + 166), f"Low {round(v[2][day_idx])}°", font=mont(18, 'SemiBold'), fill=ASH, anchor='rm')
        d.text((x + 20, y + 204), words, font=mont(20, 'Bold'), fill=ORG)
        d.text((x + 20, y + 232), f"Rain chance {v[3][day_idx]}%", font=mont(16, 'SemiBold'), fill=ASH)
    footer(d, 'Forecast: Open-Meteo  ·  Temperatures in °C  ·  Switch to your PlayMode')
    return im

def title_card(big, small, t, tag='PLAYMODE 24'):
    im = BG.copy(); d = ImageDraw.Draw(im); a = ease(t / 0.6)
    lg = logo(int(360 * (0.9 + 0.1 * a))); im.paste(lg, (W // 2 - lg.width // 2, 150), lg)
    y = 150 + lg.height + 30
    d.text((W // 2, y + int((1 - a) * 30)), big, font=fit(d, big, anton, 76, W - 160), fill=(255, 255, 255), anchor='ma')
    d.text((W // 2, y + 100), small, font=mont(26, 'SemiBold'), fill=ORG, anchor='ma')
    d.rounded_rectangle([W // 2 - 90, y + 150, W // 2 + 90, y + 186], 18, fill=RED)
    d.text((W // 2, y + 168), tag, font=mont(16, 'Bold'), fill=(255, 255, 255), anchor='mm')
    return im

# ---------- gist ----------
def gist_scene(card, idx, total, t, title='PLAYMODE GOSPEL GIST', sub='Church news, events and gist from across Nigeria'):
    im = BG.copy(); d = ImageDraw.Draw(im)
    header(d, im, title, sub)
    a = ease(t / 0.5)
    x = 70 + int((1 - a) * 60); y = 150
    d.rounded_rectangle([x, y, x + 140, y + 36], 18, fill=ORG if card.get('when') else RED)
    d.text((x + 70, y + 18), card.get('kicker', 'GIST').upper(), font=mont(16, 'Bold'), fill=(255, 255, 255), anchor='mm')
    f = anton(64); lines = wrap(d, card['title'], f, W - 240, 2)
    for i, ln in enumerate(lines): d.text((x, y + 60 + i * 76), ln, font=f, fill=(255, 255, 255))
    yb = y + 70 + len(lines) * 76
    if card.get('when'):
        d.text((x, yb), card['when'], font=mont(30, 'Bold'), fill=ORG); yb += 52
    fb = mont(26, 'Medium')
    for ln in wrap(d, card['body'], fb, W - 260, 4):
        d.text((x, yb), ln, font=fb, fill=CREAM); yb += 38
    if card.get('cta'):
        d.rounded_rectangle([x, H - 120, x + d.textlength(card['cta'], font=mont(22, 'Bold')) + 48, H - 74], 23, fill=RED)
        d.text((x + 24, H - 97), card['cta'], font=mont(22, 'Bold'), fill=(255, 255, 255), anchor='lm')
    for i in range(total):
        d.ellipse([W - 60 - (total - i) * 22, H - 96, W - 48 - (total - i) * 22, H - 84], fill=RED if i == idx else (80, 80, 86))
    footer(d, card.get('source', 'PlayMode Gospel  ·  Switch to your PlayMode'))
    return im

def probe(f):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)

def fit_voice(scenes, vdir, out):
    """vdir holds 00.mp3, 01.mp3 ... one per scene (any may be missing). Each scene is stretched to fit
    its line (+1.2 s breath) and the lines are laid on one track at the scene starts. Returns (scenes, wav)."""
    if not vdir or not os.path.isdir(vdir): return scenes, None
    clips = {int(f[:2]): os.path.join(vdir, f) for f in sorted(os.listdir(vdir)) if f[:2].isdigit() and f.endswith('.mp3')}
    if not clips: return scenes, None
    new, starts, t = [], {}, 0.0
    for i, (secs, fn) in enumerate(scenes):
        if i in clips:
            secs = max(secs, probe(clips[i]) + 1.2); starts[i] = t + 0.35
        new.append((secs, fn)); t += secs
    cmd = ['ffmpeg', '-y', '-loglevel', 'error']; fc = []
    for k, i in enumerate(sorted(starts)):
        cmd += ['-i', clips[i]]; ms = int(starts[i] * 1000); fc.append(f'[{k}:a]aresample=44100,adelay={ms}|{ms}[v{k}]')
    n = len(starts)
    fc.append(''.join(f'[v{k}]' for k in range(n)) + f'amix=inputs={n}:normalize=0,apad,atrim=0:{t}[o]')
    wav = out[:-4] + '.voice.wav'
    subprocess.run(cmd + ['-filter_complex', ';'.join(fc), '-map', '[o]', '-ac', '2', wav], check=True)
    return new, wav

def render(scenes, out, voice=None, voicedir=None):
    scenes, vw = fit_voice(scenes, voicedir, out)
    if vw: voice = vw
    """scenes: list of (seconds, fn(t01) -> PIL image). Crossfades 0.4 s between scenes."""
    total = sum(s for s, _ in scenes); tmp = out[:-4] + '.part.mp4'
    music = (f"aevalsrc='0.06*sin(2*PI*220*t)*(0.6+0.4*sin(2*PI*0.25*t))+0.05*sin(2*PI*277.18*t)+0.045*sin(2*PI*329.63*t)+0.03*sin(2*PI*110*t)':s=44100:d={total}")
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-f', 'lavfi', '-i', music]
    if voice: cmd += ['-i', voice]
    af = f"[1:a]lowpass=f=1800,afade=t=in:d=1.5,afade=t=out:st={total - 2}:d=2,volume={0.22 if voice else 1.0}[m]"
    af += ";[m][2:a]amix=inputs=2:duration=first:normalize=0[a]" if voice else ";[m]anull[a]"
    cmd += ['-filter_complex', af, '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p',
            '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', '-t', str(total), '-f', 'mp4', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE); prev = None
    for si, (secs, fn) in enumerate(scenes):
        n = int(secs * FPS)
        for k in range(n):
            im = fn(k / FPS)
            if si and k < 12 and prev is not None: im = Image.blend(prev, im, (k + 1) / 12)
            p.stdin.write(im.convert('RGB').tobytes())
        prev = im
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit('ffmpeg failed')
    os.replace(tmp, out)
    if vw and os.path.exists(vw): os.remove(vw)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', '3.5', '-i', out, '-frames:v', '1', '-q:v', '4', out[:-4] + '.jpg'])
    return total

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('kind', choices=['weather', 'gist'])
    ap.add_argument('--date'); ap.add_argument('--data'); ap.add_argument('--spec'); ap.add_argument('--voice'); ap.add_argument('--voicedir'); ap.add_argument('--out', required=True)
    a = ap.parse_args(); BG = background()
    if a.kind == 'weather':
        if a.data: data = json.load(open(a.data))
        else:
            from content_week1 import WEATHER as data
        d0 = datetime.date.fromisoformat(a.date); d1 = d0 + datetime.timedelta(days=1)
        lab = lambda d: d.strftime('%A %-d %B').upper()
        scenes = [(3.5, lambda t: title_card('WEATHER ACROSS NIGERIA', d0.strftime('%A %-d %B %Y'), t)),
                  (11, lambda t: weather_scene(data, 0, 'TODAY  ·  ' + lab(d0), t)),
                  (10, lambda t: weather_scene(data, 1, 'TOMORROW  ·  ' + lab(d1), t)),
                  (3, lambda t: title_card('SWITCH TO YOUR PLAYMODE', 'Weather every news hour on PlayMode 24', t))]
    else:
        spec = json.load(open(a.spec)); cards = spec['cards']
        big, tag = spec.get('big', 'GOSPEL GIST'), spec.get('tag', 'PLAYMODE GOSPEL')
        hdr, sub = spec.get('header', 'PLAYMODE GOSPEL GIST'), spec.get('sub', 'Church news, events and gist from across Nigeria')
        scenes = [(3.5, lambda t: title_card(big, spec.get('date', ''), t, tag))]
        for i, c in enumerate(cards): scenes.append((c.get('secs', 8), (lambda c, i: lambda t: gist_scene(c, i, len(cards), t, hdr, sub))(c, i)))
        scenes.append((3, lambda t: title_card('SWITCH TO YOUR PLAYMODE', spec.get('outro', 'Daily on PlayMode 24'), t, tag)))
    print('seconds', render(scenes, a.out, a.voice, a.voicedir))
