# bench_det.py - fixed-work benchmark of slowcool builds: the engine's own test mode GC_DET=<adds> schedules one cooling
# by number of add events (rebuild moves at GC_DETRB = 0.18 per add, the production ratio measured here: 0.16-0.22), so
# every build does the same work from the same seed and the wall time is comparable. Shrinks are off in this mode.
# Usage: bench_det.py OUT.tsv ADDS REPS PROCS variant[,variant..] puzzle[,puzzle..]
#   PROCS = number of identical processes started together (1: build comparison; 2-4: scaling). nice 10; process i is
#   pinned to CPU i (taskset) unless PIN=0.
import os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE); ROOT = os.path.normpath(os.path.join(R, '..', '..', '..'))
out, adds, reps, procs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
variants, puzzles = sys.argv[5].split(','), sys.argv[6].split(',')
pin = os.environ.get('PIN', '1') != '0'
wd = os.path.join(R, 'bench', 'det'); os.makedirs(wd, exist_ok=True)
SRC = os.path.join(ROOT, 'kaggle', 'engines', 'slowcool')
f = open(out, 'a')
for rep in range(reps):
    for p in puzzles:
        for v in variants:
            cmd = [os.path.join(R, 'bin', 'sc_' + v), '--puzzles', os.path.join(ROOT, 'data', 'puzzles.csv'), '--best', '/dev/null',
                   '--jobs', os.path.join(R, 'bench', 'jobs', p + '.job'), '--threads', '1', '--secs', '60', '--cyc', '60',
                   '--rb', '0.5', '--cfg', os.path.join(SRC, 'anneal.cfg'), '--repair', '1']
            t0 = time.time(); ps = []
            for i in range(procs):
                c = ['nice', '-n', '10'] + (['taskset', '-c', str(i)] if pin else []) + cmd + ['--out', os.path.join(wd, 'o%d.txt' % i)]
                ps.append(subprocess.Popen(c, cwd=wd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=dict(os.environ, GC_DET=str(adds))))
            ts, sig = [], set()
            for pr in ps:
                txt = pr.communicate()[0]
                m = re.search(r'DET \S+ ([\d.]+) s', txt); a = re.search(r'add (\d+) rem (\d+) try \d+ rb (\d+)', txt)
                ts.append(float(m.group(1)) if m else -1); sig.add(a.groups() if a else None)
            row = [v, p, procs, rep, '%.3f' % (sum(ts) / len(ts)), '%.3f' % max(ts), '%.0f' % (procs * adds / (sum(ts) / len(ts))), '|'.join('/'.join(s) if s else 'none' for s in sig)]
            f.write('\t'.join(map(str, row)) + '\n'); f.flush(); print(*row, flush=True)
