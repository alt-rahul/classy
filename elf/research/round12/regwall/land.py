#!/usr/bin/env python3
"""land.py - land a value set that is shorter than the store but does not fit 48 registers.

Runs land48_bin (superset annealer over order + recipe + implied value set, length cap Lt) on one
puzzle and, if it finds a schedule at <= 48 registers with at most Lt values, builds the register
program, validates it with src/validate.py and writes found/<pid>.json ({pid: program}).

Input set (one of):
  --steps FILE   list of [value, op, a, b] (operands by value), or {pid: [...]} / {pid: {"steps": [...]}}
  --prog FILE    register program JSON (list of [op, i, j, d]; --nreg-in registers), or {pid: prog}
  --store        the store program of the puzzle (positive control / equal-length walk)
  --valuesfrom FILE  JSON list of values (recipes found inside the set)
Options: --lt N (max computed values; default store length - 1), --secs, --round, --spares, --lambda,
--remat R, --seed, --extra "raw args for land48_bin".

usage: nice -n 15 python3 land.py scored_0450 --steps sets/scored_0450_258_vb.json --secs 600
"""
import argparse, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common, validate  # noqa: E402

BIN = os.path.join(HERE, 'land48_bin')
OPS = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b}


def build_bin():
    src = os.path.join(HERE, 'land48.cpp')
    if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(src):
        subprocess.run(['g++', '-O2', '-march=native', '-o', BIN, src], check=True)


def prog_steps(sv, prog, nreg=64):
    reg = [None] * nreg
    for i, v in enumerate(sv):
        reg[i] = v
    out = []
    for op, i, j, d in prog:
        a, b = reg[i], reg[j]
        r = OPS[op](a, b)
        out.append((r, op, a, b))
        reg[d] = r
    return out


def check_steps(p, steps):
    have = set(p.sv)
    for v, op, a, b in steps:
        assert a in have and b in have, ('operand not available', v, op, a, b)
        assert OPS[op](a, b) == v and 1 <= v <= p.limit and (op != '/' or a % b == 0), ('bad step', v, op, a, b)
        assert op != '-' or a > b
        have.add(v)
    miss = set(p.targets) - have
    assert not miss, ('missing targets', len(miss))


def alloc(sv, steps, nreg=48):
    """Register allocation for a step list (values may repeat: rematerialisation). Each operand reads
    the latest instance of its value made before the step. Returns a program or None."""
    k = len(sv)
    latest = {v: ('s', i) for i, v in enumerate(sv)}
    reads = []          # per step: instance ids of operands
    lastuse = {}
    for i, (v, op, a, b) in enumerate(steps):
        ia, ib = latest[a], latest[b]
        reads.append((ia, ib))
        lastuse[ia] = i
        lastuse[ib] = i
        latest[v] = ('c', i)
    reg = {}
    free = []
    for i in range(k):
        inst = ('s', i)
        if inst in lastuse:
            reg[inst] = i
        else:
            free.append(i)
    free += list(range(k, nreg))
    free = sorted(free, reverse=True)
    prog = []
    for i, (v, op, a, b) in enumerate(steps):
        ia, ib = reads[i]
        ra, rb = reg[ia], reg[ib]
        for inst in {ia, ib}:
            if lastuse[inst] == i:
                free.append(reg.pop(inst))
        if not free:
            return None
        d = free.pop()
        prog.append([op, ra, rb, d])
        inst = ('c', i)
        if lastuse.get(inst, -1) > i:
            reg[inst] = d
        else:
            free.append(d)
    return prog


def peak_of(sv, steps):
    """registers needed (live across + 1) of a step list, latest-instance reads."""
    for n in range(len(sv) + 1, 4096):
        if alloc(sv, steps, n) is not None:
            return n
    return None


def values_to_steps(p, vals):
    """A valid step list for a value set (values only): repeatedly derive any value whose recipe
    a op b uses values already available (starts first)."""
    have = set(p.sv)
    left = [v for v in dict.fromkeys(vals) if v not in have]
    S = set(left) | have
    out = []
    while left:
        nxt = []
        for v in left:
            r = None
            for b in have:
                if v - b in have and v - b >= 1: r = ('+', v - b, b); break
                if v + b in S and v + b in have: r = ('-', v + b, b); break
                if v % b == 0 and v // b in have and b > 1 and v // b > 1: r = ('*', v // b, b); break
                if v * b <= p.limit and v * b in have and b > 1: r = ('/', v * b, b); break
                if v == 1: r = ('/', b, b); break
            if r is None:
                nxt.append(v)
            else:
                out.append((v,) + r); have.add(v)
        if len(nxt) == len(left):
            raise SystemExit('value set not derivable: %d values stuck' % len(nxt))
        left = nxt
    return out


def load_input(p, a, st):
    if a.values:
        txt = open(a.values).read().strip()
        if txt.startswith('['):
            vals = json.loads(txt)
        else:   # tw_dump / fleet line "id tag n v1 .. vn" (first line for this puzzle)
            ln = [l for l in txt.split('\n') if l.split()[0] == p.id][0].split()
            vals = [int(x) for x in ln[3:]]
        return values_to_steps(p, vals)
    if a.store:
        return prog_steps(p.sv, st[p.id]['prog'], 48)
    if a.prog:
        d = json.load(open(a.prog))
        if isinstance(d, dict):
            d = d[p.id]
        return prog_steps(p.sv, d, a.nreg_in)
    if a.steps:
        d = json.load(open(a.steps))
        if isinstance(d, dict):
            d = d.get(p.id, d)
            d = d['steps'] if isinstance(d, dict) else d
        return [tuple(s) for s in d]
    raise SystemExit('need --steps, --prog or --store')


def run(p, steps, lt, args, log=print):
    build_bin()
    check_steps(p, steps)
    T = [t for t in p.targets if t not in set(p.sv)]
    lines = ['%d %d %d %d' % (p.limit, len(p.sv), len(T), lt), ' '.join(map(str, p.sv)), ' '.join(map(str, T)),
             str(len(steps))]
    lines += ['%d %s %d %d' % (v, op, x, y) for v, op, x, y in steps]
    t0 = time.time()
    res = subprocess.run([BIN] + [str(x) for x in args], input='\n'.join(lines) + '\n', capture_output=True, text=True)
    if res.returncode != 0:
        log(res.stderr[-3000:])
        raise SystemExit('land48 failed rc=%d' % res.returncode)
    out = res.stdout.strip().split('\n')
    h = out[0].split()
    assert h[0] == 'RESULT'
    pk, M = int(h[1]), int(h[2])
    new = []
    for ln in out[1:]:
        v, op, x, y = ln.split()
        new.append((int(v), op, int(x), int(y)))
    return pk, M, new, res.stderr, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid')
    ap.add_argument('--steps'); ap.add_argument('--prog'); ap.add_argument('--store', action='store_true')
    ap.add_argument('--values', help='JSON list of values, or a tw_dump/fleet line "id tag n v1..vn"')
    ap.add_argument('--nreg-in', type=int, default=64)
    ap.add_argument('--lt', type=int, default=None)
    ap.add_argument('--secs', type=float, default=120)
    ap.add_argument('--round', type=float, default=20)
    ap.add_argument('--spares', type=int, default=120)
    ap.add_argument('--lam', type=float, default=30)
    ap.add_argument('--remat', type=int, default=0)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--extra', default='')
    ap.add_argument('--tag', default='regwall12')
    ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--save-best', help='write the best schedule (steps) here even if it does not fit')
    a = ap.parse_args()
    P = {q.id: q for q in common.load_puzzles()}
    p = P[a.pid]
    st = common.load_store()
    store_len = st[p.id]['len']
    lt = a.lt if a.lt is not None else store_len - 1
    steps = load_input(p, a, st)
    distinct = len({s[0] for s in steps} - set(p.sv))
    print('%s: input %d steps (%d distinct values), store %d, cap %d, input peak %s' % (
        p.id, len(steps), distinct, store_len, lt, peak_of(p.sv, steps)))
    args = ['--secs', a.secs, '--round', a.round, '--spares', a.spares, '--lambda', a.lam, '--seed', a.seed,
            '--remat', a.remat] + a.extra.split()
    pk, M, new, err, wall = run(p, steps, lt, args)
    if not a.quiet:
        for ln in err.strip().split('\n'):
            if 'NEW BEST' in ln or ln.startswith('round') or 'done' in ln or ln.startswith('[') or ln.startswith('walk') or ln.startswith('xwalk'):
                print('  ' + ln.strip())
    print('%s: land48 peak %d with %d values (cap %d), %.0f s' % (p.id, pk, M, lt, wall))
    if a.save_best:
        json.dump({p.id: [list(s) for s in new]}, open(a.save_best, 'w'))
    if new:
        check_steps(p, new)
        print('  check: peak by allocation %s' % peak_of(p.sv, new))
    if pk <= 48 and M <= lt:
        prog = alloc(p.sv, new, 48)
        err48 = validate.run(p.sv, p.targets, p.limit, prog, 48) if prog else 'alloc failed'
        print('  validate: %s, length %d (store %d)' % (err48 or 'OK', len(prog) if prog else -1, store_len))
        if not err48 and len(prog) < store_len:
            os.makedirs(os.path.join(HERE, 'found'), exist_ok=True)
            fn = os.path.join(HERE, 'found', '%s.json' % p.id)
            json.dump({p.id: prog}, open(fn, 'w'))
            print('  PASS: saved %s (%d < %d)' % (fn, len(prog), store_len))
            return 0
    return 1


if __name__ == '__main__':
    sys.exit(main())
