import sys, json, csv, collections
sys.path.insert(0, 'src'); sys.path.insert(0, 'kaggle')
import common, queues
F = 'research/round14/frontier/data/'
snaps = [('20 Nov', F + 'store_531da57.json'), ('28 Nov', F + 'store_1d32806.json'), ('7 Dec', F + 'store_fc438b0.json'), ('9 Dec', F + 'store_d6c2ec4.json'), ('13 Dec', 'store/best.json')]
S = [(n, json.load(open(f))) for n, f in snaps]
P = {p.id: p for p in common.load_puzzles()}
fam = {r['id']: r['fam'] for r in csv.DictReader(open('kaggle/families.csv'))}
def cls(k):
    c = queues.pclass(P[k], fam.get(k)); L = S[-1][1][k]['len']
    if c != 'rand': return c
    return 'rand %s' % ('<150' if L < 150 else '150-199' if L < 200 else '200+')
keys = sorted(set(cls(k) for k in P))
print('%-14s %4s %6s' % ('class', 'n', 'tgts') + ''.join('%9s' % n for n, _ in S) + '   d(28N-7D)/day d(7D-9D)/day d(9D-13D)/day  %/day now  ops/tgt')
days = [None, 7.2, 9.95, 1.2, 4.6]
tot = collections.Counter()
for c in keys + ['ALL']:
    ks = [k for k in P if c == 'ALL' or cls(k) == c]
    v = [sum(s[k]['len'] for k in ks) for _, s in S]; nt = sum(len(P[k].targets) for k in ks)
    r = [(v[i - 1] - v[i]) / days[i] for i in range(1, 5)]
    print('%-14s %4d %6d' % (c, len(ks), nt) + ''.join('%9d' % x for x in v) + '   %8.1f %12.1f %12.1f %10.3f %8.2f' % (r[1], r[2], r[3], 100 * r[3] / v[-1], v[-1] / nt))
# information-style slack proxy: bits of targets per instruction
import math
print('\nbits of target info per instruction (sum log2(target) over distinct non-start targets / ops), per class, 13 Dec')
for c in keys:
    ks = [k for k in P if cls(k) == c]
    bits = sum(math.log2(t) for k in ks for t in set(P[k].targets) - set(P[k].sv)); ops = sum(S[-1][1][k]['len'] for k in ks)
    print('  %-14s bits/op %.2f' % (c, bits / ops))
