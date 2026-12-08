# exc.py NAME=GLOB ... : per-excess time, down-moves and up-moves per CPU-s and per proposal (twr2+ X lines)
import sys, glob, collections
H = '/home/user/classy/elf/research/round13/rtune/out/'
for arg in sys.argv[1:]:
    name, pat = arg.split('=')
    X = collections.defaultdict(lambda: [0.0] * 11); n = 0
    for f in glob.glob(H + pat):
        n += 1
        for l in open(f):
            if l.startswith('X ') and l.split()[2] != 'ex':
                t = l.split()
                if len(t) < 14: continue
                b = int(t[2]); v = [float(x) for x in t[3:14]]
                for i in range(11): X[b][i] += v[i]
    T = sum(v[0] for v in X.values()) or 1
    print('== %s (%d runs, %.0f CPU-s)' % (name, n, T))
    for b in sorted(X):
        v = X[b]
        if v[0] < 0.005 * T: continue
        print('  ex %2d time %5.1f%%  prop/s %6.0f  down/s %6.1f up/s %6.1f  down/prop %.5f up/prop %.5f  rbacc/s %5.1f' % (b, 100 * v[0] / T, v[2] / v[0], v[9] / v[0], v[10] / v[0], v[9] / max(v[2], 1), v[10] / max(v[2], 1), v[7] / v[0]))
