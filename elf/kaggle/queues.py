"""Work queues and adaptive allocation for the fleet's 'tasks' profile.

Queues (priority order):
  fresh     puzzles whose stored program changed since we last searched them (hourly public refresh, our own wins)
  lin       alternative lineages: older public programs / our week-old store within ~8% of the best and sharing < 70% of
            values with it (store/lineage_pool.jsonl); polished lineages stay in the pool so later rounds continue
  conv_mul  converged programs of the multiplicative family (families.csv), least searched first
  conv      all other converged programs, least searched first
An arm is engine@queue. Capacity left after the fresh queue goes to arms by Thompson sampling on the measured merged
gain per CPU-hour (Gamma posterior with a weak prior); an arm with >= drop_hours CPU-h below drop_rate per CPU-h is
dropped. Every program a kernel returns is merged through common.offer by fleet.harvest.
"""
import collections, csv, hashlib, json, os, random, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
POOL = os.path.join(ROOT, 'store', 'lineage_pool.jsonl')
FAMILIES = os.path.join(HERE, 'families.csv')
csv.field_size_limit(10 ** 9)


def phash(prog):
    return hashlib.sha1(json.dumps(prog, separators=(',', ':')).encode()).hexdigest()[:12]


def families():
    try:
        return {r['id']: r['fam'] for r in csv.DictReader(open(FAMILIES, newline=''))}
    except OSError:
        return {}


def pclass(p, f):
    """Round 9 red team classes: 'pure' = structured family (shared / mixed / multiplicative) with >= 20 targets and no
    block of >= 12 targets in one 12/15/18-digit decade; 'rand' = independent or such a random-like block; 'small'."""
    t = p.targets
    if f == 'independent': return 'rand'
    if len(t) < 20 or f == 'tiny': return 'small'
    c = collections.Counter(len(str(x)) for x in t)
    return 'rand' if any(c.get(k, 0) >= 12 for k in (12, 15, 18)) else 'pure'


def parity_out(cfg, k):
    """Two fleets (user's and teammate's Kaggle accounts, 8 Dec) split the non-fresh work by puzzle number:
    profile key parity = [mod, rem] keeps puzzles whose number % mod == rem. Fresh puzzles run in both fleets."""
    pr = cfg.get('parity')
    if not pr:
        return False
    try:
        return int(k.rsplit('_', 1)[-1]) % int(pr[0]) != int(pr[1])
    except ValueError:
        return False


def skipped(cfg, st, P, fam):
    """Puzzles whose class is in cfg['skip_classes'] (e.g. 'small': 51 CPU-h, 0 hits in the 28 Nov run)."""
    sk = set(cfg.get('skip_classes') or [])
    return {k for k in st if k in P and pclass(P[k], fam.get(k)) in sk} if sk else set()


def zscores():
    """Residual z of each puzzle's frontier length against a per-family size regression (kaggle/residuals.json, from
    research/round6): high z = longer than its size predicts. Used as the tie-breaker inside a queue."""
    try:
        return {r[0]: float(r[3]) for r in json.load(open(os.path.join(HERE, 'residuals.json')))}
    except (OSError, ValueError, IndexError, TypeError):
        return {}


def size_resid(st, P, fam):
    """Round 12 alloc (research/round12/alloc): standardised residual of each puzzle's frontier length against a
    per-family fit len ~ a + b * ntargets * log2(max target). On the 27 Nov TPU session, pure puzzles with residual
    < -0.5 (short for their size) gave 1 hit in 61 puzzles (0.04 per CPU-h) vs 21 in 111 (0.42) for the rest."""
    import math
    g = collections.defaultdict(list)
    for k in st:
        if k in P: g[fam.get(k, '?')].append(k)
    out = {}
    for f, ks in g.items():
        x = [len(P[k].targets) * math.log2(max(P[k].targets)) for k in ks]; y = [st[k]['len'] for k in ks]; n = len(ks)
        mx, my = sum(x) / n, sum(y) / n; sxx = sum((a - mx) ** 2 for a in x) or 1.0
        b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx; a0 = my - b * mx
        r = [c - a0 - b * a for a, c in zip(x, y)]; sd = (sum(e * e for e in r) / n) ** .5 or 1.0
        for k, e in zip(ks, r): out[k] = e / sd
    return out


def mids(p, prog):
    """Intermediate (non-target) values a program computes."""
    r = list(p.sv) + [None] * (p.nreg - len(p.sv)); out = set(); T = set(p.targets)
    for op, i, j, d in prog:
        a, b = r[i], r[j]
        v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        r[d] = v
        if v not in T: out.add(v)
    return out


def overlap(m, base):
    return len(m & base) / max(1, min(len(m), len(base)))


# ------------------------------------------------------------------ fresh
def update_fresh(s, st, now=None):
    """Record program hashes; a puzzle whose program changed since the last look becomes fresh. Returns new fresh ids."""
    now = now or time.time()
    seen = s.setdefault('seen', {}); fresh = s.setdefault('fresh', {})
    new = []
    for k, v in st.items():
        h = phash(v['prog'])
        if seen.get(k) != h:
            if k in seen:
                fresh[k] = now; new.append(k)
            seen[k] = h
    return new


# ------------------------------------------------------------------ lineage pool
def load_pool():
    out = []
    if os.path.exists(POOL):
        for l in open(POOL):
            try: out.append(json.loads(l))
            except ValueError: pass
    return out


def save_pool(pool):
    tmp = POOL + '.tmp'
    with open(tmp, 'w') as f:
        for r in pool: f.write(json.dumps(r, separators=(',', ':')) + '\n')
    os.replace(tmp, POOL)


def build_lineages(P, st, sources, rel=0.08, maxov=0.7, per=8, check=None):
    """sources: list of (name, {id: program}). Adds new lineages to the pool (kept: tries, walks of existing ones)."""
    pool = load_pool()
    have = {}
    for r in pool: have.setdefault(r['k'], []).append(r)
    known = {r['lid'] for r in pool}
    added = 0
    for k, p in P.items():
        best = st[k]['prog']
        if len(best) < 20: continue
        base = mids(p, best)
        reps = [base] + [mids(p, r['p']) for r in have.get(k, [])]
        cands = []
        for name, d in sources:
            q = d.get(k)
            if not isinstance(q, list) or len(q) > len(best) * (1 + rel) + 1: continue
            try:
                if check is not None and check(p, q) is not None: continue
            except Exception:
                continue
            cands.append((len(q), name, q))
        cands.sort(key=lambda x: x[0])
        for ln, name, q in cands:
            if len(reps) > per: break
            lid = '%s:%s' % (k, phash(q))
            if lid in known: continue
            m = mids(p, q)
            if all(overlap(m, r) < maxov for r in reps):
                reps.append(m); known.add(lid); added += 1
                pool.append({'lid': lid, 'k': k, 'p': q, 'len': ln, 'len0': ln, 'src': name, 'ov': round(overlap(m, base), 3),
                             'tries': 0, 'gain': 0, 'at': time.time()})
    save_pool(pool)
    return pool, added


# ------------------------------------------------------------------ allocation
def arm_stats(s, arm):
    return s.setdefault('arms', {}).setdefault(arm, {'runs': 0, 'cpu_s': 0.0, 'kgain': 0, 'merged': 0.0, 'lin_gain': 0,
                                                     'kernels': 0})


def arm_rate(s, arm):
    t = s.get('arms', {}).get(arm, {})
    h = t.get('cpu_s', 0.0) / 3600
    return (t.get('merged', 0.0) / h if h else 0.0), h


def dropped_arms(cfg, s):
    out = set(s.get('dropped_arms', []))
    for arm in s.get('arms', {}):
        r, h = arm_rate(s, arm)
        if h >= float(cfg.get('drop_hours', 20)) and r < float(cfg.get('drop_rate', 0.3)):
            out.add(arm)
    return out


def sample_rate(s, arm, a0, h0, rng, qprior=None):
    """Thompson sample of an arm's merged gain per CPU-hour: Gamma(a0 * queue prior + gain, 1 / (h0 + hours))."""
    t = s.get('arms', {}).get(arm, {})
    a = a0 * float((qprior or {}).get(arm.split('@')[-1], 1.0))
    return rng.gammavariate(max(1e-3, a + max(0.0, t.get('merged', 0.0))), 1.0 / (h0 + t.get('cpu_s', 0.0) / 3600))


def build_tasks(cfg, s, st, P, busy_k, busy_lid, budget_s, rng=None):
    """Task list for one kernel: fresh first, then Thompson-sampled arms over lin / conv_mul / conv.
    Returns (tasks, programs, lineages, fresh_used)."""
    if cfg.get('slowcool'):   # profile tasks_slowcool: a fixed puzzle queue instead of the arms below
        return build_slowcool(cfg, s, st, P)
    rng = rng or random.Random()
    E = {e['name']: e for e in cfg['engines']}
    drop = dropped_arms(cfg, s)
    arms = [(e['name'], q) for e in cfg['engines'] for q in e.get('queues', []) if '%s@%s' % (e['name'], q) not in drop]
    a0, h0 = float(cfg.get('prior_gain', 1.0)), float(cfg.get('prior_hours', 2.0))
    qp = cfg.get('queue_prior') or {}   # converged queues get a weaker prior: leftover capacity unless they prove out
    Z = zscores()
    workers = int(cfg.get('workers', 4)) if cfg.get('workers') not in (None, 'auto') else int(cfg.get('auto_workers', 4))
    cap = budget_s * workers * float(cfg.get('overfill', 1.2))
    max_tasks = int(cfg.get('max_tasks', 400)); minlen = int(cfg.get('min_len', 20))
    fam = families()
    busy0 = set(busy_k)
    busy_k = set(busy_k) | skipped(cfg, st, P, fam)
    tasks, used, fresh_used, taken_k = [], 0.0, [], set(busy_k)

    def secs_of(e):
        return float(E[e].get('secs', 600))

    # 0a. round 13 yield audit (8 Dec, research/round13/yield): 'hot_rand' = random-like puzzles whose program changed
    # within window_h (s['fresh'], newest first). The public repeats on a puzzle within 6 h of a change ~12% of the time
    # vs a 2.1% base, but the fresh queue below never sees random-like puzzles (skip_classes 'rand'). ignore_busy: other
    # kernels may run the same puzzle (independent seeds); all_parity: take both parities; rounds: repeat runs per kernel.
    hr = cfg.get('hot_rand') or {}
    if float(hr.get('share', 0)) > 0 and hr.get('engine') in E:
        now, win, lo = time.time(), float(hr.get('window_h', 24)) * 3600, int(hr.get('min_len', 100))
        bz = set() if hr.get('ignore_busy') else busy0
        hq = [k for _t, k in sorted(((t, k) for k, t in s.get('fresh', {}).items()
                                     if now - t <= win and k in st and k in P and k not in bz and st[k]['len'] >= lo
                                     and pclass(P[k], fam.get(k)) == 'rand'
                                     and (hr.get('all_parity') or not parity_out(cfg, k))), reverse=True)]
        hcap, hsecs = used + cap * float(hr['share']), float(hr.get('secs', secs_of(hr['engine'])))
        for _r in range(int(hr.get('rounds', 3))):
            for k in hq:
                if used >= hcap or len(tasks) >= max_tasks: break
                tasks.append({'k': k, 'q': 'hot_rand', 'e': hr['engine'], 'secs': hsecs}); used += hsecs
                taken_k.add(k); busy_k.add(k)

    # 0. round 12 think: random-like programs of >= big_rand.min_len get a fixed share of the kernel even though their
    # class is skipped (the public gives them ~1/10 of their score share and they catch up 3x slower;
    # research/round12/think). Long runs: large programs do not descend in 60 s.
    # round 13 (8 Dec): 'mid_rand' = random-like programs below 180 (29.5% of the score; 9x the 200+ band's yield on
    # known slack), same mechanism, measured as its own arm tw_*@mid_rand.
    for qname in ('big_rand', 'mid_rand'):
        br = cfg.get(qname) or {}
        if not (float(br.get('share', 0)) > 0 and br.get('engine') in E):
            continue
        cov0 = s.get('cov2', {})
        lo, hi = int(br.get('min_len', 200)), int(br.get('max_len', 10 ** 9))
        done_k = {t['k'] for t in tasks}   # busy_k / taken_k hold the skipped 'rand' class, so test busy0 instead
        bq = [k for k in st if k in P and k not in busy0 and k not in done_k and lo <= st[k]['len'] < hi
              and pclass(P[k], fam.get(k)) == 'rand' and not parity_out(cfg, k)]
        # 27 Dec: optional 'first' list (puzzle ids, 'scored_0013' or '0013') goes to the front in the given order,
        # e.g. the puzzles a previous GPU session never reached; empty or absent = the old order exactly.
        fpos = {(f if str(f).startswith('scored_') else 'scored_%s' % f): i for i, f in enumerate(br.get('first') or [])}
        bq.sort(key=lambda k: (0 if k in fpos else 1, fpos.get(k, 0), int(cov0.get(k, 0.0) // 1800), -st[k]['len'], k))
        bcap, bsecs = used + cap * float(br['share']), float(br.get('secs', secs_of(br['engine'])))
        while bq and used < bcap and len(tasks) < max_tasks:
            k = bq.pop(0)
            tasks.append({'k': k, 'q': qname, 'e': br['engine'], 'secs': bsecs}); used += bsecs
            taken_k.add(k); busy_k.add(k)

    # 1. fresh: newest change first, fresh_runs distinct engines each (Thompson ranked), at most fresh_share of capacity
    farms = [e for e, q in arms if q == 'fresh']
    fresh = sorted(((t, Z.get(k, 0.0), k) for k, t in s.get('fresh', {}).items() if k in st and k not in busy_k), reverse=True)
    for t, _z, k in fresh:
        if st[k]['len'] < minlen:
            fresh_used.append(k); continue
        if used >= cap * float(cfg.get('fresh_share', 0.6)) or not farms or len(tasks) >= max_tasks: break
        ranked = sorted(farms, key=lambda e: -sample_rate(s, '%s@fresh' % e, a0, h0, rng, qp))
        for e in ranked[:int(cfg.get('fresh_runs', 2))]:
            tasks.append({'k': k, 'q': 'fresh', 'e': e, 'secs': secs_of(e)}); used += secs_of(e)
        fresh_used.append(k); taken_k.add(k)

    # 2. the other queues
    cov = s.get('cov2', {})
    maxex = float(cfg.get('lin_rel', 0.08))
    pool = [r for r in load_pool() if r['lid'] not in busy_lid and r['k'] in st and r['k'] not in busy_k
            and 0 <= r['len'] - st[r['k']]['len'] <= max(1, maxex * st[r['k']]['len']) and r['len'] >= minlen
            and not parity_out(cfg, r['k'])]
    pool.sort(key=lambda r: (r.get('tries', 0), r['len'] - st[r['k']]['len'], -Z.get(r['k'], 0.0), rng.random()))
    conv_all = [k for k in st if st[k]['len'] >= minlen and k not in taken_k and not parity_out(cfg, k)]
    # least searched first (in 15-minute steps), then high residual z, then long programs
    conv_all.sort(key=lambda k: (int(cov.get(k, 0.0) // 900), -Z.get(k, 0.0), -st[k]['len'], k))
    pc = {k: pclass(P[k], fam.get(k)) for k in conv_all}
    queues = {'lin': [r for r in pool], 'conv_mul': [k for k in conv_all if fam.get(k) == 'multiplicative'],
              'conv_pure': [k for k in conv_all if fam.get(k) != 'multiplicative' and pc[k] == 'pure'],
              'conv': [k for k in conv_all if fam.get(k) != 'multiplicative' and pc[k] != 'pure']}
    if cfg.get('demote_resid') is not None:   # short-for-size pure puzzles go last (still run if the queue empties)
        R = size_resid(st, P, fam); lo = float(cfg['demote_resid'])
        queues['conv_pure'].sort(key=lambda k: R.get(k, 0.0) < lo)
    lineages = {}
    rest = [(e, q) for e, q in arms if q in queues]
    while used < cap and len(tasks) < max_tasks:
        live = [(e, q) for e, q in rest if queues[q]]
        if not live: break
        e, q = max(live, key=lambda a: sample_rate(s, '%s@%s' % a, a0, h0, rng, qp))
        chunk = 0.0   # one pick buys about chunk_s CPU-seconds of the arm (several tasks for a short engine)
        while chunk < float(cfg.get('chunk_s', 900)) * 0.99 and queues[q] and len(tasks) < max_tasks:
            if q == 'lin':
                r = queues[q].pop(0)
                tasks.append({'k': r['k'], 'q': 'lin', 'e': e, 'secs': secs_of(e), 'lid': r['lid']})
                lineages[r['lid']] = {'k': r['k'], 'p': r['p']}
            else:
                k = queues[q].pop(0)
                if k in taken_k: continue
                taken_k.add(k)
                for qq in ('conv', 'conv_mul', 'conv_pure'):
                    if qq != q and k in queues[qq]: queues[qq].remove(k)
                tasks.append({'k': k, 'q': q, 'e': e, 'secs': secs_of(e)})
            used += secs_of(e); chunk += secs_of(e)
    progs = {t['k']: st[t['k']]['prog'] for t in tasks}
    return tasks, progs, lineages, fresh_used


# ------------------------------------------------------------------ slowcool (fleongg's slow-cooling annealer)
# Profile tasks_slowcool (operator steps: kaggle/requests/slowcool_trial.md): one pass per puzzle down a fixed
# queue built by `python3 kaggle/slowcool/sc.py build` (best expected yield first, each puzzle with a rough start).
def slowcool_paths(sc):
    return (os.path.join(ROOT, sc.get('queue_file', 'kaggle/slowcool/queue.json')),
            os.path.join(ROOT, sc.get('exclude_file', 'kaggle/slowcool/exclude.json')))


def slowcool_exclude(sc, keys=('fleongg_tried', 'fleongg_credited', 'manual')):
    """Puzzles never queued: fleongg's own (in their experiment tables, or credited to fleongg in ishankarnick's
    sources.csv) and any listed by hand; kaggle/slowcool/exclude.json, refreshed by `sc.py exclude` before a launch.
    keys: the lists of exclude.json to read (('manual',) for a queue item marked fleongg_ok)."""
    try:
        d = json.load(open(slowcool_paths(sc)[1]))
    except (OSError, ValueError):
        return set()
    return {k for key in keys for k in d.get(key, [])}


def slowcool_done(count=False):
    """{puzzle: kernel output dir} for every slowcool pass made in a harvested kernel (stats.json 'slowcool' 'done' and
    'partial' under store/kaggle_out*/), so later sessions continue with the next puzzles of the queue. Cooling time is
    wall-clock, so 'partial' (cut by the deadline, or no seed survived) is rare; it counts as passed rather than looping.
    Puzzles in 'not_started' go back to the queue. count=True: {puzzle: number of passes} instead, a pass counted once
    per kernel tag (the same kernel output under two store/kaggle_out* directories; for repeat / max_passes).
    count='times': {puzzle: [launch time from the tag of each kernel with a pass]} (for once_after)."""
    import glob
    out, tags = {}, set()
    for fn in sorted(glob.glob(os.path.join(ROOT, 'store', 'kaggle_out*', '*', 'stats.json'))):
        try:
            with open(fn) as f:
                txt = f.read()
            if '"slowcool"' not in txt: continue
            js = json.loads(txt); d = js.get('slowcool') or {}; tag = js.get('tag') or fn
        except (OSError, ValueError, AttributeError):
            continue
        for k in d.get('done', []) + d.get('partial', []):
            if count == 'times':   # {puzzle: [launch time of each kernel that made a pass]} for once_after
                try:
                    t = float(str(tag).rsplit('_', 1)[1])
                except (IndexError, ValueError):
                    continue
                if (tag, k) not in tags: out.setdefault(k, []).append(t)
                tags.add((tag, k))
            elif count:
                if (tag, k) not in tags: out[k] = out.get(k, 0) + 1
                tags.add((tag, k))
            else: out.setdefault(k, os.path.basename(os.path.dirname(fn)))
    return out


def slowcool_running(s, profile):
    """Puzzles held by slowcool kernels that are pushed, queued or running, whatever their profile (CPU, GPU and TPU
    slowcool profiles alike), so no puzzle is in two slowcool kernels at once."""
    out = set()
    for sl in (s.get('slots') or {}).values():
        if sl.get('state') in ('pushed', 'queued', 'running') and (
                sl.get('profile') == profile or 'slowcool' in (sl.get('engines') or [])
                or any(str(a).endswith('@slowcool') for a in (sl.get('arms_planned') or {}))):
            out.update(sl.get('ids', []))
    return out


def build_slowcool(cfg, s, st, P):
    """The next `per_kernel` puzzles of the slowcool queue that are not excluded, not done in a harvested kernel and not
    held by a running slowcool kernel; one task per puzzle, carrying its rough start program (the kernel's runner
    fits the cooling time to its budget). Busy puzzles of other profiles are not skipped: the runs are independent.
    Two options in the profile's 'slowcool' object, both off by default:
      repeat N      a puzzle stays eligible until N passes of it were harvested (default 1 = one pass; true = 2), for
                    second passes down the queue file (queue.json or a second-pass list)
      skip_first N  pass over the first N eligible puzzles before taking any (eligible: not excluded, not passed,
                    not held by a kernel, start longer than the record), e.g. queue.json positions that no kernel
                    should take, or the head of the queue for a slot whose kernel waits long in Kaggle's queue
    Fields of a queue item beyond k / start / src (round-3 queue files of `sc.py round3`; queue.json has none):
      max_passes N  eligible until N passes of it were harvested (instead of the profile's repeat)
      once_after T  (unix time; overrides max_passes) eligible until one harvested pass of it from a kernel launched
                    at or after T (the launch time is the number after the last '_' of the stats.json tag): one pass
                    per queued item on each account, with no pass counting across trees (27 Dec)
      fleongg_ok    only the 'manual' list of exclude.json applies (fleongg's puzzles the plan queues on purpose)
      starts        [program, ..]: passed to the task; the runner gives seed j starts[j * len(starts) // seeds]
    Returns (tasks, programs, lineages, fresh_used) like build_tasks."""
    sc = cfg['slowcool']
    try:
        items = json.load(open(slowcool_paths(sc)[0]))['items']
    except (OSError, ValueError, KeyError):
        return [], {}, {}, []
    rep = 2 if sc.get('repeat') is True else int(sc.get('repeat') or 1)
    npass = slowcool_done(count=True) if rep > 1 or any(it.get('max_passes') for it in items) else {}
    tlaunch = slowcool_done(count='times') if any(it.get('once_after') for it in items) else {}
    done = set(slowcool_done()) if rep <= 1 else {k for k, n in npass.items() if n >= rep}
    ex, held, manual = slowcool_exclude(sc), slowcool_running(s, cfg.get('_profile')), slowcool_exclude(sc, ('manual',))
    skip = ex | done | held
    for it in items:   # per-item overrides (round-3 queue files)
        k = it['k']
        if it.get('once_after') or it.get('max_passes') or it.get('fleongg_ok'):
            if it.get('once_after'):
                passed = any(t >= float(it['once_after']) for t in tlaunch.get(k, []))
            else:
                passed = npass.get(k, 0) >= int(it['max_passes']) if it.get('max_passes') else k in done
            skip.discard(k)
            if k in held or k in (manual if it.get('fleongg_ok') else ex) or passed:
                skip.add(k)
    ename = sc.get('engine', 'slowcool')
    e = {x['name']: x for x in cfg['engines']}.get(ename, {})
    cut = float(e.get('cut', 0.4))
    secs = (int(e.get('seeds', 8)) * cut + int(e.get('keep', 2)) * (1 - cut)) * float(e.get('cool_s_max', 3750))
    per, tasks = int(sc.get('per_kernel', 9)), []
    elig = [it for it in items if it['k'] not in skip and it['k'] in st and it['k'] in P and it.get('start')
            and len(it['start']) > st[it['k']]['len']]
    n0 = int(sc.get('skip_first') or 0)
    for it in elig[n0:n0 + per]:
        tasks.append({'k': it['k'], 'q': 'slowcool', 'e': ename, 'secs': secs, 'start': it['start'],
                      'start_src': it.get('src', '')})
        if it.get('starts'): tasks[-1]['starts'] = it['starts']
    return tasks, {t['k']: st[t['k']]['prog'] for t in tasks}, {}, []


def arms_table(s):
    rows = []
    for arm, t in sorted(s.get('arms', {}).items()):
        h = t['cpu_s'] / 3600
        rows.append('| %s | %s | %d | %.1f | %.1f | %.2f | %d | %d |' % (
            arm.split('@')[0], arm.split('@')[1], t.get('kernels', 0), h, t.get('merged', 0.0),
            t.get('merged', 0.0) / h if h else 0.0, t.get('kgain', 0), t.get('lin_gain', 0)))
    tot_h = sum(t['cpu_s'] for t in s.get('arms', {}).values()) / 3600
    tot_m = sum(t.get('merged', 0.0) for t in s.get('arms', {}).values())
    hdr = ['| engine | queue | kernels | CPU-h | merged gain | per CPU-h | kernel gain | lineage gain |',
           '|---|---|---|---|---|---|---|---|']
    return '\n'.join(hdr + rows + ['| all | all | | %.1f | %.1f | %.2f | | |' % (tot_h, tot_m, tot_m / tot_h if tot_h else 0.0)])


def build_portfolio(cfg, s, st, P, busy_k, busy_lid, budget_s, workers, rng=None):
    """Fixed-share portfolio for a big session (TPU host CPUs); doubles as the per-arm measurement.
    cfg['portfolio'] = [{'share', 'engines': [...], 'order': [...], 'hot_e'?}] where order items are
      'fresh' (newest first, every engine of the part once), 'lin' (pool order), 'z' (best programs by residual z),
      'build' (fresh builds: mixed / multiplicative first by z, then independent; cycled with new seeds).
    A part's best-program puzzles (fresh, z) are excluded from later parts' 'z' sweeps.
    Returns (tasks, programs_to_embed, lineages, fresh_used)."""
    rng = rng or random.Random()
    E = {e['name']: e for e in cfg['engines']}
    Z = zscores(); fam = families()
    busy0 = set(busy_k)
    busy_k = set(busy_k) | skipped(cfg, st, P, fam)
    skipset = busy_k - busy0
    minlen = int(cfg.get('min_len', 20)); maxex = float(cfg.get('lin_rel', 0.08))
    cap = budget_s * workers * float(cfg.get('overfill', 1.15))
    tasks, fresh_used, covered = [], [], set(busy_k)
    lineages = {}
    fresh = [k for t, z, k in sorted(((t, Z.get(k, 0.0), k) for k, t in s.get('fresh', {}).items()
                                      if k in st and k not in busy_k), reverse=True)]
    pool = [r for r in load_pool() if r['lid'] not in busy_lid and r['k'] in st and r['k'] not in busy_k
            and r['len'] >= minlen and 0 <= r['len'] - st[r['k']]['len'] <= max(1, maxex * st[r['k']]['len'])
            and not parity_out(cfg, r['k'])]
    pool.sort(key=lambda r: (r.get('tries', 0), r['len'] - st[r['k']]['len'], -Z.get(r['k'], 0.0), rng.random()))
    byz = sorted((k for k in st if st[k]['len'] >= minlen and not parity_out(cfg, k)), key=lambda k: (-Z.get(k, -9.0), -st[k]['len'], k))
    parts = []
    for part in cfg['portfolio']:
        budget = cap * float(part['share']); used = 0.0; engs = list(part['engines']); ei = 0
        hot = part.get('hot_e'); tasks = []; parts.append((float(part['share']), tasks))

        def add(k, q, lid=None):
            nonlocal used, ei
            e = engs[ei % len(engs)]; ei += 1
            t = {'k': k, 'q': q, 'e': e, 'secs': float(E[e].get('secs', 1800))}
            if lid: t['lid'] = lid
            if hot: t['hot_e'] = hot
            tasks.append(t); used += t['secs']
        for src in part['order']:
            if used >= budget: break
            if src == 'fresh':
                for k in fresh:
                    if used >= budget: break
                    if k in covered: continue
                    if st[k]['len'] >= minlen:
                        for _ in engs: add(k, 'fresh')
                    covered.add(k); fresh_used.append(k)
            elif src == 'replay':   # benchmark: fixed runs from old programs (pool entries tagged replay=<tag>), no hot re-runs
                for r in sorted(load_pool(), key=lambda r: -float(r.get('secs') or 0)):   # longest first
                    if r.get('replay') == part.get('replay_tag') and r.get('tries', 0) == 0 and r['k'] in st:
                        t = {'k': r['k'], 'q': 'replay_%d' % int(r['secs']), 'e': r['e'], 'secs': float(r['secs']),
                             'lid': r['lid'], 'nohot': True}
                        tasks.append(t); used += t['secs']; lineages[r['lid']] = None
            elif src == 'lin':
                while pool and used < budget:
                    r = pool.pop(0); add(r['k'], 'lin', r['lid']); lineages[r['lid']] = None
            elif src == 'bigrand':   # round 12 think: random-like programs >= min_len, even when 'rand' is skipped
                seq = sorted((k for k in st if k in P and k not in busy0
                              and int(part.get('min_len', 200)) <= st[k]['len'] < int(part.get('max_len', 10 ** 9))
                              and pclass(P[k], fam.get(k)) == 'rand' and not parity_out(cfg, k)), key=lambda k: (-st[k]['len'], k))
                seq = [k for k in seq if k not in covered or k not in busy0 and k in skipset]
                rounds = 0   # cycle with new seeds (independent runs) until the part's budget is used
                while seq and used < budget and rounds < int(part.get('rounds', 6)):
                    for k in seq:
                        if used >= budget: break
                        add(k, part.get('q', 'big_rand'))
                    rounds += 1
                covered.update(seq)
            elif src in ('z', 'zpure', 'zrand'):   # zpure: pure structured only, longest first (z does not predict there)
                if src == 'z': seq = byz
                elif src == 'zpure': seq = sorted((k for k in byz if pclass(P[k], fam.get(k)) == 'pure'), key=lambda k: (-st[k]['len'], k))
                else: seq = [k for k in byz if pclass(P[k], fam.get(k)) == 'rand']   # random-like probe, by residual z
                for k in seq:
                    if used >= budget: break
                    if k in covered: continue
                    covered.add(k); add(k, 'mul' if fam.get(k) == 'multiplicative' else ('conv_pure' if src == 'zpure' else 'conv'))
            elif src == 'build':
                if part.get('fams'):   # restricted builds, e.g. multiplicative pure only (3 of 59 won, 43 within 1)
                    pref = [k for k in byz if fam.get(k) in part['fams'] and k not in busy_k
                            and (not part.get('pure') or pclass(P[k], fam.get(k)) == 'pure')]
                    rounds = 0
                    while used < budget and pref and rounds < 4:
                        for k in pref:
                            if used >= budget: break
                            add(k, 'build')
                        rounds += 1
                    continue
                pref = [k for k in byz if fam.get(k) in ('mixed', 'multiplicative')]
                if part.get('fam_rr'):   # alternate the families (each in z order) instead of one global z order
                    fl = [[k for k in pref if fam.get(k) == f] for f in ('mixed', 'multiplicative')]
                    pref = [x for pair in zip(*fl) for x in pair] + fl[0][len(fl[1]):] + fl[1][len(fl[0]):]
                rest = [k for k in byz if fam.get(k) not in ('mixed', 'multiplicative', 'tiny')]
                ratio = float(part.get('pref_share', 0.75)); order = []
                i = j = 0
                while i < len(pref) or j < len(rest):   # interleave about ratio : 1 - ratio
                    if i < len(pref) and (j >= len(rest) or i * (1 - ratio) <= j * ratio): order.append(pref[i]); i += 1
                    else: order.append(rest[j]); j += 1
                order = [k for k in order if k not in busy_k]
                rounds = 0
                while used < budget and order and rounds < 4:
                    for k in order:
                        if used >= budget: break
                        add(k, 'build')
                    rounds += 1
    # a part that ran out of work (one task per puzzle / lineage) caps the others, so that the list keeps the shares
    # when the runner cycles it (otherwise the first part takes every puzzle and later parts fill the rest)
    if cfg.get('keep_shares', True):
        body = [i for i, part in enumerate(cfg['portfolio']) if not part.get('first') and parts[i][1]]
        if body:
            scale = min(sum(t['secs'] for t in parts[i][1]) / parts[i][0] for i in body)
            for i in body:
                lim, acc, keep = parts[i][0] * scale * 1.0001, 0.0, []
                for t in parts[i][1]:
                    if acc + t['secs'] > lim and keep: break
                    keep.append(t); acc += t['secs']
                parts[i][1][:] = keep
            kept = {t['k'] for i in body for t in parts[i][1]} | {t['k'] for i, part in enumerate(cfg['portfolio']) if part.get('first') for t in parts[i][1]}
            fresh_used = [k for k in fresh_used if k in kept or st[k]['len'] < minlen]
            keep_lid = {t.get('lid') for _, ts in parts for t in ts}
            lineages = {lid: v for lid, v in lineages.items() if lid in keep_lid}
    # interleave the parts so that every prefix of the list keeps the shares (the session may have fewer workers
    # than planned, and workers take tasks in list order)
    out, spent, idx = [], [0.0] * len(parts), [0] * len(parts)
    for i, part in enumerate(cfg['portfolio']):   # parts marked 'first' (benchmarks) go to the front of the list
        if part.get('first'): out += parts[i][1]; idx[i] = len(parts[i][1])
    while True:
        live = [i for i, (sh, ts) in enumerate(parts) if idx[i] < len(ts)]
        if not live: break
        i = min(live, key=lambda i: spent[i] / parts[i][0])
        t = parts[i][1][idx[i]]; idx[i] += 1; spent[i] += t['secs']; out.append(t)
    progs = {k: st[k]['prog'] for k in fresh_used if k in st}
    return out, progs, lineages, fresh_used
