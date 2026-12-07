#!/usr/bin/env python3
"""lat.py: exact exchange over the divisor lattice (round 9 PLAN.md section 6).

Given a puzzle and a valid program for it, build a global value universe U:
  - every divisor of every target,
  - every value of the current program (and the starts, the targets),
  - for every target T and every current value c < SMALL: T + c, T - c and their divisors,
  - every value one instruction away from two current values, if < SMALL,
(capped at --cap values), every recipe inside U (a + b = c and a * b = c, with the - and / orientations), and ask
CP-SAT for the smallest acyclic value set that derives every target (Boolean per value, integer level per value,
each chosen non-start value has exactly one chosen recipe whose operands sit at lower levels). The result is
scheduled into the puzzle's registers and validated with an exact copy of the competition validator.

Standalone (Kaggle kernel or here; needs ortools and numpy, uses coreutils `factor` when present):
  python3 lat.py --pid scored_0872 --prog cur.json [--puzzles data/puzzles.csv] [--time 120] [--rounds 1]
                 [--out found.json] [--workers 1]
cur.json is a JSON list of [op, i, j, d] (the store's 'prog' format). With --out, a strictly shorter validated
program is written there in the same format. Exit code 0 always; the last stdout line is a JSON summary.
"""
import argparse, collections, csv, json, math, os, random, shutil, subprocess, sys, time

csv.field_size_limit(10 ** 9)
HERE = os.path.dirname(os.path.abspath(__file__))
SMALL = 10 ** 5


# ------------------------------------------------------------------ validator (exact copy of src/validate.py run())
def vrun(sv, targets, limit, prog, nreg=48):
    if not isinstance(prog, list): return 'not list'
    if len(prog) > 4096: return 'too long'
    reg = [None] * nreg
    for i, v in enumerate(sv): reg[i] = v
    need = set(targets) - set(sv)
    for k, ins in enumerate(prog):
        if not (isinstance(ins, list) and len(ins) == 4): return f'bad ins {k}'
        op, i, j, d = ins
        if op not in '+-*/' or len(op) != 1: return f'bad op {k}'
        for x in (i, j, d):
            if type(x) is not int or not 0 <= x < nreg: return f'bad reg {k}'
        a, b = reg[i], reg[j]
        if a is None or b is None: return f'undef {k}'
        if op == '+': r = a + b
        elif op == '-':
            if a <= b: return f'neg {k}'
            r = a - b
        elif op == '*': r = a * b
        else:
            if a % b: return f'inexact {k}'
            r = a // b
        if r > limit or r < 1: return f'limit {k}'
        reg[d] = r
        need.discard(r)
    return 'missing %d' % len(need) if need else None


class Puzzle:
    def __init__(self, row):
        self.id = row['id']; self.sv = json.loads(row['starting_values']); self.targets = json.loads(row['targets'])
        self.limit = int(row['value_limit']); self.nreg = int(row['registers'])


def load_puzzle(pid, path):
    for r in csv.DictReader(open(path)):
        if r['id'] == pid: return Puzzle(r)
    raise SystemExit('no puzzle %s in %s' % (pid, path))


def check(p, prog):
    return vrun(p.sv, p.targets, p.limit, prog, p.nreg)


# ------------------------------------------------------------------ factoring
def _is_prime(n):
    if n < 2: return False
    for q in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % q == 0: return n == q
    d, s = n - 1, 0
    while d % 2 == 0: d //= 2; s += 1
    for a in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        x = pow(a, d, n)
        if x in (1, n - 1): continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1: break
        else: return False
    return True


def _rho(n):
    if n % 2 == 0: return 2
    rnd = random.Random(n)
    while True:
        y, c, m = rnd.randrange(1, n), rnd.randrange(1, n), 128
        g = r = q = 1
        while g == 1:
            x = y
            for _ in range(r): y = (y * y + c) % n
            k = 0
            while k < r and g == 1:
                ys = y
                for _ in range(min(m, r - k)): y = (y * y + c) % n; q = q * abs(x - y) % n
                g = math.gcd(q, n); k += m
            r *= 2
        if g == n:
            g = 1
            while g == 1: ys = (ys * ys + c) % n; g = math.gcd(abs(x - ys), n)
        if g != n: return g


def _factor_py(n, out):
    if n == 1: return
    for q in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47):
        while n % q == 0: out[q] += 1; n //= q
    if n == 1: return
    if _is_prime(n): out[n] += 1; return
    d = _rho(n); _factor_py(d, out); _factor_py(n // d, out)


def factorize(nums):
    """dict n -> Counter(prime -> exponent)."""
    nums = sorted(set(int(x) for x in nums if x >= 1))
    res = {}
    exe = shutil.which('factor')
    if exe and nums:
        try:
            out = subprocess.run([exe], input='\n'.join(map(str, nums)) + '\n', capture_output=True, text=True,
                                 timeout=600).stdout
            for line in out.strip().split('\n'):
                a, b = line.split(':')
                res[int(a)] = collections.Counter(int(x) for x in b.split())
        except Exception:
            res = {}
    for n in nums:
        if n not in res:
            c = collections.Counter(); _factor_py(n, c); res[n] = c
    return res


def divisors(f, cap=None):
    ds = [1]
    for q, e in f.items():
        ds = [x * q ** k for x in ds for k in range(e + 1)]
        if cap and len(ds) > cap: return None
    return ds


# ------------------------------------------------------------------ program <-> value DAG
OPF = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b}


def value_dag(p, prog):
    """first-occurrence derivation of each non-start value: dict v -> (op, a, b), and the order."""
    regs = [None] * p.nreg
    for i, v in enumerate(p.sv): regs[i] = v
    seen = set(p.sv); rec = {}; order = []
    for op, i, j, d in prog:
        a, b = regs[i], regs[j]; r = OPF[op](a, b); regs[d] = r
        if r not in seen:
            seen.add(r); order.append(r)
            rec[r] = (op, max(a, b), min(a, b)) if op in '+*' else (op, a, b)   # canonical operand order
    return rec, order


def needed(p, rec):
    S = set(p.sv); need = set(); st = [t for t in p.targets if t not in S]
    while st:
        v = st.pop()
        if v in need or v in S: continue
        need.add(v); op, a, b = rec[v]; st += [a, b]
    return need


# ------------------------------------------------------------------ universe
def build_universe(p, cur, small=SMALL, cap=20000, mode='pairs'):
    """cur: set of current non-start values. Returns sorted list U, a dict of part sizes, and the small core.
    mode 'full': every divisor of every T +- c (the spec; 5-15M triples, too big for CP-SAT);
    mode 'pairs': a divisor d of m = T +- c only as a factor pair (d, m/d) with one side already in the core
    (starts, current values, targets, target divisors, pair neighbours)."""
    L = p.limit; S = set(p.sv); T = set(p.targets)
    core = set(S) | set(cur) | T
    info = {}
    fac = factorize(T)
    tdiv = set()
    for t in T:
        ds = divisors(fac[t], cap=200000)
        if ds: tdiv.update(ds)
    tdiv.discard(1)
    info['tdiv'] = len(tdiv - core)
    core |= tdiv
    # one instruction from two current values, < small
    C = sorted(set(cur) | S); nb = set()
    for i, a in enumerate(C):
        for b in C[i:]:
            for v in (a + b, b - a, a * b, b // a if b % a == 0 else 0):
                if 1 <= v < small: nb.add(v)
    info['pairnb'] = len(nb - core)
    if mode != 'lattice': core |= nb   # 'lattice': no pair neighbours (small layer = current smalls + target divisors)
    # T +- c and their divisors
    sm = [c for c in C if c < small]
    tpm = set()
    for t in T:
        for c in sm:
            if t + c <= L: tpm.add(t + c)
            if t - c >= 1: tpm.add(t - c)
    tpm -= core
    info['tpm'] = len(tpm)
    room = max(0, cap - len(core))
    U = set(core)
    if len(tpm) > room:   # keep the offsets by the smallest c first
        rank = sorted(tpm, key=lambda v: min(abs(v - t) for t in T))
        tpm = set(rank[:room])
    U |= tpm
    room = cap - len(U)
    fac2 = factorize(tpm)
    extra = collections.Counter()
    for v in tpm:
        ds = divisors(fac2[v], cap=5000) or []
        for d in ds:
            if mode in ('pairs', 'lattice'):
                if 1 < d < v and d in core and v // d not in U: extra[v // d] += 1
            elif d > 1 and d not in U: extra[d] += 1
    info['tpmdiv'] = len(extra)
    if len(extra) > room:   # prefer divisors shared by several T +- c, then the larger ones (cofactors of small ones)
        keep = sorted(extra, key=lambda d: (-extra[d], -d))[:max(room, 0)]
    else:
        keep = list(extra)
    U |= set(keep)
    U = sorted(v for v in U if 1 <= v <= L)
    info['U'] = len(U)
    score = {v for v in core if v < small}   # small core: starts, current, small target divisors, pair neighbours
    info['score'] = len(score)
    return U, info, score


def triples(U, anchors=None):
    """additive (x, y, x+y) and multiplicative (x, y, x*y) triples inside U, x <= y.
    anchors: if given, an additive triple is kept only if one of its three values is an anchor (multiplicative: all)."""
    import numpy as np
    Ua = np.array(U, dtype=np.int64); n = len(Ua)
    def member(b):
        pos = np.searchsorted(Ua, b); pos[pos >= n] = 0
        return Ua[pos] == b
    add, mul = set(), set()
    if anchors is None:
        for c in U:
            a = Ua[:np.searchsorted(Ua, c // 2, side='right')]; b = c - a; ok = member(b)
            for x, y in zip(a[ok].tolist(), b[ok].tolist()): add.add((x, y, c))
    else:
        for z in sorted(set(anchors) & set(U)):
            b = Ua + z; ok = member(b)              # z as an operand: x + z in U
            for x, c in zip(Ua[ok].tolist(), b[ok].tolist()): add.add((min(x, z), max(x, z), c))
            a = Ua[:np.searchsorted(Ua, z // 2, side='right')]; b = z - a; ok = member(b)   # z as the sum
            for x, y in zip(a[ok].tolist(), b[ok].tolist()): add.add((x, y, z))
    for c in U:
        if c < 4: continue
        a = Ua[:np.searchsorted(Ua, math.isqrt(c), side='right')]; a = a[a > 1]; a = a[c % a == 0]
        if len(a):
            b = c // a; ok = member(b)
            for x, y in zip(a[ok].tolist(), b[ok].tolist()): mul.add((x, y, c))
    return add, mul


def build_recipes(p, U, anchors=None):
    """directed recipes (v, op, a, b) from the triples: c = a+b, a = c-b, b = c-a; c = a*b, a = c/b, b = c/a."""
    S = set(p.sv)
    add, mul = triples(U, anchors)
    out = []
    for x, y, c in add:
        out.append((c, '+', y, x))
        if x != y: out.append((x, '-', c, y)); out.append((y, '-', c, x))
    for x, y, c in mul:
        out.append((c, '*', y, x))
        if x != y: out.append((x, '/', c, y)); out.append((y, '/', c, x))
    if 1 in set(U) and 1 not in S:
        s0 = p.sv[0]; out.append((1, '/', s0, s0))
    return [r for r in out if r[0] not in S]


def prune(p, U, recipes):
    """forward (derivable from the starts) and backward (useful for a target) closure."""
    S = set(p.sv); T = set(p.targets) - S
    F = set(S)
    by_op = collections.defaultdict(list)
    for r in recipes:
        by_op[r[2]].append(r)
        if r[3] != r[2]: by_op[r[3]].append(r)
    # forward: BFS by operand availability
    stk = list(S)
    pend = collections.Counter()
    while stk:
        o = stk.pop()
        for r in by_op[o]:
            v, op, a, b = r
            if v in F: continue
            if a in F and b in F:
                F.add(v); stk.append(v)
    rec = [r for r in recipes if r[0] in F and r[2] in F and r[3] in F]
    by_v = collections.defaultdict(list)
    for r in rec: by_v[r[0]].append(r)
    B = set(); stk = [t for t in T]
    while stk:
        v = stk.pop()
        if v in B or v in S: continue
        B.add(v)
        for r in by_v[v]:
            for o in (r[2], r[3]):
                if o not in B and o not in S: stk.append(o)
    rec = [r for r in rec if r[0] in B]
    missing = [t for t in T if t not in F]
    return B, rec, missing


# ------------------------------------------------------------------ CP-SAT model
def solve(p, B, rec, hint, n_le, tl, workers=1, seed=1, dmax=None, log=False, minimize=True):
    from ortools.sat.python import cp_model
    S = set(p.sv); T = set(p.targets) - S
    V = sorted(B)
    by_v = collections.defaultdict(list)
    for r in rec: by_v[r[0]].append(r)
    D = dmax or (n_le + 1)
    m = cp_model.CpModel()
    x = {v: m.NewBoolVar('') for v in V}
    lv = {v: m.NewIntVar(1, D, '') for v in V}
    ys = {}
    for v in V:
        lits = []
        for r in by_v[v]:
            _, op, a, b = r
            y = m.NewBoolVar(''); ys[r] = y; lits.append(y)
            for o in {a, b}:
                if o in S: continue
                m.AddImplication(y, x[o])
                m.Add(lv[v] >= lv[o] + 1).OnlyEnforceIf(y)
        m.Add(sum(lits) == x[v])
    for t in T: m.Add(x[t] == 1)
    obj = sum(x.values())
    m.Add(obj <= n_le)
    if minimize: m.Minimize(obj)
    # hint: the current program (needed values only)
    if hint is not None:
        hrec, hdep = hint
        for v in V:
            inc = v in hrec
            m.AddHint(x[v], 1 if inc else 0)
            if inc: m.AddHint(lv[v], min(hdep[v], D))
            for r in by_v[v]:
                m.AddHint(ys[r], 1 if inc and (r[1], r[2], r[3]) == hrec[v] else 0)
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = tl; s.parameters.num_workers = workers; s.parameters.random_seed = seed
    s.parameters.log_search_progress = log
    if workers == 1 and os.environ.get('LAT_INTERLEAVE', '1') == '1':
        s.parameters.interleave_search = True   # run the portfolio (LNS included) interleaved on one thread
    if os.environ.get('LAT_LIGHT', '1') == '1':   # the model is large; keep presolve short
        s.parameters.max_presolve_iterations = 1; s.parameters.cp_model_probing_level = 0
        s.parameters.symmetry_level = 0
    t0 = time.time()
    st = s.Solve(m)
    res = {'status': s.StatusName(st), 'bound': s.BestObjectiveBound(), 't': round(time.time() - t0, 1)}
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None, None, res
    res['obj'] = int(round(s.ObjectiveValue())) if minimize else sum(s.Value(x[v]) for v in V)
    chosen, level = {}, {}
    for v in V:
        if s.Value(x[v]):
            for r in by_v[v]:
                if s.Value(ys[r]): chosen[v] = (r[1], r[2], r[3]); level[v] = s.Value(lv[v]); break
    return chosen, level, res


def solve_sub(avail, need, V, by_v, hint, n_le, tl, seed=1, interleave=False):
    """min number of chosen values of V that derive every value of need from avail (level 0).
    by_v: v -> list of (op, a, b); operands must be in avail or V. hint: v -> (op, a, b) (a feasible choice)."""
    from ortools.sat.python import cp_model
    V = [v for v in V if v not in avail]
    Vs = set(V)
    m = cp_model.CpModel()
    x = {v: m.NewBoolVar('') for v in V}
    D = n_le + 1
    lv = {v: m.NewIntVar(1, D, '') for v in V}
    ys = {}
    for v in V:
        lits = []
        for r in by_v.get(v, ()):
            op, a, b = r
            if not ((a in avail or a in Vs) and (b in avail or b in Vs)): continue
            y = m.NewBoolVar(''); ys[(v, r)] = y; lits.append(y)
            for o in {a, b}:
                if o in avail: continue
                m.AddImplication(y, x[o]); m.Add(lv[v] >= lv[o] + 1).OnlyEnforceIf(y)
        if lits: m.Add(sum(lits) == x[v])
        else: m.Add(x[v] == 0)
    for t in need:
        if t not in avail: m.Add(x[t] == 1)
    obj = sum(x.values())
    m.Add(obj <= n_le); m.Minimize(obj)
    if hint:
        dep = {}
        def dp(v):
            if v in avail: return 0
            if v not in dep: op, a, b = hint[v]; dep[v] = 1 + max(dp(a), dp(b))
            return dep[v]
        for v in V:
            inc = v in hint
            m.AddHint(x[v], 1 if inc else 0)
            if inc: m.AddHint(lv[v], min(dp(v), D))
        for (v, r), y in ys.items(): m.AddHint(y, 1 if hint.get(v) == r else 0)
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds = tl; s.parameters.num_workers = 1; s.parameters.random_seed = seed
    if interleave: s.parameters.interleave_search = True
    st = s.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None, s.StatusName(st)
    ch = {}
    for (v, r), y in ys.items():
        if s.Value(y) and s.Value(x[v]): ch[v] = r
    return ch, s.StatusName(st)


def prune_needed(p, rec):
    S = set(p.sv); need = set(); st = [t for t in p.targets if t not in S]
    while st:
        v = st.pop()
        if v in need or v in S: continue
        need.add(v); op, a, b = rec[v]; st += [a, b]
    return {v: rec[v] for v in need}


def cones(p, rec):
    S = set(p.sv); out = {}
    for t in dict.fromkeys(p.targets):
        if t in S: continue
        c = set(); st = [t]
        while st:
            v = st.pop()
            if v in c or v in S: continue
            c.add(v); op, a, b = rec[v]; st += [a, b]
        out[t] = c
    return out


def lns(p, prog, budget, tl_sub=6.0, rebuild=120, seed=1, mode='pairs', rmin=3, rmax=14, dmax=2, l1cap=8,
        p_eq=0.5, verbose=True, sched_every=True):
    """LNS over the exact model: free the exclusive cones of k targets, keep the rest of the program as level-0 values,
    and solve the freed part exactly over the universe (recipes reachable backwards within dmax new values).
    Returns (best scheduled program, log dict)."""
    rng = random.Random(seed)
    S = set(p.sv); T = [t for t in dict.fromkeys(p.targets) if t not in S]; Tset = set(T)
    cur = prune_needed(p, value_dag(p, prog)[0])
    best_len = len(prog); best_prog = prog
    t0 = time.time(); t_end = t0 + budget
    stats = collections.Counter(); hist = [(0.0, len(prog))]
    while time.time() < t_end:
        U, info, _ = build_universe(p, set(cur), mode=mode)
        recipes = build_recipes(p, U, S | set(cur) | set(T))
        by_v = collections.defaultdict(list)
        for v, op, a, b in recipes: by_v[v].append((op, a, b))
        for v, r in cur.items():
            if r not in by_v[v]: by_v[v].append(r)
        Uset = set(U)
        stats['rebuilds'] += 1
        if verbose: print(p.id, 'rebuild at %.0fs cur %d U %d recipes %d' % (time.time() - t0, len(cur), len(U), len(recipes)), flush=True)
        t_round = time.time() + rebuild
        while time.time() < min(t_round, t_end):
            # region R: a random connected, convex set of program values (operand / user links)
            users = collections.defaultdict(set)
            for v, (op, a, b) in cur.items():
                users[a].add(v); users[b].add(v)
            size = rng.randint(rmin, rmax)
            seedv = rng.choice(list(cur)); R = {seedv}; fr = [seedv]
            while fr and len(R) < size:
                v = fr.pop(rng.randrange(len(fr)))
                nb = [o for o in cur[v][1:] if o in cur] + list(users[v])
                rng.shuffle(nb)
                for o in nb:
                    if o not in R and len(R) < size: R.add(o); fr.append(o)
                if not fr and len(R) < size:
                    rest = [v for v in cur if v not in R]
                    if rest: o = rng.choice(rest); R.add(o); fr.append(o)
            def closure(start, nxt):
                seen = set(); st = list(start)
                while st:
                    v = st.pop()
                    for o in nxt(v):
                        if o not in seen: seen.add(o); st.append(o)
                return seen
            desc = closure(R, lambda v: users[v])
            anc = closure(R, lambda v: [o for o in cur[v][1:] if o in cur] if v in cur else [])
            R |= (desc & anc)
            if len(R) > 2 * rmax: stats['bigR'] += 1; continue
            desc = closure(R, lambda v: users[v])
            fixed = set(cur) - R
            avail = S | (fixed - desc)
            chosen = sorted(v for v in R if v in Tset or any(u in fixed for u in users[v]))
            F = R
            # sub-universe: R, plus L1 = universe values one op from two values of base = avail | R.
            # R values: recipes over base | L1; L1 values: recipes over base, plus (sampled) recipes over L1 (chains)
            base = avail | R
            Bl = sorted(base); L1 = set()
            for ia, a in enumerate(Bl):
                for b in Bl[ia:]:
                    for w in (a + b, b - a, a * b, b // a if b % a == 0 else 0):
                        if w in Uset and w not in base: L1.add(w)
            sub = {}
            for v in R:
                sub[v] = [r for r in by_v[v] if (r[1] in base or r[1] in L1) and (r[2] in base or r[2] in L1)]
            used = {o for rs in sub.values() for r in rs for o in r[1:] if o in L1}
            for u in used:
                rs0 = [r for r in by_v[u] if r[1] in base and r[2] in base]
                rs1 = [r for r in by_v[u] if not (r[1] in base and r[2] in base) and (r[1] in base or r[1] in used)
                       and (r[2] in base or r[2] in used)]
                if len(rs1) > l1cap: rs1 = rng.sample(rs1, l1cap)
                sub[u] = rs0 + rs1
            V = set(R) | used
            nrec = sum(len(x) for x in sub.values())
            stats['nrec'] += nrec
            hint = {v: cur[v] for v in F}
            ch, status = solve_sub(avail, chosen, V, sub, hint, len(F), tl_sub, seed=rng.randrange(1 << 30))
            stats['subs'] += 1; stats[status] += 1
            if ch is None: continue
            # keep only what the chosen targets need
            new = dict((v, cur[v]) for v in fixed); new.update(ch)
            try: new = prune_needed(p, new)
            except KeyError: stats['broken'] += 1; continue
            if len(new) < len(cur) or (len(new) == len(cur) and set(new) != set(cur) and rng.random() < p_eq):
                if len(new) < len(cur): stats['gain'] += len(cur) - len(new)
                else: stats['eq'] += 1
                cur = new
                if len(cur) < best_len:
                    pr = schedule_many(p, cur, {}, tries=50, seed=rng.randrange(1 << 30)) if sched_every else None
                    if pr is not None and len(pr) < best_len:
                        best_len = len(pr); best_prog = pr; hist.append((round(time.time() - t0, 1), best_len))
                        if verbose: print(p.id, '  best %d at %.0fs (need %d |R|=%d |V|=%d)' % (best_len, time.time() - t0, len(chosen), len(F), len(V)), flush=True)
                    elif pr is None: stats['schedfail'] += 1
    return best_prog, {'hist': hist, 'stats': dict(stats), 'final_set': len(cur)}


# ------------------------------------------------------------------ scheduling into registers
def schedule(p, chosen, level, rng, alt=None):
    """list schedule; frees a register at the last use of its value. chosen: v -> (op, a, b). Returns program or None."""
    S = list(dict.fromkeys(p.sv)); sset = set(S)
    # prune to needed
    need = set(); st = [t for t in p.targets if t not in sset]
    while st:
        v = st.pop()
        if v in need or v in sset: continue
        need.add(v); op, a, b = chosen[v]; st += [a, b]
    chosen = {v: chosen[v] for v in need}
    users = collections.defaultdict(list)
    for v, (op, a, b) in chosen.items():
        users[a].append(v)
        if b != a: users[b].append(v)
    remaining = {v: len(users[v]) for v in list(chosen) + S}
    deps = {v: {o for o in chosen[v][1:] if o not in sset} for v in chosen}
    indeg = {v: len(deps[v]) for v in chosen}
    ready = [v for v in chosen if indeg[v] == 0]
    live = sum(1 for s0 in S if remaining[s0] > 0)
    order = []; done = set(sset)
    noise = rng.random() * 0.9
    while ready:
        def key(v):
            op, a, b = chosen[v]
            fr = (remaining[a] == 1) + (b != a and remaining[b] == 1)
            return ((1 if users[v] else 0) - fr + noise * rng.random(), level.get(v, 0) * (rng.random() < 0.5))
        best = min(range(len(ready)), key=lambda k: key(ready[k]))
        v = ready.pop(best); order.append(v); done.add(v)
        op, a, b = chosen[v]
        remaining[a] -= 1
        if b != a: remaining[b] -= 1
        for u in users[v]:
            indeg[u] -= 1
            if indeg[u] == 0: ready.append(u)
    if len(order) != len(chosen): return None
    return emit(p, chosen, order)


def emit(p, chosen, order):
    S = list(p.sv)
    last = {}
    for k, v in enumerate(order):
        op, a, b = chosen[v]; last[a] = k; last[b] = k
    reg_of = {}; occ = [None] * p.nreg
    for k, s0 in enumerate(S):
        if s0 not in reg_of: reg_of[s0] = k; occ[k] = s0
    for s0 in list(reg_of):
        if s0 not in last: occ[reg_of[s0]] = None
    prog = []
    for k, v in enumerate(order):
        op, a, b = chosen[v]; ra, rb = reg_of[a], reg_of[b]
        if occ[ra] != a or occ[rb] != b: return None
        if last.get(a) == k: occ[ra] = None
        if last.get(b) == k: occ[rb] = None
        try: d = occ.index(None)
        except ValueError: return None
        prog.append([op, ra, rb, d]); reg_of[v] = d; occ[d] = v
        if last.get(v, -1) <= k: occ[d] = None
    return prog


def schedule_many(p, chosen, level, tries=200, seed=1):
    rng = random.Random(seed)
    for k in range(tries):
        pr = schedule(p, chosen, level, rng)
        if pr is not None and check(p, pr) is None: return pr
    return None


# ------------------------------------------------------------------ one exchange round
def hint_of(p, prog):
    rec, order = value_dag(p, prog)
    need = needed(p, rec)
    hrec = {v: rec[v] for v in need}
    S = set(p.sv); dep = {}
    for v in order:
        if v in hrec:
            op, a, b = hrec[v]
            dep[v] = 1 + max(dep.get(a, 0) if a not in S else 0, dep.get(b, 0) if b not in S else 0)
    return hrec, dep


def exchange(p, prog, tl, cap=20000, small=SMALL, n_le=None, workers=1, seed=1, verbose=True, log=False, restrict=True,
             mode='pairs'):
    """One solve around prog. Returns (new_prog or None, info dict)."""
    t0 = time.time()
    hrec, hdep = hint_of(p, prog)
    if n_le is None: n_le = len(prog)   # the hint stays feasible; any solution below len(prog) is a gain
    U, info, score = build_universe(p, set(hrec), small=small, cap=cap, mode=mode)
    t1 = time.time()
    anchors = (set(p.sv) | set(hrec) | set(p.targets)) if restrict else None
    recipes = build_recipes(p, U, anchors)
    B, rec, missing = prune(p, U, recipes)
    info.update({'recipes_all': len(recipes), 'vals': len(B), 'recipes': len(rec), 'gen_s': round(time.time() - t0, 1),
                 'cur': len(prog), 'curvals': len(hrec)})
    if missing:
        info['err'] = 'targets not derivable: %d' % len(missing); return None, info
    # the hint must be inside the model
    for v, r in hrec.items():
        if v not in B: info['hint_missing'] = info.get('hint_missing', 0) + 1
    if verbose: print(p.id, 'universe', info, flush=True)
    if n_le < len(set(p.targets) - set(p.sv)):
        info['err'] = 'n_le below target count'; return None, info
    chosen, level, res = solve(p, B, rec, (hrec, hdep), n_le, tl, workers=workers, seed=seed, log=log)
    info.update(res)
    if verbose: print(p.id, 'cpsat', res, flush=True)
    if chosen is None: return None, info
    pr = schedule_many(p, chosen, level, seed=seed)
    if pr is None:
        info['sched'] = 'fail'; return None, info
    info['new'] = len(pr)
    info['total_s'] = round(time.time() - t0, 1)
    return pr, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pid', required=True)
    ap.add_argument('--prog', required=True, help='JSON list of [op,i,j,d]')
    ap.add_argument('--puzzles', default=os.path.join(HERE, '../../../data/puzzles.csv'))
    ap.add_argument('--time', type=float, default=120)
    ap.add_argument('--rounds', type=int, default=1, help='re-solve around each improvement up to this many times')
    ap.add_argument('--cap', type=int, default=20000)
    ap.add_argument('--small', type=int, default=SMALL)
    ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--out', default=None)
    ap.add_argument('--log', action='store_true')
    ap.add_argument('--mode', default='pairs', choices=['full', 'pairs', 'lattice'])
    ap.add_argument('--lns', type=float, default=0, help='run the LNS driver for this many seconds instead of one global solve')
    ap.add_argument('--sub', type=float, default=6.0, help='LNS: seconds per sub-solve')
    ap.add_argument('--dmax', type=int, default=2, help='LNS: backward depth of the sub-universe')
    a = ap.parse_args()
    p = load_puzzle(a.pid, a.puzzles)
    prog = json.load(open(a.prog))
    if isinstance(prog, dict): prog = prog['prog']
    err = check(p, prog)
    if err: raise SystemExit('input program invalid: %s' % err)
    if a.lns > 0:
        best, info = lns(p, prog, a.lns, tl_sub=a.sub, seed=a.seed, mode=a.mode, dmax=a.dmax)
        ok = check(p, best) is None
        if ok and len(best) < len(prog) and a.out:
            with open(a.out, 'w') as f: json.dump(best, f, separators=(',', ':'))
        print(json.dumps({'pid': p.id, 'old': len(prog), 'new': len(best), 'valid': ok, 'lns': info}))
        return
    cur = prog; hist = [len(prog)]; infos = []
    for rd in range(a.rounds):
        pr, info = exchange(p, cur, a.time, cap=a.cap, small=a.small, workers=a.workers, seed=a.seed + rd, log=a.log,
                            mode=a.mode)
        infos.append(info)
        if pr is None or len(pr) >= len(cur) or check(p, pr) is not None: break
        cur = pr; hist.append(len(pr))
    if len(cur) < len(prog) and a.out:
        with open(a.out, 'w') as f: json.dump(cur, f, separators=(',', ':'))
    print(json.dumps({'pid': p.id, 'old': len(prog), 'new': len(cur), 'hist': hist, 'infos': infos}))


if __name__ == '__main__':
    main()
