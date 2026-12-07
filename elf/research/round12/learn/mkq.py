# pairs.pkl -> Q records for tw_learn --feat ; also meta (one line per record)
import sys, pickle, json
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P
prs = pickle.load(open('data/pairs.pkl', 'rb'))
meta = []
with open('data/pairs.q', 'w') as f:
    for e in prs:
        p = P[e['pid']]; O = sorted(e['O']); N = sorted(e['N'])
        f.write('Q %s %d %s %d %s %d %d %d %s %d %s\n' % (p.id, len(p.sv), ' '.join(map(str, p.sv)), len(p.targets), ' '.join(map(str, p.targets)), p.limit if hasattr(p, 'limit') else p.L, p.nreg, len(O), ' '.join(map(str, O)), len(N), ' '.join(map(str, N))))
        meta.append(dict(pid=e['pid'], cls=e['cls'], src=e['src'], lo=len(O), ln=len(N), add=len(e['N'] - e['O'])))
json.dump(meta, open('data/pairs.meta.json', 'w'))
