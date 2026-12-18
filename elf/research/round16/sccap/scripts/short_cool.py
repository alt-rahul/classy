# short_cool.py - how short can the cooling be on puzzles where all 8 Kaggle seeds agreed at the 40% cut?
# One full cooling (anneal.cfg, --rb 0.5, no cut) of SECS thread-CPU seconds (--cpu 1: the container is shared) from the
# queue's start program; result checked with common.check. A local CPU-second is about 1.35-1.5 Kaggle hyperthread
# seconds on these puzzles (NOTES section 2). Usage: short_cool.py OUTDIR PAR SECS[,SECS..] SEEDS puzzle[,puzzle..]
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE); ROOT = os.path.normpath(os.path.join(R, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common
SRC = os.path.join(ROOT, 'kaggle', 'engines', 'slowcool')
out, par = os.path.abspath(sys.argv[1]), int(sys.argv[2]); os.makedirs(out, exist_ok=True)
secl = [int(x) for x in sys.argv[3].split(',')]; nseed = int(sys.argv[4]); ids = sys.argv[5].split(',')
P = {p.id: p for p in common.load_puzzles()}
Q = {it['k']: it for it in json.load(open(os.path.join(ROOT, 'kaggle', 'slowcool', 'queue.json')))['items']}
todo = [(k, secs, s) for secs in secl for k in ids for s in range(nseed)]
live = {}; res = []
def reap():
    pid, st, ru = os.wait4(-1, 0)
    k, secs, s, of, t0 = live.pop(pid)
    best = None; L = open(of).read().split('\n') if os.path.exists(of) else []
    i = 0
    while i < len(L):
        t = L[i].split()
        if len(t) == 4 and t[0] == 'R' and t[1] == k:
            n = int(t[3]); q = [[o, int(a), int(c), int(d)] for o, a, c, d in (L[i + 1 + j].split() for j in range(n))]
            if not common.check(P[k], q): best = min(best or 10 ** 9, len(q))
            i += n + 1
        else: i += 1
    row = {'k': k, 'rec': Q[k]['rec'], 'start': Q[k]['start_len'], 'secs': secs, 'seed': s, 'end': best, 'cpu_s': round(ru.ru_utime + ru.ru_stime, 1), 'wall_s': round(time.time() - t0)}
    res.append(row); print(json.dumps(row), flush=True)
    json.dump(res, open(os.path.join(out, 'results_%d.json' % os.getpid()), 'w'), indent=1)
for k, secs, s in todo:
    while len(live) >= par: reap()
    d = os.path.join(out, k); os.makedirs(d, exist_ok=True)
    tag = 't%d_s%d' % (secs, s); jf = os.path.join(d, tag + '.job'); of = os.path.join(d, tag + '.out')
    if os.path.exists(of): os.remove(of)
    with open(jf, 'w') as f:
        f.write('J %s %d %d %d\n' % (k, secs, 4242 + 17 * s + int(k[-4:]), len(Q[k]['start'])))
        for op, a, c, dd in Q[k]['start']: f.write('%s %d %d %d\n' % (op, a, c, dd))
    cmd = ['nice', '-n', '10', os.path.join(R, 'bin', 'sc_v3'), '--puzzles', os.path.join(ROOT, 'data', 'puzzles.csv'), '--best', '/dev/null',
           '--jobs', jf, '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--rb', '0.5', '--cpu', '1',
           '--cfg', os.path.join(SRC, 'anneal.cfg'), '--out', of, '--repair', '60']
    with open(os.path.join(d, tag + '.log'), 'w') as lf:
        pr = subprocess.Popen(cmd, cwd=d, stdout=lf, stderr=subprocess.STDOUT)
    live[pr.pid] = (k, secs, s, of, time.time())
while live: reap()
