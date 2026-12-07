"""CPU used by this round's runs, from the logs (stage 1 SCANDONE cpu; stage 2 walk budget + d2 CPU in free mode)."""
import re, glob
tot = 0.0
for fn in glob.glob('s1/*/log_*.txt') + glob.glob('s1/plant/*.log') + glob.glob('s1/test*_log.txt'):
    for m in re.finditer(r'SCANDONE \S+ \d+ -> \d+ cpu (\S+)', open(fn).read()): tot += float(m.group(1))
s1 = tot; print('stage 1 (incl. tests) %.0f s' % s1)
for d in sorted(glob.glob('s2/*/')):
    t = 0.0; n = 0
    for fn in glob.glob(d + 'log_*.txt'):
        txt = open(fn).read().strip().split('\n')
        if not txt or ' -> ' not in txt[-1]: continue
        sec = 200.0 if 'nov28' in d else (10.0 if 'pilot' in d else 60.0); m = re.search(r' d2T (\S+)', txt[-1]); n += 1
        t += sec + (float(m.group(1)) if m and 'free' in d or (m and 'pilot' in d) else 0.0)
    print('%-22s %3d runs %6.0f s' % (d, n, t)); tot += t
print('total %.0f s = %.1f CPU-h' % (tot, tot / 3600))
