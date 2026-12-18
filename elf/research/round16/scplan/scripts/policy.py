"""Adaptive pass policy, simulated on round 1 (in sample) and on fleongg's seeds_at_40pct.csv (out of sample).
Units: T = 1 cooling. Standard pass = 8 x 0.4 + 2 x 0.6 = 4.4 T. python3 -I policy.py"""
import json, os, random, csv, itertools
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
R = json.load(open(os.path.join(H, '../data/round1_rows.json')))
F = []
for r in csv.DictReader(open(os.path.join(ROOT, 'research/round15/jump/dl/ds_fleongg_v2/x/experiments/seeds_at_40pct.csv'))):
    a = sorted(int(x) for x in r['best_length_of_8_seeds_at_40pct'].split())
    F.append({'a': a, 'rec': int(r['record']), 'gain': max(0, int(r['record']) - int(r['final_best'])), 'cutgain': max(0, int(r['record']) - a[0])})
for r in R: r['cutgain'] = max(0, -r['amin'])
def sim(rows, gate, keep, n=300):
    """gate(first 4 sorted, rec) -> continue?; keep(all 8 sorted, rec) -> number of seeds resumed (0, 1, 2).
    Gain: full pass gain if 2 resumed; with 1 resumed the gain is kept unless it was owed to the second seed (round 1: known);
    with 0 resumed the gain at the cut."""
    random.seed(3); cpu = gain = 0.0
    for r in rows:
        a = [x - r['rec'] for x in r['a']]
        for _ in range(n):
            f = sorted(random.sample(a, 4))
            if not gate(f):
                cpu += 1.6; gain += max(0, -f[0]) if False else 0; continue
            k = keep(sorted(a)); cpu += 3.2 + 0.6 * k
            if k == 2: gain += r['gain']
            elif k == 1: gain += r['gain'] - r.get('second_owed', 0)
            else: gain += r['cutgain']
    # (with 1 of 2 resumed by the seed-level rule the resumed one is the best-at-cut seed)
    return cpu / n, gain / n
for r in R:
    b = r['b']; r['second_owed'] = max(0, min(r['rec'], b[0], r['a'][0]) - b[1]) if r['reheat'] is None or True else 0
G = {'none': lambda f: True, 'spread<=1 or best>=+4': lambda f: f[3] - f[0] > 1 and f[0] < 4, 'spread==0 or best>=+5': lambda f: f[3] > f[0] and f[0] < 5,
     'best>=+5': lambda f: f[0] < 5, 'best>=+4': lambda f: f[0] < 4,
     'best>=+4 or all equal >= rec': lambda f: f[0] < 4 and not (f[3] == f[0] and f[0] >= 0)}
K = {'2 always': lambda a: 2, '1 always': lambda a: 1, '2 if best<=+1 else 1 if best<=+4 else 0': lambda a: 2 if a[0] <= 1 else 1 if a[0] <= 4 else 0,
     '2 if best<=+2 else 0': lambda a: 2 if a[0] <= 2 else 0, '1 if best<=+2 else 0': lambda a: 1 if a[0] <= 2 else 0,
     'top-2 seeds with cut <= +2': lambda a: sum(x <= 2 for x in a[:2])}
for name, rows in (('round 1 (45 puzzles, in sample)', R), ('round 1, ipt >= 4.35 (34)', [r for r in R if r['ipt'] >= 4.35]), ('fleongg seeds_at_40pct (40 puzzles, out of sample; second-seed share unknown, taken as 0)', F)):
    b = sim(rows, G['none'], K['2 always'])
    print(name, ': standard pass %.1f T per puzzle, gain %.2f per puzzle' % (b[0] / len(rows), b[1] / len(rows)))
    for g in G:
        for k in K:
            c, x = sim(rows, G[g], K[k])
            print('   gate %-24s resume %-42s cost %.2f T  cpu x%.2f  gain x%.2f  gain per CPU x%.2f' % (g, k, c / len(rows), c / b[0], x / b[1], (x / c) / (b[1] / b[0])))
