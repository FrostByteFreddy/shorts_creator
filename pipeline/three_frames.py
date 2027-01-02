"""python3 pipeline/three_frames.py build SCENE_DIR                             scene.js + kit + characters -> build/scene.three (one file with everything), build/scene.json, audio/events.json
python3 pipeline/three_frames.py frames X.three OUTDIR PERCENT f,f,f | FIRST-LAST      pictures, resumable, REEL_SIZE and REEL_FORMAT as in frames.py
python3 pipeline/three_frames.py look SCENE_DIR                                looks for blunders -> build/look.json (what a program finds), build/look.jpg (hands and faces enlarged), pipeline/look_over.js
A browser without a window draws, on the graphics card. It gets an empty profile of its own and cannot reach the internet. The pixels are read straight from the card: some browsers put noise into pictures that leave a page the usual way."""
import sys, os, base64, json, hashlib, re, shutil, signal, subprocess, tempfile, threading, time, queue, secrets, wave, array
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote
ROOT = Path(__file__).resolve().parent.parent; LIB = ROOT / 'tools/three'; KEY = secrets.token_hex(8); mode, src, *rest = sys.argv[1:]
BROWSERS = ['google-chrome-stable', 'google-chrome', 'chromium', 'chromium-browser', 'brave', 'brave-browser', 'microsoft-edge', *(f'/Applications/{n}.app/Contents/MacOS/{n}' for n in ('Google Chrome', 'Chromium', 'Brave Browser', 'Microsoft Edge'))]
GPU = [['--use-angle=metal']] if sys.platform == 'darwin' else [['--use-angle=gl-egl'], ['--use-angle=vulkan', '--enable-features=Vulkan'], []]
PAGE = '''<!doctype html><script type="importmap">{"imports":{"three":"/lib/build/three.module.js","three/addons/":"/lib/examples/jsm/","kit":"/files/kit.js","film/":"/files/film/"}}</script><canvas id="c"></canvas><script type="module">
const send = (p, b) => fetch('/' + p, { method: 'POST', body: b, headers: { 'X-Key': '%KEY%' } }), bad = e => send('error', String(e?.stack || e)); addEventListener('error', e => bad(e.error || e.message)); addEventListener('unhandledrejection', e => bad(e.reason))
globalThis.BUNDLE = await (await fetch('/bundle')).json(); const Q = %JOB%, c = document.getElementById('c'), probe = document.createElement('canvas').getContext('webgl2'); if (!probe) { await send('nogpu', 'no'); throw Error('no graphics') }
const { open } = await import('kit'), s = await open(c, Q.w, Q.h, 1), g = s.r.getContext(), n = Q.w * Q.h * 4, read = () => { const b = new Uint8Array(n); g.bindFramebuffer(g.READ_FRAMEBUFFER, null); g.readPixels(0, 0, Q.w, Q.h, g.RGBA, g.UNSIGNED_BYTE, b); return b }
if (g.getError()) throw Error('the graphics card refused something')
if (Q.mode === 'build') {
  const L = s.total, at = [...new Set([1, ...s.info.shots.map(x => Math.round((x.first + x.last) / 2)), L])], once = at.map(f => (s.frame(f), read())); let odd = []
  for (const i of at.keys()) { const j = at.length - 1 - i; s.frame(at[j]); const b = read(); let d = 0; for (let k = 0; k < n; k += 4) if (Math.abs(b[k] - once[j][k]) > 2 || Math.abs(b[k + 1] - once[j][k + 1]) > 2 || Math.abs(b[k + 2] - once[j][k + 2]) > 2) d++; if (d > n / 4 / 2000) odd.push(at[j]) }
  await send('info', JSON.stringify({ info: s.info, events: s.events, odd, tried: at.length, triangles: s.r.info.render.triangles }))
} else if (Q.mode === 'scan') { const { scan } = await import('/files/look_over.js'); await send('found', JSON.stringify(await scan(s, () => send('alive', ''))))
} else if (Q.mode === 'close') {
  const { places } = await import('/files/look_over.js')
  for (const { frame, shot } of Q.at) for (const p of places(s, frame, Q.w, Q.h)) { const b = new Uint8Array(p.n * p.n * 4); g.bindFramebuffer(g.READ_FRAMEBUFFER, null); g.readPixels(p.x, p.y, p.n, p.n, g.RGBA, g.UNSIGNED_BYTE, b); await send(`crop/${p.n}/${frame}/${shot}`, b) }
  await send('done', '')
} else { let before; for (const f of Q.frames) { s.frame(f); const b = read(); await before; before = send('frame/' + f, b) } await before; await send('done', '') }
</script>'''


def loudness(wav, fps):
    """How loud the voice is, one number 0..1 per picture, for a mouth that follows it (kit/teller.js)"""
    with wave.open(str(wav)) as w:
        if w.getsampwidth() != 2: raise SystemExit(f'error: {wav} is not 16 bit')
        rate, ch = w.getframerate(), w.getnchannels(); x = array.array('h', w.readframes(w.getnframes()))[::ch]
    step = rate / fps; rms = []
    for i in range(int(len(x) / step) + 1):
        part = x[int(i * step):int((i + 1) * step)][::4]; rms.append((sum(v * v for v in part) / max(1, len(part))) ** .5)
    top = sorted(rms)[int(len(rms) * .95)] or 1; soft = [max(rms[i], .5 * (rms[i - 1] if i else 0)) for i in range(len(rms))]
    return [round(min(1, v / top), 2) for v in soft]


def bundle(d):
    text = (d / 'scene.js').read_text(encoding='utf-8'); where = json.loads(os.environ.get('REEL_CAST') or '{}'); cast = {}; files = {'scene.js': text, **{p.name: p.read_text(encoding='utf-8') for p in (ROOT / 'kit').glob('*.js')}}
    if d.parent.name == 'scenes': files.update({f'film/{p.name}': p.read_text(encoding='utf-8') for p in d.parent.parent.glob('*.js')})      # things several scenes of one film share
    for i, folder in where.items():
        q = json.load(open(f'{folder}/reel.json', encoding='utf-8')); own = q.get('values') or {}; cast[i] = dict(values={c['id']: own.get(c['id'], c['default']) for c in q.get('controls') or []})
        if not os.path.exists(f'{folder}/build.js'): raise SystemExit(f'error: cast/{i} has no build.js, so scenes in three.js cannot use it yet')
        files[f'cast/{i}.js'] = open(f'{folder}/build.js', encoding='utf-8').read()
    for n in sorted(set(re.findall(r'material/[a-z0-9_]+\.(?:js|jpg|png)', text))):      # maps and photos made by ./studio get: import ... from '/files/material/NAME.js', await picture('material/NAME.jpg')
        if not (d / n).exists(): raise SystemExit(f'error: {n} is missing. ./studio get brings it, material/sources.json says from where')
        files[n] = (d / n).read_text(encoding='utf-8') if n.endswith('.js') else base64.b64encode((d / n).read_bytes()).decode()
    timing = json.load(open(d / 'audio/timing.json')); timing['shots'] = json.load(open(d / 'audio/shots.json', encoding='utf-8')) if (d / 'audio/shots.json').exists() and '"shots"' in (d / 'script.json').read_text(encoding='utf-8') else []
    if 'teller.js' in text and (d / 'audio/voice.wav').exists(): timing['loud'] = loudness(d / 'audio/voice.wav', int(os.environ.get('REEL_FPS', 30)))
    return dict(fps=int(os.environ.get('REEL_FPS', 30)), timing=timing, cast=cast, files=files)


def browse(data, job, on):
    """Open the page and hand every message to on(name, bytes) until it returns True."""
    exe = next((b for b in BROWSERS if shutil.which(b)), None)
    if not exe: raise SystemExit('error: no browser found that can draw. Chrome, Chromium, Brave or Edge is needed')
    box = queue.Queue(maxsize=4); page = PAGE.replace('%KEY%', KEY).replace('%JOB%', json.dumps(job)).encode()

    class H(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def out(self, code, body=b'', kind='text/plain'):
            self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            p = self.path.split('?')[0]
            if p == '/' + KEY: return self.out(200, page, 'text/html; charset=utf-8')
            if p == '/bundle': return self.out(200, json.dumps({k: v for k, v in data.items() if k != 'files'}).encode(), 'application/json')
            if p.startswith('/files/') and p[7:] in data['files'] and p.endswith(('.jpg', '.png')): return self.out(200, base64.b64decode(data['files'][p[7:]]), 'image/png' if p.endswith('png') else 'image/jpeg')
            if p.startswith('/files/') and p[7:] in data['files']: return self.out(200, data['files'][p[7:]].encode(), 'text/javascript; charset=utf-8')
            f = (LIB / p[5:]).resolve() if p.startswith('/lib/') else None
            if f and LIB.resolve() in f.parents and f.suffix == '.js' and f.is_file(): return self.out(200, f.read_bytes(), 'text/javascript; charset=utf-8')
            if p == '/fonts/Anton-Regular.ttf': return self.out(200, (ROOT / 'fonts/Anton-Regular.ttf').read_bytes(), 'font/ttf')
            self.out(404)
        def do_POST(self):
            b = self.rfile.read(int(self.headers.get('Content-Length', 0)))
            if self.headers.get('X-Key') != KEY: return self.out(403)
            box.put((self.path[1:], b)); self.out(200)
    srv = ThreadingHTTPServer(('127.0.0.1', 0), H); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start()
    for flags in GPU:
        prof = tempfile.mkdtemp(prefix='studio_browser_'); p = subprocess.Popen([exe, '--headless=new', f'--user-data-dir={prof}', '--no-first-run', '--no-default-browser-check', '--disable-background-networking', '--disable-component-update', '--disable-sync', '--disable-extensions', '--mute-audio', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1', '--ignore-gpu-blocklist', '--disable-software-rasterizer', *flags, f'http://127.0.0.1:{srv.server_port}/{KEY}'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            last = time.time()
            while True:
                try: name, b = box.get(timeout=1)
                except queue.Empty:
                    if p.poll() is not None: raise SystemExit('error: the browser closed by itself')
                    if time.time() - last > 90: raise SystemExit('error: the browser did not answer for 90 seconds')
                    continue
                last = time.time()
                if name == 'nogpu': break
                if name == 'error': raise SystemExit('error: ' + re.sub(rf'http://127\.0\.0\.1:\d+/(files/)?', '', b.decode('utf-8', 'replace'))[:1500])
                if on(name, b): return
        finally:
            p.terminate()
            try: p.wait(8)
            except subprocess.TimeoutExpired: p.kill(); p.wait()
            shutil.rmtree(prof, ignore_errors=True)
    raise SystemExit('error: the browser cannot use the graphics card')


signal.signal(signal.SIGTERM, lambda *_: sys.exit(143)); W, H = map(int, os.environ.get('REEL_SIZE', '1920x1080').split('x'))
if mode == 'build':
    d = Path(src); data = bundle(d)
    def got(name, b):
        q = json.loads(b); (d / 'build').mkdir(exist_ok=True); (d / 'audio').mkdir(exist_ok=True)
        if q['odd']: raise SystemExit(f'error: frame {q["odd"][0]} looks different when it is drawn a second time. draw(t) may only depend on t')
        json.dump(q['info'], open(d / 'build/scene.json', 'w'), indent=1); json.dump(q['events'], open(d / 'audio/events.json', 'w'), indent=1); json.dump(data, open(d / 'build/scene.three', 'w'))
        print(f'CHECK shots {len(q["info"]["shots"])} frames {q["info"]["last"]}'); print(f'CHECK same picture every time, {q["tried"]} frames drawn twice'); return True
    browse(data, dict(mode='build', w=W // 8 * 2, h=H // 8 * 2), got)
elif mode == 'look':
    d = Path(src); data = json.load(open(d / 'build/scene.three', encoding='utf-8')); info = json.load(open(d / 'build/scene.json')); js = (ROOT / 'pipeline/look_over.js').read_text(encoding='utf-8'); data['files']['look_over.js'] = js
    sign = hashlib.sha256((json.dumps(data, sort_keys=True) + f'{W}x{H}').encode()).hexdigest(); old = json.load(open(d / 'build/look.json')) if (d / 'build/look.json').exists() and (d / 'build/look.jpg').exists() else {}
    if old.get('sign') != sign:
        found = []; crops = []
        def scanned(name, b):
            if name == 'alive': return
            found.extend(json.loads(b)); return True
        def cropped(name, b):
            if name == 'done': return True
            _, n, f, shot = name.split('/', 3); crops.append((int(f), unquote(shot), int(n), b))
        browse(data, dict(mode='scan', w=160, h=160 * H // W // 2 * 2), scanned); big = 3840 / max(W, H)
        at = {(round(s['first'] + (s['last'] - s['first']) * k), s['name']) for s in info['shots'] for k in (.2, .55, .9)} | {(q['frame'], q['shot']) for q in found}
        browse(data, dict(mode='close', w=round(W * big), h=round(H * big), at=[dict(frame=f, shot=n) for f, n in sorted(at)]), cropped)
        from PIL import Image, ImageDraw
        N, wide = 380, 5; sheet = Image.new('RGB', (N * wide, (N + 22) * max(1, -(-len(crops) // wide))), '#1b1b1b'); pen = ImageDraw.Draw(sheet)
        for i, (f, shot, n, b) in enumerate(crops):
            x, y = i % wide * N, i // wide * (N + 22); sheet.paste(Image.frombytes('RGBA', (n, n), b).transpose(Image.FLIP_TOP_BOTTOM).convert('RGB').resize((N - 6, N - 6)), (x, y)); bad = any(q['frame'] == f and q['shot'] == shot for q in found); pen.text((x + 4, y + N - 3), f'{shot}  {(f - 1) / info["fps"]:.1f} s', fill='#ff8a7a' if bad else '#ffffff')
        sheet.save(d / 'build/look.jpg', quality=88); old = dict(sign=sign, found=found, crops=len(crops)); json.dump(old, open(d / 'build/look.json', 'w'), indent=1)
    for q in old['found'][:8]: print(f'WARNING look: {q["shot"]}: {q["text"]} at {(q["frame"] - 1) / info["fps"]:.1f} s')
    print(f'CHECK look {len(info["shots"])} shots, {len(old["found"])} things found, {old["crops"]} enlarged pictures in build/look.jpg')
else:
    data = json.load(open(src, encoding='utf-8')); out, pc, pick = Path(rest[0]), int(rest[1]), rest[2]; out.mkdir(parents=True, exist_ok=True); ext = os.environ.get('REEL_FORMAT', 'jpg'); w, h = (max(2, int(x * pc / 100)) for x in (W, H))
    F = list(range(int(pick.split('-')[0]), int(pick.split('-')[1]) + 1)) if '-' in pick else [int(x) for x in pick.split(',')]; F = [f for f in F if not (out / f'{f:04d}.{ext}').exists()]; ff = None; prev = None; t = time.time()
    def stop():
        global ff
        if ff:
            ff.stdin.close()
            if ff.wait(): raise SystemExit('error: ffmpeg could not write the pictures')
            ff = None
    def got(name, b):
        global ff, prev, t
        if name == 'done': stop(); return True
        f = int(name.split('/')[1])
        if len(b) != w * h * 4: raise SystemExit('error: a picture arrived incomplete')
        if ff is None or f != prev + 1:
            stop(); ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{w}x{h}', '-r', '30', '-i', '-', '-vf', 'vflip', *(['-c:v', 'png', '-pix_fmt', 'rgb24', '-compression_level', '2'] if ext == 'png' else ['-c:v', 'mjpeg', '-q:v', '2', '-pix_fmt', 'yuvj444p']), '-start_number', str(f), '-atomic_writing', '1', str(out / f'%04d.{ext}')], stdin=subprocess.PIPE)
        ff.stdin.write(b); prev = f; print('SHOT', f, round(time.time() - t, 3), flush=True); t = time.time()
    try:
        if F: browse(data, dict(mode='frames', w=w, h=h, frames=F), got)
    finally:
        if ff: ff.stdin.close(); ff.wait()
