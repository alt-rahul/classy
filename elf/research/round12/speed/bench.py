# CPU-time benchmark of VIRT builds at a fixed virtual budget (= identical work): runs interleaved (order rotated every
# repetition), nice 15, one process at a time; median CPU (user+sys) per input; speed-up of each variant vs the first;
# also checks that every variant prints identical stdout+stderr (--verbose).
# usage: python3 -I bench.py BIN_DIR [--variants ref,new] [--reps 5] [--time 2] [--seed 1] [--inputs 0496,...] [--engine triwalk] [--args "..."]
import argparse, os, resource, subprocess, time, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
PROD = '--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005'

SECTF = os.path.join(HERE, 'gen', 'sect_%d.txt' % os.getpid())

def timed(binp, inp, args):
    if os.path.exists(SECTF): os.remove(SECTF)
    with open(inp, 'rb') as f:
        r0 = resource.getrusage(resource.RUSAGE_CHILDREN); t0 = time.perf_counter()
        p = subprocess.run(['nice', '-n', '15', binp] + args, stdin=f, capture_output=True, env=dict(os.environ, SECTF=SECTF))
        t1 = time.perf_counter(); r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    rb = 0.0
    if os.path.exists(SECTF):
        rb = sum(float(l.split()[0]) for l in open(SECTF)); os.remove(SECTF)
    return t1 - t0, (r1.ru_utime + r1.ru_stime) - (r0.ru_utime + r0.ru_stime), p.stdout + p.stderr, rb

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('bindir')
    ap.add_argument('--variants', default='ref,new'); ap.add_argument('--reps', type=int, default=5); ap.add_argument('--time', default='2')
    ap.add_argument('--seed', default='1'); ap.add_argument('--inputs', default='0496,0691,0006,0012,0592,0331')
    ap.add_argument('--engine', default='triwalk'); ap.add_argument('--args', default=PROD)
    a = ap.parse_args()
    vs = a.variants.split(','); tot = {v: 0.0 for v in vs}; gm = {}; gr = {}; gq = {}; gp = {}
    for k in a.inputs.split(','):
        inp = os.path.join(HERE, 'in', 'in_%s.txt' % k)
        full = ['--time', a.time, '--seed', a.seed, '--verbose'] + a.args.split()
        ts = {v: [] for v in vs}; cs = {v: [] for v in vs}; rbs = {v: [] for v in vs}; outs = {}
        for r in range(a.reps):
            for v in vs[r % len(vs):] + vs[:r % len(vs)]:
                dt, dc, o, rb = timed(os.path.join(a.bindir, '%s_%s' % (a.engine, v)), inp, full); ts[v].append(dt); cs[v].append(dc); rbs[v].append(rb); outs.setdefault(o, []).append(v)
        mc = {v: statistics.median(cs[v]) for v in vs}; mn = {v: min(cs[v]) for v in vs}
        pr = {v: statistics.median(cs[vs[0]][r] / cs[v][r] for r in range(a.reps)) for v in vs}   # median of paired ratios
        for v in vs: tot[v] += mc[v]; gm.setdefault(v, []).append(pr[v])
        print('%-14s ' % k + '  '.join('%s %.3fs (min %.3f) x%.3f px%.3f' % (v, mc[v], mn[v], mc[vs[0]] / mc[v], pr[v]) for v in vs) +
              ('' if len(outs) == 1 else '  OUTPUT DIFFERS ' + str([sorted(set(x)) for x in outs.values()])), flush=True)
        # split: r1 = rebuildMove CPU ratio, r2 = rest ratio (paired medians); prod = 1 / (0.85 / r1 + 0.15 / r2) is the speed-up
        # of the production time mix (rebuildMove gets rbFrac = 85% of the wall time)
        if rbs[vs[0]][0] > 0:
            line = []
            for v in vs:
                r1 = statistics.median(rbs[vs[0]][r] / rbs[v][r] for r in range(a.reps))
                r2 = statistics.median((cs[vs[0]][r] - rbs[vs[0]][r]) / (cs[v][r] - rbs[v][r]) for r in range(a.reps))
                pp = 1 / (0.85 / r1 + 0.15 / r2); gr.setdefault(v, []).append(r1); gq.setdefault(v, []).append(r2); gp.setdefault(v, []).append(pp)
                line.append('%s rb %.3fs x%.3f rest %.3fs x%.3f prod x%.3f' % (v, statistics.median(rbs[v]), r1, statistics.median(cs[v]) - statistics.median(rbs[v]), r2, pp))
            print('  split        ' + '  '.join(line), flush=True)
    print('TOTAL          ' + '  '.join('%s %.3fs x%.3f' % (v, tot[v], tot[vs[0]] / tot[v]) for v in vs))
    print('GEOMEAN paired ' + '  '.join('%s x%.3f' % (v, statistics.geometric_mean(gm[v])) for v in vs))
    if gp: print('GEOMEAN split  ' + '  '.join('%s rb x%.3f rest x%.3f prod x%.3f' % (v, statistics.geometric_mean(gr[v]), statistics.geometric_mean(gq[v]), statistics.geometric_mean(gp[v])) for v in vs))

main()
