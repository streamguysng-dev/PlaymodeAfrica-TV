"""Motion cards rendered in the Composio workbench (it has open internet; the videos never go into git).
In COMPOSIO_REMOTE_WORKBENCH:
    import requests; exec(requests.get('https://raw.githubusercontent.com/streamguysng-dev/PlaymodeAfrica-TV/main/tools/workbench_motion.py').text)
    setup(); exec(open('/tmp/pm/tools/workbench_motion.py').read())   # clone, ffmpeg, fonts; then load the latest helper
    r = reel('site/media/news-jollof.mp4', 0, 25, 'Hook...'); r = reel_result()   # call reel_result() again while pending
    up = upnext_video(u)                     # u = the JSON from `node tools/social_next.js upnext`
    st = story_videos(plan)                  # plan = the JSON from `node tools/social_next.js plan`
Each result is {'s3key', 'url'} from upload_local_file (or {'error': ...}); story_videos returns {media_id: {...}}.
upload_local_file is a workbench helper; it exists only there."""
import json, os, re, subprocess
import requests

REPO = 'https://github.com/streamguysng-dev/PlaymodeAfrica-TV.git'
ENV = 'PATH=/tmp/bin:$PATH PLAYMODE_FONTS=/tmp/fonts/ REEL_OUT=720:1280'  # the workbench has ~1 GB RAM: encode Reels at 720p

def _sh(cmd, t=170):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=t)
    return r.returncode, (r.stdout + r.stderr)[-600:]

def setup():
    _sh('rm -rf /tmp/pm && git clone -q --depth 1 ' + REPO + ' /tmp/pm')
    _sh('pip install -q pillow imageio-ffmpeg')
    import imageio_ffmpeg
    os.makedirs('/tmp/bin', exist_ok=True)
    if not os.path.exists('/tmp/bin/ffmpeg'): os.symlink(imageio_ffmpeg.get_ffmpeg_exe(), '/tmp/bin/ffmpeg')
    for url, p in (('https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf', '/tmp/fonts/ofl/anton/Anton-Regular.ttf'),
                   ('https://github.com/google/fonts/raw/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf', '/tmp/fonts/ofl/montserrat/Montserrat[wght].ttf')):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if not os.path.exists(p): open(p, 'wb').write(requests.get(url, timeout=60).content)
    return os.path.exists('/tmp/pm/tools/motion.py')

def _upload(path):
    r, e = upload_local_file(path)  # noqa: F821 (workbench helper)
    return {'error': str(e)} if e else {'s3key': r.get('s3key'), 'url': r.get('s3_url')}

def upnext_video(u):
    json.dump(u, open('/tmp/u.json', 'w'))
    code, log = _sh(f'cd /tmp/pm && {ENV} python3 tools/upnext_motion.py /tmp/u.json /tmp/upnext.mp4')
    return _upload('/tmp/upnext.mp4') if code == 0 else {'error': log}

def story_videos(plan):
    """Fetches thumbnails straight from YouTube, renders one 8 s vertical video per planned item, uploads each."""
    json.dump(plan, open('/tmp/plan.json', 'w'))
    code, ids = _sh(f'cd /tmp/pm && {ENV} python3 tools/story_card.py /tmp/plan.json --ids')
    os.makedirs('/tmp/pm/site/social/thumbs', exist_ok=True)
    for vid in (json.loads(ids.strip().splitlines()[-1]) if code == 0 else []):
        for q in ('maxresdefault', 'hqdefault'):
            r = requests.get(f'https://i.ytimg.com/vi/{vid}/{q}.jpg', timeout=20)
            if r.ok and len(r.content) > 5000: open(f'/tmp/pm/site/social/thumbs/{vid}.jpg', 'wb').write(r.content); break
    code, log = _sh(f'cd /tmp/pm && {ENV} python3 tools/story_card.py /tmp/plan.json --motion > /tmp/stories.json')
    if code: return {'error': log}
    out = {}
    for e in json.load(open('/tmp/stories.json')):
        if e['media_id'] in out or not e.get('video'): continue
        out[e['media_id']] = _upload('/tmp/pm/site/' + e['video'])
    return out

def reel(src, start, dur, hook, kicker='NOW SHOWING ON PLAYMODE 24', sub='', credit='', cta='Watch free on PlayMode TV · link in comments'):
    """Split-screen Reel. src: a path in the repo (e.g. 'site/media/news-jollof.mp4') or a local file in the sandbox.
    Only our own material or a permitted source (tools/viral/sources.json)."""
    import shlex
    p = src if os.path.isabs(src) else '/tmp/pm/' + src
    args = ' '.join(f'--{k} {shlex.quote(str(v))}' for k, v in (('src', p), ('start', start), ('dur', dur), ('hook', hook), ('kicker', kicker),
                                                                ('sub', sub), ('credit', credit), ('cta', cta), ('out', '/tmp/reel.mp4')))
    # Reels take longer than one workbench cell allows, so this starts the render in the background.
    # Call reel_result() in the next cell(s) until it returns the upload (or an error).
    for f in ('/tmp/reel.mp4', '/tmp/reel.log', '/tmp/reel.done'):
        if os.path.exists(f): os.remove(f)
    subprocess.Popen(f'cd /tmp/pm && ({ENV} python3 tools/reel_maker.py {args} > /tmp/reel.log 2>&1; echo $? > /tmp/reel.done)', shell=True, start_new_session=True)
    return {'pending': True}

def reel_result(wait=150):
    """Waits up to `wait` seconds for the background Reel; returns the upload, {'pending': True} or {'error': ...}."""
    import time
    t0 = time.time()
    while time.time() - t0 < wait:
        if os.path.exists('/tmp/reel.done'):
            code = open('/tmp/reel.done').read().strip()
            return _upload('/tmp/reel.mp4') if code == '0' else {'error': open('/tmp/reel.log').read()[-600:]}
        time.sleep(3)
    return {'pending': True}

def quote(quote, speaker, show='', kicker='ON PLAYMODE PODCASTS', credit='', cta='Watch the full conversation free on PlayMode TV'):
    """Motion quote card plus a still; returns {'video': {...}, 'still': {...}}."""
    import shlex
    args = ' '.join(f'--{k} {shlex.quote(str(v))}' for k, v in (('quote', quote), ('speaker', speaker), ('show', show), ('kicker', kicker),
                                                                ('credit', credit), ('cta', cta), ('still', '/tmp/quote.jpg'), ('out', '/tmp/quote.mp4')))
    code, log = _sh(f'cd /tmp/pm && {ENV} python3 tools/quote_card.py {args}')
    return {'video': _upload('/tmp/quote.mp4'), 'still': _upload('/tmp/quote.jpg')} if code == 0 else {'error': log}

def fetch(sha, names):
    """Bring renders pushed by tools/viral/push_renders.sh into Composio storage.
    Returns {name: {'s3key', 'url'}} ready for FACEBOOK_CREATE_VIDEO_POST (video s3key) or Instagram (video_url)."""
    out = {}
    for n in names:
        r = requests.get(f'https://raw.githubusercontent.com/streamguysng-dev/PlaymodeAfrica-TV/{sha}/{n}', timeout=90)
        if not r.ok: out[n] = {'error': f'HTTP {r.status_code}'}; continue
        open('/tmp/' + n, 'wb').write(r.content); out[n] = _upload('/tmp/' + n)
    return out
