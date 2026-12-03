#!/usr/bin/env python3
"""PlayMode teaser maker: branded social clips + picture cards.
usage: teaser.py --src in.mp4 --id m-xxx --title "..." [--artist ..] [--category Music] [--secs 15] [--start auto] --out social/
       teaser.py --card --id m-xxx --title "..." [--artist ..] [--category ..] [--thumb img.jpg] --out social/
       teaser.py --roundup --list "Song A|Song B|Song C" --id roundup-0900 --time 09:00 --out social/
Outputs: <id>-v.mp4 (1080x1920 Reels/TikTok/Shorts), <id>-h.mp4 (1280x720 Facebook/X), <id>-card.jpg (1080x1350)."""
import argparse, os, subprocess, json, textwrap
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F = os.environ.get('PLAYMODE_FONTS', '/usr/share/fonts/truetype/google-fonts/')
ANTON = F + 'ofl/anton/Anton-Regular.ttf'; MONT = F + 'ofl/montserrat/Montserrat[wght].ttf'
LOGO = os.path.join(os.path.dirname(__file__), 'logo.png')
RED, CRIM, ORG, CREAM = (227, 20, 28), (142, 11, 19), (255, 122, 26), (255, 244, 230)
SITE = 'playmodeafrica.tv'

def mont(sz, v='Bold'):
    f = ImageFont.truetype(MONT, sz)
    try: f.set_variation_by_name(v)
    except Exception: pass
    return f
def anton(sz): return ImageFont.truetype(ANTON, sz)
def fit(draw, text, font_fn, size, maxw, minsize=28):
    while size > minsize and draw.textlength(text, font=font_fn(size)) > maxw: size -= 2
    return font_fn(size)
def wrap(draw, text, font, maxw, lines=2):
    words, out, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=font) <= maxw: cur = t
        else: out.append(cur); cur = w
    out.append(cur)
    if len(out) > lines: out = out[:lines]; out[-1] = out[-1].rstrip('.,') + '…'
    return out
def logo(w):
    im = Image.open(LOGO).convert('RGBA'); return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
def pill(d, x, y, text, f, fill=RED, fg=(255, 255, 255)):
    w = d.textlength(text, font=f); h = f.size + 18
    d.rounded_rectangle([x, y, x + w + 40, y + h], h // 2, fill=fill); d.ellipse([x + 16, y + h / 2 - 7, x + 30, y + h / 2 + 7], fill=fg)
    d.text((x + 38, y + h / 2), text, font=f, fill=fg, anchor='lm'); return x + w + 40

def frame_v(title, artist, cat):
    W, H = 1080, 1920; im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im)
    lg = logo(300); im.alpha_composite(lg, ((W - lg.width) // 2, 120))
    pill(d, 0, 0, '', mont(10))  # no-op keeps API symmetric
    label = 'NOW ON PLAYMODE 24' if cat not in ('News', 'Weather', 'Sports') else f'PLAYMODE {cat.upper()}'
    f = mont(38, 'ExtraBold'); w = d.textlength(label, font=f) + 76; pill(d, (W - w) / 2, 330, label, f)
    y = 1310
    ft = anton(92); lines = wrap(d, title.upper(), ft, W - 140, 2)
    for ln in lines: d.text((W / 2, y), ln, font=ft, fill=(255, 255, 255), anchor='mt'); y += 104
    if artist: d.text((W / 2, y + 6), artist, font=mont(44, 'SemiBold'), fill=ORG, anchor='mt'); y += 70
    d.rounded_rectangle([140, 1690, W - 140, 1800], 55, fill=RED)
    d.text((W / 2, 1745), f'Watch the full video at {SITE}', font=mont(38, 'ExtraBold'), fill=(255, 255, 255), anchor='mm')
    return im
def frame_h(title, artist, cat):
    W, H = 1280, 720; im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im)
    lg = logo(150); lg.putalpha(lg.split()[3].point(lambda v: int(v * .8))); im.alpha_composite(lg, (W - lg.width - 30, 24))
    sh = Image.new('RGBA', (W, 230)); sd = ImageDraw.Draw(sh)
    for yy in range(230): sd.line([(0, yy), (W, yy)], fill=(0, 0, 0, int(200 * yy / 230)))
    im.alpha_composite(sh, (0, H - 230))
    label = 'NOW ON PLAYMODE 24' if cat not in ('News', 'Weather', 'Sports') else f'PLAYMODE {cat.upper()}'
    pill(d, 48, H - 196, label, mont(22, 'ExtraBold'))
    d.rectangle([48, H - 140, 56, H - 48], fill=RED)
    ft = fit(d, title, anton, 58, W - 140); d.text((74, H - 100), title, font=ft, fill=(255, 255, 255), anchor='ls')
    d.text((76, H - 56), (artist + '  ·  ' if artist else '') + f'Full video on {SITE}', font=mont(24, 'SemiBold'), fill=CREAM, anchor='ls')
    return im
def end_card(W, H):
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im)
    for yy in range(H): t = yy / H; d.line([(0, yy), (W, yy)], fill=(int(40 + 60 * (1 - t)), 6, 8, 255))
    portrait = H > W
    lw, y0, ts, us, gs = (int(W * .62), int(H * .28), 84, 54, 34) if portrait else (420, 70, 64, 40, 26)
    lg = logo(lw); im.alpha_composite(lg, ((W - lg.width) // 2, y0))
    y = y0 + lg.height + (60 if portrait else 34)
    d.text((W / 2, y), 'Switch to your PlayMode', font=anton(ts), fill=(255, 255, 255), anchor='mt'); y += ts + (46 if portrait else 22)
    d.text((W / 2, y), SITE, font=mont(us, 'ExtraBold'), fill=ORG, anchor='mt'); y += us + (30 if portrait else 18)
    d.text((W / 2, y), 'Live 24/7 · music · news · culture', font=mont(gs, 'Medium'), fill=CREAM, anchor='mt')
    return im

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stderr[-1500:])
def dur(src):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout or 0)

def teaser(a):
    os.makedirs(a.out, exist_ok=True); tmp = os.path.join(a.out, '.tmp'); os.makedirs(tmp, exist_ok=True)
    D = dur(a.src); secs = min(a.secs, max(6, D)); start = a.start if a.start is not None else max(0, min(D * 0.25, D - secs))
    body = secs - 2.2
    frame_v(a.title, a.artist, a.category).save(f'{tmp}/fv.png'); end_card(1080, 1920).save(f'{tmp}/ev.png')
    frame_h(a.title, a.artist, a.category).save(f'{tmp}/fh.png'); end_card(1280, 720).save(f'{tmp}/eh.png')
    fade = f"fade=t=in:st={body}:d=0.5:alpha=1"
    afx = f"afade=t=in:d=0.4,afade=t=out:st={secs-1.2}:d=1.2"
    enc = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '23', '-maxrate', '3500k', '-bufsize', '7000k', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', '-t', str(secs)]
    # vertical 9:16: blurred fill + centred 16:9 picture + frame + end card
    fc = (f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=24:2,eq=brightness=-0.25[bg];"
          f"[0:v]scale=1080:-2,setsar=1[fg];[bg][fg]overlay=0:(1920-h)/2-80[a];[a][1:v]overlay=0:0[b];"
          f"[2:v]format=rgba,{fade}[e];[b][e]overlay=0:0:enable='gte(t,{body})'[v];[0:a]{afx}[au]")
    run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-t', str(secs), '-i', a.src, '-loop', '1', '-i', f'{tmp}/fv.png', '-loop', '1', '-i', f'{tmp}/ev.png',
         '-filter_complex', fc, '-map', '[v]', '-map', '[au]'] + enc + [os.path.join(a.out, f'{a.id}-v.mp4')])
    fc = (f"[0:v]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,setsar=1[a];[a][1:v]overlay=0:0[b];"
          f"[2:v]format=rgba,{fade}[e];[b][e]overlay=0:0:enable='gte(t,{body})'[v];[0:a]{afx}[au]")
    run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-t', str(secs), '-i', a.src, '-loop', '1', '-i', f'{tmp}/fh.png', '-loop', '1', '-i', f'{tmp}/eh.png',
         '-filter_complex', fc, '-map', '[v]', '-map', '[au]'] + enc + [os.path.join(a.out, f'{a.id}-h.mp4')])
    run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start + body / 2), '-i', a.src, '-frames:v', '1', '-q:v', '3', f'{tmp}/still.jpg'])
    card(a, thumb=f'{tmp}/still.jpg')
    print(json.dumps({'vertical': f'{a.id}-v.mp4', 'horizontal': f'{a.id}-h.mp4', 'card': f'{a.id}-card.jpg', 'secs': secs, 'start': round(start, 2)}))

def card(a, thumb=None):
    """1080x1350 picture post. For videos that aren't ours we never use their artwork: the card is all PlayMode design."""
    os.makedirs(a.out, exist_ok=True); W, H = 1080, 1350
    im = Image.new('RGBA', (W, H), (11, 11, 12, 255)); d = ImageDraw.Draw(im)
    if thumb and a.rights != 'link':
        ph = Image.open(thumb).convert('RGB'); r = max(W / ph.width, 760 / ph.height); ph = ph.resize((int(ph.width * r), int(ph.height * r)))
        im.paste(ph.crop(((ph.width - W) // 2, 0, (ph.width - W) // 2 + W, 760)), (0, 150))
        sh = Image.new('RGBA', (W, 300)); sd = ImageDraw.Draw(sh)
        for yy in range(300): sd.line([(0, yy), (W, yy)], fill=(11, 11, 12, int(255 * yy / 300)))
        im.alpha_composite(sh, (0, 610))
    else:
        for yy in range(150, 910):
            t = (yy - 150) / 760; d.line([(0, yy), (W, yy)], fill=(int(142 * (1 - t) + 30 * t), int(11 * (1 - t)), int(19 * (1 - t) + 10 * t), 255))
        for i in range(14):  # equaliser motif
            h = [120, 260, 180, 330, 220, 370, 280, 200, 340, 240, 160, 300, 210, 130][i] * 0.9; x = 120 + i * 62
            d.rounded_rectangle([x, 880 - h * .9, x + 36, 880], 10, fill=ORG if i % 4 else RED)
        lgc = logo(400); im.alpha_composite(lgc, ((W - lgc.width) // 2, 180))
    d.rectangle([0, 0, W, 150], fill=(0, 0, 0)); lg = logo(220); im.alpha_composite(lg, (40, (150 - lg.height) // 2))
    label = a.label or ('NOW ON PLAYMODE 24' if a.category not in ('News', 'Weather', 'Sports') else f'PLAYMODE {a.category.upper()}')
    f = mont(30, 'ExtraBold'); pill(d, W - 80 - d.textlength(label, font=f) - 40 + 40, 46, label, f) if False else pill(d, W - d.textlength(label, font=f) - 120, 48, label, f)
    y = 940
    ft = anton(84); lines = wrap(d, a.title.upper(), ft, W - 120, 2)
    for ln in lines: d.text((60, y), ln, font=ft, fill=(255, 255, 255), anchor='lt'); y += 96
    if a.artist: d.text((62, y + 4), a.artist, font=mont(42, 'SemiBold'), fill=ORG, anchor='lt'); y += 64
    if a.time: d.text((62, y + 10), f'On PlayMode 24 at {a.time} WAT', font=mont(32, 'Medium'), fill=CREAM, anchor='lt')
    d.rounded_rectangle([60, H - 140, W - 60, H - 50], 45, fill=RED)
    d.text((W / 2, H - 95), f'Watch now at {SITE}', font=mont(38, 'ExtraBold'), fill=(255, 255, 255), anchor='mm')
    im.convert('RGB').save(os.path.join(a.out, f'{a.id}-card.jpg'), quality=88)

def roundup(a):
    os.makedirs(a.out, exist_ok=True); W, H = 1080, 1350
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im)
    for yy in range(H): t = yy / H; d.line([(0, yy), (W, yy)], fill=(int(142 * (1 - t) + 11 * t), int(11 * (1 - t) + 11 * t), int(19 * (1 - t) + 12 * t), 255))
    lg = logo(300); im.alpha_composite(lg, (60, 60))
    d.text((60, 260), 'THIS HOUR ON', font=anton(70), fill=CREAM, anchor='lt'); d.text((60, 340), 'PLAYMODE 24', font=anton(130), fill=(255, 255, 255), anchor='lt')
    if a.time: d.text((W - 60, 290), a.time, font=anton(90), fill=ORG, anchor='rt')
    y = 540
    for i, s in enumerate([x.strip() for x in a.list.split('|') if x.strip()][:6]):
        d.text((60, y), str(i + 1), font=anton(64), fill=RED, anchor='lt')
        ft = fit(d, s, lambda z: mont(z, 'Bold'), 46, W - 200); d.text((150, y + 12), s, font=ft, fill=(255, 255, 255), anchor='lt'); y += 104
    d.rounded_rectangle([60, H - 140, W - 60, H - 50], 45, fill=RED)
    d.text((W / 2, H - 95), f'Watch live at {SITE}', font=mont(38, 'ExtraBold'), fill=(255, 255, 255), anchor='mm')
    im.convert('RGB').save(os.path.join(a.out, f'{a.id}-card.jpg'), quality=88)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--src'); p.add_argument('--id', required=True); p.add_argument('--title', default=''); p.add_argument('--artist', default='')
    p.add_argument('--category', default='Music'); p.add_argument('--secs', type=float, default=15); p.add_argument('--start', type=float)
    p.add_argument('--out', default='social'); p.add_argument('--card', action='store_true'); p.add_argument('--roundup', action='store_true')
    p.add_argument('--thumb'); p.add_argument('--rights', default='own'); p.add_argument('--time', default=''); p.add_argument('--list', default=''); p.add_argument('--label', default='')
    a = p.parse_args()
    if a.roundup: roundup(a)
    elif a.card: card(a, a.thumb)
    else: teaser(a)
