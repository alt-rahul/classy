#!/usr/bin/env python3
"""vsa_elf.py (ours; round 19 vsapack) - moranzavdi's value-set annealer `vsa` (vsa.cpp) and register scheduler
(vsa_sched.cpp = their sched.cpp, renamed only), both Apache 2.0 from the Kaggle notebook
moranzavdi/santa-2026-o-engine-log v44, run in the elf protocol of kaggle/runner.py (engine kind "elf"), so the
runner's tasks mode drives it without changes.

  stdin : "P id k s1..sk m t1..tm limit regs n" + n lines "op i j d"   (runner.enc_elf)
  argv  : --time T --seed S [--hi 1.0 --lo 0.1 --rb 0.4 --age 10 --sched 10 --sched_share 0.15 --maxw 6]
  stdout: "R id n_old n_new" + n_new lines "op i j d": the shortest program found that is strictly shorter than the
          input (checked here by an exact referee; the runner checks it again). Nothing when there is none.
  stderr: one summary line "VSA ..." (the runner copies it to the kernel log when the engine has log_tag "VSA").

vsa anneals the value set for (1 - sched_share) * T CPU-s with the author's settings (hot 1.0, cold 0.1, rebuild
share 0.4, age 10) and prints every set shorter than the best so far (`V id n values..`, derivation order). Each new
such set goes at once to the scheduler (vsa paused meanwhile with SIGSTOP), `--sched` CPU-s per set, at most
sched_share * T CPU-s in all. The binaries are built by vsa_build.sh next to this file: EXE_w3 .. EXE_w6 (bitset
width by state size, as the author's notebook picks it) and EXE_sched.
"""
import ctypes, os, resource, signal, subprocess, sys, threading, time

HERE = os.path.abspath(sys.argv[0])
OPS = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b}


def referee(sv, targets, limit, prog, nreg):
    """Same rules as kaggle/runner.py referee (src/validate.py); None = valid."""
    reg = [None] * nreg
    for i, v in enumerate(sv): reg[i] = v
    need = set(targets) - set(sv)
    for k, (op, i, j, d) in enumerate(prog):
        if op not in OPS or not all(type(x) is int and 0 <= x < nreg for x in (i, j, d)): return 'bad %d' % k
        a, b = reg[i], reg[j]
        if a is None or b is None: return 'undef %d' % k
        if op == '-' and a <= b: return 'neg %d' % k
        if op == '/' and a % b: return 'inexact %d' % k
        r = OPS[op](a, b)
        if r > limit or r < 1: return 'limit %d' % k
        reg[d] = r; need.discard(r)
    return 'missing %d' % len(need) if need else None


def values(sv, prog, nreg):
    reg = list(sv) + [None] * (nreg - len(sv)); out = []
    for op, i, j, d in prog:
        reg[d] = OPS[op](reg[i], reg[j]); out.append(reg[d])
    s = set(sv)
    return [v for v in dict.fromkeys(out) if v not in s]


def die_with_parent():
    try:
        ctypes.CDLL('libc.so.6', use_errno=True).prctl(1, signal.SIGKILL)   # PR_SET_PDEATHSIG: no orphan engines
    except Exception:
        pass


def proc_cpu(pid):
    try:
        f = open('/proc/%d/stat' % pid).read().rsplit(')', 1)[1].split()
        return (int(f[11]) + int(f[12])) / os.sysconf('SC_CLK_TCK')
    except (OSError, IndexError, ValueError):
        return 0.0


def main():
    a, opt = sys.argv[1:], {}
    for i in range(0, len(a) - 1, 2): opt[a[i]] = a[i + 1]
    T = max(5.0, float(opt.get('--time', 60))); seed = int(opt.get('--seed', 1)) % (2 ** 31)
    share = min(0.5, max(0.0, float(opt.get('--sched_share', 0.15))))
    sched_s, maxw = float(opt.get('--sched', 10)), int(opt.get('--maxw', 6))
    L = sys.stdin.read().split('\n'); h = L[0].split()
    pid, k = h[1], int(h[2]); sv = [int(x) for x in h[3:3 + k]]; m = int(h[3 + k])
    tg = [int(x) for x in h[4 + k:4 + k + m]]; limit, nreg, n = int(h[4 + k + m]), int(h[5 + k + m]), int(h[6 + k + m])
    prog = [[o, int(x), int(y), int(z)] for o, x, y, z in (L[1 + t].split() for t in range(n))]
    t0 = time.time(); n0 = len(prog)
    stat = {'sets': 0, 'tried': 0, 'fit': 0, 'sched_s': 0.0, 'vsa_s': 0.0, 'why': 'end', 'minset': None}
    best = None

    def report():
        sys.stderr.write('VSA %s start %d best %s | sets %d (min %s) sched tried %d fit %d %.0f s | vsa ~%.0f s | %s | wall %.0f s\n' % (
            pid, n0, len(best) if best else '-', stat['sets'], stat['minset'], stat['tried'], stat['fit'], stat['sched_s'],
            stat['vsa_s'], stat['why'], time.time() - t0))

    if referee(sv, tg, limit, prog, nreg) is not None:
        stat['why'] = 'invalid start'; report(); return
    vals = values(sv, prog, nreg)
    nst = n0 + len(sv) + 45
    w = 3 if nst <= 192 else 4 if nst <= 256 else 5 if nst <= 320 else 6 if nst <= 384 else 99
    exe = '%s_w%d' % (HERE, w)
    if w > maxw or not os.path.exists(exe):
        stat['why'] = 'too large (%d values)' % nst; report(); return
    ts = sorted(set(tg))
    head = [pid, limit, len(sv), *sv, len(ts), *ts]
    secs = T * (1 - share); cap = T * share
    pr = subprocess.Popen([exe, '%.1f' % secs, str(seed), opt.get('--hi', '1.0'), opt.get('--lo', '0.1'),
                           opt.get('--rb', '0.4'), str(n0), opt.get('--age', '10')],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                          bufsize=1, preexec_fn=die_with_parent)
    pr.stdin.write(' '.join(map(str, head + [len(vals), *vals])) + '\n'); pr.stdin.close()
    hard = t0 + 1.5 * T + 30   # the runner kills the run at 2 T + 120 s wall
    paused = [False]

    def watchdog():
        while pr.poll() is None:
            if time.time() > hard and not paused[0]:
                stat['why'] = 'watchdog'
                try: pr.kill()
                except OSError: pass
                return
            time.sleep(1)
    threading.Thread(target=watchdog, daemon=True).start()
    seen = set()
    for line in pr.stdout:
        if not line.startswith('V '): continue
        f = line.split(); c = int(f[2]); stat['sets'] += 1
        stat['minset'] = c if stat['minset'] is None else min(stat['minset'], c)
        cur = len(best) if best else n0
        if c >= cur or stat['sched_s'] >= cap or time.time() > hard - 20: continue
        key = tuple(sorted(f[3:]))
        if key in seen: continue
        seen.add(key)
        paused[0] = True
        try: os.kill(pr.pid, signal.SIGSTOP)
        except OSError: pass
        s0 = time.time()
        try:
            o = subprocess.run(['%s_sched' % HERE, '%g' % min(sched_s, cap - stat['sched_s'] + 0.5), str(seed + stat['tried'])],
                               input=' '.join(map(str, head + [len(f) - 3] + f[3:] + [len(f) - 3])) + '\n',
                               capture_output=True, text=True, timeout=sched_s * 3 + 30, preexec_fn=die_with_parent).stdout
        except (OSError, subprocess.TimeoutExpired):
            o = ''
        stat['sched_s'] += time.time() - s0; stat['tried'] += 1
        if o.startswith('P') and '|' in o:
            x = o.split('|')[1].split()
            try:
                q = [[x[i], int(x[i + 1]), int(x[i + 2]), int(x[i + 3])] for i in range(0, len(x), 4)]
            except (ValueError, IndexError):
                q = None
            if q and len(q) < cur and referee(sv, tg, limit, q, nreg) is None:
                best = q; stat['fit'] += 1
        paused[0] = False
        try: os.kill(pr.pid, signal.SIGCONT)
        except OSError: pass
    pr.wait()
    ru = resource.getrusage(resource.RUSAGE_CHILDREN); stat['vsa_s'] = ru.ru_utime + ru.ru_stime - stat['sched_s']
    if pr.returncode not in (0, None) and stat['why'] == 'end': stat['why'] = 'vsa exit %s' % pr.returncode
    if best:
        sys.stdout.write('R %s %d %d\n' % (pid, n0, len(best)) + ''.join('%s %d %d %d\n' % tuple(i) for i in best))
        sys.stdout.flush()
    report()


if __name__ == '__main__':
    main()
