"""python3 scripts/ph_get.py kind:id:res ...   Poly Haven files into assets/polyhaven/ID, size and md5 checked, skips finished ones. kind = blend (model/texture) or hdri"""
import json,os,sys,hashlib,urllib.request as u
from concurrent.futures import ThreadPoolExecutor as P
H={'User-Agent':'Mozilla/5.0'}; R='assets/polyhaven'; J=[]
for a in sys.argv[1:]:
    k,i,r=a.split(':'); d=json.load(u.urlopen(u.Request('https://api.polyhaven.com/files/'+i,headers=H),timeout=60))
    if k=='hdri': e=d['hdri'][r]; e=e.get('exr') or e['hdr']; J.append((f'{R}/{i}/{os.path.basename(e["url"])}',e))
    else:
        b=d['blend'][r]['blend']; J.append((f'{R}/{i}/{os.path.basename(b["url"])}',b))
        for n,e in b.get('include',{}).items():
            assert not n.startswith('/') and '..' not in n; J.append((f'{R}/{i}/{n}',e))
def md(p): h=hashlib.md5(); f=open(p,'rb'); [h.update(c) for c in iter(lambda:f.read(1<<20),b'')]; return h.hexdigest()
def get(j):
    p,e=j; os.makedirs(os.path.dirname(p),exist_ok=True)
    for t in range(4):
        if os.path.exists(p) and os.path.getsize(p)==e['size'] and md(p)==e['md5']: return 1
        try:
            assert e['url'].startswith('https://dl.polyhaven.org/'),e['url']
            with u.urlopen(u.Request(e['url'],headers=H),timeout=60) as s,open(p+'.part','wb') as f:
                for c in iter(lambda:s.read(1<<20),b''): f.write(c)
            os.replace(p+'.part',p)
        except Exception as x: print('retry',p,x,flush=True)
    print('FAILED',p); return 0
with P(6) as x: ok=sum(x.map(get,J))
print('files',ok,'of',len(J),round(sum(e['size'] for _,e in J)/1e6),'MB'); sys.exit(ok!=len(J))
