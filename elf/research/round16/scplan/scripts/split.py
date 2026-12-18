"""Rerun decay from 4 / 4 splits of the 8 observed cut values (exact over all 70 splits). python3 -I split.py
Gains are at the 40% cut (the level at which 12 of the 17 round-1 instructions were already there)."""
import json, os, itertools, statistics as S, collections, csv
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
R = json.load(open(os.path.join(H, '../data/round1_rows.json')))
F = []
for r in csv.DictReader(open(os.path.join(ROOT, 'research/round15/jump/dl/ds_fleongg_v2/x/experiments/seeds_at_40pct.csv'))):
    F.append({'a': sorted(int(x) for x in r['best_length_of_8_seeds_at_40pct'].split()), 'rec': int(r['record']), 'k': r['id']})
def study(rows, name):
    first = second = 0.0; sel = collections.defaultdict(lambda: [0.0, 0.0]); n = 0
    for r in rows:
        a = [x - r['rec'] for x in r['a']]
        for idx in itertools.combinations(range(8), 4):
            A = [a[i] for i in idx]; B = [a[i] for i in range(8) if i not in idx]
            g1 = max(0, -min(A)); g2 = max(0, min(0, min(A)) - min(B)); first += g1 / 70; second += g2 / 70
            key = 'A best <= -1' if min(A) < 0 else 'A best = 0' if min(A) == 0 else 'A best +1..+2' if min(A) <= 2 else 'A best +3..+4' if min(A) <= 4 else 'A best +5 and more'
            if max(A) == min(A): key = 'A spread 0'
            sel[key][0] += 1 / 70; sel[key][1] += g2 / 70
    n = len(rows)
    print('%s: %d puzzles. first 4 seeds: %.2f per puzzle; 4 more seeds on the same puzzle: %.2f per puzzle (x%.2f)' % (name, n, first / n, second / n, second / first if first else 0))
    for k in sorted(sel): print('     after %-20s share of puzzles %.2f  gain of 4 more seeds %.2f per puzzle (x%.2f of a first batch)' % (k, sel[k][0] / n, sel[k][1] / sel[k][0], sel[k][1] / sel[k][0] / (first / n)))
study(R, 'round 1, all 45')
study([r for r in R if r['ipt'] >= 4.35], 'round 1, instr per target >= 4.35')
study([r for r in R if r['ipt'] < 4.35], 'round 1, instr per target < 4.35')
study(F, 'fleongg seeds_at_40pct, all 40')
study([r for r in F if r['a'][0] - r['rec'] <= 6], 'fleongg, best seed within 6 of the record')
