# mkjobs.py - write engine job files ("J id secs seed n" + program) for queue puzzles. Usage: mkjobs.py OUTDIR idx[,idx..] [secs] [seed]
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
q = json.load(open(os.path.join(ROOT, 'kaggle', 'slowcool', 'queue.json')))['items']
out = sys.argv[1]; idx = [int(x) for x in sys.argv[2].split(',')]
secs = int(sys.argv[3]) if len(sys.argv) > 3 else 60; seed = int(sys.argv[4]) if len(sys.argv) > 4 else 7
os.makedirs(out, exist_ok=True)
for i in idx:
    it = q[i]
    with open(os.path.join(out, '%s.job' % it['k']), 'w') as f:
        f.write('J %s %d %d %d\n' % (it['k'], secs, seed, len(it['start'])))
        for op, a, b, d in it['start']: f.write('%s %d %d %d\n' % (op, a, b, d))
    print(i, it['k'], 'tier', it['tier'], it['zone'], it['fam'], 'rec', it['rec'], 'targets', it['targets'], 'start', it['start_len'])
