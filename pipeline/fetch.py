"""Real material for a video, free, without account or subscription. Everything lands in videos/ID/material/, source and licence in material/sources.json and credits.txt.
./studio find VIDEO photo "WORDS"            photos and documents (Wikimedia Commons): list with licence + one sheet of small pictures, material/.find/sheet.jpg
./studio find VIDEO audio "WORDS"            recordings: old radio, speeches, NASA (Wikimedia Commons)
./studio get VIDEO photo NAME NUMBER         number from the last list -> material/NAME.jpg, at most 2400 pixels wide
./studio get VIDEO audio NAME NUMBER         -> material/NAME.wav, for "voices" see docs/material.md
./studio get VIDEO map NAME LAT LON KM       water, canals, coast, roads and places around a point (OpenStreetMap) -> material/NAME.js
./studio get VIDEO world NAME W S E N        land, states and countries in a frame of degrees (Natural Earth) -> material/NAME.js
./studio get VIDEO satellite NAME LAT LON KM the ground from above (USGS for the USA, else NASA, coarse) -> material/NAME.jpg + the corners in NAME.js
Only public domain, CC0, CC BY and CC BY-SA are listed. CC BY-SA binds: the whole film may have to carry the same licence, so they stand last."""
import html, http.client, json, math, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; UA = {'User-Agent': 'shorts-studio/1.0 (local video tool)'}; MOST = 400e6   # bytes of one file

def load(url, data=None, tries=3, wait=45):
    if not str(url).startswith('https://'): raise SystemExit(f'error: not a web address: {str(url)[:80]}')    # addresses come from answers, file:// would read this PC
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=UA), timeout=wait) as r: b = r.read(int(MOST) + 1)
            if len(b) > MOST: raise SystemExit(f'error: the file is bigger than {MOST / 1e6:.0f} MB')
            return b
        except urllib.error.HTTPError as e:
            if e.code not in (429, 502, 503, 504) or n == tries - 1: raise SystemExit(f'error: {urllib.parse.urlparse(url).netloc} answers {e.code}')
            late = e.headers.get('Retry-After') or ''; time.sleep(min(30, int(late) if late.isdecimal() and int(late) else 4 * (n + 1)))    # may also be a date
        except (OSError, http.client.HTTPException) as e:
            if n == tries - 1: raise SystemExit(f'error: {urllib.parse.urlparse(url).netloc} cannot be reached: {e}')
            time.sleep(2)
def answer(b, who):
    try: r = json.loads(b)
    except ValueError: r = None
    if not isinstance(r, dict): raise SystemExit(f'error: {who} sent something broken, try again later')
    return r
def picture(b):
    from PIL import Image
    try: return Image.open(BytesIO(b)).convert('RGB')
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError): raise SystemExit('error: what came is not a picture, or a broken one')
def number(s, low, high, what):
    try: v = float(s)
    except ValueError: v = math.nan
    if not low <= v <= high: raise SystemExit(f'error: {what} must be a number from {low:g} to {high:g}, not {s}')
    return v
def note(d, file, **q):                                                    # where it comes from, for credits.txt and for facts.md
    f = d / 'material/sources.json'; all = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}; row = lambda k, v: f'{k}: {v["title"]}, {v.get("by") or "author not named"}, {v["licence"]}, {v["source"]}'; ours = {row(k, v) for k, v in all.items()}; all[file] = q; f.write_text(json.dumps(all, indent=1, ensure_ascii=False, sort_keys=True), encoding='utf-8')
    c = d / 'credits.txt'; old = c.read_text(encoding='utf-8') if c.exists() else ''; begin = '--- material (written by ./studio get) ---'
    own, _, rest = old.partition(begin); rest = '\n'.join(l for l in rest.splitlines() if l not in ours).strip(); own = '\n\n'.join(x for x in (own.rstrip(), rest) if x)    # lines somebody added below ours stay
    c.write_text((own + '\n\n' if own else '') + begin + '\n' + '\n'.join(row(k, v) for k, v in sorted(all.items())) + '\n', encoding='utf-8')
plain = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', str(s or '')))).strip()
def free(s):                                                               # 0 best .. 2, None = not free enough
    s = s.lower(); w = set(re.findall('[a-z0-9]+', s))                     # whole words: "Sampling" is not SA, "accorded" is not CC
    if w & {'nc', 'nd', 'non', 'noncommercial', 'noderivs', 'noderivatives', 'sampling'}: return None
    return 0 if 'public domain' in s or w & {'cc0', 'pd', 'pdm'} or 'no restrictions' in s else None if 'cc' not in w else 2 if 'sa' in w else 1 if 'by' in w else None

def find(d, kind, words):
    q = dict(action='query', format='json', generator='search', gsrnamespace=6, gsrlimit=40, gsrsearch=words + (' filetype:audio' if kind == 'audio' else ' filetype:bitmap'), prop='imageinfo', iiprop='size|url|extmetadata', iiurlwidth=420, iiextmetadatafilter='LicenseShortName|Artist|ImageDescription|DateTimeOriginal')
    for n in range(6):                                                     # the search of Wikimedia is often "too busy"
        r = answer(load('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(q)), 'Wikimedia'); got = []
        if 'error' not in r: break
        time.sleep(3 + 2 * n)
    else: raise SystemExit('error: Wikimedia: ' + r['error'].get('info', '')[:120])
    for p in sorted(r.get('query', {}).get('pages', {}).values(), key=lambda p: p.get('index', 0)):
        i = (p.get('imageinfo') or [{}])[0]; m = {k: plain(v.get('value')) for k, v in (i.get('extmetadata') or {}).items()}; f = free(m.get('LicenseShortName', ''))
        if f is None or not i.get('url') or kind == 'photo' and ((i.get('width') or 0) < 600 or not i.get('thumburl')): continue
        got.append(dict(title=plain(p['title'][5:]), licence=m['LicenseShortName'], by=m.get('Artist', '')[:80], when=m.get('DateTimeOriginal', '')[:40], about=m.get('ImageDescription', '')[:160], url=i['url'], page=i.get('descriptionurl') or i['url'], w=i.get('width'), h=i.get('height'), small=i.get('thumburl'), rank=f))
    got.sort(key=lambda g: g['rank'] == 2); box = d / 'material/.find'; box.mkdir(parents=True, exist_ok=True); (box / f'{kind}.json').write_text(json.dumps(got, indent=1, ensure_ascii=False), encoding='utf-8')
    for n, g in enumerate(got, 1): print(f'{n:3} {g["licence"]:14} {g["w"] or ""}x{g["h"] or ""}  {g["title"][:90]}  {g["when"]}')
    if not got: print('nothing free found. Other words? Short ones work best')
    if kind == 'photo' and got:
        from PIL import Image, ImageDraw
        N, H = 300, 230; sheet = Image.new('RGB', (N * 6, H * -(-len(got) // 6)), '#1b1b1b'); pen = ImageDraw.Draw(sheet)
        def small(g):                                                      # one that fails leaves its place empty
            try: return picture(load(g['small']))
            except SystemExit: return Image.new('RGB', (N, H), '#333')
        with ThreadPoolExecutor(3) as ex: pics = list(ex.map(small, got))
        for n, im in enumerate(pics):
            im.thumbnail((N - 8, H - 24)); x, y = n % 6 * N, n // 6 * H; sheet.paste(im, (x + 4, y + 18)); pen.text((x + 6, y + 3), f'{n + 1}  {got[n]["licence"]}', fill='#ffcc33')
        sheet.save(box / 'sheet.jpg', quality=85); print('look at', box / 'sheet.jpg')

def picked(d, kind, n):
    f = d / f'material/.find/{kind}.json'
    if not f.exists(): raise SystemExit(f'error: first ./studio find {d.name} {kind} "WORDS"')
    got = json.loads(f.read_text(encoding='utf-8'))
    if not got: raise SystemExit('error: the last search found nothing')
    if not n.isdecimal() or not 1 <= int(n) <= len(got): raise SystemExit(f'error: the list has the numbers 1 to {len(got)}')
    return got[int(n) - 1]
def photo(d, name, n):
    g = picked(d, 'photo', n); u = g['url'] if g['w'] <= 2400 else re.sub(r'(/|-)\d+px-([^/]*)$', r'\g<1>1920px-\2', g['small']); im = picture(load(u)); im.thumbnail((2400, 2400)); im.save(d / f'material/{name}.jpg', quality=90)
    note(d, f'{name}.jpg', title=g['title'], by=g['by'], licence=g['licence'], source=g['page'], when=g['when'], about=g['about']); print(f'material/{name}.jpg', im.size)
def audio(d, name, n):
    g = picked(d, 'audio', n); raw = d / 'material/.find/raw'; raw.write_bytes(load(g['url'], wait=90))
    try: subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(raw), '-ac', '1', '-ar', '48000', str(d / f'material/{name}.wav')], check=True)
    except (OSError, subprocess.CalledProcessError) as e: raise SystemExit(f'error: ffmpeg could not read the recording: {e}')
    finally: raw.unlink()
    note(d, f'{name}.wav', title=g['title'], by=g['by'], licence=g['licence'], source=g['page'], when=g['when'], about=g['about']); print(f'material/{name}.wav')

def simple(p, tol):                                                        # fewer points, same shape (Douglas-Peucker)
    if len(p) < 3: return p
    keep, todo = {0, len(p) - 1}, [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop(); (x0, y0), (x1, y1) = p[a], p[b]; l = math.hypot(x1 - x0, y1 - y0); best, at = 0, None
        for i in range(a + 1, b):
            x, y = p[i]; e = abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / l if l > 1e-12 else math.hypot(x - x0, y - y0)
            if e > best: best, at = e, i
        if best > tol: keep.add(at); todo += [(a, at), (at, b)]
    return [p[i] for i in sorted(keep)]
def rings(ways):                                                           # pieces of a shore -> closed rings
    ways = [list(w) for w in ways if len(w) > 1]; out = []
    while ways:
        r = ways.pop()
        while r[0] != r[-1]:
            k = next((i for i, w in enumerate(ways) if r[-1] in (w[0], w[-1])), None)
            if k is None: break
            w = ways.pop(k); r += (w if w[0] == r[-1] else w[::-1])[1:]
        out.append(r)
    return out
def write(d, name, what, **q):
    (d / f'material/{name}.js').write_text(f'// {what}. Made by ./studio get, do not change by hand\n' + ''.join(f'export const {k} = {json.dumps(v, ensure_ascii=False, separators=(",", ":"))}\n' for k, v in q.items()), encoding='utf-8'); print(f'material/{name}.js', {k: len(v) for k, v in q.items() if hasattr(v, '__len__')})

def map(d, name, lat, lon, km):                                            # units: kilometres from the point, x east, z north
    lat, lon, km = number(lat, -85, 85, 'LAT'), number(lon, -180, 180, 'LON'), number(km, .05, 500, 'KM'); kx, kz = 111.32 * math.cos(math.radians(lat)), 110.57; r = km; box = f'({lat - r / kz:.5f},{lon - r / kx:.5f},{lat + r / kz:.5f},{lon + r / kx:.5f})'
    big = '' if km > 40 else f'way["natural"="water"]{box};relation["natural"="water"]{box};way["landuse"="reservoir"]{box};'
    ask = f'[out:json][timeout:60];({big}way["waterway"~"^(river|canal)$"]{box};way["natural"="coastline"]{box};way["highway"~"^(motorway|trunk|primary|secondary)$"]{box};node["place"~"^(city|town|village|hamlet|island)$"]{box};);out geom;'
    r = answer(load('https://overpass-api.de/api/interpreter', urllib.parse.urlencode({'data': ask}).encode(), wait=75), 'OpenStreetMap')
    if r.get('remark'): raise SystemExit('error: OpenStreetMap: ' + r['remark'] + '. Try a smaller distance')
    at = lambda g: [round((g['lon'] - lon) * kx, 4), round((g['lat'] - lat) * kz, 4)]; tol = km / 500; water, lines, places = [], [], []
    for e in r.get('elements', []):
        t = e.get('tags', {}); n = t.get('name', '')
        if e['type'] == 'node': places.append([n, *at(e), t['place']]); continue
        if t.get('natural') == 'water' or t.get('landuse') == 'reservoir':
            ways = [[at(g) for g in m['geometry']] for m in e.get('members', []) if m.get('role') != 'inner' and m.get('geometry')] if e['type'] == 'relation' else [[at(g) for g in e['geometry']]]
            inner = rings([[at(g) for g in m['geometry']] for m in e.get('members', []) if m.get('role') == 'inner' and m.get('geometry')])
            for w in rings(ways):
                size = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(w, w[1:]))) / 2
                if size > (km / 150) ** 2: water.append(dict(name=n, size=round(size, 3), shore=simple(w, tol), islands=[simple(i, tol) for i in inner if abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(i, i[1:]))) / 2 > (km / 100) ** 2]))
        else: lines.append(dict(name=n, kind=t.get('waterway') or ('coast' if t.get('natural') else 'road'), path=simple([at(g) for g in e['geometry']], tol)))
    water.sort(key=lambda w: -w['size']); write(d, name, f'{km:g} km around {lat}, {lon}. Units km, x east, z north. Map data (c) OpenStreetMap contributors, ODbL', water=water, lines=lines, places=places)
    note(d, f'{name}.js', title=f'Map data around {lat}, {lon}', by='(c) OpenStreetMap contributors', licence='ODbL', source='https://www.openstreetmap.org/copyright')
def world(d, name, w, s, e, n):                                            # units: kilometres from the middle of the frame, flat (equirectangular), good up to the size of a continent
    w, s, e, n = number(w, -180, 180, 'W'), number(s, -90, 90, 'S'), number(e, -180, 180, 'E'), number(n, -90, 90, 'N')
    if w >= e or s >= n: raise SystemExit('error: the frame is W S E N, west before east and south before north')
    own = ROOT / 'assets/maps'; own.mkdir(parents=True, exist_ok=True); big = max(e - w, n - s); out = {}; lon, lat = (w + e) / 2, (s + n) / 2; kx, kz = 111.32 * math.cos(math.radians(lat)), 110.57
    for key, f in dict(land='ne_10m_land' if big < 40 else 'ne_50m_land', countries='ne_50m_admin_0_countries', states='ne_50m_admin_1_states_provinces').items():
        file = own / f'{f}.geojson'
        if not file.exists():                                              # kept for all videos, so never keep a broken one
            print('loading', f); b = load(f'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/{f}.geojson', wait=120)
            if 'features' not in answer(b, 'Natural Earth'): raise SystemExit('error: Natural Earth sent something else than a map')
            part = own / f'{f}.part'; part.write_bytes(b); part.replace(file)
        got = []; P = 3
        for q in json.loads(file.read_text(encoding='utf-8'))['features']:
            g = q['geometry']; p = {k.lower(): v for k, v in q['properties'].items()}
            for poly in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]):
                ring = poly[0]; xs, zs = [c[0] for c in ring], [c[1] for c in ring]
                if max(xs) < w - P or min(xs) > e + P or max(zs) < s - P or min(zs) > n + P: continue
                near = [[min(max(c[0], w - P * 3), e + P * 3), min(max(c[1], s - P * 3), n + P * 3)] for c in ring]; path = simple([[round((x - lon) * kx, 2), round((z - lat) * kz, 2)] for x, z in near], big * 111 / 2500)
                if len(path) > 3: got.append(dict(name=p.get('name') or '', shore=path))
        out[key] = got
    write(d, name, f'frame {w} {s} {e} {n}, units km from {lat}, {lon}. Natural Earth, public domain', middle=[lat, lon], **out); note(d, f'{name}.js', title='Land, states, countries', by='Natural Earth', licence='public domain', source='https://www.naturalearthdata.com')
def satellite(d, name, lat, lon, km):
    from PIL import Image
    lat, lon, km = number(lat, -85, 85, 'LAT'), number(lon, -180, 180, 'LON'), number(km, .05, 10000, 'KM')
    if abs(lat) + km * .5625 / 110.57 >= 85 or abs(lon) + km / 111.32 / math.cos(math.radians(lat)) >= 180: raise SystemExit('error: the frame goes over the edge of the map, try a smaller distance')
    usa = 18 < lat < 72 and -180 < lon < -65; wide = 2 * km; z = min(16 if usa else 8, int(math.log2(40075 * math.cos(math.radians(lat)) / wide * 1920 / 256)) + 1)
    px = lambda la, lo: ((lo + 180) / 360 * 2 ** z * 256, (1 - math.asinh(math.tan(math.radians(la))) / math.pi) / 2 * 2 ** z * 256); kx, kz = 111.32 * math.cos(math.radians(lat)), 110.57; x0, y0 = px(lat + km * .5625 / kz, lon - km / kx); x1, y1 = px(lat - km * .5625 / kz, lon + km / kx)
    T = [(x, y) for x in range(int(x0 // 256), int(x1 // 256) + 1) for y in range(int(y0 // 256), int(y1 // 256) + 1)]
    if len(T) > 160: raise SystemExit('error: too many tiles')
    url = (lambda x, y: f'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}') if usa else (lambda x, y: f'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_NextGeneration/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg')
    with ThreadPoolExecutor(6) as ex: pics = list(ex.map(lambda t: load(url(*t)), T))
    X0, Y0 = T[0][0] * 256, min(t[1] for t in T) * 256; im = Image.new('RGB', ((max(t[0] for t in T) + 1) * 256 - X0, (max(t[1] for t in T) + 1) * 256 - Y0))
    for (x, y), b in zip(T, pics): im.paste(picture(b), (x * 256 - X0, y * 256 - Y0))
    im = im.crop((round(x0 - X0), round(y0 - Y0), round(x1 - X0), round(y1 - Y0))); im.thumbnail((2880, 1620)); im.save(d / f'material/{name}.jpg', quality=90); who = ('USGS The National Map, orthoimagery', 'public domain', 'https://basemap.nationalmap.gov') if usa else ('NASA Blue Marble, GIBS', 'public domain', 'https://earthdata.nasa.gov/gibs')
    write(d, name, f'the picture {name}.jpg shows this far around {lat}, {lon}, km', reach=[km, round(km * .5625, 4)]); note(d, f'{name}.jpg', title=f'Ground around {lat}, {lon}', by=who[0], licence=who[1], source=who[2]); print(im.size)

def taken(d, name, kind):                                                  # a map and a satellite picture both write NAME.js
    f = d / f'material/{name}.js'
    if kind in ('map', 'world', 'satellite') and f.exists() and f.read_text(encoding='utf-8').startswith('// the picture') != (kind == 'satellite'): raise SystemExit(f'error: material/{name}.js is already something else, take another name')

if __name__ == '__main__':
    d, what, kind, *rest = Path(sys.argv[1]), *sys.argv[2:]; (d / 'material').mkdir(exist_ok=True)
    try:
        if what == 'find' and kind in ('photo', 'audio') and len(rest) == 1: find(d, kind, rest[0])
        elif what == 'get' and kind in ('photo', 'audio', 'map', 'world', 'satellite') and rest and re.fullmatch(r'[a-z0-9][a-z0-9_]*', rest[0]): taken(d, rest[0], kind); globals()[kind](d, *rest)
        else: raise SystemExit(__doc__)
    except TypeError as e:
        if 'positional' in str(e): raise SystemExit(__doc__)
        raise
