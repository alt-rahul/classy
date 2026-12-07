# time for an arm to reach the level stock reached in 60 CPU-s (same seed), from the BEST lines
import sys, re, glob, statistics as st
def traj(f):
    t = open(f).read(); m = re.search(r'(scored_\d+) (\d+) -> (\d+)', t); ev = [(int(a), float(b)) for a, b in re.findall(r'BEST (\d+) t ([\d.e+-]+)', t)]
    return int(m.group(2)), int(m.group(3)), ev
for d, sd in [(x.split(':')[0], x.split(':')[1]) for x in sys.argv[2:]]:
    r = []; full = 0
    for f in sorted(glob.glob('%s/log_*_s%s.txt' % (sys.argv[1], sd))):
        s0, s1, _ = traj(f); a0, a1, ev = traj(f.replace(sys.argv[1], d)); tt = [t for c, t in ev if c <= s1]
        r.append(60 / max(tt[0], 0.05) if tt else None) if s1 < s0 else None
    ok = [x for x in r if x]; print('%-18s seed %s: reached the stock 60-s level on %d of %d puzzles; time ratio stock/arm median %.1fx (unreached counted as < 1)' % (d, sd, len(ok), len(r), st.median([x if x else 0.5 for x in r])), ' '.join('%.1f' % x if x else '-' for x in r))
