# Speed of VIRT builds at a fixed virtual budget (= the same work): interleaved runs (order rotated every repetition),
# single-threaded, median wall time per input and arg set, speed-up of each variant against the first; also checks that all
# variants print identical output. Also reports the median CPU time (user+sys) of the runs, less sensitive to a loaded machine.
# usage: python3 -I bench.py BIN_DIR ENGINE [--variants ref,new] [--reps 3] [--time 2] [--seed 1] [--argsets 0,1] [--inputs 0001,0879]
import argparse, os, resource, subprocess, time, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = {
    'triwalk': [['--rb', '0.85', '--deep', '0.4', '--pu0', '0.02', '--pu1', '0.0005'],
                ['--cap', '2', '--T', '0.2', '--rb', '0.85', '--deep', '0.4']],
    'twspare': [['--spare', '30', '--shrink', '0.2', '--rb', '0.6', '--deep', '0.2'],
                ['--spare', '40', '--shrink', '0.3', '--rb', '0.85', '--deep', '0.4']],
}

def timed(binp, inp, args):
    with open(inp, 'rb') as f:
        r0 = resource.getrusage(resource.RUSAGE_CHILDREN); t0 = time.perf_counter()
        p = subprocess.run(['nice', '-n', '0', binp] + args, stdin=f, capture_output=True)
        t1 = time.perf_counter(); r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return t1 - t0, (r1.ru_utime + r1.ru_stime) - (r0.ru_utime + r0.ru_stime), p.stdout + p.stderr

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('bindir'); ap.add_argument('engine')
    ap.add_argument('--variants', default='ref,new'); ap.add_argument('--reps', type=int, default=3); ap.add_argument('--time', default='2')
    ap.add_argument('--seed', default='1'); ap.add_argument('--argsets', default=''); ap.add_argument('--inputs', default='0001,0670,0879')
    a = ap.parse_args()
    vs = a.variants.split(',')
    sets = list(enumerate(ARGS[a.engine])) if not a.argsets else [(int(i), ARGS[a.engine][int(i)]) for i in a.argsets.split(',')]
    for ai, args in sets:
        for k in a.inputs.split(','):
            inp = os.path.join(HERE, '..', 'in_scored_%s.txt' % k)
            full = ['--time', a.time, '--seed', a.seed, '--verbose'] + args
            ts = {v: [] for v in vs}; cs = {v: [] for v in vs}; outs = set()
            for r in range(a.reps):
                for v in vs[r % len(vs):] + vs[:r % len(vs)]:
                    dt, dc, o = timed(os.path.join(a.bindir, '%s_%s' % (a.engine, v)), inp, full); ts[v].append(dt); cs[v].append(dc); outs.add(o)
            med = {v: statistics.median(ts[v]) for v in vs}; mc = {v: statistics.median(cs[v]) for v in vs}
            print('%s a%d %s  ' % (a.engine, ai, k) + '  '.join('%s %.2fs x%.3f' % (v, med[v], med[vs[0]] / med[v]) for v in vs) +
                  '   cpu ' + '  '.join('%s %.2fs x%.3f' % (v, mc[v], mc[vs[0]] / mc[v]) for v in vs) +
                  ('' if len(outs) == 1 else '  OUTPUT DIFFERS'), flush=True)

main()
