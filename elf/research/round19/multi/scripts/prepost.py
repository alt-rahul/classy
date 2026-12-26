"""shared layer before / after the public drop on the five kill-test puzzles"""
import sys, json
sys.path.insert(0, '/home/user/classy/elf/research/round19/moves/scripts')
from dag import load_puzzles, defs_of, gc, users_of
P = load_puzzles(); ids = ['scored_0857', 'scored_0204', 'scored_0494', 'scored_0594', 'scored_0117']
def split(prog, p):
    S = set(p['sv']); D, order = defs_of(prog, p['sv'], p['nreg']); D = gc(D, p['targets'], S); T = set(p['targets'])
    U = users_of(D); order = [v for v in order if v in D]; reach = {}
    for v in reversed(order):
        r = {v} if v in T else set()
        for u in U.get(v, ()): r |= reach[u]
        reach[v] = r
    return D, {v for v in D if len(reach[v]) >= 2}
print('puzzle | old -> new | shared old -> new | private old -> new | old shared kept | new shared values not in old program | of those within 1 op of old pool | bits of new shared (median)')
for l in open('/home/user/classy/elf/research/round19/moves/runs/events.jsonl'):
    e = json.loads(l)
    if e['pid'] in ids and e['date'] >= '2026-12-22' and e['old']['len'] - e['new']['len'] >= 3:
        p = P[e['pid']]; Do, so = split(e['old']['prog'], p); Dn, sn = split(e['new']['prog'], p)
        pool = set(Do) | set(p['sv']); pl = sorted(pool)
        s1 = set()
        for a in pl:
            for b in pl:
                s1.add(a + b); s1.add(a * b)
                if a > b: s1.add(a - b)
                if a > b and a % b == 0: s1.add(a // b)
        newsh = [v for v in sn if v not in Do]
        import statistics
        print(e['pid'], '|', len(Do), '->', len(Dn), '|', len(so), '->', len(sn), '|', len(Do) - len(so), '->', len(Dn) - len(sn), '|', len(so & set(Dn)),
              '|', len(newsh), '|', sum(v in s1 for v in newsh), '|', statistics.median(v.bit_length() for v in newsh) if newsh else '-')
