"""Notes of the user on a picture or a moment. The page writes them, the agent in the terminal reads and answers them."""
import secrets
from .core import FileLock, StudioError, now, read_json, write_json
from .project import TEXT

STATUS = ('draft', 'open', 'working', 'answered', 'closed')   # draft = not sent yet, answered = the agent is done, closed = the user is happy


def listen(p, on=True):
    """'./studio wait' says every two seconds that somebody is there."""
    f = p.meta / 'listening'
    if on:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.touch()
    else:
        f.unlink(missing_ok=True)


def listening(p):
    try:
        return now() - (p.meta / 'listening').stat().st_mtime < 8
    except OSError:
        return False


def path(p):
    return p.dir / 'feedback.json'


def notes(p):
    return read_json(path(p), []) or []


def change(p, fn):
    with FileLock(p.meta / 'feedback.lock'):
        items = notes(p)
        out = fn(items)
        write_json(path(p), items)
        return out


def add(p, step, text, result=None, frame=None, x=None, y=None):
    text = str(text or '').strip()
    if not text or len(text) > 4000:
        raise StudioError('Write a note first (up to 4000 letters).')
    if step not in TEXT:
        raise StudioError('unknown step')
    if frame is not None and (isinstance(frame, bool) or not isinstance(frame, int) or frame < 0):
        raise StudioError('bad frame number')
    pin = [round(min(1, max(0, float(v))), 4) for v in (x, y)] if x is not None and y is not None else None
    r = p.result(result) if result else None
    if result and (not r or r['step'] != step):
        raise StudioError('This result no longer exists.')
    item = dict(id=secrets.token_hex(3), step=step, text=text, result=result, version=r.get('version') if r else p.head(), frame=frame, pin=pin, status='draft', made=now(), replies=[])
    if r and frame is not None and r.get('shots'):
        item['shot'] = next((s['name'] for s in r['shots'] if s['first'] <= frame <= s['last']), None)
    change(p, lambda items: items.append(item))
    return item


def _find(items, id):
    for i in items:
        if i['id'] == id:
            return i
    raise StudioError(f'there is no note {id}')


def set_status(p, id, status):
    if status not in STATUS:
        raise StudioError('unknown status')
    change(p, lambda items: _find(items, id).update(status=status, changed=now()))


def remove(p, id):
    change(p, lambda items: items.remove(_find(items, id)))


def send(p):
    """Hand all unsent notes to the agent."""
    def go(items):
        new = [i for i in items if i['status'] == 'draft']
        for i in new:
            i.update(status='open', sent=now())
        return len(new)
    n = change(p, go)
    if not n:
        raise StudioError('There are no new notes to send.')
    return n


def reply(p, id, text, status='answered', who='agent'):
    def go(items):
        i = _find(items, id)
        i['replies'].append(dict(who=who, text=str(text).strip()[:4000], made=now(), version=p.head()))
        i.update(status=status, changed=now())
    change(p, go)
