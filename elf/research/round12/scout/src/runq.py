# Job queue (adapted from research/round12/bigctl/src/runq.py): <= W engine processes at nice 15, --cpu budgets;
# CPU time per job from wait4 rusage. jobs file lines: tag|bin|args|input|seed|secs -> runs/<tag>.out/.err/.cpu
# args may contain {secs} and {seed}; if args contains NOCPU, --cpu --time --seed are not added (wrapper decides).
import sys, os, subprocess, threading, time, shlex
jobs_f = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 2
B = '/home/user/classy/elf/research/round12/scout/'
lock = threading.Lock()
def pending():
    out = []
    for l in open(jobs_f):
        l = l.strip()
        if not l or l.startswith('#'): continue
        tag, b, args, inp, seed, secs = l.split('|')
        if os.path.exists(B + 'runs/%s.cpu' % tag): continue
        out.append((tag, b, args, inp, seed, secs))
    return out
taken = set()
def worker():
    while True:
        if os.path.exists(B + 'STOP'): return
        with lock:
            js = [j for j in pending() if j[0] not in taken]
            if not js: return
            j = js[0]; taken.add(j[0])
        tag, b, args, inp, seed, secs = j
        exe = b if b.startswith('/') else B + b
        if 'NOCPU' in args:
            cmd = ['nice', '-n', '15', exe] + shlex.split(args.replace('NOCPU', '').replace('{secs}', secs).replace('{seed}', seed))
        else:
            cmd = ['nice', '-n', '15', exe, '--cpu', '--time', secs, '--seed', seed] + shlex.split(args)
        t0 = time.time()
        os.makedirs(os.path.dirname(B + 'runs/%s' % tag), exist_ok=True)
        with open(inp) as fi, open(B + 'runs/%s.out' % tag, 'w') as fo, open(B + 'runs/%s.err' % tag, 'w') as fe:
            fe.write('# ' + ' '.join(cmd) + ' < ' + inp + '\n'); fe.flush()
            p = subprocess.Popen(cmd, stdin=fi, stdout=fo, stderr=fe, cwd=B + 'runs')
            _, status, ru = os.wait4(p.pid, 0)
        with open(B + 'runs/%s.cpu' % tag, 'w') as f:
            f.write('%.2f %.2f %.1f %d\n' % (ru.ru_utime, ru.ru_stime, time.time() - t0, status))
        with lock:
            print(time.strftime('%H:%M:%S'), tag, 'cpu %.1f wall %.1f' % (ru.ru_utime + ru.ru_stime, time.time() - t0), flush=True)
ts = [threading.Thread(target=worker) for _ in range(W)]
for t in ts: t.start()
for t in ts: t.join()
print('done', flush=True)
