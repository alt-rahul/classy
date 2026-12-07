# Inventory of random-like puzzles with frontier length >= 200: lengths of older store / public versions (read-only)
import sys, pickle, json, datetime
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P, store, cls, FAM, check
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
H = pickle.load(open(S + 'hist.pkl', 'rb'))
st = store('work')
old = {'s20': store('531da57'), 's28': store('1d32806')}
C = sorted(k for k in st if k in P and cls(k) == 'rand' and len(st[k]['prog']) >= 200)
print('candidates', len(C), 'instr', sum(len(st[k]['prog']) for k in C))
vers = [('s20', None)] + [('h%d' % i, H[i]) for i in range(0, 12)] + [('s28', None)]
rows = []
for k in C:
    L = len(st[k]['prog']); r = {'k': k, 'L': L, 'bits': max(P[k].targets).bit_length(), 'T': len(P[k].targets), 'fam': FAM.get(k)}
    for name, h in vers:
        if h is None: q = old[name].get(k, {}).get('prog')
        else: q = h[2].get(k)
        r[name] = len(q) if isinstance(q, list) else None
    rows.append(r)
json.dump(rows, open('inventory.json', 'w'))
for i in range(12): print('h%d' % i, H[i][0], datetime.datetime.fromtimestamp(H[i][1], datetime.UTC).strftime('%m-%d %H:%M'))
import collections
for name, _ in vers:
    d = [r[name] - r['L'] for r in rows if r[name]]
    print(name, 'n', len(d), 'slack sum', sum(d), 'in 5..25:', sum(1 for x in d if 5 <= x <= 25), 'median', sorted(d)[len(d)//2] if d else None)
