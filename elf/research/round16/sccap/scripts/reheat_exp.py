# reheat_exp.py - does a reheat (reheat.cfg) of a slowcool result that is already BELOW the record find more?
# Input: the 9 improved programs of round 1 (improved.csv of c01 v14, c02..c05 v13). The fleet reheats only results 1-3
# ABOVE the record (reheat_lo 1), so these 9 got none. Each gets REPS reheats (different seeds), as run_R does it:
# engine job from the program, reheat.cfg, --rb 0.5, one cycle. Time is thread CPU time (--cpu 1) because the container
# is shared: SECS CPU-seconds here stand for 600 s of a Kaggle hyperthread (local core measured 1.35-1.5x faster on
# the same puzzles). Results are checked with common.check. Usage: reheat_exp.py OUTDIR SECS REPS PAR
import csv, json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE); ROOT = os.path.normpath(os.path.join(R, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common
csv.field_size_limit(10 ** 9)
SRC = os.path.join(ROOT, 'kaggle', 'engines', 'slowcool')
out, secs, reps, par = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
os.makedirs(out, exist_ok=True)
P = {p.id: p for p in common.load_puzzles()}
items = []
for fn in sorted(os.listdir(os.path.join(R, 'data', 'improved'))):
    for r in csv.DictReader(open(os.path.join(R, 'data', 'improved', fn))):
        prog = json.loads(r['program']); assert not common.check(P[r["id"]], prog) and len(prog) == int(r['len'])
        items.append((r['id'], int(r['base_len']), prog))
print('%d improved programs: %s' % (len(items), [(k, b, len(p)) for k, b, p in items]), flush=True)
todo = [(k, b, prog, rep) for rep in range(reps) for k, b, prog in items]
live = {}; res = []
def reap():
    pid, st, ru = os.wait4(-1, 0)
    k, b, prog, rep, of, t0 = live.pop(pid)
    best = len(prog); L = open(of).read().split('\n') if os.path.exists(of) else []
    i = 0
    while i < len(L):
        t = L[i].split()
        if len(t) == 4 and t[0] == 'R' and t[1] == k:
            n = int(t[3]); q = [[o, int(a), int(c), int(d)] for o, a, c, d in (L[i + 1 + j].split() for j in range(n))]
            if not common.check(P[k], q): best = min(best, len(q))
            else: print('INVALID', k, rep)
            i += n + 1
        else: i += 1
    row = {'k': k, 'record_before_round1': b, 'round1': len(prog), 'rep': rep, 'reheat': best, 'cpu_s': round(ru.ru_utime + ru.ru_stime, 1), 'wall_s': round(time.time() - t0)}
    res.append(row); print(json.dumps(row), flush=True)
    json.dump(res, open(os.path.join(out, 'results.json'), 'w'), indent=1)
for k, b, prog, rep in todo:
    while len(live) >= par: reap()
    d = os.path.join(out, k); os.makedirs(d, exist_ok=True)
    seed = 1000 + 7919 * (rep + 1) + int(k[-4:])
    jf = os.path.join(d, 'jr%d.txt' % rep); of = os.path.join(d, 'r%d.out' % rep)
    if os.path.exists(of): os.remove(of)
    with open(jf, 'w') as f:
        f.write('J %s %d %d %d\n' % (k, secs, seed, len(prog)))
        for op, a, c, dd in prog: f.write('%s %d %d %d\n' % (op, a, c, dd))
    cmd = ['nice', '-n', '10', os.path.join(R, 'bin', 'sc_v3'), '--puzzles', os.path.join(ROOT, 'data', 'puzzles.csv'), '--best', '/dev/null',
           '--jobs', jf, '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--rb', '0.5', '--cpu', '1',
           '--cfg', os.path.join(SRC, 'reheat.cfg'), '--out', of, '--repair', '60']
    with open(os.path.join(d, 'r%d.log' % rep), 'w') as lf:
        pr = subprocess.Popen(cmd, cwd=d, stdout=lf, stderr=subprocess.STDOUT)
    live[pr.pid] = (k, b, prog, rep, of, time.time())
while live: reap()
n = len(res); imp = sum(1 for r in res if r['reheat'] < r['round1'])
print('reheats %d, improved %d, instructions %d' % (n, imp, sum(r['round1'] - r['reheat'] for r in res)))
