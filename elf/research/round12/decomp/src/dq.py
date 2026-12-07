# Driver queue: runs drive.py jobs, at most W at a time (each driver runs one engine process at a time).
# jobs file lines: tag|drive args (without --tag)   -> out/<tag>.jsonl, out/<tag>.final.json ; skipped if the summary exists
import sys, os, subprocess, threading, time, shlex, json
jobs_f = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 2
B = '/home/user/classy/elf/research/round12/decomp/'
lock = threading.Lock(); taken = set()
def done(tag):
    f = B + 'out/%s.jsonl' % tag
    if not os.path.exists(f): return False
    return '"summary"' in open(f).read()
def pending():
    out = []
    for l in open(jobs_f):
        l = l.strip()
        if not l or l.startswith('#'): continue
        tag, args = l.split('|', 1)
        if done(tag): continue
        out.append((tag, args))
    return out
def worker():
    while True:
        with lock:
            js = [j for j in pending() if j[0] not in taken]
            if not js: return
            j = js[0]; taken.add(j[0])
        tag, args = j
        t0 = time.time()
        r = subprocess.run(['python3', '-I', B + 'src/drive.py', '--tag', tag] + shlex.split(args), capture_output=True, text=True)
        with lock:
            print(time.strftime('%H:%M:%S'), tag, 'wall %.0f' % (time.time() - t0), r.stdout.strip()[:200], r.stderr.strip()[-300:], flush=True)
ts = [threading.Thread(target=worker) for _ in range(W)]
for t in ts: t.start()
for t in ts: t.join()
print('done', flush=True)
