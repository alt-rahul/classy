# our own gains of the 28 Nov fleet run (the only harvested fleet data): yield per class, and what survived to 7 Dec
import glob, collections, math
from lib import *
S0 = snap('1d32806'); now = snap('HEAD'); ev = events()
runs = ['elf-c01_v6', 'elf-c02_v3', 'elf-t01_v1']
gain = {}          # puzzle -> (base, ours, engine)
spent = collections.defaultdict(float)
single = {}        # puzzles that got exactly one 1800 s tw_live run on the TPU
for r in runs:
    d = R + '/store/kaggle_out/' + r
    st = json.load(open(d + '/stats.json'))
    for k, s in st['spent_s'].items():
        spent[k] += s
        if r == 'elf-t01_v1' and abs(s - 1800) < 30: single[k] = 1
    for row in csv.DictReader(open(d + '/improved.csv')):
        k = row['id']; l = int(row['len']); b = int(row['base_len'])
        if l < b and (k not in gain or l < gain[k][1]): gain[k] = (max(b, gain.get(k, (0,))[0]), l, row['engine'])
print('gains on %d puzzles, %d instructions, %.0f CPU-h' % (len(gain), sum(b - l for b, l, e in gain.values()), sum(spent.values()) / 3600))
# when did the public reach our length? (event log ends 4 Dec; 7 Dec store for the rest)
def overtaken(k, l):
    for u, kk, o, n, a in ev:
        if kk == k and u > '2026-11-28 06' and n <= l: return u[5:10]
    return '12-07' if now[k] <= l else None
agg = collections.defaultdict(lambda: [0.0, 0, 0, 0, 0, 0])   # cpu_s, puzzles, hits, gross, retained, puzzles retained
for k, s in spent.items():
    a = agg[cls(k)]; a[0] += s; a[1] += 1
print('\n%-12s %-20s %9s %4s %5s %4s %7s %8s  %s' % ('puzzle', 'class', 'engine', 'base', 'ours', 'pub7', 'retained', 'pub drop', 'public reached our length on'))
for k, (b, l, e) in sorted(gain.items(), key=lambda x: cls(x[0])):
    ret = max(0, now[k] - l); a = agg[cls(k)]
    a[2] += 1; a[3] += b - l; a[4] += ret; a[5] += ret > 0
    print('%-12s %-20s %9s %4d %5d %4d %7d %8d  %s' % (k, cls(k), e.split('@')[0][:9], b, l, now[k], ret, S0[k] - now[k], overtaken(k, l) or 'never (still ours)'))
print('\n%-20s %7s %5s %5s %6s %9s %8s %10s %9s' % ('class', 'CPU-h', 'puzz', 'hits', 'gross', 'gross/h', 'retained', 'durable/h', 'survival'))
grp = {'rand': ['indep12', 'indep15', 'indep18', 'mixed-rand', 'shared-rand', 'multiplicative-rand'], 'pure': ['mixed-pure', 'shared-pure', 'multiplicative-pure'], 'small': ['small']}
def line(name, cs):
    h = sum(agg[c][0] for c in cs) / 3600; g = sum(agg[c][3] for c in cs); r = sum(agg[c][4] for c in cs)
    if h == 0: return
    print('%-20s %7.1f %5d %5d %6d %9.3f %8d %10.3f %9s' % (name, h, sum(agg[c][1] for c in cs), sum(agg[c][2] for c in cs), g, g / h, r, r / h, '%.2f' % (r / g) if g else '-'))
for c in sum(grp.values(), []): line(c, [c])
for g, cs in grp.items(): line('== ' + g, cs)
line('== all', sum(grp.values(), []))
# clean sub-sample: puzzles with exactly one 1800 s tw_live run on the TPU host
print('\nclean sub-sample: one 1800 s tw_live run per puzzle (TPU, z order), 28 Nov frontier')
for g, cs in grp.items():
    ks = [k for k in single if cls(k) in cs]
    hits = [k for k in ks if k in gain and gain[k][2].startswith('tw_live')]
    gg = sum(gain[k][0] - gain[k][1] for k in hits); rr = sum(max(0, now[k] - gain[k][1]) for k in hits)
    n = len(ks)
    if n: print('  %-6s runs %3d  hits %2d (%.0f%%)  gross %2d = %.3f per CPU-h  retained %d  | public dropped on %.0f%% of these puzzles, mean %.2f' % (
        g, n, len(hits), 100 * len(hits) / n, gg, gg / (n * 0.5), rr, 100 * sum(S0[k] > now[k] for k in ks) / n, sum(S0[k] - now[k] for k in ks) / n))
json.dump({k: [b, l, e] for k, (b, l, e) in gain.items()}, open('own_gains.json', 'w'))
