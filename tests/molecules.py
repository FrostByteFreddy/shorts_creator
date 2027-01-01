"""python3 tests/molecules.py   are the molecules of kit/micro.js the real ones? Same atoms, same connections as the official formulas (PubChem, without hydrogen). Needs node"""
import re, subprocess, sys
from collections import Counter
from pathlib import Path
REAL = dict(imatinib='CC1=C(C=C(C=C1)NC(=O)C2=CC=C(C=C2)CN3CCN(CC3)C)NC4=NC=CC(=N4)C5=CN=CC=C5', nilotinib='CC1=C(C=C(C=C1)C(=O)NC2=CC(=CC(=C2)C(F)(F)F)N3C=C(N=C3)C)NC4=NC=CC(=N4)C5=CN=CC=C5', dasatinib='CC1=C(C(=CC=C1)Cl)NC(=O)C2=CN=C(S2)NC3=CC(=NC(=N3)C)N4CCN(CC4)CCO', bosutinib='CN1CCN(CC1)CCCOC2=C(C=C3C(=C2)N=CC(=C3NC4=CC(=C(C=C4Cl)Cl)OC)C#N)OC', asciminib='C1CN(CC1O)C2=C(C=C(C=N2)C(=O)NC3=CC=C(C=C3)OC(F)(F)Cl)C4=CC=NN4', atp='C1=NC(=C2C(=N1)N(C=N2)C3C(C(C(O3)COP(=O)(O)OP(=O)(O)OP(=O)(O)O)O)O)N')
def smiles(s):
    A, B, stack, last, ring = [], [], [], None, {}
    for q in re.findall(r'Cl|[CNOSPF]|\d|[()=#]', s):
        if q == '(': stack.append(last)
        elif q == ')': last = stack.pop()
        elif q.isdigit():
            if q in ring: B.append((ring.pop(q), last))
            else: ring[q] = last
        elif q not in '=#':
            A.append('X' if q == 'Cl' else q)
            if last is not None: B.append((last, len(A) - 1))
            last = len(A) - 1
    return A, B
def mark(A, B):
    """Each atom is described by its neighbours, their neighbours and so on"""
    near = {i: [] for i in range(len(A))}; [(near[i].append(j), near[j].append(i)) for i, j in B]; c = list(A)
    for _ in range(12): c = [str(hash((c[i], tuple(sorted(c[j] for j in near[i]))))) for i in range(len(A))]
    return Counter(c)
s = (Path(__file__).parent.parent / 'kit/micro.js').read_text(encoding='utf-8')
def part(name):
    i = s.index(name); k = s.index('{', i); d = 0
    while True:
        d += (s[k] == '{') - (s[k] == '}'); k += 1
        if not d: return s[i:k]
js = 'const {sin,cos,PI,round,max,min,abs,sqrt}=Math,rad=a=>a*PI/180;' + '\n'.join(part(n) for n in ['class Mol', *(f'function {n}(' for n in REAL)]) + f'\nconsole.log(JSON.stringify([{",".join(n + "()" for n in REAL)}]))'
import json; got = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout); bad = 0
for (n, f), m in zip(REAL.items(), got):
    A, B = [a[2] for a in m['a']], m['b']; RA, RB = smiles(f); ok = mark(A, B) == mark(RA, RB); bad += not ok; print('ok ' if ok else 'BAD', n, dict(Counter(A)), '' if ok else f'should be {dict(Counter(RA))}, bonds {len(B)} of {len(RB)}')
sys.exit(bad > 0)
