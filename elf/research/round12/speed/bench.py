# CPU-time benchmark of VIRT builds at a fixed virtual budget (= identical work): runs interleaved (order rotated every
# repetition), nice 15, one process at a time; median CPU (user+sys) per input; speed-up of each variant vs the first;
# also checks that every variant prints identical stdout+stderr (--verbose).
# usage: python3 -I bench.py BIN_DIR [--variants ref,new] [--reps 5] [--time 2] [--seed 1] [--inputs 0496,...] [--engine triwalk] [--args "..."]
import argparse, os, resource, subprocess, time, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
PROD = '--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005'

def timed(binp, inp, args):
    with open(inp, 'rb') as f:
        r0 = resource.getrusage(resource.RUSAGE_CHILDREN); t0 = time.perf_counter()
        p = subprocess.run(['nice', '-n', '15', binp] + args, stdin=f, capture_output=True)
        t1 = time.perf_counter(); r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return t1 - t0, (r1.ru_utime + r1.ru_stime) - (r0.ru_utime + r0.ru_stime), p.stdout + p.stderr

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('bindir')
    ap.add_argument('--variants', default='ref,new'); ap.add_argument('--reps', type=int, default=5); ap.add_argument('--time', default='2')
    ap.add_argument('--seed', default='1'); ap.add_argument('--inputs', default='0496,0691,0006,0012,0592,0331')
    ap.add_argument('--engine', default='triwalk'); ap.add_argument('--args', default=PROD)
    a = ap.parse_args()
    vs = a.variants.split(','); tot = {v: 0.0 for v in vs}
    for k in a.inputs.split(','):
        inp = os.path.join(HERE, 'in', 'in_%s.txt' % k)
        full = ['--time', a.time, '--seed', a.seed, '--verbose'] + a.args.split()
        ts = {v: [] for v in vs}; cs = {v: [] for v in vs}; outs = {}
        for r in range(a.reps):
            for v in vs[r % len(vs):] + vs[:r % len(vs)]:
                dt, dc, o = timed(os.path.join(a.bindir, '%s_%s' % (a.engine, v)), inp, full); ts[v].append(dt); cs[v].append(dc); outs.setdefault(o, []).append(v)
        mc = {v: statistics.median(cs[v]) for v in vs}; mn = {v: min(cs[v]) for v in vs}
        for v in vs: tot[v] += mc[v]
        print('%-14s ' % k + '  '.join('%s %.3fs (min %.3f) x%.3f' % (v, mc[v], mn[v], mc[vs[0]] / mc[v]) for v in vs) +
              ('' if len(outs) == 1 else '  OUTPUT DIFFERS ' + str([sorted(set(x)) for x in outs.values()])), flush=True)
    print('TOTAL          ' + '  '.join('%s %.3fs x%.3f' % (v, tot[v], tot[vs[0]] / tot[v]) for v in vs))

main()
