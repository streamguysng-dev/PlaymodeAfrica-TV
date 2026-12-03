"""PlayMode voice lines, made in the cloud (Composio workbench, which can reach Microsoft's Edge TTS).
In the workbench:
    import requests; exec(requests.get(RAW + 'tools/voice_gen.py').text)
    files = await make_voices('2026-12-04')      # {repo_path: bytes}
then commit `files` to the repo (tools/daily/voice/<date>/<key>/NN.mp3).
Scene numbering matches bulletin.py: 00 = title card, 01.. = cards (weather: today, tomorrow), last = outro."""
import json, os, re, requests

RAW = 'https://raw.githubusercontent.com/streamguysng-dev/PlaymodeAfrica-TV/main/'

def scene_lines(brief):
    out = {}
    if brief.get('weather_say'): out['weather'] = list(brief['weather_say'])
    for key in ('headlines', 'sports', 'gospel_gist', 'vibe_gist', 'news_jollof'):
        sp = brief.get(key)
        if not sp: continue
        lines = [sp.get('say_intro')] + [c.get('say') for c in sp.get('cards', [])] + [sp.get('say_outro')]
        if any(lines): out[key] = lines
    return out

def respell(text, table):
    """Fix words the voice misreads, e.g. Pidgin 'na' (read as 'N A' or 'no'). Whole words only, case kept."""
    for w, r in (table or {}).items():
        text = re.sub(rf"(?<![\w'])({re.escape(w)})(?![\w'])", lambda m: (r[0].upper() + r[1:]) if m.group(1)[0].isupper() else r, text, flags=re.I)
    return text

async def make_voices(date, brief=None, voices=None):
    try:
        import edge_tts
    except ImportError:
        os.system('pip install -q edge-tts'); import edge_tts
    brief = brief or requests.get(f'{RAW}tools/daily/{date}.json', timeout=30).json()
    voices = voices or requests.get(RAW + 'tools/voices.json', timeout=30).json()
    files, tmp = {}, f'/tmp/pmvoice/{date}'
    os.makedirs(tmp, exist_ok=True)
    for key, lines in scene_lines(brief).items():
        cfg = voices.get(key, {'voices': ['en-GB-RyanNeural']}); vs = cfg['voices']; n = 0
        for i, text in enumerate(lines):
            if not text: continue
            v = vs[n % len(vs)]; n += 1; text = respell(text, cfg.get('respell'))
            f = f'{tmp}/{key}-{i:02d}.mp3'
            await edge_tts.Communicate(text, v, rate=cfg.get('rate', '+0%'), pitch=cfg.get('pitch', '+0Hz'), volume=cfg.get('volume', '+0%')).save(f)
            files[f'tools/daily/voice/{date}/{key}/{i:02d}.mp3'] = open(f, 'rb').read()
    return files
