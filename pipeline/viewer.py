"""./studio viewer VIDEO [NAME]     does somebody understand the film? A fresh viewer (agy) sees the reviewed round once and answers the questions in videos/ID/quiz.json.
quiz.json: {"questions": [{"q", "a"}]}. a = "NOT SAID" is a trap: the film does not tell it, so an answer means the viewer knows it from elsewhere.
Somebody else (codex) compares with the right answers. -> .studio/reviews/NAME/viewer.json. The same questions in every round, or the numbers cannot be compared."""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path


def lines(t, n):
    """'3 | right | why' -> {3: ('right', 'why')}"""
    out = {}
    for l in t.splitlines():
        m = re.match(r'\W*(\d{1,2})\W*\|\s*(.*)', l)
        if m and 1 <= int(m[1]) <= n: out[int(m[1])] = [x.strip(' *') for x in m[2].split('|')]
    return out


def count(quiz, marks):
    """-> right answers, real questions, traps somebody fell into"""
    real = [i for i, q in enumerate(quiz, 1) if q['a'] != 'NOT SAID']; ok = lambda i: marks.get(i, [''])[0].lower() == 'right'
    return sum(map(ok, real)), len(real), sum(not ok(i) for i in range(1, len(quiz) + 1) if i not in real)


def ask(cmd, where, limit):
    try: return subprocess.run(cmd, cwd=where, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=limit).stdout
    except subprocess.TimeoutExpired: raise SystemExit(f'error: {cmd[0]} took too long')


def main(d, name=None):
    D = Path(d).resolve(); R = D / '.studio/reviews'
    if not (D / 'quiz.json').is_file(): raise SystemExit('error: quiz.json is missing, see pipeline/viewer.py')
    quiz = json.loads((D / 'quiz.json').read_text(encoding='utf-8'))['questions']
    done = sorted((p.parent.parent for p in R.glob('*/see/film.mp4')), key=lambda p: (p / 'see/film.mp4').stat().st_mtime)
    O = R / name if name and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', name) else done[-1] if done and not name else None
    if not O or not (O / 'see/film.mp4').is_file(): raise SystemExit('error: no reviewed round of that name. First: ./studio review')
    for t in ('agy', 'codex'):
        if not shutil.which(t): raise SystemExit(f'error: {t} is not installed')
    with tempfile.TemporaryDirectory(prefix='viewer_') as tmp:
        shutil.copy(O / 'see/film.mp4', Path(tmp) / 'film.mp4')
        said = lines(ask(['agy', '--mode', 'accept-edits', '--model', 'gemini-helium-high', '--add-dir', tmp, '-p', 'Watch film.mp4 once, from beginning to end, with sound, as somebody who knows nothing about it. Then answer from the film ONLY. What you know from elsewhere is forbidden. If the film does not say it, answer NOT SAID. Change no files. One line per question and nothing else:\nNUMBER | answer in one sentence | time in the film where you learned it\n\n' + '\n'.join(f'{i}. {q["q"]}' for i, q in enumerate(quiz, 1))], tmp, 600), len(quiz))
        if not said: raise SystemExit('error: the viewer gave no usable answer')
        sheet = '\n\n'.join(f'{i}. {q["q"]}\nRIGHT: {q["a"]}\nANSWER: {said.get(i, ["no answer"])[0]}' for i, q in enumerate(quiz, 1))
        marks = lines(ask(['codex', 'exec', '--skip-git-repo-check', '-s', 'read-only', '-C', tmp, 'Mark a test. An answer is right if its meaning contains the main point of RIGHT, other words are fine. Where RIGHT is NOT SAID, only NOT SAID is right. One line per question and nothing else:\nNUMBER | right or wrong | what is missing, at most 12 words\n\n' + sheet], tmp, 300), len(quiz))
    if not marks: raise SystemExit('error: the answers could not be marked')
    good, of, fell = count(quiz, marks)
    (O / 'viewer.json').write_text(json.dumps(dict(right=good, of=of, traps=fell, answers=[dict(q=q['q'], said=said.get(i), mark=marks.get(i)) for i, q in enumerate(quiz, 1)]), indent=1, ensure_ascii=False), encoding='utf-8')
    print(f'{O.name}: {good} of {of} understood' + (f'. Careful: {fell} answers came from elsewhere, not from the film' if fell else ''))
    for i, q in enumerate(quiz, 1):
        if marks.get(i, [''])[0].lower() != 'right': print(f'  {q["q"]}\n     said: {" | ".join(said.get(i, ["nothing"]))}\n     {" | ".join(marks.get(i, [""])[1:])}')


if __name__ == '__main__': main(*sys.argv[1:3])
