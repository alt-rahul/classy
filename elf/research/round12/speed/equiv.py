# Equivalence: run reference and candidate deterministic builds (VIRT + EQ line) on every (input, seed, arg set) and compare
# stdout and stderr (--verbose stats, EQ rng state + final set hash) byte for byte. One process at a time (nice 15) unless --jobs.
# usage: python3 -I equiv.py [--engine triwalk] [--new new] [--ref ref] [--seeds 1,2,3,4] [--time 2] [--inputs ...] [--argsets prod]
import argparse, os, subprocess, sys, hashlib
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = {'prod': '--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005', 'cap2': '--cap 2 --T 0.2 --rb 0.85 --deep 0.4',
        'sp30': '--spare 30 --shrink 0.2 --rb 0.6 --deep 0.2', 'sp40': '--spare 40 --shrink 0.3 --rb 0.85 --deep 0.4',
        'rex': '--rb 0.85 --deep 0.4 --reps 6 --pmin 0.0003 --pmax 0.03 --xevery 4000 --chkcold 2 --adapt 1'}
ALL = '0496,0691,0006,0012,0592,0331,scored_0001,scored_0670,scored_0879'

def run(binp, inp, args):
    with open(inp, 'rb') as f:
        r = subprocess.run(['nice', '-n', '15', binp] + args, stdin=f, capture_output=True)
    return r.returncode, r.stdout, r.stderr

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--engine', default='triwalk'); ap.add_argument('--seeds', default='1,2,3,4')
    ap.add_argument('--time', default='2'); ap.add_argument('--jobs', type=int, default=1); ap.add_argument('--inputs', default=ALL)
    ap.add_argument('--new', default='new'); ap.add_argument('--ref', default='ref'); ap.add_argument('--argsets', default='prod')
    a = ap.parse_args()
    cases = [(k, sd, aset) for aset in a.argsets.split(',') for k in a.inputs.split(',') for sd in a.seeds.split(',')]
    def one(c):
        k, sd, aset = c; inp = os.path.join(HERE, 'in', 'in_%s.txt' % k)
        args = ['--time', a.time, '--seed', sd, '--verbose'] + ARGS[aset].split()
        b = os.path.join(HERE, 'bin', '%s_%%s' % a.engine)
        return c, run(b % a.ref, inp, args), run(b % a.new, inp, args)
    bad = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for (k, sd, aset), r0, r1 in ex.map(one, cases):
            same = r0 == r1; bad += not same
            eq = [l for l in r0[2].decode().splitlines() if l.startswith('EQ')]
            st = [l for l in r0[2].decode().splitlines() if '->' in l]
            print('%s %-12s s%s %s md5 %s | %s | %s' % ('SAME' if same else 'DIFF', k, sd, aset, hashlib.md5(r0[1] + r0[2]).hexdigest()[:8],
                  eq[-1][:40] if eq else '', st[-1][-24:] if st else ''), flush=True)
            if not same:
                print('   ref:', r0[2].decode()[-300:]); print('   new:', r1[2].decode()[-300:])
    print('%d cases, %d differ' % (len(cases), bad)); sys.exit(1 if bad else 0)

main()
