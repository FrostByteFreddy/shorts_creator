"""./studio review VIDEO [NAME]     gives the newest draft and docs/rating_rules.md to Gemini (agy, sees and hears) and codex (pictures and text), at the same time.
-> videos/ID/.studio/reviews/NAME/: film.mp4, sheet_*.jpg, text.md, gemini.md, codex.md, table.md (all 50 rules side by side). Both are optional: what is not installed is skipped.
They get the film, its text and the rules, nothing else."""
import json, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; D = Path(sys.argv[1]).resolve(); R = D / '.studio/reviews'; R.mkdir(parents=True, exist_ok=True)
draft = sorted((D / '.studio/results').glob('draft-*/draft.mp4'), key=lambda p: p.stat().st_mtime)
if not draft: raise SystemExit('error: there is no draft yet')
O = R / (sys.argv[2] if len(sys.argv) > 2 else time.strftime('%m%d_%H%M'))
if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', sys.argv[2] if len(sys.argv) > 2 else 'x'): raise SystemExit('error: NAME may have letters, numbers, _ and -')
see = O / 'see'; shutil.rmtree(see, ignore_errors=True); see.mkdir(parents=True, exist_ok=True); film = draft[-1]
read = lambda f: json.loads((D / f).read_text(encoding='utf-8')); shots, lines = read('audio/shots.json'), read('audio/timing.json')['lines']
bed = read('script.json').get('bed') if (D / 'script.json').exists() else None; now_ = (bed or {}).get('first', 'none')
def mood(s):                                                               # a mood goes on until the next one
    global now_; now_ = (bed.get('moods') or {}).get(s['name'], now_); return now_
def run(*a): subprocess.run(['ffmpeg', '-y', '-v', 'error', *map(str, a)], check=True)
def asked(cmd, to, where):
    if not shutil.which(cmd[0]): print(f'{cmd[0]} is not installed, skipped'); return None
    return subprocess.Popen(cmd, cwd=where, stdout=open(to, 'w'), stderr=open(str(to) + '.log', 'w'), stdin=subprocess.DEVNULL)
run('-i', film, '-vf', 'scale=960:-2', '-c:v', 'libx264', '-crf', 27, '-preset', 'veryfast', '-c:a', 'aac', '-ac', 2, '-b:a', '160k', see / 'film.mp4')
from PIL import Image, ImageDraw                                           # three pictures of every shot, 30 on a sheet
W, H, every = 480, 270, [(s, k) for s in shots for k in (.08, .5, .93)]; tmp = O / 'one'; tmp.mkdir(exist_ok=True)
small = see / 'film.mp4'
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(6) as ex: list(ex.map(lambda q: run('-ss', round(q[1][0]['start'] + (q[1][0]['end'] - q[1][0]['start']) * q[1][1], 2), '-i', small, '-frames:v', 1, '-vf', f'scale={W}:{H}', '-q:v', 3, tmp / f'{q[0]:04d}.jpg'), enumerate(every)))
pics = [tmp / f'{i:04d}.jpg' for i in range(len(every))]                   # behind the end of the film there is no picture, its place stays empty
for n in range(0, len(pics), 30):
    sheet = Image.new('RGB', (W * 3, (H + 18) * -(-len(pics[n:n + 30]) // 3)), '#111'); pen = ImageDraw.Draw(sheet)
    for i, f in enumerate(pics[n:n + 30]): s, k = every[n + i]; x, y = i % 3 * W, i // 3 * (H + 18); f.exists() and sheet.paste(Image.open(f), (x, y + 18)); t = s['start'] + (s['end'] - s['start']) * k; pen.text((x + 5, y + 3), f'{int(t // 60)}:{t % 60:04.1f}  {s["name"]}', fill='#ffcc33')
    sheet.save(see / f'sheet_{n // 30 + 1}.jpg', quality=82)
shutil.rmtree(tmp); stamp = lambda t: f'{int(t // 60)}:{t % 60:04.1f}'
(see / 'text.md').write_text('# What is said\n' + '\n'.join(f'{stamp(l["start"])} {l["text"]}' for l in lines if l['text']) + '\n\n# Shots, their sounds and the music (none = no music, the rest are moods, always quieter than the voice)\n' + '\n'.join(f'{stamp(s["start"])}-{stamp(s["end"])} {s["name"]}: {s.get("sound", "")}' + (f' | music: {mood(s)}' if bed else '') for s in shots), encoding='utf-8'); shutil.copy(ROOT / 'docs/rating_rules.md', see / 'rules.md')
away = Path(tempfile.mkdtemp(prefix='review_')); show = shutil.copytree(see, away / 'see')            # a neutral folder: the real path holds the name of the user
old = json.loads((D / 'faults.json').read_text(encoding='utf-8')) if (D / 'faults.json').is_file() else {}      # the list that stays over all rounds: {"open": [{"id", "what"}], "decided": ["..."]}
known = ('\n7. KNOWN: one line for each of these old faults: NUMBER | gone, half or still | time and proof\n' + '\n'.join(f'   {x["id"]}. {x["what"]}' for x in old['open']) if old.get('open') else '') + ('\nAlready decided by the maker, do not bring it up again: ' + '; '.join(old['decided']) if old.get('decided') else '')
known = known.replace('{', '(').replace('}', ')')
Q = f"""You are a strict editor for a documentary channel with millions of viewers. In {show} are: {{what}}, text.md (every sentence with its time, every shot with its sounds), rules.md (50 rules).
{{how}} Be as strict as if it came from a competitor, but invent nothing. The maker wants long unbroken takes in one place, like the series Adolescence: never ask for more cuts or shorter shots, ask for more action inside the take. Change no files. Answer in exactly this form and nothing else:
1. Fifty lines, one per rule:  NUMBER | 0, 1 or 2 | time | proof in at most 15 words
2. SUM: NUMBER
3. RETELL: the story in five sentences, as you understood it after one time.
4. CONFUSING: up to 6 sentences or pictures one does not understand at once, with time and a better version.
5. FIX: the 8 changes that would raise the film most, strongest first, each concrete enough to draw or write at once.
6. KEEP: 3 things that must stay.{known}"""
a = asked(['agy', '--mode', 'accept-edits', '--model', 'gemini-helium-high', '--add-dir', str(show), '-p', Q.format(what='film.mp4, sheet_*.jpg', how='Really watch film.mp4 from beginning to end, WITH its sound.')], O / 'gemini.md', show)
c = asked(['codex', 'exec', '--skip-git-repo-check', '-s', 'read-only', '-C', str(show), *[x for f in sorted(show.glob('sheet_*.jpg')) for x in ('-i', str(f))], '--', Q.format(what='sheet_*.jpg (three pictures of every shot, with times)', how='You cannot hear the film: judge rules 44 to 48 from the list of sounds and say "list" as time.')], O / 'codex.md', show)
def table(t):                                                              # NUMBER | SCORE | time | proof, also with a list number in front, or NUMBER. SCORE | time | proof
    out = {}
    for l in t.splitlines():
        m = re.match(r'\W*(\d{1,2})\W*\|\s*\**([012])\**\s*\|(.*)', l) or re.match(r'\W*\d{1,2}[.)]\s+(\d{1,2})\W*\|\s*\**([012])\**\s*\|(.*\|.*)', l) or re.match(r'\W*(\d{1,2})[.)]\**\s+\**([012])\**\s*\|(?!\s*\d+\s*\|.*\|)(.*)', l)
        n = int(m[1]) if m else 0; front = re.match(r'\W*(\d{1,2})[.)]\s+\d', l)
        if n in out and front and int(front[1]) not in out: n = int(front[1])       # "47. 1 | 2 | ...": the list number is right, the rule number a slip
        if 1 <= n <= 50: out[n] = int(m[2]), m[3].strip()
    return out
end = time.time() + 900; got = {}
for n, p in (('gemini', a), ('codex', c)):
    if p:
        try: p.wait(max(1, end - time.time()))
        except subprocess.TimeoutExpired: p.kill(); print(n, 'took too long')
        t = table((O / f'{n}.md').read_text(encoding='utf-8', errors='replace'))
        if t: got[n] = t
        else: print(f'{n} gave no scores (exit code {p.poll()}), see {O / n}.md and .md.log')
shutil.rmtree(away, ignore_errors=True)
rules = {int(m[1]): m[2] for m in re.finditer(r'^(\d+)\. (.*)$', (ROOT / 'docs/rating_rules.md').read_text(encoding='utf-8').split('\n## How a round')[0], re.M)}; names = list(got)
out = ['| Rule | ' + ' | '.join(names) + ' |', '|---|' + '---|' * len(names)] + [f'| {n}. {r} | ' + ' | '.join(f'**{got[k][n][0]}** {got[k][n][1].replace("|", "/")}' if n in got[k] else '-' for k in names) + ' |' for n, r in rules.items()]
sums = {k: (sum(v[0] for v in got[k].values()), len(got[k])) for k in names}; (O / 'table.md').write_text('\n'.join(out), encoding='utf-8')
log = R / 'scores.json'; new = {k: s for k, (s, n) in sums.items() if n == 50}
try: old = json.loads(log.read_text(encoding='utf-8')) if log.exists() else {}
except ValueError: log.replace(R / 'scores.broken.json'); old = {}; print('scores.json was broken, it is now scores.broken.json')
if new: old[O.name] = new; log.write_text(json.dumps(old, indent=1), encoding='utf-8')
print(O); [print(f'{k}: {s} of 100' + ('' if n == 50 else f' (only {n} rules answered)')) for k, (s, n) in sums.items()]
for k in names:
    m = re.search(r'KNOWN\b(.*)', (O / f'{k}.md').read_text(encoding='utf-8', errors='replace'), re.S)
    if known and m: print(f'old faults, {k}:'); [print('  ' + l.strip()) for l in m[1].splitlines() if re.match(r'\W*\d+\W', l)]
if len(names) == 2: print('lost points with both:'); [print(f'  {n}. {r}') for n, r in rules.items() if all(got[k].get(n, (2,))[0] < 2 for k in names)]
if (a or c) and not got: raise SystemExit('error: no reviewer gave scores')
