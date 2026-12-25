#!/usr/bin/env python3
"""Mimic kaggle/runner.py SlowCool.run_A (and optionally B) for one puzzle/seed locally.
usage: drive.py PID SEED T CUT EXE SRCDIR OUTDIR [--full] [--end_rep 300] [--fin_rep 30] [--start FILE.json] [--env K=V ...]
CUT = fraction of T at which the A run is killed (runner: 0.4); --full: run to the end (B-like, no cut)."""
import argparse, csv, json, os, subprocess, sys, time
ROOT = '/home/user/classy/elf'
sys.path.insert(0, os.path.join(ROOT, 'src'))
csv.field_size_limit(10 ** 9)

def referee(sv, targets, limit, prog, nreg=48):
    reg = [None] * nreg
    for i, v in enumerate(sv): reg[i] = v
    need = set(targets) - set(sv)
    for k, (op, i, j, d) in enumerate(prog):
        a, b = reg[i], reg[j]
        if a is None or b is None: return 'undef %d' % k
        if op == '+': r = a + b
        elif op == '-':
            if a <= b: return 'neg'
            r = a - b
        elif op == '*': r = a * b
        else:
            if a % b: return 'inexact'
            r = a // b
        if r > limit or r < 1: return 'limit'
        reg[d] = r; need.discard(r)
    return 'missing %d' % len(need) if need else None

def ck_el(p):
    try:
        t = open(p).read().split()
        return float(t[0]) if len(t) >= 3 and t[-1] == 'END' else None
    except (OSError, ValueError):
        return None

def parse(path, pid):
    out, vs = [], []
    try: L = open(path).read().split('\n')
    except OSError: return out, vs
    i = 0
    while i < len(L):
        t = L[i].split()
        if len(t) == 4 and t[0] == 'R' and t[1] == pid:
            n = int(t[3]); out.append([[o, int(a), int(b), int(d)] for o, a, b, d in (L[i + 1 + j].split() for j in range(n))]); i += n + 1; continue
        if t and t[0] == 'V' and len(t) > 2 and t[1] == pid: vs.append(int(t[2]))
        i += 1
    return out, vs

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid'); ap.add_argument('seed', type=int); ap.add_argument('T', type=float); ap.add_argument('cut', type=float)
    ap.add_argument('exe'); ap.add_argument('src'); ap.add_argument('outdir')
    ap.add_argument('--full', action='store_true'); ap.add_argument('--end_rep', type=float, default=300); ap.add_argument('--fin_rep', type=float, default=30)
    ap.add_argument('--start'); ap.add_argument('--cfg', default='anneal.cfg'); ap.add_argument('--env', nargs='*', default=[])
    ap.add_argument('--rb', default='0.5'); ap.add_argument('--extra', default=''); ap.add_argument('--resume', action='store_true', help='B phase: resume the existing checkpoint, run to the end')
    a = ap.parse_args()
    pz = {r['id']: r for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'puzzles.csv')))}
    r = pz[a.pid]; sv = json.loads(r['starting_values']); tg = json.loads(r['targets']); lim = int(r['value_limit'])
    store = json.load(open(os.path.join(ROOT, 'store', 'best.json')))
    rec = store[a.pid]['prog']; prog = json.load(open(a.start)) if a.start else rec
    d = os.path.abspath(a.outdir); os.makedirs(d, exist_ok=True); ckd = os.path.join(d, 'ck'); os.makedirs(ckd, exist_ok=True)
    puz = os.path.join(ROOT, 'data', 'puzzles.csv')
    best_csv = os.path.join(d, 'best.csv')
    with open(best_csv, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'program']); w.writerow([a.pid, json.dumps(rec)])
    jf = os.path.join(d, 'j%d.txt' % a.seed)
    with open(jf, 'w') as f:
        f.write('J %s %d %d %d\n' % (a.pid, max(1, int(a.T)), a.seed, len(prog)))
        for op, x, y, z in prog: f.write('%s %d %d %d\n' % (op, x, y, z))
    env = dict(os.environ)
    for kv in a.env: k, v = kv.split('=', 1); env[k] = v
    def cmd(out, rep, finish=False):
        c = [a.exe, '--puzzles', puz, '--best', best_csv, '--jobs', jf, '--threads', '1', '--secs', '%d' % max(1, round(a.T)),
             '--cyc', '%d' % max(1, round(a.T)), '--rb', a.rb, '--cfg', os.path.join(a.src, a.cfg), '--out', out, '--ckdir', ckd, '--repair', '%g' % rep]
        if finish: c += ['--finish', '1']
        if a.extra and not finish: c += a.extra.split()
        return c
    ck = os.path.join(ckd, '%s_%d.ck' % (a.pid, a.seed))
    tag = ('b' if a.resume else 'a') + str(a.seed)
    out = os.path.join(d, tag + '.out')
    for p in (out,):
        try: os.remove(p)
        except OSError: pass
    t0 = time.time(); why = 'end'
    with open(os.path.join(d, tag + '.log'), 'w') as lf:
        pr = subprocess.Popen(cmd(out, a.end_rep), cwd=d, stdout=lf, stderr=subprocess.STDOUT, env=env)
        cut_at = None if (a.full or a.resume) else a.cut * a.T
        while True:
            try: pr.wait(timeout=1); break
            except subprocess.TimeoutExpired: pass
            if cut_at is not None and (ck_el(ck) or 0) >= cut_at:
                why = 'cut'; pr.kill(); pr.wait(); break
    secs = time.time() - t0
    progs, vs = parse(out, a.pid); fin_secs = 0; fprogs = []
    if why != 'end':
        for ext in ('', '.best'):
            p = ck + ext
            if not os.path.exists(p) and os.path.exists(p + '.tmp'): os.replace(p + '.tmp', p)
        fo = os.path.join(d, 'f%d.out' % a.seed)
        try: os.remove(fo)
        except OSError: pass
        t1 = time.time()
        rr = subprocess.run(cmd(fo, a.fin_rep, True), cwd=d, capture_output=True, text=True, env=env)
        open(os.path.join(d, 'f%d.log' % a.seed), 'w').write(rr.stdout + rr.stderr)
        fin_secs = time.time() - t1
        fprogs, fvs = parse(fo, a.pid); vs += fvs; progs += fprogs
    good = [q for q in progs if referee(sv, tg, lim, q) is None]
    bad = len(progs) - len(good)
    L = min(len(q) for q in good) if good else None
    res = {'pid': a.pid, 'seed': a.seed, 'T': a.T, 'cut': a.cut, 'why': why, 'secs': round(secs, 1), 'fin_secs': round(fin_secs, 1),
           'L': L, 'record': len(rec), 'start': len(prog), 'nprog': len(progs), 'invalid': bad, 'V': vs, 'exe': os.path.basename(a.exe), 'env': a.env, 'phase': tag[0]}
    if good:
        q = min(good, key=len); json.dump(q, open(os.path.join(d, '%s_%d.prog.json' % (tag, a.seed)), 'w'))
        if len(q) < len(rec):
            res['FIND'] = True
            json.dump({a.pid: {'len': len(q), 'prog': q}}, open(os.path.join(d, 'FIND_%s_%d.json' % (tag, a.seed)), 'w'))
    print(json.dumps(res)); sys.stdout.flush()
    with open(os.path.join(d, 'results.jsonl'), 'a') as f: f.write(json.dumps(res) + '\n')

main()
