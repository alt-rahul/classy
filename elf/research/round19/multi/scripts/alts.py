"""alternatives per current value by bit size, from a pickled universe"""
import sys, json, pickle, collections
sys.path.insert(0, '/home/user/classy/elf/research/round19/moves/scripts')
from dag import load_puzzles, defs_of, gc, users_of
P = load_puzzles(); pid = 'scored_0857'
for l in open('/home/user/classy/elf/research/round19/moves/runs/events.jsonl'):
    e = json.loads(l)
    if e['pid'] == pid and e['date'] >= '2026-12-22' and e['old']['len'] - e['new']['len'] >= 3: break
p = P[pid]; S = set(p['sv']); T = set(p['targets'])
D, order = defs_of(e['old']['prog'], p['sv'], p['nreg']); D = gc(D, p['targets'], S)
rec = pickle.load(open('runs/uni_0857.pkl', 'rb'))
B = collections.defaultdict(lambda: collections.Counter())
for v in D:
    b = min(v.bit_length() // 10 * 10, 50); c = B[b]; c['n'] += 1; c['targets'] += v in T
    k = collections.Counter()
    for r in rec[v]:
        if tuple(D[v]) == r: continue
        nf = sum(1 for x in r[1:] if x not in D and x not in S)
        if nf == 1 and any((x not in D and x not in S) and all(y in D or y in S for rr in rec.get(x, ()) for y in rr[1:]) is False for x in r[1:]): pass
        k[nf] += 1
    # R4 recipes have 1 fresh operand that is itself 2-level: detect
    for r in rec[v]:
        if tuple(D[v]) == r: continue
        for x in r[1:]:
            if x not in D and x not in S and any(y not in D and y not in S for rr in rec.get(x, ()) for y in rr[1:]): k['chain2'] += 1; k[1] -= 1; break
    c['alt0'] += k[0]; c['alt1'] += k[1]; c['alt2'] += k[2] + k['chain2']
    c['has0'] += k[0] > 0; c['has1'] += k[1] > 0; c['has2'] += (k[2] + k['chain2']) > 0; c['none'] += sum(k.values()) == 0
print('bits  n targets | alt recipes: 0 fresh, 1 fresh, 2 fresh (capped 150+150) | values with any: 0f 1f 2f | values with none')
for b in sorted(B):
    c = B[b]; print('%d-%d' % (b, b + 9), c['n'], c['targets'], '|', c['alt0'], c['alt1'], c['alt2'], '|', c['has0'], c['has1'], c['has2'], '|', c['none'])
