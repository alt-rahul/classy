# Excess (cost - best) at the 24 trace points of each run, by arm: share of trace points at excess 0 / 1 / 2 / 3+,
# in the second half of the run (cooler part).
import sys, glob, re, os, collections
B = '/home/user/classy/elf/research/round12/bigctl/'
for pre in sys.argv[1:]:
    c = collections.Counter(); n = 0
    for f in glob.glob(B + 'out/%s_s*_*.err' % pre):
        if not os.path.exists(f[:-4] + '.cpu'): continue
        tr = re.findall(r'^  t ([\d.]+) pUp [\d.]+ cost (\d+) best (\d+)', open(f).read(), re.M)
        h = tr[len(tr) // 2:]
        for t, co, be in h: c[min(3, int(co) - int(be))] += 1; n += 1
    print('%-10s' % pre, 'n %d' % n, ' '.join('e%d %.0f%%' % (e, 100 * c[e] / max(n, 1)) for e in range(4)))
