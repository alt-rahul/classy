# queue runner: python3 runq.py JOBFILE NWORKERS   (NWORKERS <= 2; nice 15; CPU-second budgets)
# job line: VARIANT CONTROL PID SECS SEED BIN ARGS...   CONTROL in {in20, in28, front}; skips jobs whose .npz exists
# after each run: analyse the dump (pxan.py), save rows to runs/CONTROL/VARIANT/sSEED/PID.npz, delete the dump
import sys, os, subprocess, threading, json, time
import numpy as np
sys.path.insert(0, '/home/user/classy/elf/research/round12/proxy')
import pxan
D = '/home/user/classy/elf/research/round12/proxy'
IN = {'in20': '/home/user/classy/elf/research/round10/learn/in20', 'in28': '/home/user/classy/elf/research/round10/learn/in',
      'front': D + '/inputs'}
def run(job):
    v, ctl, pid, secs, seed, binp = job[:6]; args = job[6:]
    od = '%s/runs/%s/%s/s%s' % (D, ctl, v, seed); os.makedirs(od, exist_ok=True)
    npz = '%s/%s.npz' % (od, pid)
    if os.path.exists(npz): return
    inp = '%s/in_%s.txt' % (IN[ctl], pid); dump = '%s/dump' % od
    t0 = time.time()
    with open(inp) as fi, open('%s/out_%s.txt' % (od, pid), 'w') as fo, open('%s/log_%s.txt' % (od, pid), 'w') as fe:
        subprocess.run(['nice', '-n', '15', D + '/bin/' + binp, '--cpu', '--time', secs, '--seed', seed, '--verbose', '--dump', dump, '--dgap', '0.02'] + args, stdin=fi, stdout=fo, stderr=fe)
    df = dump + '.' + pid
    R, H, (U, I, O), info = pxan.analyse(df, inp)
    np.savez_compressed(npz, R=R, H=H, U=U, I=I, O=O, info=json.dumps(info))
    os.remove(df)
    print('%s %s %s %s wins %d final %d snaps %d wall %.0f' % (ctl, v, pid, seed, len(info['wins']), info['final'], len(R), time.time() - t0), flush=True)
jobs = [l.split() for l in open(sys.argv[1]) if l.strip() and not l.startswith('#')]
nw = min(2, int(sys.argv[2])); lock = threading.Lock()
def worker():
    while True:
        with lock:
            if not jobs: return
            j = jobs.pop(0)
        try: run(j)
        except Exception as e: print('FAIL', j, e, flush=True)
ts = [threading.Thread(target=worker) for _ in range(nw)]
[t.start() for t in ts]; [t.join() for t in ts]
print('queue done', flush=True)
