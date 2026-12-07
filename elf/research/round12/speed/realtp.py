# Real-clock throughput (production behaviour, --cpu clock = process CPU seconds): proposals per CPU second and rebuild
# moves per CPU second of the reference and the candidate real-clock builds, same seed, runs interleaved, nice 15.
# usage: python3 -I realtp.py [--time 3] [--reps 2] [--ref bin/triwalk_ref_real] [--new bin/triwalk_newreal] [--inputs ...]
import argparse, os, re, subprocess, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
PROD = '--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005'
ap = argparse.ArgumentParser(); ap.add_argument('--time', default='3'); ap.add_argument('--reps', type=int, default=2)
ap.add_argument('--ref', default=os.path.join(HERE, 'bin', 'triwalk_ref_real')); ap.add_argument('--new', default=os.path.join(HERE, 'bin', 'triwalk_newreal'))
ap.add_argument('--inputs', default='0496,0691,0006,0012,0592,0331'); ap.add_argument('--args', default=PROD)
a = ap.parse_args()
def one(b, k, sd):
    with open(os.path.join(HERE, 'in', 'in_%s.txt' % k), 'rb') as f:
        e = subprocess.run(['nice', '-n', '15', b, '--cpu', '--time', a.time, '--seed', sd, '--verbose'] + a.args.split(), stdin=f, capture_output=True).stderr.decode()
    prop = int(re.search(r'prop/s (\d+)', e).group(1)); rb = int(re.search(r' rb (\d+)/', e).group(1))
    return prop, rb / float(a.time)
gp, gr = [], []
for k in a.inputs.split(','):
    R = {'ref': [], 'new': []}
    for r in range(a.reps):
        for v in (['ref', 'new'] if r % 2 == 0 else ['new', 'ref']): R[v].append(one(a.ref if v == 'ref' else a.new, k, str(r + 1)))
    pr = statistics.median(n[0] / o[0] for o, n in zip(R['ref'], R['new'])); rr = statistics.median(n[1] / o[1] for o, n in zip(R['ref'], R['new']))
    gp.append(pr); gr.append(rr)
    print('%-6s prop/s ref %7d new %7d x%.3f | rebuild moves/s ref %6.0f new %6.0f x%.3f' % (k, statistics.median(x[0] for x in R['ref']), statistics.median(x[0] for x in R['new']), pr,
          statistics.median(x[1] for x in R['ref']), statistics.median(x[1] for x in R['new']), rr), flush=True)
print('GEOMEAN prop/s x%.3f  rebuild moves/s x%.3f' % (statistics.geometric_mean(gp), statistics.geometric_mean(gr)))
