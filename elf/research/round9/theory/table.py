from lib import *
import numpy as np, csv
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
rows = json.load(open('rows.json')); old = json.load(open(S+'best_1d32806.json'))
P = {p.id: p for p in load_puzzles('scored')}
print('sum targets not in starts (trivial LB):', sum(r['n'] for r in rows), ' counting bound sum(bits - log2 n!)/12.17: %.0f' % sum((r['tb'] - math.lgamma(r['n']+1)/math.log(2)) / 12.17 for r in rows), ' total', sum(r['ops'] for r in rows))
def bucket(r):
    d = r['dig']
    if r['fam'] == 'independent': return (r['fam'], r['hard'], d)
    return (r['fam'], r['hard'], 0 if d <= 12 else 1 if d <= 14 else 2 if d <= 16 else 3)
B = collections.defaultdict(list)
for r in rows: B[bucket(r)].append(r)
tot_eq = collections.Counter()
for k, R in B.items():
    if len(R) < 8:
        for r in R: r['z'] = 0.0; r['res'] = 0.0
        continue
    X = np.array([[1, r['n'], r['tb'], r['ns']] for r in R], float); y = np.array([r['ops'] for r in R], float)
    b, *_ = np.linalg.lstsq(X, y, rcond=None); res = y - X @ b; sd = res.std() or 1
    for r, e in zip(R, res): r['res'] = float(e); r['z'] = float(e / sd)
    # equalisation potential: bring every puzzle down to the 10th percentile residual
    q = np.quantile(res, 0.10); tot_eq[k[0]] += float(np.maximum(res - q, 0).sum())
print('equalisation potential (everyone to the 10th-percentile residual of its class):', {k: round(v) for k, v in tot_eq.items()}, round(sum(tot_eq.values())))
with open('puzzle_table.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['id', 'family', 'hard', 'digits', 'targets', 'starts', 'ops', 'ops_per_target', 'bits_per_op', 'peak_regs', 'resid_ops', 'z', 'gain_28Nov_7Dec'])
    for r in sorted(rows, key=lambda r: -r['z']):
        w.writerow([r['id'], r['fam'], int(r['hard']), r['dig'], r['n'], r['ns'], r['ops'], '%.2f' % (r['ops']/max(r['n'],1)), '%.2f' % (r['tb']/r['ops']), r['peak'], '%.1f' % r['res'], '%.2f' % r['z'], old[r['id']]['len'] - r['ops']])
# residual SD by family (hard)
for fam in ['independent', 'mixed', 'shared', 'multiplicative']:
    v = [r['res'] for r in rows if r['fam'] == fam and r['hard']]; o = [r['ops'] for r in rows if r['fam'] == fam and r['hard']]
    print(fam, 'resid SD %.2f ops (%.1f%% of mean length %.0f)' % (np.std(v), 100*np.std(v)/np.mean(o), np.mean(o)))
