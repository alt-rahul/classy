# Equivalence harness: run reference and new VIRT builds on the round-8 inputs with the production args and several seeds,
# compare stdout and stderr (--verbose) byte for byte.
# usage: python3 -I equiv.py BIN_DIR [--seeds 1,2,3,4] [--time 2] [--jobs 2] [--engines triwalk,twspare]
import argparse, os, subprocess, sys, hashlib
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = [os.path.join(HERE, '..', 'in_scored_%s.txt' % k) for k in ('0001', '0670', '0879')]
ARGS = {
    'triwalk': [['--rb', '0.85', '--deep', '0.4', '--pu0', '0.02', '--pu1', '0.0005'],
                ['--cap', '2', '--T', '0.2', '--rb', '0.85', '--deep', '0.4']],
    'twspare': [['--spare', '30', '--shrink', '0.2', '--rb', '0.6', '--deep', '0.2'],
                ['--spare', '40', '--shrink', '0.3', '--rb', '0.85', '--deep', '0.4'],
                ['--rb', '0.85', '--deep', '0.4', '--pu0', '0.02', '--pu1', '0.0005']],
}

def run(binp, inp, args):
    with open(inp, 'rb') as f:
        r = subprocess.run([binp] + args, stdin=f, capture_output=True)
    return r.returncode, r.stdout, r.stderr

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('bindir'); ap.add_argument('--seeds', default='1,2,3,4')
    ap.add_argument('--time', default='2'); ap.add_argument('--jobs', type=int, default=2); ap.add_argument('--engines', default='triwalk,twspare')
    ap.add_argument('--new', default='new'); ap.add_argument('--ref', default='ref')
    a = ap.parse_args()
    cases = []
    for e in a.engines.split(','):
        for ai, args in enumerate(ARGS[e]):
            for inp in INPUTS:
                for sd in a.seeds.split(','):
                    cases.append((e, ai, inp, ['--time', a.time, '--seed', sd, '--verbose'] + args))
    def one(c):
        e, ai, inp, args = c
        r0 = run(os.path.join(a.bindir, '%s_%s' % (e, a.ref)), inp, args)
        r1 = run(os.path.join(a.bindir, '%s_%s' % (e, a.new)), inp, args)
        return c, r0, r1
    bad = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for (e, ai, inp, args), r0, r1 in ex.map(one, cases):
            same = r0 == r1
            tag = 'SAME' if same else 'DIFF'
            if not same: bad += 1
            h = hashlib.md5(r0[1] + r0[2]).hexdigest()[:8]
            last = r0[2].decode().strip().splitlines()[-1] if r0[2] else ''
            print('%s %s a%d %s %s md5 %s | %s' % (tag, e, ai, os.path.basename(inp)[10:14], ' '.join(args[:4]), h, last[-60:]), flush=True)
            if not same:
                print('   ref:', r0[2].decode()[-400:]); print('   new:', r1[2].decode()[-400:])
    print('%d cases, %d differ' % (len(cases), bad))
    sys.exit(1 if bad else 0)

main()
