"""TODAH Room 2.0 director's-cut intro (7 s) and YouTube end card (20 s), 1920x1080, built on tools/motion.py.
usage: python3 tools/todah_cards.py LAYERS_DIR OUT_DIR "PRINX EMMANUEL" [--sub "LIVE | Director's Cut"]"""
import os, sys, argparse
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from motion import Layer, render

W, H = 1920, 1080
F = '/usr/share/fonts/truetype/google-fonts/'
NAVY, GOLD, RED, WHITE = (8, 20, 64), (236, 172, 32), (178, 24, 30), (255, 255, 255)

def font(name, size): return ImageFont.truetype(F + name, size)

def canvas(): return Image.new('RGBA', (W, H), (0, 0, 0, 0))

def background(layers_dir):
    bg = Image.open(os.path.join(layers_dir, 'bg.png')).convert('RGB').resize((W, H))
    bg = bg.filter(ImageFilter.GaussianBlur(40))
    base = Image.new('RGB', (W, H), NAVY)
    base = Image.blend(base, bg, 0.35)
    # vignette + a soft gold glow behind the title side
    v = Image.new('L', (W, H), 0); d = ImageDraw.Draw(v)
    for i in range(60):
        d.ellipse([-300 + i * 12, -200 + i * 9, W + 300 - i * 12, H + 200 - i * 9], fill=int(i * 3.2))
    dark = Image.new('RGB', (W, H), (2, 6, 22))
    base = Image.composite(base, dark, v)
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([80, 160, 980, 960], fill=GOLD + (70,))
    base = base.convert('RGBA'); base.alpha_composite(glow.filter(ImageFilter.GaussianBlur(160)))
    return base

def text_layer(text, fnt, fill, xy, anchor='la', stroke=0):
    im = canvas(); ImageDraw.Draw(im).text(xy, text, font=fnt, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return im

def tag_layer(text, fnt, xy, color=RED):
    im = canvas(); d = ImageDraw.Draw(im)
    l, t, r, b = d.textbbox(xy, text, font=fnt)
    d.rounded_rectangle([l - 26, t - 14, r + 26, b + 14], 10, fill=color)
    d.text(xy, text, font=fnt, fill=WHITE); return im

def image_layer(path, box_w, xy):
    src = Image.open(path).convert('RGBA'); src = src.crop(src.getchannel('A').getbbox())
    s = box_w / src.width; src = src.resize((box_w, int(src.height * s)), Image.LANCZOS)
    im = canvas(); im.alpha_composite(src, xy); return im, src.size

def playmode_logo(repo, w, xy):
    return image_layer(os.path.join(repo, 'site/assets/logo.png'), w, xy)[0]

def intro(layers_dir, repo, out, artist, sub):
    lays = []
    title, (tw, th) = image_layer(os.path.join(layers_dir, 'WM.png'), 760, (110, 0))
    title = title.transform((W, H), Image.AFFINE, (1, 0, 0, 0, 1, -(H - th) // 2)); lays.append(Layer(title, 0.15, dx=-160))
    x = 1000
    lays.append(Layer(tag_layer("DIRECTOR'S CUT", font('Poppins-Bold.ttf', 40), (x + 26, 300)), 0.6, dx=120))
    size = 120
    while font('Poppins-Bold.ttf', size).getlength(artist) > W - x - 80: size -= 4
    big = font('Poppins-Bold.ttf', size)
    lays.append(Layer(text_layer(artist, big, WHITE, (x, 380)), 0.85, dx=160))
    lays.append(Layer(text_layer(sub, font('Poppins-Bold.ttf', 50), GOLD, (x + 4, 530)), 1.05, dx=160))
    lays.append(Layer(text_layer('26 APRIL 2026  •  COT FAITH CATHEDRAL, ASABA', font('Poppins-Medium.ttf', 32), (210, 220, 245), (x + 4, 620)), 1.25, dy=40))
    lays.append(Layer(image_layer(os.path.join(layers_dir, 'logos.png'), 330, (x, 760))[0], 1.5, dy=60))
    lays.append(Layer(playmode_logo(repo, 210, (W - 300, 60)), 1.7, dy=-60))
    return render((W, H), background(layers_dir), lays, out, dur=7.0, out_at=6.1)

def endcard(layers_dir, repo, out, artist):
    lays = []
    lays.append(Layer(text_layer('THANK YOU FOR WATCHING', font('Poppins-Bold.ttf', 78), WHITE, (W // 2, 70), 'ma'), 0.1, dy=-60))
    lays.append(Layer(text_layer(f'{artist}  •  TODAH Room 2.0 (Sounds of Victory) with Kezzy Praiz', font('Poppins-Medium.ttf', 34), GOLD, (W // 2, 175), 'ma'), 0.35, dy=-40))
    # placeholders where the YouTube end-screen elements sit (two videos + subscribe)
    frames = canvas(); d = ImageDraw.Draw(frames); lab = font('Poppins-Bold.ttf', 34)
    for (x0, y0, label) in ((150, 300, 'WATCH NEXT'), (1010, 300, 'FULL CONCERT PLAYLIST')):
        d.rounded_rectangle([x0, y0, x0 + 760, y0 + 428], 18, outline=GOLD, width=5, fill=(0, 0, 0, 90))
        d.text((x0 + 380, y0 + 214), label, font=lab, fill=(255, 255, 255, 120), anchor='mm')
    lays.append(Layer(frames, 0.6, dy=80))
    lays.append(Layer(playmode_logo(repo, 190, (W // 2 - 95, 790)), 0.9, dy=60))
    lays.append(Layer(text_layer('SUBSCRIBE to PlayMode Africa', font('Poppins-Bold.ttf', 40), WHITE, (W // 2, 900), 'ma'), 1.05, dy=50))
    cred = 'Video production: COT Media × StreamGuys   |   Post production: StreamGuys'
    lays.append(Layer(text_layer(cred, font('Poppins-Medium.ttf', 26), (190, 200, 230), (W // 2, 990), 'ma'), 1.2, dy=30))
    return render((W, H), background(layers_dir), lays, out, dur=20.0, out_at=19.2)

if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('layers'); a.add_argument('out'); a.add_argument('artist')
    a.add_argument('--sub', default='LIVE AT TODAH ROOM 2.0'); a.add_argument('--still', action='store_true')
    o = a.parse_args(); repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(o.out, exist_ok=True); slug = o.artist.lower().replace(' ', '-')
    print(intro(o.layers, repo, f'{o.out}/todah-intro-{slug}.mp4', o.artist, o.sub))
    print(endcard(o.layers, repo, f'{o.out}/todah-endcard-{slug}.mp4', o.artist))
