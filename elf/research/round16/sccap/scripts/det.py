# det.py - fixed-work runs of the slowcool engine in its own test mode (GC_DET=<adds>: one cooling scheduled by add
# events, rebuild moves at 0.18 per add = the production ratio measured here, 0.16-0.22; shrinks off). The same job and
# seed give the same trajectory in every build (checked through the add/rem/rb counters), so time per run is comparable.
# The container is shared with other agents' runs, so the measure is the child's CPU time (user + sys, os.wait4), not
# wall time; variants are interleaved (ABAB) so that drift cancels.
# Usage: det.py OUT.tsv ADDS REPS PAR variant[,..] puzzle[,..]|@first:N [CFG]
#   PAR = number of runs kept in flight (1 or 2 here); CFG default kaggle/engines/slowcool/anneal.cfg
import json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE); ROOT = os.path.normpath(os.path.join(R, '..', '..', '..'))
SRC = os.path.join(ROOT, 'kaggle', 'engines', 'slowcool')
out, adds, reps, par = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
variants = sys.argv[5].split(',')
cfgf = os.path.abspath(sys.argv[7]) if len(sys.argv) > 7 else os.path.join(SRC, 'anneal.cfg')
jd = os.path.join(R, 'bench', 'jobs'); os.makedirs(jd, exist_ok=True)
if sys.argv[6].startswith('@first:'):
    q = json.load(open(os.path.join(ROOT, 'kaggle', 'slowcool', 'queue.json')))['items'][:int(sys.argv[6][7:])]
    puzzles = []
    for it in q:
        with open(os.path.join(jd, it['k'] + '.job'), 'w') as f:
            f.write('J %s 60 7 %d\n' % (it['k'], len(it['start'])))
            for op, a, b, d in it['start']: f.write('%s %d %d %d\n' % (op, a, b, d))
        puzzles.append(it['k'])
else:
    puzzles = sys.argv[6].split(',')
wd = os.path.join(R, 'bench', 'det'); os.makedirs(wd, exist_ok=True)
todo = [(rep, p, v) for rep in range(reps) for p in puzzles for v in variants]
fo = open(out, 'a'); live = {}
def reap():
    pid, st, ru = os.wait4(-1, 0)
    rep, p, v, t0, lp = live.pop(pid)
    txt = open(lp).read()
    m = re.search(r'DET \S+ ([\d.]+) s', txt); a = re.search(r'add (\d+) rem (\d+) try \d+ rb (\d+)', txt)
    cpu = ru.ru_utime + ru.ru_stime
    row = [v, p, rep, '%.3f' % cpu, '%.3f' % (float(m.group(1)) if m else -1), '%.0f' % (adds / cpu), '/'.join(a.groups()) if a else 'none', os.path.basename(cfgf)]
    fo.write('\t'.join(map(str, row)) + '\n'); fo.flush(); print(*row, flush=True)
for i, (rep, p, v) in enumerate(todo):
    while len(live) >= par: reap()
    lp = os.path.join(wd, 'log_%d_%d.txt' % (os.getpid(), i % (par + 1)))
    cmd = ['nice', '-n', '10', os.path.join(R, 'bin', 'sc_' + v), '--puzzles', os.path.join(ROOT, 'data', 'puzzles.csv'), '--best', '/dev/null',
           '--jobs', os.path.join(jd, p + '.job'), '--threads', '1', '--secs', '60', '--cyc', '60', '--rb', '0.5', '--cfg', cfgf,
           '--repair', '1', '--out', os.path.join(wd, 'o_%d_%d.txt' % (os.getpid(), i % (par + 1)))]
    with open(lp, 'w') as lf:
        pr = subprocess.Popen(cmd, cwd=wd, stdout=lf, stderr=subprocess.STDOUT, env=dict(os.environ, GC_DET=str(adds)))
    live[pr.pid] = (rep, p, v, time.time(), lp)
while live: reap()
