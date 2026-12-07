# Generation statistics of a head-to-head dir: per puzzle, valid lineages by excess, Jaccard to the frontier (min/median),
# pairwise Jaccard among the selected ones, CPU-s per lineage (generator CPU from cpu.tsv), strictly shorter found.
# usage: python3 -I gstats.py DIR
import collections, glob, json, re, statistics, sys
sys.path.insert(0, '/home/user/classy/elf/research/round12/lineage/src')
import lin2in
O = sys.argv[1]; cpu = {}
for l in open(O + '/cpu.tsv'):
    name, t, _ = l.rstrip('\n').split('\t')
    if name.startswith('G_'): cpu[name[2:]] = sum(map(float, t.split()))
tot = collections.Counter(); allJ = {0: [], 1: []}; allLen = collections.Counter(); share = []
for pid in sorted(cpu):
    p = lin2in.PZ[pid]; F = lin2in.vals(p, [tuple(x) for x in lin2in.front[pid]]); n0 = len(lin2in.front[pid])
    try: res = lin2in.parse(O + '/L/lin_%s.txt' % pid)
    except OSError: res = []
    ex = collections.Counter(); Js = []; bad = 0
    for r in res:
        if lin2in.common.check(p, r['prog']): bad += 1; continue
        v = lin2in.vals(p, [tuple(x) for x in r['prog']]); e = len(r['prog']) - n0; J = lin2in.jac(v, F)
        ex[e] += 1; Js.append(J); allJ.setdefault(e, []).append(J); allLen[e] += 1; share.append(len(v & F) / len(F))
    g = open(O + '/L/glog_%s.txt' % pid).read(); m = re.search(r'-> (scored_\d+) (\d+) -> (\d+)', g)
    n = sum(ex.values()); tot['lin'] += n; tot['cpu'] += cpu[pid]; tot['bad'] += bad
    if m and int(m.group(3)) < n0: tot['shorter'] += 1
    print('%s n0 %d lineages %3d %s invalid %d minJ %s medJ %s cpu %.0f s/lin %s %s' % (pid[-4:], n0, n, dict(sorted(ex.items())), bad,
          '%.2f' % min(Js) if Js else '-', '%.2f' % statistics.median(Js) if Js else '-', cpu[pid], '%.1f' % (cpu[pid] / n) if n else '-',
          'SHORTER %s' % m.group(3) if m and int(m.group(3)) < n0 else ''))
print('total lineages %d (invalid %d) in %.0f CPU-s = %.2f CPU-s per lineage; strictly shorter found on %d puzzles' % (tot['lin'], tot['bad'], tot['cpu'], tot['cpu'] / max(1, tot['lin']), tot['shorter']))
for e, J in sorted(allJ.items()):
    if J: q = statistics.quantiles(J, n=10) if len(J) > 1 else J * 9; print('excess %+d: %d lineages, J p10 %.2f median %.2f p90 %.2f min %.2f' % (e, len(J), q[0], statistics.median(J), q[-1], min(J)))
if share: print('share of frontier values kept: median %.2f min %.2f' % (statistics.median(share), min(share)))
