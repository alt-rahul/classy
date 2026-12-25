"""Exclusive-cone statistics of store snapshots: are today's programs shorter through shorter private chains or more sharing?"""
import json, sys, os, subprocess, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dag import *
P = load_puzzles()
def stats(store, ids):
    tot = 0; priv = 0; hist = collections.Counter(); bybits = collections.defaultdict(list); nt = 0
    for pid in ids:
        p = P[pid]; S = set(p['sv']); tset = set(p['targets']) - S
        D, _ = defs_of(store[pid]['prog'], p['sv']); D = gc(D, tset, S); U = users_of(D)
        tot += len(D)
        for t in tset:
            C = excl_cone(D, U, t, tset, S); priv += len(C); hist[min(len(C), 10)] += 1; nt += 1
            bybits[t.bit_length() // 10 * 10].append(len(C))
    return tot, priv, nt, hist, bybits
cur = json.load(open(ROOT + '/store/best.json'))
ids = [pid for pid in cur if cur[pid]['len'] >= 100 and len(str(P[pid]['limit'])) >= 13]
print('puzzles', len(ids))
for rev in sys.argv[1:]:
    st = cur if rev == 'cur' else json.loads(subprocess.check_output(['git', '-C', ROOT, 'show', rev + ':elf/store/best.json']))
    tot, priv, nt, hist, bb = stats(st, ids)
    print(rev, 'total', tot, 'targets', nt, 'private', priv, '(%.1f%%)' % (100 * priv / tot), 'shared', tot - priv, 'priv/target %.2f' % (priv / nt), 'shared/target %.2f' % ((tot - priv) / nt))
    print('   cone hist', sorted(hist.items()))
    print('   mean cone by target bits', {b: round(sum(v) / len(v), 2) for b, v in sorted(bb.items())})
