"""Elf compute runner: improve a shard of Santa 2026 programs with native engines for a time budget.

Runs inside a private Kaggle script kernel (fleet.py prepends `CONFIG = {...}` to this file and pushes it),
or locally for tests:  python3 runner.py --config cfg.json --input DIR [DIR ...] --out OUTDIR
Inputs: puzzles.csv (competition data), programs.csv and engine sources (our private dataset); CONFIG may
also embed fresh programs for its shard. Every program an engine returns is replayed by an exact referee
(same rules as src/validate.py) and kept only if strictly shorter. Outputs, rewritten every few minutes:
  improved.csv  id,len,base_len,engine,program   (only puzzles that got shorter)
  stats.json    per-engine runs / cpu seconds / gains, per-puzzle time spent
Engine protocols:
  elf  (goodpjw elfopt and compatible): stdin "P id k s.. m t.. limit regs n" + n lines "op i j d";
       stdout "R id n_old n_new" + n_new lines, only when strictly shorter. Gets --time and --seed.
  wj   (Wang Jakie strategies): stdin count, then per puzzle "limit regs rounds 0 seed", starts, targets,
       ntapes, tapes; stdout one line "n op a b d ..." per puzzle.
"""
import csv, glob, json, os, random, re, shutil, subprocess, sys, threading, time

csv.field_size_limit(10 ** 9)
T_START = time.time()


def log(*a):
    print('[%7.1f min]' % ((time.time() - T_START) / 60), *a, flush=True)


# ------------------------------------------------------------------ referee (rules of src/validate.py)
def referee(sv, targets, limit, prog, nreg=48):
    if not isinstance(prog, list): return 'not list'
    if len(prog) > 4096: return 'too long'
    reg = [None] * nreg
    for i, v in enumerate(sv): reg[i] = v
    need = set(targets) - set(sv)
    for k, ins in enumerate(prog):
        if not (isinstance(ins, list) and len(ins) == 4): return 'bad ins %d' % k
        op, i, j, d = ins
        if not isinstance(op, str) or len(op) != 1 or op not in '+-*/': return 'bad op %d' % k
        for x in (i, j, d):
            if type(x) is not int or not 0 <= x < nreg: return 'bad reg %d' % k
        a, b = reg[i], reg[j]
        if a is None or b is None: return 'undef %d' % k
        if op == '+': r = a + b
        elif op == '-':
            if a <= b: return 'neg %d' % k
            r = a - b
        elif op == '*': r = a * b
        else:
            if a % b: return 'inexact %d' % k
            r = a // b
        if r > limit or r < 1: return 'limit %d' % k
        reg[d] = r
        need.discard(r)
    if need: return 'missing %d' % len(need)
    if len(json.dumps(prog, separators=(',', ':')).encode()) > 131072: return 'cell too big'
    return None


class Puz:
    __slots__ = ('id', 'sv', 'targets', 'limit', 'nreg')

    def __init__(self, r):
        self.id = r['id']; self.sv = json.loads(r['starting_values']); self.targets = json.loads(r['targets'])
        self.limit = int(r['value_limit']); self.nreg = int(r['registers'])

    def check(self, prog):
        return referee(self.sv, self.targets, self.limit, prog, self.nreg)


def find_file(dirs, name):
    for d in dirs:
        hits = sorted(glob.glob(os.path.join(d, '**', name), recursive=True))
        if hits: return hits[0]
    return None


def read_programs(path):
    out = {}
    with open(path, newline='', encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            out[row['id']] = json.loads(row['program'])
    return out


# ------------------------------------------------------------------ engines
def build_engines(cfg, dirs, bindir):
    """Copy every engine's sources into one directory first, then compile in parallel (retry failures serially).
    An engine that still fails to build is dropped from the run instead of aborting it."""
    src = os.path.join(bindir, 'src'); os.makedirs(src, exist_ok=True)
    todo = {}
    for e in cfg['engines']:
        name = e.get('bin') or e['name']   # engine variants with the same 'bin' share one executable
        if name in todo: continue
        ok = True
        for fn in (e.get('sources') or [e['main']]) + e.get('includes', []):
            p = find_file(dirs, fn)
            if p is None:
                log('engine %s: source %s not found, dropped' % (name, fn)); ok = False; break
            dst = os.path.join(src, fn)
            if not os.path.exists(dst): shutil.copy(p, dst)
        if ok: todo[name] = e

    def cmd_for(name, e):
        exe = os.path.join(bindir, name)
        cmd = e.get('compile') or ['g++', '-std=c++17', '-O3', '-march=native', '-o', exe, os.path.join(src, e['main'])]
        return exe, [c.replace('{exe}', exe).replace('{src}', src) for c in cmd]

    built, failed = {}, {}
    names = list(todo)
    nj = max(1, int(cfg.get('build_jobs') or os.cpu_count() or 4))
    for b in range(0, len(names), nj):
        jobs = []
        for name in names[b:b + nj]:
            exe, cmd = cmd_for(name, todo[name])
            try:
                pr = subprocess.Popen(cmd, cwd=src, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            except OSError:
                pr = None
            jobs.append((name, exe, pr))
        for name, exe, pr in jobs:
            if pr is None: failed[name] = 'no compiler'; continue
            out, _ = pr.communicate()
            if pr.returncode == 0 and os.path.exists(exe): built[name] = exe
            else: failed[name] = out
    for name in list(failed):
        exe, cmd = cmd_for(name, todo[name])
        try:
            r = subprocess.run(cmd, cwd=src, capture_output=True, text=True)
            ok, out = r.returncode == 0 and os.path.exists(exe), r.stdout + r.stderr
        except OSError as ex:   # no compiler on this image
            ok, out = False, repr(ex)
        if ok:
            built[name] = exe; del failed[name]; continue
        pre = find_file(dirs, name + '.static')   # statically linked x86-64-v2 build shipped in the dataset
        if pre:
            shutil.copy(pre, exe); os.chmod(exe, 0o755)
            try:
                subprocess.run([exe, '--time', '0.1'], input='', capture_output=True, timeout=20)
                built[name] = exe; del failed[name]
                log('compile %s failed, using prebuilt %s' % (name, os.path.basename(pre))); continue
            except (OSError, subprocess.TimeoutExpired) as ex:
                out += ' | prebuilt failed: %r' % (ex,)
        log('compile %s failed, engine dropped: %s' % (name, out[-1500:]))
    if not built: raise SystemExit('no engine could be built')
    log('built engines', sorted(built))
    return {e['name']: built[e.get('bin') or e['name']] for e in cfg['engines'] if (e.get('bin') or e['name']) in built}


def enc_elf(p, prog):
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets]
    s += [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'


def parse_elf(text, variants=None):
    """R blocks (strictly shorter programs) -> {id: prog}; V blocks (equal-length plateau programs) appended to
    variants as (id, prog) when a list is given."""
    res, lines, k = {}, text.split('\n'), 0
    while k < len(lines):
        ln = lines[k].split()
        if ln and ln[0] in ('R', 'V') and len(ln) >= 3:
            pid, n = ln[1], int(ln[3] if ln[0] == 'R' else ln[2])
            try:
                prog = [[o, int(i), int(j), int(d)] for o, i, j, d in (lines[k + 1 + t].split() for t in range(n))]
                if ln[0] == 'R': res[pid] = prog
                elif variants is not None: variants.append((pid, prog))
            except (ValueError, IndexError):
                pass
            k += n + 1
        else:
            k += 1
    return res


def enc_wj(p, tapes, rounds, seed):
    rows = ['%d %d %d 0 %d' % (p.limit, p.nreg, rounds, seed), ' '.join(map(str, (len(p.sv), *p.sv))),
            ' '.join(map(str, (len(set(p.targets)), *sorted(set(p.targets))))), str(len(tapes))]
    for t in tapes:
        rows.append(str(len(t))); rows += ['%s %d %d %d' % (op, x, y, d) for op, x, y, d in t]
    return '\n'.join(rows)


def parse_wj(line):
    tok = line.split()
    if not tok: return None
    try:
        return [[tok[i], int(tok[i + 1]), int(tok[i + 2]), int(tok[i + 3])] for i in range(1, len(tok), 4)]
    except (ValueError, IndexError):
        return None


OPI = {'+': 0, '-': 1, '*': 2, '/': 3}


def enc_bank(p, prog):
    """Ross Wade's bank format (rosswade/santa-2026-elf-calculator-proved): P id limit regs / S starts / T targets / G program."""
    return 'P %s %d %d\nS %d %s\nT %d %s\nG %d\n%s\n' % (
        p.id, p.limit, p.nreg, len(p.sv), ' '.join(map(str, p.sv)), len(p.targets), ' '.join(map(str, p.targets)),
        len(prog), '\n'.join('%d %d %d %d' % (OPI[o], i, j, d) for o, i, j, d in prog))


def parse_bank(text, pid):
    out = []
    for ln in text.split('\n'):
        t = ln.split()
        if len(t) < 3 or t[0] != 'R' or t[1] != pid: continue
        try:
            n = int(t[2]); v = [int(x) for x in t[3:3 + 4 * n]]
        except ValueError:
            continue
        if len(v) == 4 * n and all(0 <= v[4 * q] < 4 for q in range(n)):
            out.append([['+-*/'[v[4 * q]], v[4 * q + 1], v[4 * q + 2], v[4 * q + 3]] for q in range(n)])
    return out


def parse_blocks(text, pid):
    """All R (shorter) and V (equal-length end state) blocks of the elf protocol for one puzzle, as a list of programs.
    triwalk writes 'R|V id n_old n_new', elfopt_v writes 'V id n'."""
    res, lines, k = [], text.split('\n'), 0
    while k < len(lines):
        ln = lines[k].split()
        if ln and ln[0] in ('R', 'V') and len(ln) >= 3:
            try:
                n = int(ln[3]) if len(ln) >= 4 else int(ln[2])
                prog = [[o, int(i), int(j), int(d)] for o, i, j, d in (lines[k + 1 + t].split() for t in range(n))]
                if ln[1] == pid: res.append(prog)
            except (ValueError, IndexError):
                n = 0
            k += n + 1
        else:
            k += 1
    return res


# register allocation of a value-step list (copy of src/solver.regalloc, ours)
def regalloc(sv, steps, targets, nreg=48):
    """steps: list of (op, a_val, b_val, r_val) in execution order; operands refer to the most
    recent definition of that value. Returns a register program or None if > nreg live."""
    cur = {}
    defs = []
    nid = 0
    start_ids = []
    for v in sv:
        if v in cur:
            start_ids.append(None)
            continue
        cur[v] = nid
        start_ids.append(nid)
        nid += 1
    val_of = {}
    for i, v in enumerate(sv):
        if start_ids[i] is not None:
            val_of[start_ids[i]] = v
    for (op, a, b, r) in steps:
        ia, ib = cur[a], cur[b]
        cur[r] = nid
        val_of[nid] = r
        defs.append((op, ia, ib, nid))
        nid += 1
    # DCE: keep first producer of each uncovered target and everything feeding kept steps
    tset = set(targets) - set(sv)
    first_prod = {}
    for k, (op, ia, ib, ir) in enumerate(defs):
        v = val_of[ir]
        if v in tset and v not in first_prod:
            first_prod[v] = k
    if len(first_prod) != len(tset):
        return None
    need = [False] * len(defs)
    for k in first_prod.values():
        need[k] = True
    def_of = {d[3]: k for k, d in enumerate(defs)}
    for k in range(len(defs) - 1, -1, -1):
        if need[k]:
            op, ia, ib, ir = defs[k]
            for x in (ia, ib):
                j = def_of.get(x)
                if j is not None:
                    need[j] = True
    defs = [d for k, d in enumerate(defs) if need[k]]
    last = {}
    for k, (op, ia, ib, ir) in enumerate(defs):
        last[ia] = k
        last[ib] = k
    reg = {}
    free = set(range(nreg))
    for i, sid in enumerate(start_ids):
        if sid is not None and sid in last:
            reg[sid] = i
            free.discard(i)
    prog = []
    for k, (op, ia, ib, ir) in enumerate(defs):
        ra, rb = reg[ia], reg[ib]
        for x in (ia, ib):
            if last.get(x) == k and x in reg:
                free.add(reg.pop(x))
        if not free:
            return None
        d = ra if ra in free else (rb if rb in free else min(free))
        free.discard(d)
        prog.append([op, ra, rb, d])
        if ir in last:
            reg[ir] = d
        else:
            free.add(d)
    return prog


OPF = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b}


def build_cons7(e, p, seed, timeout):
    """From-scratch build with our rolling-pool constructor cons7 (research/round6/replan) + regalloc."""
    init, have = [], set(p.sv)
    if len(have) < 4:   # tiny start sets: seed the pool with 1, 2, ... (as rp.cons does)
        sv = sorted(have); s0 = sv[0]

        def add(op, a, b):
            v = OPF[op](a, b)
            if v not in have and 1 <= v <= p.limit: init.append((op, a, b, v)); have.add(v)
        add('/', s0, s0)
        if len(sv) < 3: add('+', 1, 1)
        if len(sv) < 2: add('+', 2, 1); add('*', s0, s0)
    args = list(e.get('cons_args'))
    args[3] = str(seed % 1000000007)
    inp = '%d %d %s\n%d %s\n%d\n' % (p.limit, len(p.sv), ' '.join(map(str, p.sv)), len(p.targets), ' '.join(map(str, p.targets)), len(init))
    inp += ''.join('%s %d %d %d\n' % tuple(x) for x in init)
    try:
        r = subprocess.run([e['_cons_exe']] + args, input=inp, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    steps = []
    for ln in r.stdout.split('\n'):
        f = ln.split()
        if f and f[0] == 'S':
            try: steps.append((f[1], int(f[2]), int(f[3]), int(f[4])))
            except (ValueError, IndexError): pass
    if not steps: return None
    try:
        q = regalloc(p.sv, steps, p.targets, p.nreg)
    except (KeyError, ValueError):
        return None
    return q if q and not p.check(q) else None


def run_build(e, exe, p, prog, secs, seed, rng, tmpdir):
    """Fresh lineage: build a program from scratch with the constructor engine (elfopt --construct, fed a padded input so
    that every build is printed), then polish it with this engine (triwalk) for the rest of the time.
    Returns ([built, polished...], wall seconds); the caller keeps the shortest, near-best ones become lineages."""
    t0 = time.time()
    if e.get('cons_kind') == 'cons7':
        q = build_cons7(e, p, seed, float(e.get('cons_timeout', secs * 0.5)))
        built = [q] if q else []
    else:   # elfopt --construct (goodpjw2008), fed a padded input so that every build is printed
        pad = prog + [['+', 0, 0, p.nreg - 1]] * (2 * len(prog) + 20)
        ctime = float(e.get('cons_time', 60))
        cmd = [e['_cons_exe'], '--construct', str(e.get('cons_reps', 4)), '--crand', str(e.get('cons_rand', 3)), '--time', '%.1f' % ctime,
               '--seed', str(seed)] + list(e.get('cons_args', []))
        try:
            r = subprocess.run(cmd, input=enc_elf(p, pad), capture_output=True, text=True, timeout=ctime * 4 + 300)
            built = [q for q in parse_blocks(r.stdout, p.id) if not p.check(q)]
        except subprocess.TimeoutExpired:
            built = []
    if not built:
        return [], time.time() - t0
    b0 = min(built, key=len)
    left = secs - (time.time() - t0)
    out = [b0]
    if left > 20:
        args = list(e.get('polish_args', []))
        try:
            r = subprocess.run([exe, '--time', '%.1f' % left, '--seed', str(seed + 1)] + args, input=enc_elf(p, b0),
                               capture_output=True, text=True, timeout=left * 2 + 120)
            out += parse_blocks(r.stdout, p.id)
        except subprocess.TimeoutExpired:
            pass
    return out, time.time() - t0


def log_engine(e, pid, r=None):
    """Opt-in per engine ('log_tag', e.g. gpud2): copy the engine's stderr lines that start with the tag into the kernel log,
    and log a failed exit or a timeout (r None), so that a broken engine is never silent."""
    tag = e['log_tag']
    if r is None:
        log('%s %s: timeout' % (tag, pid)); return
    for ln in (r.stderr or '').split('\n'):
        if ln.startswith(tag): log(ln[:500])
    if r.returncode:
        log('%s %s: exit %s: %s' % (tag, pid, r.returncode, (r.stderr or '')[-800:].replace('\n', ' | ')))


def run_once(e, exe, p, prog, secs, seed, rng, tmpdir):
    """One engine run for `secs` seconds on one program; returns (list of candidate programs, wall seconds)."""
    t0 = time.time(); kind = e.get('kind', 'elf')
    if kind == 'build':
        return run_build(e, exe, p, prog, secs, seed, rng, tmpdir)
    args = list(e.get('args', []))
    if e.get('arg_sets'): args += rng.choice(e['arg_sets']).split()
    try:
        if kind == 'bank':
            d = os.path.join(tmpdir, 'b%d_%d' % (os.getpid(), seed)); os.makedirs(d, exist_ok=True)
            bank, out = os.path.join(d, 'bank.txt'), os.path.join(d, 'out.txt')
            with open(bank, 'w') as f: f.write(enc_bank(p, prog))
            cmd = [exe, bank, out, '%d' % max(1, int(secs)), '0', '1', '-', str(e.get('slack', 2))] + args
            env = dict(os.environ, SA_SEED=str(seed), **{k: str(v) for k, v in (e.get('env') or {}).items()})
            subprocess.run(cmd, capture_output=True, text=True, timeout=secs * 1.5 + 120, env=env)
            txt = open(out).read() if os.path.exists(out) else ''
            shutil.rmtree(d, ignore_errors=True)
            return parse_bank(txt, p.id), time.time() - t0
        cmd = [exe, '--time', '%.1f' % secs, '--seed', str(seed)] + args
        r = subprocess.run(cmd, input=enc_elf(p, prog), capture_output=True, text=True, timeout=secs * 2 + 120)
        if e.get('log_tag'): log_engine(e, p.id, r)
        return parse_blocks(r.stdout, p.id), time.time() - t0
    except subprocess.TimeoutExpired:
        if e.get('log_tag'): log_engine(e, p.id)
        return [], time.time() - t0


def run_engine(e, exe, p, prog, variants, seed, deadline, newvars):
    """Returns (program or None, cpu seconds used); equal-length donor programs are appended to newvars."""
    t0 = time.time()
    kind = e.get('kind', 'elf')
    if kind == 'recomb':
        return run_recomb(e, exe, p, prog, variants, seed, deadline, t0, newvars)
    if kind == 'elf':
        tl = min(float(e.get('time', 60)), max(5.0, deadline - time.time() - 30))
        cmd = [exe, '--time', '%.1f' % tl, '--seed', str(seed)] + list(e.get('args', []))
        inp = enc_elf(p, prog)
        timeout = tl * 2 + 120
    else:
        cmd = [exe] + list(e.get('args', []))
        tapes = [prog] + (variants[:int(e.get('max_seeds', 4))] if e.get('seeded') else [])
        inp = '1\n' + enc_wj(p, tapes, int(e.get('rounds', 700)), seed % (2 ** 32)) + '\n'
        timeout = max(60.0, min(float(e.get('timeout', 900)), deadline - time.time()))
    try:
        r = subprocess.run(cmd, input=inp, capture_output=True, text=True, timeout=timeout)
        out = r.stdout
    except subprocess.TimeoutExpired:
        return None, time.time() - t0
    vv = []
    new = parse_elf(out, vv).get(p.id) if kind == 'elf' else parse_wj(out.split('\n')[0] if out else '')
    newvars.extend(q for k, q in vv if k == p.id)
    return new, time.time() - t0


# ------------------------------------------------------------------ CP-SAT recombination
# Adapted from goodpjw2008's recombine.py (dataset goodpjw2008/santa-2026-dag-lns-programs, Apache-2.0):
# pool the recipes v = a op b seen by an LNS run (--hall 1 --dump) and in known programs, add every cross recipe
# between pooled values, and let CP-SAT pick the fewest values (one recipe each, acyclic via integer levels)
# that still build every target; then list-schedule into the registers.
OPS = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b}


def program_recipes(sv, nreg, prog):
    regs = list(sv) + [None] * (nreg - len(sv)); out = set()
    for op, i, j, d in prog:
        a, b = regs[i], regs[j]; v = OPS[op](a, b); regs[d] = v
        out.add((op, a, b, v))
    return out


def read_dump(path):
    out = set()
    try:
        lines = open(path).read().split('\n')
    except OSError:
        return out
    k = 0
    while k < len(lines):
        ln = lines[k].split()
        if ln and ln[0] == 'D':
            n = int(ln[2])
            for t in range(n):
                try:
                    op, a, b, v = lines[k + 1 + t].split(); out.add((op, int(a), int(b), int(v)))
                except (ValueError, IndexError):
                    pass
            k += n + 1
        else:
            k += 1
    return out


def cross_recipes(limit, values):
    vs = sorted(values); S = set(vs); out = set()
    for i, a in enumerate(vs):
        for b in vs[i:]:
            s = a + b
            if s in S: out.add(('+', a, b, s))
            m = a * b
            if m <= limit and m in S: out.add(('*', a, b, m))
            if b > a and b - a in S: out.add(('-', b, a, b - a))
            if b != a and b % a == 0 and b // a in S: out.add(('/', b, a, b // a))
    return out


def schedule(sv, nreg, chosen, level):
    import collections
    starts = list(sv); sset = set(starts)
    users = collections.defaultdict(list)
    for v, (op, a, b) in chosen.items():
        users[a].append(v)
        if b != a: users[b].append(v)
    remaining = {v: len(users[v]) for v in list(chosen) + starts}
    indeg = {v: sum(1 for x in {chosen[v][1], chosen[v][2]} if x not in sset) for v in chosen}
    ready = [v for v in chosen if indeg[v] == 0]
    done = set(sset); order = []
    while ready:
        def key(v):
            op, a, b = chosen[v]
            fr = (remaining[a] == 1) + (b != a and remaining[b] == 1)
            return ((1 if users[v] else 0) - fr, level.get(v, 0))
        ready.sort(key=key); v = ready.pop(0); order.append(v); done.add(v)
        op, a, b = chosen[v]
        remaining[a] -= 1
        if b != a: remaining[b] -= 1
        for u in users[v]:
            indeg[u] -= 1
        for u in users[v]:
            if indeg[u] == 0 and u not in done and u not in ready:
                if chosen[u][1] in done and chosen[u][2] in done: ready.append(u)
    if len(order) != len(chosen): return None
    last = {}
    for k, v in enumerate(order):
        op, a, b = chosen[v]; last[a] = k; last[b] = k
    reg_of = {}; occ = [None] * nreg
    for k, s0 in enumerate(starts):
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


def recombine(sv, targets, limit, nreg, recipes, hint_prog, time_limit):
    import collections
    from ortools.sat.python import cp_model
    sset = set(sv); T = set(targets) - sset
    values = {v for (_, a, b, v) in recipes} | {a for (_, a, b, v) in recipes} | {b for (_, a, b, v) in recipes} | sset
    recipes = set(recipes) | cross_recipes(limit, values)
    rec_by_v = collections.defaultdict(list)
    for r in recipes:
        op, a, b, v = r
        if v in sset or v == a or v == b: continue
        rec_by_v[v].append(r)
    V = list(rec_by_v)
    m = cp_model.CpModel()
    x = {v: m.NewBoolVar('') for v in V}
    lvl = {v: m.NewIntVar(1, len(V) + 1, '') for v in V}
    for t in T:
        if t not in x: return None
        m.Add(x[t] == 1)
    for v in V:
        ys = []
        for (op, a, b, _) in rec_by_v[v]:
            if (a not in sset and a not in x) or (b not in sset and b not in x): continue
            y = m.NewBoolVar(''); ys.append(((op, a, b), y))
            for o in {a, b}:
                if o in sset: continue
                m.AddImplication(y, x[o]); m.Add(lvl[v] >= lvl[o] + 1).OnlyEnforceIf(y)
        if not ys: m.Add(x[v] == 0); rec_by_v[v] = []; continue
        m.Add(sum(y for _, y in ys) == x[v])
        rec_by_v[v] = ys
    m.Minimize(sum(x.values()))
    hr = {}
    for (op, a, b, v) in program_recipes(sv, nreg, hint_prog): hr.setdefault(v, (op, a, b))
    need, st = set(), list(T)
    while st:
        v = st.pop()
        if v in need or v in sset: continue
        need.add(v); op, a, b = hr[v]; st += [a, b]
    depth = {}
    def dep(v):
        if v in sset: return 0
        if v not in depth: op, a, b = hr[v]; depth[v] = 1 + max(dep(a), dep(b))
        return depth[v]
    for v in V:
        m.AddHint(x[v], 1 if v in need else 0)
        if v in need: m.AddHint(lvl[v], dep(v))
        for rec, y in rec_by_v[v]:
            m.AddHint(y, 1 if (v in need and rec == hr.get(v)) else 0)
    sol = cp_model.CpSolver(); sol.parameters.max_time_in_seconds = time_limit; sol.parameters.num_workers = 1
    status = sol.Solve(m)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    chosen, level = {}, {}
    for v in V:
        if sol.Value(x[v]):
            for rec, y in rec_by_v[v]:
                if sol.Value(y): chosen[v] = rec; level[v] = sol.Value(lvl[v]); break
    return schedule(sv, nreg, chosen, level)


def recomb_subprocess():
    d = json.load(sys.stdin)
    rec = [tuple(r) for r in d['recipes']]
    try:
        prog = recombine(d['sv'], d['targets'], d['limit'], d['nreg'], rec, d['hint'], float(d['time']))
    except ImportError as ex:
        print(json.dumps({'error': 'import: %s' % ex})); return
    print(json.dumps({'program': prog}))


HAVE_CPSAT = [None]
SELF_PATH = [None]   # script to run with --recomb (this file, else the dataset copy)


def run_recomb(e, exe, p, prog, variants, seed, deadline, t0, newvars):
    tl = min(float(e.get('time', 15)), max(5.0, deadline - time.time() - 60))
    dump = '/tmp/elfdump_%d_%d.txt' % (os.getpid(), seed)
    cmd = [exe, '--time', '%.1f' % tl, '--seed', str(seed), '--kicks', '1000', '--kslack', '2', '--hall', '1',
           '--dump', dump] + list(e.get('args', []))
    best = None
    try:
        r = subprocess.run(cmd, input=enc_elf(p, prog), capture_output=True, text=True, timeout=tl * 2 + 120)
        vv = []
        best = parse_elf(r.stdout, vv).get(p.id)
        newvars.extend(q for k, q in vv if k == p.id)
    except subprocess.TimeoutExpired:
        pass
    if best is not None and (len(best) >= len(prog) or p.check(best)): best = None
    hint = best or prog
    recs = read_dump(dump)
    try: os.remove(dump)
    except OSError: pass
    cp = min(float(e.get('cp', 25)), deadline - time.time() - 30)
    if HAVE_CPSAT[0] is False or cp < 5 or not SELF_PATH[0]:
        return best, time.time() - t0
    for q in [prog] + list(variants[:int(e.get('max_seeds', 4))]) + ([best] if best else []):
        recs |= program_recipes(p.sv, p.nreg, q)
    inp = json.dumps({'sv': p.sv, 'targets': p.targets, 'limit': p.limit, 'nreg': p.nreg, 'hint': hint,
                      'recipes': [list(r) for r in recs], 'time': cp})
    try:
        r = subprocess.run([sys.executable, SELF_PATH[0], '--recomb'], input=inp, capture_output=True,
                           text=True, timeout=cp * 3 + 120)
        out = json.loads(r.stdout.strip().split('\n')[-1]) if r.stdout.strip() else {'error': r.stderr[-300:]}
    except (subprocess.TimeoutExpired, ValueError) as ex:
        out = {'error': repr(ex)[:200]}
    if 'error' in out:
        if HAVE_CPSAT[0] is None and 'import' in out['error']:
            HAVE_CPSAT[0] = False; log('CP-SAT unavailable (%s); recomb runs LNS only' % out['error'])
        return best, time.time() - t0
    HAVE_CPSAT[0] = True
    rp = out.get('program')
    if rp and len(rp) < len(hint) and not p.check(rp):
        best = rp
    return best, time.time() - t0


# ------------------------------------------------------------------ pydriver mode (our research drivers, e.g. lever B)
def run_pydriver(cfg, dirs, outdir, P, start, ids):
    """Rebuild a minimal repo tree in /tmp, run a research driver (grun.py / jrun.py) on the shard with a kernel-local
    store, and export every program that got shorter (re-validated) as improved.csv."""
    import signal
    root = os.path.abspath(cfg.get('repo_root') or '/tmp/elfrepo')
    for base, rel in cfg['tree'].items():
        src = find_file(dirs, base)
        if src is None: raise SystemExit('pydriver file %s not found' % base)
        dst = os.path.join(root, rel); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst)
    os.makedirs(os.path.join(root, 'data'), exist_ok=True); os.makedirs(os.path.join(root, 'store'), exist_ok=True)
    shutil.copy(find_file(dirs, 'puzzles.csv'), os.path.join(root, 'data', 'puzzles.csv'))
    store = {k: {'len': len(v), 'prog': v, 'tag': 'kg-start'} for k, v in start.items()}
    spath = os.path.join(root, 'store', 'best.json')
    with open(spath, 'w') as f: json.dump(store, f, separators=(',', ':'))
    drv = cfg['driver']; ddir = os.path.join(root, drv['cwd'])
    with open(os.path.join(ddir, 'ids_kshard.txt'), 'w') as f: f.write(','.join(ids))
    for cmd in cfg.get('builds', []):
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        if r.returncode != 0: raise SystemExit('build %s failed: %s' % (cmd, (r.stdout + r.stderr)[-1500:]))
    log('built', [c[-1] for c in cfg.get('builds', [])])
    tag = cfg.get('driver_tag', 'k')
    nw = int(cfg.get('workers') or os.cpu_count() or 4)
    args = [a.replace('{tag}', tag).replace('{workers}', str(nw)).replace('{idsfile}', 'ids_kshard.txt') for a in drv['args']]
    name = drv.get('name', drv['script'])
    dlog = open(os.path.join(outdir, 'driver.log'), 'w')
    t0 = time.time(); deadline = T_START + float(cfg['budget_s'])
    pr = subprocess.Popen([sys.executable, '-u', drv['script']] + args, cwd=ddir, stdout=dlog, stderr=subprocess.STDOUT,
                          start_new_session=True, env=dict(os.environ, **drv.get('env', {})))
    log('driver started:', drv['script'], ' '.join(args))
    base = {k: start[k] for k in ids}

    def export(final=False):
        try: cur = json.load(open(spath))
        except (OSError, ValueError): cur = None   # mid-write: try again next time
        rows = []
        if cur is not None:
            for k in ids:
                prog = cur.get(k, {}).get('prog')
                if prog and len(prog) < len(base[k]) and not P[k].check(prog):
                    rows.append((k, len(prog), len(base[k]), name, prog))
            tmp = os.path.join(outdir, '.improved.csv.tmp')
            with open(tmp, 'w', newline='', encoding='utf-8') as f:
                w = csv.writer(f); w.writerow(['id', 'len', 'base_len', 'engine', 'program'])
                for k, n, b, e, prog in rows: w.writerow([k, n, b, e, json.dumps(prog, separators=(',', ':'))])
            os.replace(tmp, os.path.join(outdir, 'improved.csv'))
        runs = []
        rp = os.path.join(ddir, 'runs_%s.jsonl' % tag)
        if os.path.exists(rp):
            for l in open(rp):
                try: runs.append(json.loads(l))
                except ValueError: pass
            shutil.copy(rp, os.path.join(outdir, 'runs_%s.jsonl' % tag))
        ip = os.path.join(ddir, 'improved_%s.jsonl' % tag)
        if os.path.exists(ip): shutil.copy(ip, os.path.join(outdir, 'improved_%s.jsonl' % tag))
        el = time.time() - t0
        gain = sum(r[2] - r[1] for r in rows)
        stats = {'engines': {name: {'runs': len(runs), 'cpu_s': el * nw, 'gain': gain, 'hits': len(rows), 'invalid': 0}},
                 'elapsed_s': time.time() - T_START, 'final': final, 'shard': ids, 'mode': 'pydriver',
                 'spent_s': {r[0]: float(r[4]) for r in runs}, 'finished': [r[0] for r in runs],
                 'gain': gain, 'tag': cfg.get('tag', ''), 'env': cfg.get('_env', {}), 'timeline': []}
        tmp = os.path.join(outdir, '.stats.json.tmp')
        with open(tmp, 'w') as f: json.dump(stats, f)
        os.replace(tmp, os.path.join(outdir, 'stats.json'))
        return stats

    last = 0
    while pr.poll() is None and time.time() < deadline:
        time.sleep(10)
        if time.time() - last > float(cfg.get('write_every_s', 300)):
            st = export(); last = time.time()
            log('progress: %d finished, gain %d' % (len(st['finished']), st['gain']))
    if pr.poll() is None:
        log('budget reached, stopping driver')
        try: os.killpg(pr.pid, signal.SIGTERM)
        except OSError: pass
        try: pr.wait(60)
        except subprocess.TimeoutExpired:
            try: os.killpg(pr.pid, signal.SIGKILL)
            except OSError: pass
            pr.wait()
    dlog.close()
    st = export(final=True)
    log('done: driver exit %s, %d of %d puzzles finished, gain %d on %d puzzles' % (
        pr.returncode, len(st['finished']), len(ids), st['gain'], st['engines'][name]['hits']))


# ------------------------------------------------------------------ tasks mode (work queues: fresh / lineage / converged)
class TaskRun:
    """Workers take tasks in priority order. A task is (puzzle, queue, engine, seconds[, lineage id]). Best-program tasks
    start from the kernel's current best of the puzzle (or an equal-length variant), lineage tasks from the lineage's
    current program, which walks on (shorter or equal-length different results replace it). A run that shortens the
    best is queued again at once (re-annealing right after an improvement often yields another). When the list is
    used up, it is cycled again with new seeds. Accounting per arm = engine@queue."""

    def __init__(self, P, start, cfg, outdir):
        self.P, self.cfg, self.outdir = P, cfg, outdir
        lins = cfg.get('lineages') or {}
        self.tasks = [t for t in cfg['tasks'] if t['k'] in P and t['k'] in start and (not t.get('lid') or t['lid'] in lins)]
        self.newlin, self.newlin_seen = [], set()
        self.base = {t['k']: start[t['k']] for t in self.tasks if t['k'] in start}
        self.best = dict(self.base); self.who = {}; self.credits = {}
        self.vars = {k: [] for k in self.base}
        self.lin = {lid: d['p'] for lid, d in (cfg.get('lineages') or {}).items()}
        self.lin_base = {lid: len(p) for lid, p in self.lin.items()}
        self.lin_changed, self.lin_runs = set(), {}
        self.spent = {}; self.arms = {}; self.timeline = []; self.hot = []; self.i = 0; self.cycle = 0
        self.lock = threading.Lock()

    def arm(self, t):
        return '%s@%s' % (t['e'], t['q'])

    def next_task(self):
        with self.lock:
            if self.hot: return self.hot.pop(0)
            if not self.tasks: return None
            for _ in range(len(self.tasks) + 1):
                if self.i >= len(self.tasks): self.i = 0; self.cycle += 1
                t = self.tasks[self.i]; self.i += 1
                if self.cycle > 0 and t.get('nohot'): continue   # benchmark tasks (replay) run once per session
                return t
            return None

    def start_prog(self, t, rng):
        with self.lock:
            if t.get('lid'): return self.lin[t['lid']]
            k = t['k']
            if self.vars[k] and rng.random() < 0.5: return rng.choice(self.vars[k])
            return self.best[k]

    def report(self, t, res, secs):
        k, lid, a = t['k'], t.get('lid'), self.arm(t)
        p = self.P[k]
        with self.lock:
            st = self.arms.setdefault(a, {'runs': 0, 'cpu_s': 0.0, 'gain': 0, 'hits': 0, 'lin_gain': 0, 'lin_hits': 0,
                                           'invalid': 0, 'walks': 0})
            st['runs'] += 1; st['cpu_s'] += secs; self.spent[k] = self.spent.get(k, 0.0) + secs
            if lid: self.lin_runs[lid] = self.lin_runs.get(lid, 0) + 1
            good = []
            for q in res:
                if p.check(q): st['invalid'] += 1
                else: good.append(q)
            good.sort(key=len)
            for q in good:
                if k in self.best and len(q) < len(self.best[k]):
                    g = len(self.best[k]) - len(q)
                    st['gain'] += g; st['hits'] += 1
                    c = self.credits.setdefault(k, {}); c[a] = c.get(a, 0) + g
                    self.best[k] = q; self.who[k] = a
                    self.vars[k] = [v for v in self.vars[k] if len(v) <= len(q)]
                    self.timeline.append([round(time.time() - T_START), k, a, len(q) + g, len(q)])
                    log('GAIN %s %s %d -> %d (base %d)' % (k, a, len(q) + g, len(q), len(self.base[k])))
                    nt = dict(t, lid=None, nohot=None) if lid else dict(t)   # a lineage that won continues as the best
                    if t.get('hot_e'): nt['e'] = t['hot_e']          # e.g. a fresh build that won is annealed next
                    self.hot.append(nt)
            if lid and good:
                q = good[0]; cur = self.lin[lid]
                if len(q) < len(cur):
                    st['lin_gain'] += len(cur) - len(q); st['lin_hits'] += 1
                    self.lin[lid] = q; self.lin_changed.add(lid)
                    if (k not in self.best or len(q) >= len(self.best[k])) and not t.get('nohot'): self.hot.append(dict(t))
                elif len(q) == len(cur) and q != cur:
                    self.lin[lid] = q; self.lin_changed.add(lid); st['walks'] += 1
            if t['q'] == 'build' and good and k in self.best:   # near-best fresh builds become new lineages
                q = good[0]; h = json.dumps(q, separators=(',', ':'))
                if len(q) <= len(self.best[k]) * (1 + float(self.cfg.get('lin_rel', 0.08))) + 1 and h not in self.newlin_seen:
                    self.newlin_seen.add(h); self.newlin.append((k, len(q), len(self.best[k]), a, q))
                st['built'] = st.get('built', 0) + 1; st['built_excess'] = st.get('built_excess', 0) + len(q) - len(self.base[k])
            elif not lid and k in self.best:
                for q in good:
                    if len(q) == len(self.best[k]) and q != self.best[k] and q not in self.vars[k]:
                        self.vars[k] = ([q] + self.vars[k])[:4]; break

    def write(self, final=False):
        with self.lock:
            rows = [(k, len(self.best[k]), len(self.base[k]), self.who.get(k, ''), json.dumps(self.credits.get(k, {})), self.best[k])
                    for k in self.best if len(self.best[k]) < len(self.base[k])]
            lrows = [(lid, self.cfg['lineages'][lid]['k'], len(self.lin[lid]), self.lin_base[lid], self.lin[lid])
                     for lid in sorted(self.lin_changed)]
            nrows = list(self.newlin)
            eng = {}
            for a, v in self.arms.items():
                e = eng.setdefault(a.split('@')[0], {'runs': 0, 'cpu_s': 0.0, 'gain': 0, 'hits': 0, 'invalid': 0})
                for f in e: e[f] += v[f]
            stats = {'mode': 'tasks', 'arms': self.arms, 'engines': eng, 'elapsed_s': time.time() - T_START, 'final': final,
                     'workers': self.cfg.get('workers'), 'newlin': len(self.newlin), 'hw': self.cfg.get('_hw', {}),
                     'shard': sorted(self.base), 'spent_s': self.spent, 'timeline': self.timeline, 'cycle': self.cycle,
                     'pos': self.i, 'n_tasks': len(self.tasks), 'lin_runs': self.lin_runs,
                     'gain': sum(r[2] - r[1] for r in rows), 'tag': self.cfg.get('tag', ''), 'env': self.cfg.get('_env', {})}
        for name, hdr, data in (('improved.csv', ['id', 'len', 'base_len', 'engine', 'credits', 'program'], rows),
                                ('lineages.csv', ['lid', 'id', 'len', 'base_len', 'program'], lrows),
                                ('newlin.csv', ['id', 'len', 'best_len', 'engine', 'program'], nrows)):
            tmp = os.path.join(self.outdir, '.' + name + '.tmp')
            with open(tmp, 'w', newline='', encoding='utf-8') as f:
                w = csv.writer(f); w.writerow(hdr)
                for r in data: w.writerow(list(r[:-1]) + [json.dumps(r[-1], separators=(',', ':'))])
            os.replace(tmp, os.path.join(self.outdir, name))
        tmp = os.path.join(self.outdir, '.stats.json.tmp')
        with open(tmp, 'w') as f: json.dump(stats, f)
        os.replace(tmp, os.path.join(self.outdir, 'stats.json'))
        return stats


def _burn(n):
    t = time.time(); x = 0
    for i in range(n): x += i * i % 7
    return time.time() - t


def hw_check(cfg):
    """Log cores / RAM; with ht_check, time a CPU-bound burn on all logical CPUs vs half of them and keep half the
    workers when the extra hyperthreads add less than ht_min_gain throughput."""
    hw = {'nproc': os.cpu_count()}
    try:
        hw['mem_gb'] = round(int([l.split()[1] for l in open('/proc/meminfo') if l.startswith('MemTotal')][0]) / 2 ** 20, 1)
    except Exception: pass
    try:
        hw['affinity'] = len(os.sched_getaffinity(0))
    except Exception: pass
    try:
        r = subprocess.run('lscpu', capture_output=True, text=True, timeout=20).stdout
        hw['lscpu'] = {l.split(':')[0].strip(): l.split(':', 1)[1].strip() for l in r.split('\n') if ':' in l and l.split(':')[0].strip() in (
            'Model name', 'Thread(s) per core', 'Core(s) per socket', 'Socket(s)', 'CPU(s)', 'NUMA node(s)')}
    except Exception: pass
    try:
        hw['gxx'] = subprocess.run(['g++', '--version'], capture_output=True, text=True, timeout=20).stdout.split('\n')[0]
    except Exception as ex: hw['gxx'] = 'missing: %r' % (ex,)
    n = os.cpu_count() or 4
    if cfg.get('ht_check') and n >= 8:
        import multiprocessing as mp
        it = 2_000_000
        try:
            res = {}
            for m in (n // 2, n):
                t0 = time.time()
                with mp.get_context('fork').Pool(m) as pool: pool.map(_burn, [it] * m)
                res[m] = m / (time.time() - t0)
            hw['throughput'] = {str(m): round(v, 2) for m, v in res.items()}
            if res[n] < res[n // 2] * float(cfg.get('ht_min_gain', 1.05)):
                cfg['workers'] = n // 2; hw['ht'] = 'hyperthreads add < %.0f%%: %d workers' % ((cfg.get('ht_min_gain', 1.05) - 1) * 100, n // 2)
            else:
                hw['ht'] = 'all %d logical CPUs used' % n
        except Exception as ex:
            hw['ht'] = 'check failed: %r' % (ex,)
    cfg['_hw'] = hw
    log('hardware', json.dumps(hw))


def run_tasks(cfg, dirs, outdir, P, start, bindir):
    hw_check(cfg)
    if cfg.get('lineages_file'):   # lineage programs from the dataset (only the lids that tasks need)
        need = {t['lid'] for t in cfg['tasks'] if t.get('lid')} - set(cfg.get('lineages') or {})
        lp = find_file(dirs, cfg['lineages_file']); cfg.setdefault('lineages', {})
        if lp and need:
            for l in open(lp):
                try: r = json.loads(l)
                except ValueError: continue
                if r.get('lid') in need: cfg['lineages'][r['lid']] = {'k': r['k'], 'p': r['p']}
        log('lineages from %s: %d of %d needed' % (lp, len(need & set(cfg['lineages'])), len(need)))
    if cfg.get('fresh_file') and cfg.get('fresh_engines'):   # puzzles that turned fresh after the push (queued kernels)
        fp = find_file(dirs, cfg['fresh_file'])
        try:
            fq = json.load(open(fp)) if fp else {}
        except (OSError, ValueError):
            fq = {}
        have = {t['k'] for t in cfg['tasks'] if t['q'] == 'fresh'}
        new = [k for k, t in sorted((fq.get('fresh') or {}).items(), key=lambda x: -x[1])
               if k in P and k in start and k not in have and len(start[k]) >= int(cfg.get('min_len', 20))]
        E0 = {e['name']: e for e in cfg['engines']}
        add = [{'k': k, 'q': 'fresh', 'e': e, 'secs': float(E0[e].get('secs', 1800))} for k in new for e in cfg['fresh_engines'] if e in E0]
        cfg['tasks'] = add + cfg['tasks']
        log('fresh queue from %s (written %.1f h after push): %d new fresh puzzles, %d tasks prepended' % (
            fp, ((fq.get('at') or 0) - float(cfg.get('pushed_at', 0))) / 3600, len(new), len(add)))
    if cfg.get('build_jobs') is None: cfg['build_jobs'] = min(16, os.cpu_count() or 4)
    exes = build_engines(cfg, dirs, bindir)
    E = {e['name']: e for e in cfg['engines'] if e['name'] in exes}
    for e in E.values():
        if e.get('kind') == 'build':
            e['_cons_exe'] = exes.get(e.get('cons'))
    E = {n: e for n, e in E.items() if e.get('kind') != 'build' or e.get('_cons_exe')}
    scn = [n for n, e in E.items() if e.get('kind') == 'slowcool']
    if scn:   # profile tasks_slowcool: fleongg's slow-cooling annealer with its own scheduler (run_slowcool below)
        return run_slowcool(cfg, dirs, outdir, P, start, bindir, E[scn[0]], exes[scn[0]])
    cfg['tasks'] = [t for t in cfg['tasks'] if t['e'] in E and (not t.get('hot_e') or t['hot_e'] in E)]
    S = TaskRun(P, start, cfg, outdir)
    log('tasks %d (%s), lineages %d, engines %s' % (len(S.tasks), json.dumps(
        {q: sum(1 for t in S.tasks if t['q'] == q) for q in sorted({t['q'] for t in S.tasks})}), len(S.lin), sorted(E)))
    S.write()
    deadline = T_START + float(cfg['budget_s'])
    rng0 = random.Random(cfg.get('seed', 1)); seed_lock = threading.Lock()
    tmpdir = os.path.join(bindir, 'tmp'); os.makedirs(tmpdir, exist_ok=True)
    min_s = float(cfg.get('min_task_s', 30))

    def worker(wi):
        with seed_lock: rng = random.Random(rng0.randrange(2 ** 62))
        while True:
            left = deadline - time.time() - 30
            if left < min_s: return
            t = S.next_task()
            if t is None: return
            secs = min(float(t['secs']), left)
            prog = S.start_prog(t, rng)
            try:
                res, el = run_once(E[t['e']], exes[t['e']], P[t['k']], prog, secs, rng.randrange(1, 2 ** 31), rng, tmpdir)
            except Exception as ex:  # keep the worker alive
                log('engine error', t['e'], t['k'], repr(ex)[:200]); res, el = [], 1.0
            S.report(t, res, el)

    nw = int(cfg.get('workers') or os.cpu_count() or 4)
    th = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(nw)]
    for t in th: t.start()
    last = time.time()
    while any(t.is_alive() for t in th):
        time.sleep(5)
        if time.time() - last > float(cfg.get('write_every_s', 300)):
            st = S.write(); last = time.time()
            log('progress gain %d, cycle %d pos %d/%d, arms %s' % (st['gain'], st['cycle'], st['pos'], st['n_tasks'],
                {a: (v['runs'], v['gain'], v['lin_gain']) for a, v in st['arms'].items()}))
        if time.time() > deadline + 900:
            log('workers overran the deadline, stopping'); break
    st = S.write(final=True)
    log('done: gain %d; arms %s' % (st['gain'], json.dumps(st['arms'])))
    shutil.rmtree(bindir, ignore_errors=True)


# ------------------------------------------------------------------ slowcool mode (profile tasks_slowcool)
# fleongg's grand-canonical "slow cooling" annealer (kaggle/engines/slowcool: Kaggle dataset
# fleongg/santa-2026-slow-cooling-engine-and-programs v2, Apache 2.0, source unchanged), run with the author's
# production recipe scaled to Kaggle vCPUs. Per puzzle: `seeds` (8) coolings of T seconds from the task's rough start
# program; each is stopped at `cut` (40%) of its cooling through the engine's own checkpoint (--ckdir, saved every 60 s)
# and finished there (--finish 1) to rank it; the best `keep` (2) resume from their checkpoints and cool to the end
# (skipped when all seeds are at the same length at the cut: skip_b_agree, on by default); a finished result
# reheat_lo..reheat_hi above the record (default 1..3; reheat_lo -99 = any result) gets one reheat (reheat.cfg) in
# otherwise idle slots. Pass rules of the round-3 plan (research/round16/scplan/NOTES.md section 4; all off by default):
# seeds_first N opens a puzzle with N seeds; with gate_above G the puzzle is done ('gated') when the best of them at the
# cut is G or more above the record, else the other seeds start; resume_above R resumes only seeds at most R above the
# record at the cut (none: done). A task may carry starts [a, b, ..]: seed j of the puzzle starts from
# starts[j * len(starts) // seeds].
# One engine process per slot (`workers`). T is fitted so that all of the kernel's puzzles complete in the budget (at most
# cool_s_max = 25 desktop-minutes x 2.5). At the deadline every running cooling is stopped and finished from its
# checkpoint, so partial work still yields a program. Every program is replayed by the referee; strictly shorter ones go
# to improved.csv (tasks-mode format, merged by fleet.harvest_tasks); stats.json 'slowcool' lists the puzzles whose pass
# completed ('done'), which kaggle/queues.py build_slowcool skips in later sessions.
SC_ADD = re.compile(r'\badd (\d+) .*\bmiss (\d+)')


def sc_ck_el(path):
    """Elapsed cooling seconds stored in an engine checkpoint file ('el n v1 .. vn END'), or None."""
    try:
        with open(path) as f:
            t = f.read().split()
        return float(t[0]) if len(t) >= 3 and t[-1] == 'END' else None
    except (OSError, ValueError):
        return None


def sc_fix_ck(ck):
    """The engine saves a checkpoint as write tmp, remove old, rename: a kill in between leaves only the tmp file."""
    for ext in ('', '.best'):
        p = ck + ext
        if not os.path.exists(p) and os.path.exists(p + '.tmp') and (ext or sc_ck_el(p + '.tmp') is not None):
            try: os.replace(p + '.tmp', p)
            except OSError: pass


def sc_vcost(paths, pid):
    """Smallest value-set size among the engine's 'V <id> <n> ...' lines (an end state with no 48-register program), or None."""
    best = None
    for path in paths:
        try:
            for line in open(path):
                t = line.split(None, 3)
                if len(t) >= 3 and t[0] == 'V' and t[1] == pid and t[2].isdigit():
                    best = int(t[2]) if best is None else min(best, int(t[2]))
        except OSError:
            pass
    return best


def sc_job_file(path, k, secs, seed, prog):
    with open(path, 'w') as f:
        f.write('J %s %d %d %d\n' % (k, max(1, int(secs)), seed, len(prog)))
        for op, a, b, d in prog:
            f.write('%s %d %d %d\n' % (op, a, b, d))
    return path


def sc_parse(path, pid):
    """Programs of the engine's 'R <id> <start len> <n>' blocks in an --out file ('V' lines are value sets: skipped)."""
    out = []
    try:
        L = open(path).read().split('\n')
    except OSError:
        return out
    i = 0
    while i < len(L):
        t = L[i].split()
        if len(t) == 4 and t[0] == 'R' and t[1] == pid:
            try:
                n = int(t[3])
                out.append([[o, int(a), int(b), int(d)] for o, a, b, d in (L[i + 1 + j].split() for j in range(n))])
                i += n + 1
                continue
            except (ValueError, IndexError):
                pass
        i += 1
    return out


def sc_plan(n, T, w, seeds, keep, cut, fin, rep):
    """Makespan in seconds of n puzzle passes on w slots under SlowCool.next_job's rules (kept seeds first; the next
    puzzle opens once every seed of the current one has started). Reheats are left out: they fill the idle tail."""
    ca = -(-cut * T // 60) * 60 + 2   # the engine checkpoints every 60 s of cooling: the cut lands on the next save
    a, b = ca + fin, max(T - ca, 0.0) + rep
    t, run, bq, cur, started, done = 0.0, [], [], 0, [0] * n, [0] * n
    while True:
        while len(run) < w:
            if bq:
                run.append((t + b, 1, bq.pop(0)))
            elif cur < n:
                started[cur] += 1; run.append((t + a, 0, cur))
                if started[cur] == seeds: cur += 1
            else:
                break
        if not run:
            return t
        run.sort(); t, kind, k = run.pop(0)
        if kind == 0:
            done[k] += 1
            if done[k] == seeds: bq += [k] * keep


def sc_fit(n, avail, w, e):
    """Longest cooling T in [cool_s_min, cool_s_max] whose planned makespan for n puzzles fits in avail seconds."""
    lo, hi = float(e.get('cool_s_min', 2400)), float(e.get('cool_s_max', 3750))
    a = (w, int(e.get('seeds', 8)), int(e.get('keep', 2)), float(e.get('cut', 0.4)), float(e.get('fin_est_s', 40)),
         float(e.get('rep_est_s', 60)))
    if sc_plan(n, hi, *a) <= avail: return hi
    if sc_plan(n, lo, *a) > avail: return lo
    for _ in range(30):
        mid = (lo + hi) / 2
        if sc_plan(n, mid, *a) <= avail: lo = mid
        else: hi = mid
    return lo


def sc_avx512():
    try:
        fl = set([l for l in open('/proc/cpuinfo') if l.startswith('flags')][0].split(':', 1)[1].split())
    except (OSError, IndexError):
        return False
    return {'avx512f', 'avx512dq', 'avx512bw', 'avx512vl'} <= fl


class SlowCool:
    def __init__(self, cfg, dirs, outdir, P, start, bindir, e, exe):
        self.cfg, self.P, self.outdir, self.e, self.exe = cfg, P, outdir, e, exe
        self.src, self.work = os.path.join(bindir, 'src'), os.path.join(bindir, 'sc')
        os.makedirs(self.work, exist_ok=True)
        self.puz = find_file(dirs, 'puzzles.csv')
        g = lambda key, d: float(e.get(key, d))
        self.seeds, self.keep, self.cut = int(e.get('seeds', 8)), int(e.get('keep', 2)), g('cut', 0.4)
        self.rb, self.fin_rep, self.end_rep = str(e.get('rb', 0.5)), g('fin_repair_s', 30), g('end_repair_s', 300)
        self.reheat_s, self.rh_lo, self.rh_hi = g('reheat_s', 600), int(e.get('reheat_lo', 1)), int(e.get('reheat_hi', 3))
        self.skip_b = bool(e.get('skip_b_agree', True))   # no B phase when every seed has the same length at the cut
        # bigreg (round 18): engine config files per phase (big.cfg for records of 200+), and ranking of seeds without a
        # program at the cut by the size of their end value set (+0.5) instead of dropping them
        self.cfg_a, self.cfg_r, self.rank_v = e.get('cfg_a', 'anneal.cfg'), e.get('cfg_r', 'reheat.cfg'), bool(e.get('rank_v', False))
        opt = lambda key: None if e.get(key) is None else int(e[key])
        self.seeds_first, self.gate_above, self.resume_above = opt('seeds_first'), opt('gate_above'), opt('resume_above')
        if not self.seeds_first or self.seeds_first >= self.seeds or self.gate_above is None: self.seeds_first = None
        self.workers = int(cfg.get('workers') or os.cpu_count() or 4)
        self.hard = T_START + float(cfg['budget_s']) - g('end_margin_s', 300)
        self.ename = e['name']; self.arm = '%s@slowcool' % self.ename
        rng = random.Random(cfg.get('seed', 1))
        self.items, seen = [], set()
        for t in cfg.get('tasks', []):
            k = t['k']
            if k in seen or k not in P or k not in start or not t.get('start'): continue
            err = P[k].check(t['start'])
            if err:
                log('[SC] %s: start program invalid (%s), skipped' % (k, err)); continue
            seen.add(k); s0 = rng.randrange(1, 2 ** 30)
            starts = [q for q in (t.get('starts') or []) if q and not P[k].check(q)]
            if len(starts) < len(t.get('starts') or []):
                log('[SC] %s: %d of %d starts invalid, dropped' % (k, len(t['starts']) - len(starts), len(t['starts'])))
            self.items.append({'k': k, 'start': t['start'], 'src': t.get('start_src', ''), 'base': len(start[k]),
                               'seeds': [s0 + j for j in range(self.seeds)], 'a_started': 0, 'a': {}, 'kept': [],
                               'b': {}, 'b_left': 0, 'r': None, 'bestp': None, 'state': 'queued', 'killed': 0,
                               'starts': starts if len(starts) > 1 else None, 'gate': None})
        self.base = {it['k']: start[it['k']] for it in self.items}
        self.best = dict(self.base); self.credits, self.timeline, self.spent, self.runs = {}, [], {}, []
        self.st = {'runs': 0, 'cpu_s': 0.0, 'gain': 0, 'hits': 0, 'lin_gain': 0, 'lin_hits': 0, 'invalid': 0, 'walks': 0}
        self.bq, self.rq, self.cur, self.running, self.dirty = [], [], 0, 0, False
        self.aq = []   # seeds after the first `seeds_first` of a puzzle that passed the gate
        self.lock = threading.Lock(); self.T = 0.0; self.march = 'x86-64-v4' if sc_avx512() else 'x86-64-v3'
        self.best_csv = os.path.join(self.work, 'best.csv')   # read by the engine only for its log line ('best' column)
        with open(self.best_csv, 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['id', 'program'])
            for k, prog in self.base.items(): w.writerow([k, json.dumps(prog)])

    def pdir(self, k, sub=''):
        d = os.path.join(self.work, k, sub)
        os.makedirs(d, exist_ok=True)
        return d

    def cmd(self, jf, secs, cfgf, out, ckdir=None, repair=None, finish=False):
        c = [self.exe, '--puzzles', self.puz, '--best', self.best_csv, '--jobs', jf, '--threads', '1',
             '--secs', '%d' % max(1, round(secs)), '--cyc', '%d' % max(1, round(secs)), '--rb', self.rb,
             '--cfg', os.path.join(self.src, cfgf), '--out', out]
        if ckdir: c += ['--ckdir', ckdir]
        if repair is not None: c += ['--repair', '%g' % repair]
        if finish: c += ['--finish', '1']
        return c

    def smoke(self):
        """8 s cooling with the engine's self-check (GC_CHECK=1) on the smallest start: exit 0, 'miss 0', valid output."""
        it = min(self.items, key=lambda x: len(x['start']))
        d = self.pdir('_smoke'); jf = sc_job_file(os.path.join(d, 'j.txt'), it['k'], 8, 7, it['start'])
        out = os.path.join(d, 'out.txt')
        try: os.remove(out)
        except OSError: pass
        try:
            r = subprocess.run(self.cmd(jf, 8, 'anneal.cfg', out, None, 5), cwd=d, capture_output=True, text=True,
                               timeout=300, env=dict(os.environ, GC_CHECK='1'))
        except (OSError, subprocess.TimeoutExpired) as ex:
            return False, repr(ex)[:200]
        progs = sc_parse(out, it['k']); bad = [q for q in progs if self.P[it['k']].check(q)]
        ok = r.returncode == 0 and re.search(r'\bmiss 0\s*$', r.stdout, re.M) is not None and not bad
        return ok, 'exit %s, %d programs (%d invalid): %s' % (r.returncode, len(progs), len(bad),
                                                             (r.stdout + r.stderr)[-300:].replace('\n', ' | '))

    def engine(self, cmd, d, tag, ck=None, cut_at=None):
        """One engine process; stopped when its checkpoint reaches cut_at seconds of cooling, or at the deadline.
        Returns (wall seconds, why: 'end' | 'cut' | 'deadline', add events, miss count)."""
        t0, why, lp = time.time(), 'end', os.path.join(d, tag + '.log')
        with open(lp, 'w') as lf:
            pr = subprocess.Popen(cmd, cwd=d, stdout=lf, stderr=subprocess.STDOUT)
            while True:
                try:
                    pr.wait(timeout=2); break
                except subprocess.TimeoutExpired:
                    pass
                if cut_at is not None and ck and (sc_ck_el(ck) or 0.0) >= cut_at: why = 'cut'
                elif time.time() >= self.hard: why = 'deadline'
                else: continue
                pr.kill(); pr.wait(); break
        txt = open(lp).read(); m = SC_ADD.search(txt)
        if why == 'end' and pr.returncode:
            log('[SC] %s %s: engine exit %s: %s' % (os.path.basename(d), tag, pr.returncode, txt[-400:].replace('\n', ' | ')))
        return time.time() - t0, why, int(m.group(1)) if m else None, int(m.group(2)) if m else None

    def finish_ck(self, it, seed, jf, ckd, ck, cfgf, tag):
        """--finish 1: the saved state, its best shrink and its saved sets go straight to the end step."""
        sc_fix_ck(ck)
        if sc_ck_el(ck) is None: return []
        d = os.path.dirname(jf); out = os.path.join(d, tag + '.out'); t0 = time.time()
        try:
            subprocess.run(self.cmd(jf, self.T, cfgf, out, ckd, self.fin_rep, finish=True), cwd=d, capture_output=True,
                           text=True, timeout=self.fin_rep + 300)
        except (OSError, subprocess.TimeoutExpired) as ex:
            log('[SC] %s %s finish failed: %r' % (it['k'], tag, ex))
        self.account(it['k'], 'F', seed, time.time() - t0, None, None, 'finish')
        return sc_parse(out, it['k'])

    def account(self, k, phase, seed, secs, adds, miss, why):
        with self.lock:
            self.st['runs'] += 1; self.st['cpu_s'] += secs; self.spent[k] = self.spent.get(k, 0.0) + secs
            self.runs.append([k, phase, seed, round(secs, 1), adds, miss, why])

    def offer(self, it, progs, phase):
        """Referee every program; returns the shortest valid length (any length) or None. Strictly shorter than the
        kernel's best counts as a gain."""
        k, p, good = it['k'], self.P[it['k']], []
        with self.lock:
            for q in progs:
                err = p.check(q)
                if err:
                    self.st['invalid'] += 1; log('[SC] INVALID %s %s: %s' % (k, phase, err))
                else:
                    good.append(q)
            if not good: return None
            q = min(good, key=len)
            if it['bestp'] is None or len(q) < len(it['bestp']): it['bestp'] = q
            if len(q) < len(self.best[k]):
                g = len(self.best[k]) - len(q)
                self.st['gain'] += g; self.st['hits'] += 1
                c = self.credits.setdefault(k, {}); c[self.arm] = c.get(self.arm, 0) + g
                self.timeline.append([round(time.time() - T_START), k, self.arm, len(self.best[k]), len(q)])
                log('GAIN %s %s %d -> %d (base %d) [%s]' % (k, self.arm, len(self.best[k]), len(q), len(self.base[k]), phase))
                self.best[k] = q; self.dirty = True
            return len(q)

    def seed_start(self, it, seed):
        """(index, program): seed j of a puzzle with starts [a, b, ..] starts from starts[j * len(starts) // seeds]."""
        if not it.get('starts'): return None, it['start']
        i = it['seeds'].index(seed) * len(it['starts']) // self.seeds
        return i, it['starts'][i]

    def run_A(self, it, seed, prog):
        k, d = it['k'], self.pdir(it['k'])
        ckd = self.pdir(k, 'ck'); ck = os.path.join(ckd, '%s_%d.ck' % (k, seed))
        si, sp = self.seed_start(it, seed)
        jf = sc_job_file(os.path.join(d, 'j%d.txt' % seed), k, self.T, seed, sp)
        out = os.path.join(d, 'a%d.out' % seed)
        secs, why, adds, miss = self.engine(self.cmd(jf, self.T, self.cfg_a, out, ckd, self.end_rep), d, 'a%d' % seed,
                                            ck, self.cut * self.T)
        self.account(k, 'A', seed, secs, adds, miss, why)
        progs = sc_parse(out, k)
        if why != 'end': progs += self.finish_ck(it, seed, jf, ckd, ck, self.cfg_a, 'f%d' % seed)
        L = self.offer(it, progs, 'A')
        if L is None and self.rank_v:
            vc = sc_vcost([out, os.path.join(d, 'f%d.out' % seed)], k)
            if vc is not None:
                with self.lock: it.setdefault('av', {})[seed] = vc
        log('[SC] %s A seed %d: %s at %.0f s (ck %.0f s) -> %s (record %d, start %d%s)' % (
            k, seed, why, secs, sc_ck_el(ck) or 0, L, it['base'], len(sp), '' if si is None else ' [start %d]' % si))
        return L, why == 'cut'

    def run_B(self, it, seed, prog):
        k, d = it['k'], self.pdir(it['k'])
        ckd = self.pdir(k, 'ck'); ck = os.path.join(ckd, '%s_%d.ck' % (k, seed))
        jf, out = os.path.join(d, 'j%d.txt' % seed), os.path.join(d, 'b%d.out' % seed)
        secs, why, adds, miss = self.engine(self.cmd(jf, self.T, self.cfg_a, out, ckd, self.end_rep), d, 'b%d' % seed)
        self.account(k, 'B', seed, secs, adds, miss, why)
        progs = sc_parse(out, k)
        if why != 'end': progs += self.finish_ck(it, seed, jf, ckd, ck, self.cfg_a, 'g%d' % seed)
        L = self.offer(it, progs, 'B')
        log('[SC] %s B seed %d: %s after %.0f s -> %s (record %d)' % (k, seed, why, secs, L, it['base']))
        return L, why == 'end'

    def run_R(self, it, seed, prog):
        k, d = it['k'], self.pdir(it['k'])
        ckd = self.pdir(k, 'ckr'); ck = os.path.join(ckd, '%s_%d.ck' % (k, seed))
        jf, out = sc_job_file(os.path.join(d, 'jr.txt'), k, self.reheat_s, seed, prog), os.path.join(d, 'r.out')
        secs, why, adds, miss = self.engine(self.cmd(jf, self.reheat_s, self.cfg_r, out, ckd, self.end_rep), d, 'r')
        self.account(k, 'R', seed, secs, adds, miss, why)
        progs = [prog] + sc_parse(out, k)   # without a gain the engine prints its scheduled end set, often longer
        if why != 'end': progs += self.finish_ck(it, seed, jf, ckd, ck, self.cfg_r, 'fr')
        L = self.offer(it, progs, 'R')
        log('[SC] %s reheat from %d: %s after %.0f s -> %s (record %d)' % (k, len(prog), why, secs, L, it['base']))
        return L, why == 'end'

    def next_job(self):
        with self.lock:
            now = time.time()
            if now >= self.hard: return None
            if self.bq:
                self.running += 1; return self.bq.pop(0)
            if self.aq:   # second batch of a puzzle that passed the gate, before any new puzzle
                j = self.aq.pop(0); j[1]['a_started'] += 1
                self.running += 1; return j
            first, fin = self.seeds_first or self.seeds, float(self.e.get('fin_est_s', 40))
            while self.cur < len(self.items):
                it = self.items[self.cur]
                if it['a_started'] == 0:
                    need = self.T + fin + 60 if first == self.seeds else (1 + self.cut) * self.T + 2 * fin + 60
                    if self.hard - now < need:   # could not finish now (with a gate: two batches to the cut, then B)
                        self.cur = len(self.items); break
                    it['state'] = 'A'; it['t0'] = round(now - T_START)
                if it['a_started'] < first:
                    seed = it['seeds'][it['a_started']]; it['a_started'] += 1
                    if it['a_started'] == first: self.cur += 1
                    self.running += 1
                    return ('A', it, seed, None)
                self.cur += 1
            if self.rq and self.cur >= len(self.items) and now + self.reheat_s + 120 < self.hard:   # in the idle tail only,
                self.running += 1; return self.rq.pop(0)                                          # so the plan holds
            return 'wait' if self.running else None

    def done(self, kind, it, seed, L, ok):
        with self.lock:
            self.running -= 1
            if kind == 'A':
                it['a'][seed] = L
                if it.get('starts'): it.setdefault('a_start', {})[seed] = self.seed_start(it, seed)[0]
                n, gn = len(it['a']), self.seeds_first or self.seeds
                if n == gn and self.gate_above is not None:   # gate: best of the first seeds far above the record
                    va = [v for v in it['a'].values() if v is not None]
                    m = min(va) if va else None
                    gated = m is not None and m - it['base'] >= self.gate_above
                    it['gate'] = {'seeds': n, 'best': m, 'above': None if m is None else m - it['base'], 'gated': gated}
                    if gated:
                        self.drop_ck(it, list(it['a']))
                        it['state'] = 'gated'; it['t1'] = round(time.time() - T_START)
                    elif n < self.seeds:
                        self.aq += [('A', it, s, None) for s in it['seeds'][n:]]
                    log('[SC] %s gate after %d seeds: best %s (record %d) -> %s' % (
                        it['k'], n, m, it['base'], 'gated (%d or more above)' % self.gate_above if gated else
                        'continue with %d more seeds' % (self.seeds - n) if n < self.seeds else 'pass'))
                    self.dirty = True
                if n == self.seeds and it['state'] != 'gated':   # every seed ranked at the cut: resume the best `keep`
                    av = it.get('av', {})   # rank_v: a seed without a program ranks by its end value-set size + 0.5
                    rk = {s: it['a'][s] if it['a'][s] is not None else (av[s] + 0.5 if self.rank_v and s in av else None)
                          for s in it['a']}
                    order = sorted(it['a'], key=lambda s: (rk[s] is None, rk[s] or 0, it['seeds'].index(s)))
                    va = list(it['a'].values())   # all seeds at one length: the B phase changed nothing in round 1
                    agree = self.skip_b and self.seeds > self.keep and None not in va and len(set(va)) == 1
                    ra = self.resume_above   # resume only seeds at most this far above the record at the cut
                    it['kept'] = [] if agree else [s for s in order[:self.keep] if rk[s] is not None and
                                                   (ra is None or rk[s] - it['base'] <= ra)]
                    self.drop_ck(it, [s for s in order if s not in it['kept']])
                    it['b_left'] = len(it['kept']); it['state'] = 'B' if it['kept'] else 'failed'
                    self.bq += [('B', it, s, None) for s in it['kept']]
                    if not it['kept'] and any(v is not None for v in va):   # agree, or none close enough to resume:
                        it['state'] = 'done'; it['t1'] = round(time.time() - T_START); bp = it['bestp']   # pass complete
                        if bp is not None and self.rh_lo <= len(bp) - it['base'] <= self.rh_hi:   # reheat rule as after B
                            self.rq.append(('R', it, it['seeds'][0] + 7919, bp)); it['r'] = 'queued'
                    log('[SC] %s at %.0f%%: seeds %s -> kept %s%s' % (
                        it['k'], 100 * self.cut, sorted(v for v in it['a'].values() if v), it['kept'],
                        ' (all seeds agree: no B phase)' if agree else
                        ' (none within %d of the record: no B phase)' % ra if not it['kept'] and it['state'] == 'done'
                        else ''))
                    self.dirty = True
            elif kind == 'B':
                it['b'][seed] = L; it['b_left'] -= 1; it['killed'] += 0 if ok else 1
                if it['b_left'] <= 0:
                    it['state'] = 'done' if not it['killed'] else 'partial'; it['t1'] = round(time.time() - T_START)
                    bp = it['bestp']
                    if it['state'] == 'done' and bp is not None and self.rh_lo <= len(bp) - it['base'] <= self.rh_hi:
                        self.rq.append(('R', it, it['seeds'][0] + 7919, bp)); it['r'] = 'queued'
                    self.dirty = True
            else:
                it['r'] = L; self.dirty = True

    def drop_ck(self, it, seeds):
        for s in seeds:
            ck = os.path.join(self.work, it['k'], 'ck', '%s_%d.ck' % (it['k'], s))
            for ext in ('', '.best', '.raw', '.tmp', '.best.tmp', '.raw.tmp'):
                try: os.remove(ck + ext)
                except OSError: pass

    def worker(self):
        while True:
            j = self.next_job()
            if j is None: return
            if j == 'wait':
                time.sleep(5); continue
            kind, it, seed, prog = j
            L, ok = None, False
            try:
                L, ok = getattr(self, 'run_' + kind)(it, seed, prog)
            except Exception as ex:   # keep the worker and the state machine alive
                log('[SC] %s %s seed %s error: %r' % (kind, it['k'], seed, ex))
            self.done(kind, it, seed, L, ok)

    def write(self, final=False):
        with self.lock:
            self.dirty = False
            rows = [(k, len(self.best[k]), len(self.base[k]), self.arm, json.dumps(self.credits.get(k, {})), self.best[k])
                    for k in self.best if len(self.best[k]) < len(self.base[k])]
            items = {}
            for it in self.items:
                items[it['k']] = {'state': it['state'], 'record': it['base'], 'start': len(it['start']), 'src': it['src'],
                                  'a': {str(s): v for s, v in it['a'].items()}, 'kept': it['kept'],
                                  'av': {str(s): v for s, v in it.get('av', {}).items()},
                                  'b': {str(s): v for s, v in it['b'].items()}, 'reheat': it['r'],
                                  'best': len(it['bestp']) if it['bestp'] else None, 't0': it.get('t0'), 't1': it.get('t1')}
                if it.get('gate'): items[it['k']]['gate'] = it['gate']
                if it.get('starts'):
                    items[it['k']]['starts'] = [len(q) for q in it['starts']]
                    items[it['k']]['a_start'] = {str(s): v for s, v in it.get('a_start', {}).items()}
            sc = {'T': round(self.T), 'seeds': self.seeds, 'keep': self.keep, 'cut': self.cut, 'reheat_s': self.reheat_s,
                  'march': self.march, 'puzzles': items, 'runs': self.runs,
                  'done': [it['k'] for it in self.items if it['state'] in ('done', 'gated')],   # gated: a complete pass
                  'partial': [it['k'] for it in self.items if it['state'] not in ('done', 'gated', 'queued')],
                  'not_started': [it['k'] for it in self.items if it['state'] == 'queued']}
            if self.gate_above is not None or self.resume_above is not None:
                sc.update(seeds_first=self.seeds_first, gate_above=self.gate_above, resume_above=self.resume_above,
                          gated=[it['k'] for it in self.items if it['state'] == 'gated'])
            eng = {self.ename: {f: self.st[f] for f in ('runs', 'cpu_s', 'gain', 'hits', 'invalid')}}
            stats = {'mode': 'tasks', 'arms': {self.arm: dict(self.st)}, 'engines': eng, 'elapsed_s': time.time() - T_START,
                     'final': final, 'workers': self.workers, 'newlin': 0, 'hw': self.cfg.get('_hw', {}),
                     'shard': sorted(self.base), 'spent_s': dict(self.spent), 'timeline': list(self.timeline), 'cycle': 0,
                     'pos': self.cur, 'n_tasks': len(self.items), 'lin_runs': {}, 'gain': sum(r[2] - r[1] for r in rows),
                     'tag': self.cfg.get('tag', ''), 'env': self.cfg.get('_env', {}), 'slowcool': sc}
        tmp = os.path.join(self.outdir, '.improved.csv.tmp')
        with open(tmp, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f); w.writerow(['id', 'len', 'base_len', 'engine', 'credits', 'program'])
            for r in rows: w.writerow(list(r[:-1]) + [json.dumps(r[-1], separators=(',', ':'))])
        os.replace(tmp, os.path.join(self.outdir, 'improved.csv'))
        tmp = os.path.join(self.outdir, '.stats.json.tmp')
        with open(tmp, 'w') as f: json.dump(stats, f)
        os.replace(tmp, os.path.join(self.outdir, 'stats.json'))
        return stats


def run_slowcool(cfg, dirs, outdir, P, start, bindir, e, exe):
    S = SlowCool(cfg, dirs, outdir, P, start, bindir, e, exe)
    if not S.items:
        log('[SC] no puzzle with a valid start: nothing to do'); S.write(final=True); return
    try: log('[SC] engine built by %s' % open(exe + '.cxx').read().strip())   # written by slowcool_build.sh
    except OSError: pass
    ok, why = S.smoke()
    log('[SC] smoke test (%s build): %s, %s' % (S.march, 'ok' if ok else 'FAILED', why))
    if not ok:   # e.g. an illegal instruction: rebuild for AVX2 and test again
        r = subprocess.run(['bash', os.path.join(S.src, 'slowcool_build.sh'), exe, S.src, 'v3'], capture_output=True, text=True)
        S.march = 'x86-64-v3 (fallback)'
        ok, why = S.smoke() if r.returncode == 0 else (False, (r.stdout + r.stderr)[-300:])
        log('[SC] smoke test after the AVX2 rebuild: %s, %s' % ('ok' if ok else 'FAILED', why))
        if not ok:
            S.write(final=True); raise SystemExit('slowcool engine unusable on this host')
    avail = S.hard - time.time() - float(e.get('slack_s', 120))
    S.T = sc_fit(len(S.items), avail, S.workers, e)
    a = (S.workers, S.seeds, S.keep, S.cut, float(e.get('fin_est_s', 40)), float(e.get('rep_est_s', 60)))
    fit = 0
    while fit < len(S.items) and sc_plan(fit + 1, S.T, *a) <= avail: fit += 1
    log('[SC] %d puzzles, %d workers, cooling T = %.0f s (%.2f x 25 desktop-min), cut at %.0f%%, keep %d of %d seeds; '
        'planned %d puzzles in %.2f h of %.2f h left; reheat %.0f s for results %d..%d above the record' % (
            len(S.items), S.workers, S.T, S.T / 1500, 100 * S.cut, S.keep, S.seeds, fit, sc_plan(fit, S.T, *a) / 3600,
            avail / 3600, S.reheat_s, S.rh_lo, S.rh_hi))
    if S.gate_above is not None or S.resume_above is not None:
        log('[SC] pass rules: gate after %s seeds at %s or more above the record; resume seeds at most %s above' % (
            S.seeds_first or S.seeds, S.gate_above, S.resume_above))
    S.write()
    th = [threading.Thread(target=S.worker, daemon=True) for _ in range(S.workers)]
    for t in th: t.start()
    last = time.time()
    while any(t.is_alive() for t in th):
        time.sleep(5)
        if S.dirty or time.time() - last > float(cfg.get('write_every_s', 300)):
            S.write(); last = time.time()
        if time.time() > T_START + float(cfg['budget_s']) + 600:
            log('[SC] workers overran the deadline, stopping'); break
    st = S.write(final=True)
    sc = st['slowcool']
    log('[SC] done: gain %d on %d puzzles; passes done %d%s, partial %d, not started %d; %.1f CPU-h; per puzzle %s' % (
        st['gain'], len([1 for k in S.best if len(S.best[k]) < len(S.base[k])]), len(sc['done']),
        ' (%d gated)' % len(sc['gated']) if 'gated' in sc else '', len(sc['partial']),
        len(sc['not_started']), S.st['cpu_s'] / 3600,
        {k: '%s/%s' % (v['best'], v['record']) for k, v in sc['puzzles'].items()}))
    if not cfg.get('keep_bindir'):
        shutil.rmtree(bindir, ignore_errors=True)


# ------------------------------------------------------------------ main loop
class State:
    def __init__(self, P, ids, start, outdir, cfg):
        self.P, self.ids, self.outdir, self.cfg = P, ids, outdir, cfg
        self.base = {k: start[k] for k in ids}
        self.best = dict(self.base)
        self.who = {}
        self.variants = {k: [] for k in ids}
        self.spent = {k: 0.0 for k in ids}
        self.busy = set()
        self.passes = {k: 0 for k in ids}
        self.lock = threading.Lock()
        self.stats = {e['name']: {'runs': 0, 'cpu_s': 0.0, 'gain': 0, 'hits': 0, 'invalid': 0} for e in cfg['engines']}
        self.timeline = []

    def pick(self):
        with self.lock:
            free = [k for k in self.ids if k not in self.busy]
            if not free: return None
            # least-visited first, longer programs first within a pass
            k = min(free, key=lambda x: (self.passes[x], -len(self.best[x]), x))
            self.busy.add(k); self.passes[k] += 1
            return k, self.passes[k], [list(map(list, v)) for v in self.variants[k]], self.best[k]

    def sig(self, k, prog):
        p = self.P[k]
        return frozenset(r[3] for r in program_recipes(p.sv, p.nreg, prog))

    def add_variant(self, k, prog, front=True):
        """Keep distinct (by value set) valid programs within 3 of the best; at most 8 per puzzle."""
        if len(prog) > len(self.best[k]) + 3 or self.P[k].check(prog): return False
        sg = self.sig(k, prog)
        if sg == self.sig(k, self.best[k]) or any(sg == self.sig(k, v) for v in self.variants[k]): return False
        if front: self.variants[k].insert(0, prog)
        else: self.variants[k].append(prog)
        self.variants[k] = [v for v in self.variants[k] if len(v) <= len(self.best[k]) + 3][:8]
        return True

    def report(self, k, ename, new, cpu, newvars=()):
        with self.lock:
            self.busy.discard(k)
            st = self.stats[ename]; st['runs'] += 1; st['cpu_s'] += cpu; self.spent[k] += cpu
            for v in newvars:
                if len(v) == len(self.best[k]) and self.add_variant(k, v):
                    st['donors'] = st.get('donors', 0) + 1
            if new is None: return
            cur = self.best[k]
            if len(new) >= len(cur):
                return
            err = self.P[k].check(new)
            if err:
                st['invalid'] += 1; log('INVALID from', ename, k, err); return
            st['gain'] += len(cur) - len(new); st['hits'] += 1
            self.best[k] = new; self.who[k] = ename
            self.variants[k] = [v for v in ([cur] + self.variants[k]) if len(v) <= len(new) + 3][:8]
            self.timeline.append([round(time.time() - T_START), k, ename, len(cur), len(new)])
            log('GAIN %s %s %d -> %d (base %d)' % (k, ename, len(cur), len(new), len(self.base[k])))

    def write(self, final=False):
        with self.lock:
            rows = [(k, len(self.best[k]), len(self.base[k]), self.who.get(k, ''), self.best[k])
                    for k in self.ids if len(self.best[k]) < len(self.base[k])]
            stats = {'engines': self.stats, 'elapsed_s': time.time() - T_START, 'final': final,
                     'shard': self.ids, 'spent_s': self.spent, 'timeline': self.timeline,
                     'gain': sum(r[2] - r[1] for r in rows), 'tag': self.cfg.get('tag', ''),
                     'env': self.cfg.get('_env', {})}
        tmp = os.path.join(self.outdir, '.improved.csv.tmp')
        with open(tmp, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f); w.writerow(['id', 'len', 'base_len', 'engine', 'program'])
            for k, n, b, e, prog in rows:
                w.writerow([k, n, b, e, json.dumps(prog, separators=(',', ':'))])
        os.replace(tmp, os.path.join(self.outdir, 'improved.csv'))
        tmp = os.path.join(self.outdir, '.stats.json.tmp')
        with open(tmp, 'w') as f: json.dump(stats, f)
        os.replace(tmp, os.path.join(self.outdir, 'stats.json'))
        return stats


def main(cfg, dirs, outdir):
    os.makedirs(outdir, exist_ok=True)
    bindir = os.path.abspath(cfg.get('bindir') or '/tmp/elfbin')
    os.makedirs(bindir, exist_ok=True)
    pz = find_file(dirs, 'puzzles.csv')
    if not pz: raise SystemExit('puzzles.csv not found in %s' % dirs)
    with open(pz, newline='', encoding='utf-8-sig') as f:
        P = {r['id']: Puz(r) for r in csv.DictReader(f)}
    start = {}
    pp = find_file(dirs, cfg.get('programs_file', 'programs.csv'))
    if pp: start = read_programs(pp)
    for k, prog in (cfg.get('programs') or {}).items():      # fresh programs embedded at push time
        if k not in start or len(prog) < len(start[k]): start[k] = prog
    ids = [k for k in cfg['ids'] if k in P and k in start]
    bad = [k for k in ids if P[k].check(start[k])]
    if bad: log('start programs invalid, dropped:', bad)
    ids = [k for k in ids if k not in bad]
    log('shard %d puzzles, %d instructions, budget %.0f s, cpus %s' % (
        len(ids), sum(len(start[k]) for k in ids), cfg['budget_s'], os.cpu_count()))
    env = {'python': sys.version.split()[0], 'cpus': os.cpu_count()}
    try:
        env['cpu'] = [l.split(':', 1)[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')][0]
    except Exception:
        pass
    try:
        import ortools; env['ortools'] = ortools.__version__
    except Exception as ex:
        env['ortools'] = 'missing: %r' % (ex,)
    f = globals().get('__file__')
    SELF_PATH[0] = os.path.abspath(f) if f and os.path.exists(f) else find_file(dirs, 'runner.py')
    env['self'] = SELF_PATH[0]
    log('env', env)
    cfg['_env'] = env
    if cfg.get('mode') == 'pydriver':
        cfg['_env'] = env
        return run_pydriver(cfg, dirs, outdir, P, start, ids)
    if cfg.get('mode') == 'tasks':
        if cfg.get('workers') in (None, 0, 'auto'): cfg['workers'] = os.cpu_count() or 4
        return run_tasks(cfg, dirs, outdir, P, {k: v for k, v in start.items() if k not in bad}, bindir)
    exes = build_engines(cfg, dirs, bindir)
    cfg['engines'] = [e for e in cfg['engines'] if e['name'] in exes]
    S = State(P, ids, start, outdir, cfg)
    vp = find_file(dirs, cfg.get('variants_file', 'variants.csv'))
    if vp:   # near-length public variants: crossover seeds for the seeded strategies
        nv = 0
        with open(vp, newline='', encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                k = row['id']
                if k not in S.variants: continue
                try: prog = json.loads(row['program'])
                except ValueError: continue
                if S.add_variant(k, prog, front=False): nv += 1
        log('loaded %d variants' % nv)
    S.write()
    deadline = T_START + float(cfg['budget_s'])
    engines = cfg['engines']
    weights = [float(e.get('weight', 1)) for e in engines]
    rng = random.Random(cfg.get('seed', 1))
    seed_lock = threading.Lock()

    def worker(wi):
        while time.time() < deadline - float(cfg.get('min_task_s', 20)):
            got = S.pick()
            if got is None:
                time.sleep(1); continue
            k, npass, variants, prog = got
            with seed_lock:
                e = engines[rng.choices(range(len(engines)), weights)[0]] if cfg.get('random_engine', True) \
                    else engines[(npass - 1) % len(engines)]
                seed = rng.randrange(1, 2 ** 31)
            try:
                nv = []
                new, cpu = run_engine(e, exes[e['name']], P[k], prog, variants, seed, deadline, nv)
            except Exception as ex:  # keep the worker alive
                log('engine error', e['name'], k, repr(ex)[:200]); new, cpu, nv = None, 1.0, []
            S.report(k, e['name'], new, cpu, nv)

    nw = int(cfg.get('workers') or os.cpu_count() or 4)
    th = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(nw)]
    for t in th: t.start()
    last = time.time()
    while any(t.is_alive() for t in th):
        time.sleep(5)
        if time.time() - last > float(cfg.get('write_every_s', 180)):
            st = S.write(); last = time.time()
            log('progress gain %d, runs %s' % (st['gain'], {n: v['runs'] for n, v in st['engines'].items()}))
        if time.time() > deadline + 600:
            log('workers overran the deadline, stopping'); break
    st = S.write(final=True)
    log('done: gain %d on %d puzzles; engines %s' % (st['gain'], sum(1 for k in ids if len(S.best[k]) < len(S.base[k])),
                                                    json.dumps(st['engines'])))
    shutil.rmtree(bindir, ignore_errors=True)


if __name__ == '__main__':
    if '--recomb' in sys.argv:
        recomb_subprocess()
    elif 'CONFIG' in globals():
        main(CONFIG, ['/kaggle/input'], '/kaggle/working')
    else:
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument('--config', required=True); ap.add_argument('--input', nargs='+', required=True)
        ap.add_argument('--out', required=True)
        a = ap.parse_args()
        main(json.load(open(a.config)), a.input, a.out)
