"""Stage 1 table from s1/<set>/log_*.txt."""
import sys, re, glob, collections
from mkin import P, FAM
import queues
for st in sys.argv[1:]:
    print('== set', st)
    print('%-12s %-6s %5s %5s %4s %4s %6s %6s %6s %6s %6s %7s %7s' % ('puzzle', 'class', 'cost', 'vals', 'f>=3', 'T', 'strict', 'sReal', 'lat', 'latAp', 'lat>s', 'cpu', 'cpu/X'))
    tot = collections.Counter(); fd = collections.Counter(); T = 0.0; NX = 0
    for fn in sorted(glob.glob('s1/%s/log_*.txt' % st)):
        txt = open(fn).read(); m = re.search(r'SCANSUM (\S+) cost (\d+) values (\d+) scanned (\d+) strictSets (\d+) strictReal (\d+) latSets (\d+) latApplied (\d+) latToStrict (\d+) cpu (\S+) cpuPerX (\S+)', txt)
        if not m: continue
        pid = m.group(1); nT = 0; sched = 0
        for l in txt.split('\n'):
            if l.startswith('SCANX'):
                f = int(re.search(r' f (\d+)', l).group(1)); fd[f] += 1
                if f >= 3 and ' T 1 ' in l: nT += 1
            if l.startswith('SCANWIN') and 'sched 1' in l: sched += 1
        c = queues.pclass(P[pid], FAM.get(pid))
        vals = [int(m.group(i)) for i in range(2, 10)]
        print('%-12s %-6s %5d %5d %4d %4d %6d %6d %6d %6d %6d %7.1f %7.3f' % (pid, c, vals[0], vals[1], vals[2], nT, vals[3], vals[4], vals[5], vals[6], vals[7], float(m.group(10)), float(m.group(11))))
        for k, v in zip(('prog', 'vals', 'fge3', 'strict', 'sReal', 'lat', 'latAp', 'lat2s'), [1] + vals[1:]): tot[k] += v
        tot['T'] += nT; tot['sched'] += sched; T += float(m.group(10)); NX += vals[2]
    print('TOTAL', dict(tot), 'cpu %.1f s, cpu per searched value %.3f s' % (T, T / max(1, NX)))
    print('f distribution over all values', sorted(fd.items()))
