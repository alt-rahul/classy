"""Round 19 vsapack: vsa (moranzavdi, Apache 2.0) against slowcool (fleongg, Apache 2.0) on the same starts and CPU.
usage: bench.py vsa  START SECS SEED [SCHED_S] [SCHED_CAP]   one vsa run; V sets below the start go to sched at once
       bench.py sc   START T SEEDS SEED0 [CFG]               slowcool seeds of T s (short mode), stop after a find
       bench.py plan START [START ...] VSECS T SEEDS          both engines on each start, in that order
Results are appended to data/bench.jsonl; logs go to runs/logs/. One process at a time, nice 10, CPU clocks."""
import json, os, resource, signal, subprocess, sys, time, csv
R = '/home/user/classy/elf'; B = R + '/research/round19/vsapack/'
sys.path.insert(0, R + '/src')
from common import load_puzzles, check
P = {p.id: p for p in load_puzzles()}
S = {s['name']: s for s in json.load(open(B + 'data/starts.json'))}
BIN = B + 'runs/bin/'; LOG = B + 'runs/logs/'; os.makedirs(LOG, exist_ok=True)
OUT = os.environ.get('BENCH_OUT', B + 'data/bench.jsonl')
OP = {'+': lambda x, y: x + y, '-': lambda x, y: x - y, '*': lambda x, y: x * y, '/': lambda x, y: x // y}


def values(p, prog):
    regs = list(p.sv) + [None] * (p.nreg - len(p.sv)); vs = []
    for op, i, j, d in prog:
        v = OP[op](regs[i], regs[j]); regs[d] = v; vs.append(v)
    sv = set(p.sv)
    return [v for v in dict.fromkeys(vs) if v not in sv]


def vsa_text(p, vals, hint=False):
    t = sorted(set(p.targets))
    x = [p.id, p.limit, len(p.sv), *p.sv, len(t), *t, len(vals), *vals] + ([len(vals)] if hint else [])
    return ' '.join(map(str, x)) + '\n'


def cpu_children():
    r = resource.getrusage(resource.RUSAGE_CHILDREN); return r.ru_utime + r.ru_stime


def proc_cpu(pid):
    try:
        f = open('/proc/%d/stat' % pid).read().rsplit(')', 1)[1].split()
        return (int(f[11]) + int(f[12])) / os.sysconf('SC_CLK_TCK')
    except (OSError, IndexError, ValueError):
        return None


def sched(p, vals, secs, seed):
    """sched.cpp on one value set (values in vsa's derivation order, passed as the hint). Returns (prog or None, head, cpu)."""
    c0 = cpu_children()
    o = subprocess.run(['nice', '-n', '10', BIN + 'sched', str(secs), str(seed)], input=vsa_text(p, vals, True),
                       capture_output=True, text=True).stdout
    c = cpu_children() - c0
    if not o.startswith('P'): return None, o.strip()[:80], c
    x = o.split('|')[1].split(); pr = [[x[i], *map(int, x[i + 1:i + 4])] for i in range(0, len(x), 4)]
    err = check(p, pr)
    return (pr if err is None else None), o.split('|')[0].strip() + ('' if err is None else ' CHECK ' + err), c


def width(p, n0):
    n = n0 + len(p.sv) + 45
    return 3 if n <= 192 else 4 if n <= 256 else 5


def run_vsa(name, secs, seed, sched_s=10.0, sched_cap=150.0, stop_first=True, hi='1.0', rb='0.4'):
    s = S[name]; p = P[s['pid']]; prog = s['prog']; n0 = len(prog); w = width(p, n0)
    c0 = cpu_children(); t0 = time.time()
    lp = LOG + 'vsa_%s_%s.log' % (name, seed)
    lf = open(lp, 'w')
    pr = subprocess.Popen(['nice', '-n', '10', BIN + 'vsa%d' % w, str(secs), str(seed), hi, '0.1', rb, str(n0), '10'],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    pr.stdin.write(vsa_text(p, values(p, prog))); pr.stdin.close()
    # nice wraps the engine: the engine is the child of nice after exec, same pid
    seen, tried, sched_cpu, finds, first, nsets, minset, last = set(), [], 0.0, [], None, 0, None, ''
    for line in pr.stdout:
        lf.write(line); last = line.strip() or last
        if not line.startswith('V '): continue
        f = line.split(); c = int(f[2]); vals = list(map(int, f[3:])); nsets += 1
        minset = c if minset is None else min(minset, c)
        if c >= n0: continue
        key = tuple(sorted(vals))
        if key in seen or sched_cpu >= sched_cap: continue
        seen.add(key)
        vcpu = proc_cpu(pr.pid)
        try: os.kill(pr.pid, signal.SIGSTOP)
        except OSError: pass
        q, head, sc = sched(p, vals, sched_s, len(tried) + 1); sched_cpu += sc
        tried.append([c, q is not None, head, round(vcpu or 0, 1), round(sc, 1)])
        if q is not None and len(q) < n0:
            finds.append(dict(len=len(q), vsa_cpu=vcpu, sched_cpu=round(sched_cpu, 1), prog=q))
            if first is None: first = round((vcpu or 0) + sched_cpu, 1)
            lf.write('# FIND %d at vsa cpu %.1f + sched %.1f\n' % (len(q), vcpu or 0, sched_cpu)); lf.flush()
            if stop_first:
                try: os.kill(pr.pid, signal.SIGKILL)
                except OSError: pass
        try: os.kill(pr.pid, signal.SIGCONT)
        except OSError: pass
    pr.wait(); lf.close()
    cpu = cpu_children() - c0
    rec = dict(engine='vsa', start=name, pid=s['pid'], cls=s['cls'], n0=n0, target=s['target'], w=w, secs=secs, seed=seed,
               cpu=round(cpu, 1), sched_cpu=round(sched_cpu, 1), wall=round(time.time() - t0), rc=pr.returncode,
               nsets=nsets, minset=minset, tried=tried, best=min([f['len'] for f in finds], default=None),
               hit=bool(finds), at_target=any(f['len'] <= s['target'] for f in finds), first=first, last=last[:300],
               finds=finds)
    open(OUT, 'a').write(json.dumps(rec) + '\n')
    print(json.dumps({k: v for k, v in rec.items() if k not in ('finds', 'tried')}), flush=True)
    return rec


def run_sc(name, T, seeds, seed0, cfgf='big.cfg', repair=120, stop_first=True):
    s = S[name]; p = P[s['pid']]; prog = s['prog']; n0 = len(prog)
    d = B + 'runs/sc/%s/' % name; os.makedirs(d, exist_ok=True)
    bc = d + 'best.csv'
    with open(bc, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'program']); w.writerow([s['pid'], json.dumps(prog)])
    cum, per, finds, first = 0.0, [], [], None
    for j in range(seeds):
        seed = seed0 + j
        jf = d + 'j%d.txt' % seed
        with open(jf, 'w') as f:
            f.write('J %s %d %d %d\n' % (s['pid'], int(T), seed, n0))
            for op, a, b, dd in prog: f.write('%s %d %d %d\n' % (op, a, b, dd))
        out = d + 'a%d.out' % seed
        try: os.remove(out)
        except OSError: pass
        c0 = cpu_children()
        cmd = ['nice', '-n', '10', BIN + 'slowcool', '--puzzles', R + '/data/puzzles.csv', '--best', bc, '--jobs', jf,
               '--threads', '1', '--secs', str(int(T)), '--cyc', str(int(T)), '--rb', '0.5', '--cfg', B + 'runs/src/' + cfgf,
               '--out', out, '--repair', str(repair), '--cpu', '1']
        with open(LOG + 'sc_%s_%d.log' % (name, seed), 'w') as lf:
            r = subprocess.run(cmd, cwd=d, stdout=lf, stderr=subprocess.STDOUT)
        c = cpu_children() - c0; cum += c
        progs, L = [], open(out).read().split('\n') if os.path.exists(out) else []
        i = 0
        while i < len(L):
            t = L[i].split()
            if len(t) == 4 and t[0] == 'R':
                n = int(t[3]); progs.append([[o, int(a), int(b), int(dd)] for o, a, b, dd in (L[i + 1 + k].split() for k in range(n))]); i += n + 1
            else: i += 1
        vline = [l for l in L if l.startswith('V ')]
        good = [q for q in progs if check(p, q) is None]; bad = len(progs) - len(good)
        endl = min([len(q) for q in good], default=None)
        per.append([seed, round(c, 1), endl, bad, int(vline[0].split()[2]) if vline else None, r.returncode])
        for q in good:
            if len(q) < n0:
                finds.append(dict(len=len(q), seed=seed, cum_cpu=round(cum, 1), prog=q))
                if first is None: first = round(cum, 1)
        if finds and stop_first: break
    rec = dict(engine='slowcool', start=name, pid=s['pid'], cls=s['cls'], n0=n0, target=s['target'], T=T, cfg=cfgf,
               seeds=per, cpu=round(cum, 1), best=min([f['len'] for f in finds], default=None), hit=bool(finds),
               at_target=any(f['len'] <= s['target'] for f in finds), first=first, finds=finds)
    open(OUT, 'a').write(json.dumps(rec) + '\n')
    print(json.dumps({k: v for k, v in rec.items() if k != 'finds'}), flush=True)
    return rec


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'vsa':
        run_vsa(a[1], float(a[2]), int(a[3]), *(float(x) for x in a[4:6]))
    elif a[0] == 'sc':
        run_sc(a[1], float(a[2]), int(a[3]), int(a[4]), *(a[5:6]))
    elif a[0] == 'plan':
        names, vsecs, T, seeds = a[1:-3], float(a[-3]), float(a[-2]), int(a[-1])
        for k, nm in enumerate(names):
            if os.path.exists(B + 'runs/STOP'): print('STOP file: stopping'); break
            run_vsa(nm, vsecs, 1000 + k)
            run_sc(nm, T, seeds, 2000 + 10 * k)
