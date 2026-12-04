"""Open-source transcription (faster-whisper) for any PlayMode broadcast item, run in the Composio workbench.
In COMPOSIO_REMOTE_WORKBENCH (start a fresh cell; Whisper needs most of the workbench's ~1 GB of memory, so do not
render videos in the same workbench session):
    import requests; exec(requests.get('https://raw.githubusercontent.com/streamguysng-dev/PlaymodeAfrica-TV/main/tools/workbench_transcribe.py').text)
    tsetup()
    segs = transcribe('yt:c0whPgqfCbA', start=0, dur=480)          # a YouTube item: 8 minutes per call fits one cell
    segs = transcribe('site/media/news-jollof.mp4')                # one of our own videos in the repo
Returns [[start_seconds, end_seconds, text], ...] (times are from the start of the whole video). Long episodes: call
again with start=480, 960, ... in later cells. Quotes taken from it must be checked against the audio context and
kept short (under 25 words), with credit. Whisper can mishear names: never put a misheard name on a card."""
import os, subprocess
import numpy as np, requests

_M = {}

def tsetup(model='base'):
    subprocess.run('pip install -q yt-dlp faster-whisper imageio-ffmpeg', shell=True, capture_output=True, timeout=170)
    import imageio_ffmpeg
    _M['ff'] = imageio_ffmpeg.get_ffmpeg_exe()
    from faster_whisper import WhisperModel
    _M['model'] = WhisperModel(model, device='cpu', compute_type='int8', cpu_threads=2)
    return True

def _pcm(path, start, dur):
    a = [_M['ff'], '-loglevel', 'error', '-ss', str(start)] + (['-t', str(dur)] if dur else []) + ['-i', path, '-f', 's16le', '-ac', '1', '-ar', '16000', '-']
    return np.frombuffer(subprocess.run(a, capture_output=True).stdout, np.int16).astype(np.float32) / 32768.0

def transcribe(source, start=0, dur=480, language=None):
    if 'model' not in _M: tsetup()
    if source.startswith('yt:'):
        vid = source[3:]
        for f in os.listdir('/tmp'):
            if f.startswith('ta.'): os.remove('/tmp/' + f)
        sec = f'*{int(start)}-{int(start + dur)}' if dur else '*0-inf'
        subprocess.run(['yt-dlp', '-q', '--no-warnings', '--ffmpeg-location', _M['ff'], '-f', 'ba[ext=m4a]/ba', '--download-sections', sec,
                        '-o', '/tmp/ta.%(ext)s', f'https://www.youtube.com/watch?v={vid}'], capture_output=True, timeout=150)
        got = [f for f in os.listdir('/tmp') if f.startswith('ta.')]
        if not got: return {'error': 'audio not available for ' + vid}
        pcm, offset = _pcm('/tmp/' + got[0], 0, None), start
    else:
        local = '/tmp/ta_src' + os.path.splitext(source)[1]
        r = requests.get('https://raw.githubusercontent.com/streamguysng-dev/PlaymodeAfrica-TV/main/' + source, timeout=120)
        if not r.ok: return {'error': f'HTTP {r.status_code} for {source}'}
        open(local, 'wb').write(r.content)
        pcm, offset = _pcm(local, start, dur), start
    segs, info = _M['model'].transcribe(pcm, beam_size=1, vad_filter=True, language=language)
    return [[round(s.start + offset, 1), round(s.end + offset, 1), s.text.strip()] for s in segs]
