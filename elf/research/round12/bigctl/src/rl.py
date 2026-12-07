# Run-length comparison on the 4 movers (0104 0269 0655 0771, selected on seed-1 runs of the patched arms):
# recovered per CPU-h for 120-s runs (seed-2 runs of pat and sh5: independent of the selection), 300-s runs (seeds 21, 22)
# and 900-s runs (seed 11), all with production args on the patched engine. Event times from --ev.
import sys, glob, re, os
sys.path.insert(0, '/home/user/classy/elf/research/round12/bigctl/src')
from summ import parse
B = '/home/user/classy/elf/research/round12/bigctl/'
M = ['0104', '0269', '0655', '0771']
groups = {'120 s (pat s2, sh5 s2)': ['ab_pat_s2_%s', 'ab_sh5_s2_%s'], '120 s (all 8 patched-default runs incl. seed 1, biased)': ['ab_pat_s1_%s', 'ab_sh5_s1_%s', 'ab_pat_s2_%s', 'ab_sh5_s2_%s'],
          '300 s (s21, s22)': ['rl300_s21_%s', 'rl300_s22_%s'], '900 s (s11)': ['rl900_s11_%s']}
for g, pats in groups.items():
    tot = cpu = n = imp = 0; per = []; evs = []
    for k in M:
        r = 0
        for pt in pats:
            f = B + 'out/' + (pt % k) + '.err'
            if not os.path.exists(f[:-4] + '.cpu'): continue
            d = parse(f); r += d['start'] - d['best']; cpu += d['cpu']; n += 1; imp += d['best'] < d['start']; evs += [(k, t, c) for t, c in d['ev']]
        per.append(r); tot += r
    print('%-55s runs %2d CPU-s %5.0f recovered %2d (per puzzle %s) improved runs %d -> %.1f per CPU-h' % (g, n, cpu, tot, per, imp, tot / max(cpu, 1) * 3600))
    if g.startswith('900') or g.startswith('300'): print('   events (puzzle, CPU-s, new best):', evs)
