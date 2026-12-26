"""acyclic alternatives per current value by bit size, from a pickled universe (scored_0857, record before 22 Dec)"""
import sys, json, pickle, collections
sys.path.insert(0, '/home/user/classy/elf/research/round19/moves/scripts')
from dag import load_puzzles, defs_of, gc, users_of, desc
P = load_puzzles(); pid = 'scored_0857'
for l in open('/home/user/classy/elf/research/round19/moves/runs/events.jsonl'):
    e = json.loads(l)
    if e['pid'] == pid and e['date'] >= '2026-12-22' and e['old']['len'] - e['new']['len'] >= 3: break
p = P[pid]; S = set(p['sv']); T = set(p['targets'])
D, order = defs_of(e['old']['prog'], p['sv'], p['nreg']); D = gc(D, p['targets'], S)
rec = pickle.load(open('runs/uni_0857.pkl', 'rb')); U = users_of(D)
B = collections.defaultdict(collections.Counter)
def cost(x, bad, depth=0):
    """fresh instructions needed for operand x without touching bad; None if impossible"""
    if x in S: return 0
    if x in D: return None if x in bad else 0
    if depth >= 2: return None
    best = None
    for r in rec.get(x, ()):
        cs = [cost(y, bad, depth + 1) for y in r[1:]]
        if None in cs: continue
        c = 1 + sum(cs)
        if best is None or c < best: best = c
    return best
for v in D:
    bad = desc(U, v) | {v}
    b = min(v.bit_length() // 10 * 10, 50); c = B[b]; c['n'] += 1; c['targets'] += v in T
    k = collections.Counter()
    for r in rec[v]:
        if tuple(D[v]) == r: continue
        cs = [cost(x, bad) for x in r[1:]]
        if None in cs: continue
        k[sum(cs)] += 1
    for f in (0, 1, 2): c['alt%d' % f] += k[f]; c['has%d' % f] += k[f] > 0
    c['none'] += (k[0] + k[1] + k[2]) == 0
print('bits | values | targets | acyclic alt recipes with 0 / 1 / 2 fresh values | values having one: 0f / 1f / 2f | values with none')
for b in sorted(B):
    c = B[b]; print('%d-%d | %d | %d | %d / %d / %d | %d / %d / %d | %d' % (b, b + 9, c['n'], c['targets'], c['alt0'], c['alt1'], c['alt2'], c['has0'], c['has1'], c['has2'], c['none']))
