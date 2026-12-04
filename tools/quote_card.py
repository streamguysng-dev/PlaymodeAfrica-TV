#!/usr/bin/env python3
"""Motion quote card (1080x1350, 10 s loop) from an interview or podcast: a short quote, the speaker, the show and a credit.
Text only: no frames or audio from the original video. Keep quotes short (under 25 words) and exact.
usage: python3 tools/quote_card.py --quote "..." --speaker "Name" --show "With Chude" [--kicker "ON PLAYMODE PODCASTS"] \
         [--credit "Source: With Chude (YouTube)"] [--still out.jpg] --out card.mp4"""
import argparse, os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
from teaser import mont, anton, logo, RED, CRIM, ORG, CREAM
from motion import Layer, render
W, H = 1080, 1350

def wrap(d, text, font, width):
    out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= width: cur = t
        else: out.append(cur); cur = w
    return out + ([cur] if cur else [])

def build(a):
    L = lambda: Image.new('RGBA', (W, H), (0, 0, 0, 0))
    bg = Image.new('RGB', (W, H)); d = ImageDraw.Draw(bg)
    for y in range(H): d.line([(0, y), (W, y)], fill=(int(24 + 30 * y / H), int(10 + 2 * y / H), int(14 + 2 * y / H)))
    bg = bg.convert('RGBA')
    bars = L(); bd = ImageDraw.Draw(bars); bd.polygon([(W - 300, 0), (W, 0), (W, 420)], fill=CRIM); bd.polygon([(W - 190, 0), (W - 140, 0), (W, 210), (W, 280)], fill=RED)
    lg = L(); im = logo(220); lg.paste(im, (60, 56), im)
    kick = L(); kd = ImageDraw.Draw(kick); kw = kd.textlength(a.kicker, font=mont(28, 'Bold')) + 60
    kd.rounded_rectangle([60, 250, 60 + kw, 308], 29, fill=RED); kd.text((90, 279), a.kicker, font=mont(28, 'Bold'), fill=(255, 255, 255), anchor='lm')
    qm = L(); ImageDraw.Draw(qm).text((48, 300), '“', font=anton(260), fill=RED)
    # size the quote to fit
    q = L(); qd = ImageDraw.Draw(q)
    for size in (84, 76, 68, 60, 54, 48):
        f = anton(size); lines = wrap(qd, a.quote, f, W - 160)
        if len(lines) * size * 1.18 <= 620: break
    y = 470
    for ln in lines: qd.text((80, y), ln, font=f, fill=(255, 255, 255)); y += int(size * 1.18)
    who = L(); wd = ImageDraw.Draw(who)
    wd.rectangle([80, y + 30, 150, y + 36], fill=ORG)
    wd.text((80, y + 56), a.speaker, font=mont(42, 'Bold'), fill=CREAM)
    wd.text((80, y + 112), a.show, font=mont(32, 'SemiBold'), fill=(176, 176, 184))
    foot = L(); fd = ImageDraw.Draw(foot)
    fd.rectangle([0, H - 120, W, H], fill=(10, 10, 12)); fd.rectangle([0, H - 120, W, H - 114], fill=RED)
    fd.text((W // 2, H - 82), a.cta, font=mont(30, 'Bold'), fill=(255, 255, 255), anchor='mm')
    if a.credit: fd.text((W // 2, H - 38), a.credit, font=mont(22, 'Medium'), fill=(176, 176, 184), anchor='mm')
    return bg, [Layer(bars, 0.0, 300, -160, 0.7), Layer(foot, 0.2, 0, 120, 0.5), Layer(lg, 0.2, 0, -30), Layer(kick, 0.35, -420, 0, 0.55),
                Layer(qm, 0.5, 0, 40, 0.5), Layer(q, 0.65, 0, 40, 0.7), Layer(who, 1.1, -300, 0, 0.6)], q

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--quote', required=True); ap.add_argument('--speaker', required=True); ap.add_argument('--show', default='')
    ap.add_argument('--kicker', default='ON PLAYMODE PODCASTS'); ap.add_argument('--credit', default='')
    ap.add_argument('--cta', default='Watch the full conversation free on PlayMode TV'); ap.add_argument('--still'); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    bg, lay, q = build(a)
    if a.still:
        im = bg.copy()
        for l in lay: im.alpha_composite(l.img)
        im.convert('RGB').save(a.still, quality=90)
    render((W, H), bg, lay, a.out, dur=10.0, out_at=8.7, glints=[(2.4, q.getchannel('A')), (6.0, q.getchannel('A'))])
    print(a.out)
