# Equivalence check of tw_p1.cpp against the production triwalk.cpp (round-8 method: both built with -DVIRT, a virtual clock,
# so equal work gives byte-identical stdout + stderr --verbose). Runs sequentially (one core).
# usage: python3 -I equiv_p1.py BIN_DIR [--seeds 1,2,3,4] [--time 2] [--extra "--heavy 0"]
#   BIN_DIR holds triwalk_ref (production, VIRT) and triwalk_new (tw_p1, VIRT); --extra = flags given to the new binary only.
# A case is SAME if both outputs are byte-identical. If the new binary logged a P1 event (P1EV line), the case is EVENT and the
# check is that every stderr line before the first P1EV line equals the reference's.
import argparse, os, subprocess, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); R8 = os.path.join(HERE, '..', '..', 'round8')
INPUTS = [os.path.join(R8, 'in_scored_%s.txt' % k) for k in ('0001', '0670', '0879')] + \
         [os.path.join(HERE, 'in', 'in_scored_%s.txt' % k) for k in ('0002', '0020', '0031')]
ARGS = [['--rb', '0.85', '--deep', '0.4', '--pu0', '0.02', '--pu1', '0.0005', '--trace', '20'],
        ['--cap', '2', '--T', '0.2', '--rb', '0.85', '--deep', '0.4']]
def run(binp, inp, args):
    with open(inp, 'rb') as f: r = subprocess.run(['nice', '-n', '15', binp] + args, stdin=f, capture_output=True)
    return r.returncode, r.stdout, r.stderr
ap = argparse.ArgumentParser(); ap.add_argument('bindir'); ap.add_argument('--seeds', default='1,2,3,4'); ap.add_argument('--time', default='2')
ap.add_argument('--extra', default=''); a = ap.parse_args()
nsame = nev = nbad = 0
for ai, args in enumerate(ARGS):
    for inp in INPUTS:
        for sd in a.seeds.split(','):
            base = ['--time', a.time, '--seed', sd, '--verbose'] + args
            r0 = run(os.path.join(a.bindir, 'triwalk_ref'), inp, base); r1 = run(os.path.join(a.bindir, 'triwalk_new'), inp, base + a.extra.split())
            tag = os.path.basename(inp)[10:14]; h = hashlib.md5(r0[1] + r0[2]).hexdigest()[:8]
            last = r0[2].decode().strip().splitlines()[-1][-40:] if r0[2] else ''
            if r0 == r1: nsame += 1; print('SAME  a%d %s seed %s md5 %s |%s' % (ai, tag, sd, h, last), flush=True); continue
            e1 = r1[2].decode().splitlines(); e0 = r0[2].decode().splitlines()
            k = next((i for i, l in enumerate(e1) if l.startswith('P1EV')), None)
            if k is not None and e1[:k] == e0[:k]:
                nev += 1; print('EVENT a%d %s seed %s: identical up to the first event (%d lines); %s' % (ai, tag, sd, k, e1[k]), flush=True)
            else:
                nbad += 1; print('DIFF  a%d %s seed %s' % (ai, tag, sd)); print('   ref:', r0[2].decode()[-300:]); print('   new:', r1[2].decode()[-300:])
print('extra "%s": %d SAME, %d EVENT (identical before the event), %d DIFF' % (a.extra, nsame, nev, nbad))
sys.exit(1 if nbad else 0)
