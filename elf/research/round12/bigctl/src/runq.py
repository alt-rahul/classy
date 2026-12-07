# Job queue: <= W engine processes at nice 15, --cpu budgets; records CPU time per job (os.wait4 rusage).
# jobs file lines: tag|bin|args|input|seed|secs   -> out/<tag>.out (stdout), out/<tag>.err (stderr), out/<tag>.cpu
import sys, os, subprocess, threading, time, shlex
jobs_f = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 2
B = '/home/user/classy/elf/research/round12/bigctl/'
lock = threading.Lock()
def pending():
    out = []
    for l in open(jobs_f):
        l = l.strip()
        if not l or l.startswith('#'): continue
        tag, b, args, inp, seed, secs = l.split('|')
        if os.path.exists(B + 'out/%s.cpu' % tag): continue
        out.append((tag, b, args, inp, seed, secs))
    return out
taken = set()
def worker():
    while True:
        with lock:
            js = [j for j in pending() if j[0] not in taken]
            if not js: return
            j = js[0]; taken.add(j[0])
        tag, b, args, inp, seed, secs = j
        cmd = ['nice', '-n', '15', B + b, '--cpu', '--time', secs, '--seed', seed] + shlex.split(args)
        t0 = time.time()
        with open(B + inp) as fi, open(B + 'out/%s.out' % tag, 'w') as fo, open(B + 'out/%s.err' % tag, 'w') as fe:
            fe.write('# ' + ' '.join(cmd) + ' < ' + inp + '\n'); fe.flush()
            p = subprocess.Popen(cmd, stdin=fi, stdout=fo, stderr=fe)
            _, status, ru = os.wait4(p.pid, 0); p.returncode = status
        with open(B + 'out/%s.cpu' % tag, 'w') as f:
            f.write('%.2f %.2f %.1f %d\n' % (ru.ru_utime, ru.ru_stime, time.time() - t0, status))
        with lock:
            print(time.strftime('%H:%M:%S'), tag, 'cpu %.1f wall %.1f' % (ru.ru_utime + ru.ru_stime, time.time() - t0), flush=True)
ts = [threading.Thread(target=worker) for _ in range(W)]
for t in ts: t.start()
for t in ts: t.join()
print('done', flush=True)
