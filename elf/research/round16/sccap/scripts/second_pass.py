# second_pass.py - rough value of a second 8-seed pass on the round-1 puzzles (bootstrap over the observed seeds).
# Model: a pass draws 8 values at the cut from the puzzle's own 8 observed cut values (with replacement), keeps the best 2
# and adds to each a "B delta" drawn from the pooled (B result - cut value) of all kept seeds of round 1; the pass result
# is the minimum. Gain of a second pass = max(0, bar - result), bar = min(record, round-1 best).
# Caveat: resampling 8 observed values cannot go below the observed minimum at the cut, so the tail is underestimated;
# pooling the B deltas over puzzles ignores that converged puzzles have delta 0.
import json, os, random, sys
D = sys.argv[1]; rng = random.Random(1)
P = []; deltas = []; dz = {}
for fn in sorted(os.listdir(D)):
    if not fn.endswith('stats.json'): continue
    sc = json.load(open(os.path.join(D, fn))).get('slowcool')
    if not sc: continue
    for k, v in sc['puzzles'].items():
        a = [x for x in v['a'].values() if x]
        d = [v['b'][s] - v['a'][s] for s in v['b'] if v['b'][s] and v['a'].get(s)]
        P.append((k, v['record'], v['best'], a, d, fn.split('__')[0])); deltas += d
print('B deltas (B result - value at the cut), n %d: %s' % (len(deltas), {x: deltas.count(x) for x in sorted(set(deltas))}))
first = sum(max(0, rec - best) for k, rec, best, a, d, kn in P)
N = 4000; tot = 0.0; tot8 = 0.0; totA = 0.0
rows = []
for k, rec, best, a, d, kn in P:
    bar = min(rec, best); g = 0.0; gA = 0.0
    own = d if (max(a) - min(a) <= 1) else deltas     # converged puzzles: use their own deltas
    for _ in range(N):
        s = sorted(rng.choice(a) for _ in range(8))
        res = min(s[0] + rng.choice(own), s[1] + rng.choice(own))
        g += max(0, bar - res); gA += max(0, bar - s[0])
    rows.append((g / N, k, rec, best, sorted(a), kn)); tot += g / N; totA += gA / N
print('round 1: %d puzzles, gain %d' % (len(P), first))
print('expected gain of a second full pass on the same %d puzzles: %.1f (cut-only passes, no B phase: %.1f)' % (len(P), tot, totA))
rows.sort(reverse=True)
top = rows[:15]
print('top 15 puzzles by expected second-pass gain hold %.1f of it:' % sum(r[0] for r in top))
for g, k, rec, best, a, kn in top: print('  %.2f %s rec %d best %d cut values %s' % (g, k, rec, best, a))
