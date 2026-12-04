#!/usr/bin/env python3
"""PlayMode split-screen Reel (1080x1920): the clip on top, an animated hook card below.
For our own material and for creators who have given permission (see tools/viral/sources.json).
usage: python3 tools/reel_maker.py --src clip.mp4 --start 12 --dur 25 --hook "Did Lagos just..." \
         [--kicker "NOW SHOWING ON PLAYMODE 24"] [--sub "PlayMode News"] [--credit "Video: Channels TV (with permission)"] \
         [--cta "Watch free on PlayMode TV. Link in comments"] --out reel.mp4"""
import argparse, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from teaser import mont, anton, logo, RED, CRIM, ORG, CREAM
W, H, FPS = 1080, 1920, 30
VW, VH, VY = 1080, 608, 230  # the clip's frame

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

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

def layers(a):
    bg = Image.new('RGB', (W, H)); d = ImageDraw.Draw(bg)
    for y in range(H): d.line([(0, y), (W, y)], fill=(int(20 + 30 * y / H), int(9 + 3 * y / H), int(12 + 3 * y / H)))
    d.polygon([(W - 300, H), (W, H - 420), (W, H)], fill=CRIM)
    bg = bg.convert('RGBA')
    top = Image.new('RGBA', (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(top)
    lg = logo(210); top.paste(lg, (44, 40), lg)
    td.rounded_rectangle([W - 300, 70, W - 44, 130], 30, fill=RED)
    td.text((W - 172, 100), 'PLAYMODE 24', font=mont(28, 'Bold'), fill=(255, 255, 255), anchor='mm')
    kick = Image.new('RGBA', (W, H), (0, 0, 0, 0)); kd = ImageDraw.Draw(kick)
    kw = kd.textlength(a.kicker, font=mont(30, 'Bold')) + 64
    kd.rounded_rectangle([60, 890, 60 + kw, 952], 31, fill=RED)
    kd.text((92, 921), a.kicker, font=mont(30, 'Bold'), fill=(255, 255, 255), anchor='lm')
    hook = Image.new('RGBA', (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(hook)
    f = anton(104); y = 990
    for ln in wrap(hd, a.hook, f, W - 120, 5):
        hd.text((60, y), ln, font=f, fill=(255, 255, 255)); y += 122
    sub = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sub)
    if a.sub: sd.text((60, y + 40), a.sub, font=mont(40, 'SemiBold'), fill=ORG)
    foot = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(foot)
    fd.rectangle([0, H - 190, W, H], fill=(10, 10, 12)); fd.rectangle([0, H - 190, W, H - 184], fill=RED)
    fd.text((W // 2, H - 128), a.cta, font=mont(34, 'Bold'), fill=(255, 255, 255), anchor='mm')
    if a.credit: fd.text((W // 2, H - 66), a.credit, font=mont(26, 'Medium'), fill=(176, 176, 184), anchor='mm')
    return bg, top, kick, hook, sub, foot

def put(base, lay, dx=0, dy=0, alpha=1.0):
    if alpha <= 0.003: return
    if alpha < 0.997:
        lay = lay.copy(); lay.putalpha(lay.getchannel('A').point(lambda v: int(v * alpha)))
    base.alpha_composite(lay, (int(dx), int(dy)))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True); ap.add_argument('--start', type=float, default=0); ap.add_argument('--dur', type=float, default=40)
    ap.add_argument('--hook', required=True); ap.add_argument('--kicker', default='NOW SHOWING ON PLAYMODE 24'); ap.add_argument('--sub', default='')
    ap.add_argument('--credit', default=''); ap.add_argument('--cta', default='Watch free on PlayMode TV · link in comments'); ap.add_argument('--out', required=True)
    a = ap.parse_args(); dur = min(max(a.dur, 5), 60)  # Reels: 30-60 s with the clip's own sound
    bg, top, kick, hook, sub, foot = layers(a)
    dec = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-ss', str(a.start), '-t', str(dur), '-i', a.src,
                            '-vf', f'scale={VW}:{VH}:force_original_aspect_ratio=increase,crop={VW}:{VH},fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                           stdout=subprocess.PIPE)
    tmp = a.out[:-4] + '.part.mp4'
    enc = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-ss', str(a.start), '-t', str(dur), '-i', a.src, '-map', '0:v', '-map', '1:a?', '-shortest',
                            *(['-vf', 'scale=' + os.environ['REEL_OUT'] + ':flags=lanczos'] if os.environ.get('REEL_OUT') else []),
                            '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-threads', '2', '-x264-params', 'rc-lookahead=8:sync-lookahead=0', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k',
                            '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    n, sz = 0, VW * VH * 3
    shadow = Image.new('RGBA', (VW + 40, VH + 40), (0, 0, 0, 0)); ImageDraw.Draw(shadow).rectangle([20, 20, VW + 20, VH + 20], fill=(0, 0, 0, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    while True:
        buf = dec.stdout.read(sz)
        if len(buf) < sz: break
        t = n / FPS; im = bg.copy()
        k = ease(t / 0.5); im.alpha_composite(shadow, (-20, VY - 14))
        fr = Image.frombuffer('RGB', (VW, VH), buf).convert('RGBA')
        if k < 1: fr.putalpha(int(255 * k))
        im.alpha_composite(fr, (0, VY))
        ImageDraw.Draw(im).rectangle([0, VY + VH, int(W * t / dur), VY + VH + 8], fill=RED)  # progress bar
        put(im, top, 0, (1 - ease(t / 0.6)) * -40, ease(t / 0.6))
        put(im, kick, (1 - ease((t - 0.3) / 0.5)) * -500, 0, ease((t - 0.3) / 0.5))
        put(im, hook, (1 - ease((t - 0.45) / 0.6)) * -600, 0, ease((t - 0.45) / 0.6))
        put(im, sub, 0, (1 - ease((t - 0.9) / 0.5)) * 20, ease((t - 0.9) / 0.5))
        put(im, foot, 0, (1 - ease((t - 0.2) / 0.5)) * 190, 1)
        if 2.0 < t < 3.0 or 9.0 < t < 10.0:  # a soft glint over the hook every so often
            x = int(-300 + (W + 300) * ((t % 1.0)))
            gl = Image.new('L', (W, H), 0); ImageDraw.Draw(gl).polygon([(x, 980), (x + 120, 980), (x + 20, 1620), (x - 100, 1620)], fill=60)
            m = Image.composite(gl, Image.new('L', (W, H), 0), hook.getchannel('A'))
            g = Image.new('RGBA', (W, H), (255, 255, 255, 0)); g.putalpha(m); im.alpha_composite(g)
        enc.stdin.write(im.convert('RGB').tobytes()); n += 1
    enc.stdin.close(); enc.wait(); dec.wait()
    if enc.returncode or n == 0: raise SystemExit('render failed')
    os.replace(tmp, a.out); print(a.out)

if __name__ == '__main__':
    main()
