#!/usr/bin/env python3
"""Strong offline re-check of value sets dumped by tw_rc (lines "TAG pid k t cost best n v1..vn") with the round 12
regwall scheduler (land48_bin --mode batch): each set in up to --orders random orders, --eval CPU-s each, stop at
the first fit. A fit with cost < store length is turned into a register program, validated with src/validate.py
and written to found/<pid>.json.
usage: python3 recheck48.py DUMP [--tags F,D] [--sample N] [--seed 1] [--eval 5] [--orders 3] [--pid P]"""
import argparse, json, os, random, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
RW = os.path.join(ROOT, 'research', 'round12', 'regwall')
sys.path.insert(0, RW); sys.path.insert(0, os.path.join(ROOT, 'src'))
import land, common, validate  # noqa: E402

def cpu_children():
    t = os.times(); return t.children_user + t.children_system

def check_set(p, vals, evalsecs, orders, seed, tmpdir):
    T = [t for t in p.targets if t not in set(p.sv)]
    hdr = '\n'.join(['%d %d %d %d' % (p.limit, len(p.sv), len(T), 100000), ' '.join(map(str, p.sv)), ' '.join(map(str, T)), '0']) + '\n'
    res = []
    for o in range(orders):
        rnd = random.Random(seed * 1000 + o); w = list(vals); rnd.shuffle(w)
        fn = os.path.join(tmpdir, 'set.txt'); open(fn, 'w').write('%s x %d %s\n' % (p.id, len(w), ' '.join(map(str, w))))
        r = subprocess.run(['nice', '-n', '15', land.BIN, '--mode', 'batch', '--sets', fn, '--eval', str(evalsecs), '--evalcycles', '2',
                            '--seed', str(seed * 100 + o + 1), '--log', '0'], input=hdr, capture_output=True, text=True)
        out = r.stdout.strip().split('\n'); peak, over, M, steps = None, None, None, []
        for i, ln in enumerate(out):
            f = ln.split()
            if f and f[0] == 'SET' and len(f) > 10: M, peak, over = int(f[6]), int(f[8]), int(f[10])
            if f and f[0] == 'RESULT':
                steps = [(int(a), b, int(c), int(d)) for a, b, c, d in (x.split() for x in out[i + 1:])]
                break
        res.append((peak, over, M))
        if peak is not None and peak <= 48: return True, res, steps
    return False, res, []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dump'); ap.add_argument('--tags', default='F,D'); ap.add_argument('--sample', type=int, default=0)
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--eval', type=float, default=5); ap.add_argument('--orders', type=int, default=3)
    ap.add_argument('--pid'); ap.add_argument('--maxcpu', type=float, default=1e9)
    a = ap.parse_args()
    P = {q.id: q for q in common.load_puzzles()}; st = common.load_store()
    land.build_bin()
    rows = []
    for ln in open(a.dump):
        f = ln.split()
        if not f or f[0] not in a.tags.split(',') or len(f) < 8: continue
        if a.pid and f[1] != a.pid: continue
        n = int(f[6]); vals = [int(x) for x in f[7:7 + n]]
        if len(vals) != n: continue
        rows.append((f[0], f[1], int(f[2]), int(f[4]), int(f[5]), vals))
    if a.sample and len(rows) > a.sample:
        rows = random.Random(a.seed).sample(rows, a.sample); rows.sort(key=lambda r: (r[1], r[2]))
    c0 = cpu_children(); nfit = 0
    with tempfile.TemporaryDirectory() as td:
        for tag, pid, k, c, best, vals in rows:
            if cpu_children() - c0 > a.maxcpu: print('cpu budget reached'); break
            p = P[pid]; t0 = cpu_children()
            ok, res, steps = check_set(p, vals, a.eval, a.orders, a.seed + k, td)
            nfit += ok
            msg = ''
            if ok and steps:
                prog = land.alloc(p.sv, steps, 48)
                err = validate.run(p.sv, p.targets, p.limit, prog, 48) if prog else 'alloc failed'
                msg = 'validate %s len %d store %d' % (err or 'OK', len(prog) if prog else -1, st[pid]['len'])
                if not err and len(prog) < st[pid]['len']:
                    os.makedirs(os.path.join(HERE, 'found'), exist_ok=True)
                    fn = os.path.join(HERE, 'found', '%s_%d.json' % (pid, len(prog)))
                    json.dump({pid: prog}, open(fn, 'w')); msg += ' SAVED ' + fn
            print('%s %s %d c %d best %d fit %d orders %s cpu %.1f %s' % (tag, pid, k, c, best, ok, ' '.join('%s/%s/%s' % r for r in res), cpu_children() - t0, msg), flush=True)
    print('TOTAL sets %d fit %d cpu %.1f' % (len(rows), nfit, cpu_children() - c0))

if __name__ == '__main__':
    main()
