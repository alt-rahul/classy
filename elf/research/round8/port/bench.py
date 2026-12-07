# Speed of two VIRT builds at a fixed virtual budget (= the same work): interleaved runs (ABBA order), single-threaded,
# median wall time per input and arg set; also checks the outputs are identical.
# usage: python3 -I bench.py BIN_DIR ENGINE [--reps 3] [--time 2] [--seed 1] [--old ref] [--new new]
import argparse, os, subprocess, sys, time, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
INPUTS = [os.path.join(HERE, '..', 'in_scored_%s.txt' % k) for k in ('0001', '0670', '0879')]
ARGS = {
    'triwalk': [['--rb', '0.85', '--deep', '0.4', '--pu0', '0.02', '--pu1', '0.0005'],
                ['--cap', '2', '--T', '0.2', '--rb', '0.85', '--deep', '0.4']],
    'twspare': [['--spare', '30', '--shrink', '0.2', '--rb', '0.6', '--deep', '0.2'],
                ['--spare', '40', '--shrink', '0.3', '--rb', '0.85', '--deep', '0.4']],
}

def timed(binp, inp, args):
    with open(inp, 'rb') as f:
        t0 = time.perf_counter()
        p = subprocess.Popen(['nice', '-n', '0', binp] + args, stdin=f, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out, err = p.communicate()
        t1 = time.perf_counter()
    return t1 - t0, out + err

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('bindir'); ap.add_argument('engine')
    ap.add_argument('--reps', type=int, default=3); ap.add_argument('--time', default='2'); ap.add_argument('--seed', default='1')
    ap.add_argument('--old', default='ref'); ap.add_argument('--new', default='new'); ap.add_argument('--argsets', default='')
    a = ap.parse_args()
    old = os.path.join(a.bindir, '%s_%s' % (a.engine, a.old)); new = os.path.join(a.bindir, '%s_%s' % (a.engine, a.new))
    sets = ARGS[a.engine] if not a.argsets else [ARGS[a.engine][int(i)] for i in a.argsets.split(',')]
    for ai, args in enumerate(sets):
        for inp in INPUTS:
            full = ['--time', a.time, '--seed', a.seed, '--verbose'] + args
            to, tn = [], []; same = True
            for r in range(a.reps):
                order = [(old, to), (new, tn)] if r % 2 == 0 else [(new, tn), (old, to)]
                outs = []
                for b, lst in order:
                    dt, o = timed(b, inp, full); lst.append(dt); outs.append(o)
                same &= outs[0] == outs[1]
            mo, mn = statistics.median(to), statistics.median(tn)
            print('%s a%d %s old %.3f new %.3f speedup x%.3f %s  [old %s] [new %s]' % (a.engine, ai, os.path.basename(inp)[10:14], mo, mn, mo / mn,
                  'same' if same else 'OUTPUT DIFFERS', ' '.join('%.2f' % x for x in to), ' '.join('%.2f' % x for x in tn)), flush=True)

main()
