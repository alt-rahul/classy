# usage: python3 statsumm.py DIR SEED  -> aggregate --stat output over the puzzles of one run
import sys, re, glob, collections
d, sd = sys.argv[1], sys.argv[2]
hq = [collections.Counter() for _ in range(4)]; ups = [0]*4; ret = collections.Counter(); retlen = collections.Counter(); prod = collections.Counter(); opn = collections.Counter()
best = []
for f in sorted(glob.glob(d + '/log_*_s%s.txt' % sd)):
    first = True
    for l in open(f):
        if l.startswith('BEST'):
            m = re.search(r'BEST (\d+) t (\S+) .*maxC (\d+) .*pUp (\S+) from (-?\d+) exH (\d+) exLen (\d+) distB (\d+)(?: dwell (-?\d+))? ctx (\w+)', l)
            if first: first = False; continue
            best.append(dict(c=int(m.group(1)), t=float(m.group(2)), maxC=int(m.group(3)) - int(m.group(1)) - 1, p=float(m.group(4)), frm=int(m.group(5)), exH=int(m.group(6)), exLen=int(m.group(7)), dB=int(m.group(8)), dw=int(m.group(9)) if m.group(9) else -2, kind=m.group(10)))
        if l.startswith('STATQ'):
            p = l.split(); q = int(p[1]); ups[q] += int(p[5])
            for kv in p[7:]: e, n = kv.split(':'); hq[q][int(e)] += int(n)
        if l.startswith('STATEX'):
            sec = None
            for tok in l.split()[1:]:
                if tok.endswith(':') and tok[:-1] in ('ret', 'prod', 'open'): sec = tok[:-1]; continue
                e, v = tok.split(':')
                if sec == 'ret': n, ln = v.split('/'); ret[int(e)] += int(n); retlen[int(e)] += int(n) * int(ln)
                elif sec == 'prod': prod[int(e)] += int(v)
                else: opn[int(e)] += int(v)
print('proposals by excess (cost - best), share per quarter:')
for q in range(4):
    tot = sum(hq[q].values()) or 1
    print(' Q%d props %9d ups %7d  ' % (q, tot, ups[q]) + ' '.join('%d:%.3f' % (e, hq[q][e] / tot) for e in sorted(hq[q]) if hq[q][e] / tot >= 0.005))
print('excursions above best by max height h: returned n (mean length in proposals) | productive (ended in a new best) | open at end/restart')
H = sorted(set(ret) | set(prod) | set(opn))
for h in H: print('  h=%2d ret %6d (len %8.0f) prod %3d open %3d' % (h, ret[h], retlen[h] / ret[h] if ret[h] else 0, prod[h], opn[h]))
print('new bests: n=%d' % len(best))
if best:
    import statistics as S
    for k in ('frm', 'exH', 'exLen', 'dB', 'maxC', 'dw'):
        v = sorted(b[k] for b in best); print('  %-6s median %s  quartiles %s %s  max %s' % (k, S.median(v), v[len(v)//4], v[3*len(v)//4], v[-1]))
    print('  pUp at new best: ' + ' '.join('%.4f' % b['p'] for b in sorted(best, key=lambda b: -b['p'])))
    print('  kinds', collections.Counter(b['kind'] for b in best))
