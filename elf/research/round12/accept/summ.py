# usage: python3 summ.py DIR [DIR...]  -> per seed: total recovered, per-puzzle gains, CPU
import sys, re, glob, collections
for d in sys.argv[1:]:
    seeds = sorted(set(re.search(r'_s(\d+)\.txt$', f).group(1) for f in glob.glob(d + '/log_*_s*.txt')), key=int)
    for sd in seeds:
        tot = 0; n = 0; rows = []; cpu = 0.0; rs = 0
        for f in sorted(glob.glob(d + '/log_*_s%s.txt' % sd)):
            t = open(f).read(); m = re.search(r'(scored_\d+) (\d+) -> (\d+) \|', t)
            if not m: continue
            n += 1; g = int(m.group(2)) - int(m.group(3)); tot += g; rows.append('%s:%d' % (m.group(1)[-4:], g))
            c = re.search(r' cpu (\S+)', t[m.start():]); cpu += float(c.group(1)) if c else 0
            r = re.search(r'restarts (\d+) rets (\d+)', t); rs += int(r.group(1)) + int(r.group(2)) if r else 0
        fl = open(d + '/flags_s%s.txt' % sd).read().strip() if glob.glob(d + '/flags_s%s.txt' % sd) else ''
        print('%-28s s%s n=%2d total %3d cpu %6.0f rs %d | %s | %s' % (d.rstrip('/').split('/')[-1], sd, n, tot, cpu, rs, ' '.join(rows), fl))
