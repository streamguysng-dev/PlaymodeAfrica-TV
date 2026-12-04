"""Shared motion engine for PlayMode cards: every element enters (slide + fade, staggered), the design holds
with subtle life (a glint across the headline, a pulsing highlight), then everything leaves the way it came,
so the clip loops cleanly. Rendered frame by frame with Pillow and encoded to H.264 MP4 with a silent track."""
import math, os, subprocess
from PIL import Image, ImageChops, ImageDraw

FPS = 30

def bed(dur):
    """An original PlayMode music bed (no samples, no licence needed): 120 bpm Afro-style kick, shaker and clap
    over a warm C-Am-F-G pad. Returns ffmpeg input args and an audio filter with soft fades."""
    chord = "if(lt(mod(t,8),2),261.63,if(lt(mod(t,8),4),220,if(lt(mod(t,8),6),174.61,196)))"
    expr = ("0.42*sin(2*PI*(52+60*exp(-25*mod(t,0.5)))*t)*exp(-9*mod(t,0.5))"            # kick on every beat
            "+0.05*(random(0)*2-1)*exp(-70*mod(t,0.125))"                                 # shaker, 16ths
            "+0.10*(random(1)*2-1)*exp(-28*mod(t+0.5,1))"                                  # clap on 2 and 4
            f"+0.055*sin(2*PI*{chord}*t)+0.04*sin(2*PI*{chord}*1.5*t)+0.035*sin(2*PI*{chord}*0.5*t)")  # pad
    return (['-f', 'lavfi', '-i', f"aevalsrc='{expr}':s=44100:c=stereo:d={dur}"],
            f'lowpass=f=9000,afade=t=in:d=0.4,afade=t=out:st={max(0, dur - 0.7)}:d=0.7,volume=0.9')

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

class Layer:
    def __init__(self, img, t_in, dx=0, dy=0, dur=0.6, t_out=None):
        self.img, self.t_in, self.dx, self.dy, self.dur, self.t_out = img, t_in, dx, dy, dur, t_out

def put(base, lay, dx=0, dy=0, alpha=1.0):
    if alpha <= 0.003: return
    if alpha < 0.997:
        lay = lay.copy(); lay.putalpha(lay.getchannel('A').point(lambda v: int(v * alpha)))
    base.alpha_composite(lay, (int(round(dx)), int(round(dy))))

def sweep_strip(w, h):
    s = Image.new('L', (w, h), 0); d = ImageDraw.Draw(s)
    for x in range(w): d.line([(x, 0), (x, h)], fill=int(80 * math.sin(math.pi * x / w)))
    return s

def render(size, bg, layers, out, dur=10.0, out_at=8.8, glints=(), pulse=None):
    """layers: [Layer]; glints: [(start_s, mask L-image)]; pulse: (box, radius) drawn during the hold."""
    W, H = size; strip = sweep_strip(220, H)
    tmp = out[:-4] + '.part.mp4'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           *bed(dur)[0], '-map', '0:v', '-map', '1:a', '-af', bed(dur)[1], '-shortest',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '64k', '-movflags', '+faststart', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n_layers = len(layers)
    for n in range(int(dur * FPS)):
        t = n / FPS; im = bg.copy()
        for i, L in enumerate(layers):
            k_in = ease((t - L.t_in) / L.dur)
            # leave in reverse order of entry, quickly, back the way they came
            to = L.t_out if L.t_out is not None else out_at + 0.06 * (n_layers - 1 - i)
            k_out = ease((t - to) / 0.45)
            k = min(k_in, 1 - k_out)
            put(im, L.img, (1 - k) * L.dx, (1 - k) * L.dy, k)
        for start, mask in glints:
            if start <= t <= start + 0.9:
                x = int(-220 + (W + 220) * (t - start) / 0.9)
                s = Image.new('L', (W, H), 0); s.paste(strip, (x, 0))
                a = ImageChops.multiply(s, mask).point(lambda v: min(255, v * 2))
                g = Image.new('RGBA', (W, H), (255, 255, 255, 0)); g.putalpha(a); im.alpha_composite(g)
        if pulse and 2.2 < t < out_at - 0.1:
            box, r = pulse; a = 0.5 + 0.5 * math.sin((t - 2.2) * 3.2)
            ImageDraw.Draw(im).rounded_rectangle(box, r, outline=(255, int(60 + 80 * a), int(40 + 40 * a)), width=2)
        p.stdin.write(im.convert('RGB').tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit('ffmpeg failed')
    os.replace(tmp, out)
    return out
