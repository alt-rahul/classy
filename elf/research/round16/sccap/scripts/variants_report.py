# variants_report.py - CPU seconds per fixed work (det.py) by build, relative to v3 on the same puzzle. Usage: variants_report.py TSV
import collections, statistics as st, sys
d = collections.defaultdict(list); sig = collections.defaultdict(set)
for l in open(sys.argv[1]):
    v, p, rep, cpu, wall, rate, s, cfg = l.rstrip('\n').split('\t'); d[(v, p)].append(float(cpu)); sig[p].add(s)
puz = sorted({p for v, p in d}); var = sorted({v for v, p in d}, key=lambda v: st.mean(st.mean(d[(v, p)]) / st.mean(d[('v3', p)]) for p in puz))
print('same work in every build:', {p: len(sig[p]) == 1 for p in puz})
print('%-14s %s  mean speed vs v3' % ('build', '  '.join('%-26s' % p for p in puz)))
for v in var:
    rel = [st.mean(d[('v3', p)]) / st.mean(d[(v, p)]) for p in puz]
    print('%-14s %s  %.3f' % (v, '  '.join('%-26s' % ('%.2f s (%s)' % (st.mean(d[(v, p)]), ' '.join('%.1f' % x for x in d[(v, p)]))) for p in puz), st.mean(rel)))
