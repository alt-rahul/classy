"""mitmwalk driver (round 19 mitmpack; ours): plateau walk + exact meet-in-the-middle oracle, for the fleet's pydriver mode.

usage: python3 mitmdrv.py TAG WORKERS IDSFILE [--budget S] [--threads 1] [--seeds 3] [--max-seeds 12] [--dmax 18]
                          [--gap 2000] [--walk-time 150] [--mincut 5] [--maxk 5] [--outdir DIR] ...

Work unit = (puzzle, seed), run as a subprocess of this script (--unit), WORKERS at a time, seed-major order (every
puzzle gets seed 1 before any gets seed 2). A unit:
  1. reads the puzzle's current best from ../store/best.json (the runner's kernel-local store);
  2. first seed only (--oracle-start 1): runs the oracle on that program itself (variant 'rec');
  3. walks (mw_twdump: stock triwalk moves, up-move probability 2e-5, cap 0; DMAX value sets at cost == best, GAP
     accepted moves apart, at most WALK_TIME CPU-s; a strictly shorter program the walk finds is a 'walk' find);
     the first dump (one accepted move from the start program) is skipped (--skip-dump0 1);
  4. every distinct walk variant: value set -> derivation DAG -> every cut of MINCUT+ -> mw_mitm at depth
     min(|cut| - 1, MAXK) (so depth 5 on cuts of 6+, depth 4 on cuts of 5) -> any chain shorter than its cut is
     spliced, scheduled into 48 registers (mw_sched) and checked by the referee (src/validate.py).
A strict find (a valid program shorter than the unit's start program) is written to OUTDIR/mw_finds_TAG/ at once and
merged by this process into ../store/best.json (common.offer + save_store), which the runner exports as improved.csv.

Time: the driver must have exited BUDGET seconds after it started (set it to the profile's budget_s minus ~15 min).
No variant starts unless 1.5 x the median variant wall fits before BUDGET - RESERVE; children are killed at
BUDGET - 30 s at the latest; SIGTERM (the runner's stop) ends everything at once with the same final writes.

Outputs. OUTDIR = --outdir, else the directory of driver.log (the runner's outdir, /kaggle/working on Kaggle):
  mw_variants_TAG.jsonl  one row per variant: puzzle, seed, tag, lengths, queries, cut sizes, statuses
                         (f found / n none / t timeout), lookups, wall, CPU, chains found, finds
  mw_units_TAG.jsonl     one row per unit: walk stats, variants, duplicates, cut short, wall, CPU
  mw_finds_TAG/          every strict find: program + provenance (JSON), written by the unit at once
  mw_finds_TAG.jsonl     the same finds as merged by the driver (+ merged, store_before)
  mw_summary_TAG.json    totals and per puzzle (rewritten every --summary-every s and at the end)
  mw_logs_TAG/           engine stderr and walk logs per worker slot
In the driver's cwd (the runner copies both to its outdir):
  runs_TAG.jsonl         one line per puzzle when it is closed: [id, start_len, final_len, summary, seconds]
                         (run_pydriver reads r[0] = id and float(r[4]) = seconds; fleet.lever_done reads int(r[2]))
  improved_TAG.jsonl     [id, program] per merged find
"""
import argparse, json, os, re, resource, signal, statistics, subprocess, sys, time, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mw_lib  # noqa: E402
from mw_lib import common  # noqa: E402

HARD_MARGIN = 30.0   # children are killed this many seconds before the deadline


def cpu_now():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time() + r.ru_utime + r.ru_stime


def jdump(path, obj):
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(obj, f, separators=(',', ':'))
    os.replace(tmp, path)


def opts(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('tag', nargs='?')
    ap.add_argument('workers', nargs='?', type=int)
    ap.add_argument('idsfile', nargs='?')
    ap.add_argument('--budget', type=float, default=3600, help='seconds from driver start until it has exited')
    ap.add_argument('--threads', type=int, default=1, help='engine threads per worker')
    ap.add_argument('--seeds', type=int, default=3, help='planned walks (seeds) per puzzle')
    ap.add_argument('--max-seeds', type=int, default=12, help='more walks per puzzle while time remains')
    ap.add_argument('--seed0', type=int, default=1)
    ap.add_argument('--dmax', type=int, default=18, help='dumps per walk (variants = dmax - 1 with --skip-dump0 1)')
    ap.add_argument('--gap', type=int, default=2000, help='accepted moves between variants')
    ap.add_argument('--walk-time', type=float, default=150, help='walk CPU-s limit')
    ap.add_argument('--mincut', type=int, default=5)
    ap.add_argument('--maxk', type=int, default=5)
    ap.add_argument('--tpq', type=float, default=600, help='engine seconds per query')
    ap.add_argument('--sched-tl', type=float, default=30)
    ap.add_argument('--oracle-start', type=int, default=1, help='oracle on the start program in the first walk')
    ap.add_argument('--skip-dump0', type=int, default=1, help='skip each walk\'s first dump (one move from the start)')
    ap.add_argument('--reserve', type=float, default=60, help='no variant may end later than budget - reserve')
    ap.add_argument('--est0', type=float, default=150, help='variant wall estimate before any is measured')
    ap.add_argument('--summary-every', type=float, default=300)
    ap.add_argument('--outdir')
    # unit mode (internal)
    ap.add_argument('--unit', nargs=4, metavar=('PID', 'SEED', 'FIRST', 'UNITDIR'))
    ap.add_argument('--deadline', type=float)
    ap.add_argument('--est', type=float)
    ap.add_argument('--west', type=float)
    ap.add_argument('--slot', type=int, default=0)
    return ap.parse_args(argv)


# ====================================================================== unit (one puzzle, one seed)
WALK_RE = re.compile(r'(\S+) (\d+) -> (\d+) dumps (\d+) dumps1 (\d+) acc (\d+) cpu ([\d.]+)')


def _uterm(signum, frame):
    ch = mw_lib.CHILD[0]
    if ch is not None:
        try: ch.kill()
        except OSError: pass
    os._exit(3)


def unit_main(a):
    signal.signal(signal.SIGTERM, _uterm)
    pid, seed, first, ud = a.unit[0], int(a.unit[1]), a.unit[2] == '1', a.unit[3]
    os.makedirs(ud, exist_ok=True)
    rows = open(os.path.join(ud, 'rows.jsonl'), 'a')

    def emit(d):
        rows.write(json.dumps(d, separators=(',', ':')) + '\n')
        rows.flush()

    t0, c0 = time.time(), cpu_now()
    deadline = a.deadline
    stop_at = deadline - a.reserve
    est = a.est or a.est0
    logdir, findsdir = os.path.join(a.outdir, 'mw_logs_%s' % a.tag), os.path.join(a.outdir, 'mw_finds_%s' % a.tag)
    errlog = os.path.join(logdir, 'engine_w%d.log' % a.slot)
    urow = {'type': 'unit', 'pid': pid, 'seed': seed, 'first': first, 'variants': 0, 'dups': 0, 'skipped': 0,
            'cut': False, 'finds': 0, 'walk_finds': 0, 'errors': 0}
    try:
        P = {p.id: p for p in common.load_puzzles()}
        p = P[pid]
        prog = common.load_store()[pid]['prog']
        ulen = len(prog)
        urow['ulen'] = ulen
        seen = set()
        walls = []

        def find(newp, src, info):
            d = dict(type='find', pid=pid, seed=seed, src=src, ulen=ulen, newlen=len(newp), prog=newp, **info)
            os.makedirs(findsdir, exist_ok=True)
            jdump(os.path.join(findsdir, '%s_%d_s%d_%s_%d.json' % (pid, len(newp), seed, src, int(time.time() * 1000) % 10 ** 9)), d)
            emit(d)
            urow['finds'] += 1

        def variant(D, vtag):
            """oracle on one DAG; returns the shortest valid program shorter than ulen, or None."""
            tv, cv = time.time(), cpu_now()
            qs = mw_lib.queries(D, a.mincut, a.maxk)
            cuts = {}
            for q in qs:
                cuts[str(q[2])] = cuts.get(str(q[2]), 0) + 1
            row = {'type': 'variant', 'pid': pid, 'seed': seed, 'tag': vtag, 'ulen': ulen, 'vlen': len(D.needed),
                   'nq': len(qs), 'cuts': cuts, 'st': '', 'look': 0, 'found': [], 'finds': 0}
            best = None
            try:
                if qs:
                    res = mw_lib.run_engine(D, qs, a.threads, a.tpq, errlog, deadline - HARD_MARGIN - time.time())
                    for i, (x, K, nc, pool, c) in enumerate(qs):
                        r = res[i]
                        row['st'] += r['status'][0]
                        row['look'] += r['look']
                        if r['status'] == 'found' and r['k'] < nc:
                            newp, nval, info = mw_lib.try_chain(D, x, c, r['chain'], tl=a.sched_tl,
                                                                timeout=max(5.0, min(a.sched_tl * 3 + 30, deadline - HARD_MARGIN - time.time())))
                            row['found'].append({'X': x, 'cut': nc, 'k': r['k'], 'newvals': nval, 'sched': info,
                                                 'newlen': len(newp) if newp else None})
                            if newp is not None and len(newp) < ulen:
                                row['finds'] += 1
                                if best is None or len(newp) < len(best[0]):
                                    best = (newp, {'tag': vtag, 'X': x, 'cut': nc, 'k': r['k'], 'vlen': len(D.needed)})
            except mw_lib.ChildTimeout as ex:
                row['err'] = 'timeout: %s' % ex
                urow['cut'] = True
            except Exception as ex:   # engine or scheduler failure: log it, go on with the next variant
                row['err'] = repr(ex)[:300]
                urow['errors'] += 1
            row['wall'] = round(time.time() - tv, 2)
            row['cpu'] = round(cpu_now() - cv, 2)
            if best is not None:
                find(best[0], 'oracle', best[1])
            emit(row)
            urow['variants'] += 1
            walls.append(row['wall'])
            return best[0] if best else None

        def time_for_variant():
            e = max(est, statistics.median(walls)) if walls else est
            return time.time() + 1.5 * e <= stop_at

        # 2. the start program itself
        if first and a.oracle_start:
            D = mw_lib.Dag(p, prog)
            seen.add(frozenset(v for v in D.order if v in D.needed))
            if time_for_variant():
                newp = variant(D, 'rec')
                if newp is not None:
                    prog = newp   # walk from the shorter program
            else:
                urow['cut'] = True
        # 3. walk
        wd = ud
        bf = os.path.join(wd, 'dumps.txt')
        for f in (bf, os.path.join(wd, 'walk.out')):
            if os.path.exists(f): os.remove(f)
        walk_est = a.west if a.west else min(a.walk_time * 1.2 + 10, a.dmax * a.gap / 1000.0 + 10)
        if not urow['cut'] and time.time() + walk_est + 1.5 * est <= stop_at:
            with open(os.path.join(wd, 'walk_in.txt'), 'w') as f:
                f.write(mw_lib.pblock(p, prog))
            tw = time.time()
            cmd = [os.path.join(mw_lib.BIN, 'mw_twdump'), '--cpu', '--time', '%g' % a.walk_time, '--seed', str(seed),
                   '--rb', '0.85', '--deep', '0.4', '--pu0', '0.00002', '--pu1', '0.00002', '--cap', '0',
                   '--dump', bf, '--dgap', str(a.gap), '--dmax', str(a.dmax)]
            wlog = os.path.join(wd, 'walk.log')
            rc = None
            try:
                with open(os.path.join(wd, 'walk_in.txt')) as fi, open(os.path.join(wd, 'walk.out'), 'w') as fo, open(wlog, 'w') as fe:
                    rc, _, _ = mw_lib.run_child(cmd, stdin=fi, stdout=fo, stderr=fe,
                                                timeout=max(5.0, min(a.walk_time * 3 + 60, deadline - HARD_MARGIN - time.time())))
            except mw_lib.ChildTimeout:
                urow['cut'] = True
            wtxt = open(wlog).read() if os.path.exists(wlog) else ''
            m = WALK_RE.search(wtxt)
            urow['walk'] = {'rc': rc, 'wall': round(time.time() - tw, 1), 'start': len(prog)}
            if m:
                urow['walk'].update({'best': int(m.group(3)), 'dumps': int(m.group(4)), 'acc': int(m.group(6)),
                                     'cpu': float(m.group(7))})
            with open(os.path.join(logdir, 'walk_w%d.log' % a.slot), 'a') as f:
                f.write('%s s%d rc %s: %s\n' % (pid, seed, rc, wtxt.strip().replace('\n', ' | ')[-400:]))
            # walk finds (strictly shorter programs the walk itself reached; re-checked by the referee)
            wout = open(os.path.join(wd, 'walk.out')).read() if os.path.exists(os.path.join(wd, 'walk.out')) else ''
            for kind, wid, nold, wprog in mw_lib.parse_walk_out(wout):
                if kind == 'R' and wid == pid and len(wprog) < ulen and common.check(p, wprog) is None:
                    find(wprog, 'walk', {'tag': 'walk', 'vlen': nold})
                    urow['walk_finds'] += 1
            # 4. variants
            for di, (vtag, vals) in enumerate(mw_lib.read_dumps(bf)):
                if di == 0 and a.skip_dump0:
                    urow['dump0_skipped'] = vtag
                    continue
                key = frozenset(v for v in vals if v not in p.sv)
                if key in seen:
                    urow['dups'] += 1
                    continue
                seen.add(key)
                if urow['cut'] or not time_for_variant():
                    urow['cut'] = True
                    urow['skipped'] += 1
                    continue
                try:
                    D = mw_lib.SetDag(p, vals)
                except ValueError as ex:
                    emit({'type': 'variant', 'pid': pid, 'seed': seed, 'tag': vtag, 'ulen': ulen, 'err': 'setdag: %s' % ex,
                          'nq': 0, 'st': '', 'look': 0, 'wall': 0, 'cpu': 0, 'finds': 0, 'found': []})
                    urow['errors'] += 1
                    continue
                variant(D, vtag)
        else:
            urow['cut'] = True
    except Exception:
        urow['errors'] += 1
        emit({'type': 'error', 'pid': pid, 'seed': seed, 'trace': traceback.format_exc()[-2000:]})
    urow['wall'] = round(time.time() - t0, 1)
    urow['cpu'] = round(cpu_now() - c0, 1)
    emit(urow)
    rows.close()


# ====================================================================== driver (dispatch, merge, accounting)
STOP = [False]


def _mterm(signum, frame):
    STOP[0] = True


def resolve_outdir(a):
    if a.outdir:
        return os.path.abspath(a.outdir)
    try:
        t = os.readlink('/proc/self/fd/1')
        if os.path.basename(t) == 'driver.log' and os.path.isdir(os.path.dirname(t)):
            return os.path.dirname(t)
    except OSError:
        pass
    return os.getcwd()


def say(*x):
    print('[mitmdrv %6.1f min]' % ((time.time() - T0[0]) / 60), *x, flush=True)


T0 = [time.time()]


class Driver:
    def __init__(self, a):
        self.a = a
        self.tag = a.tag
        self.t0 = T0[0] = time.time()
        self.deadline = self.t0 + a.budget
        self.outdir = resolve_outdir(a)
        a.outdir = self.outdir
        self.cwd = os.getcwd()
        self.work = os.path.join(self.cwd, 'mw_work_%s' % self.tag)
        for d in (self.work, os.path.join(self.outdir, 'mw_logs_%s' % self.tag)):
            os.makedirs(d, exist_ok=True)
        self.P = {p.id: p for p in common.load_puzzles()}
        st = common.load_store()
        raw = open(a.idsfile).read().replace('\n', ',').replace(' ', ',').split(',')
        ids = [k.strip() for k in raw if k.strip()]
        self.ids = [k for k in dict.fromkeys(ids) if k in self.P and k in st]
        if len(self.ids) != len(ids):
            say('ids dropped (not in puzzles or store):', [k for k in ids if k not in self.ids])
        self.start_len = {k: st[k]['len'] for k in self.ids}
        self.best_len = dict(self.start_len)
        self.units = [(k, s) for s in range(a.seed0, a.seed0 + max(a.seeds, a.max_seeds)) for k in self.ids]
        self.nplanned = len(self.ids) * a.seeds
        self.next_unit = 0
        self.running = {}          # slot -> state
        self.free = list(range(a.workers))
        self.agg = {k: {'variants': 0, 'variants_err': 0, 'variants_killed': 0, 'rec': 0, 'queries': 0, 'st': {'f': 0, 'n': 0, 't': 0}, 'cuts': {}, 'look': 0,
                        'wall': 0.0, 'cpu': 0.0, 'finds_var': 0, 'finds': [], 'walk_finds': 0, 'units': 0,
                        'units_cut': 0, 'units_empty': 0, 'errors': 0, 'unit_wall': 0.0, 'unit_cpu': 0.0, 'merged_gain': 0}
                    for k in self.ids}
        self.vwalls, self.wwalls = [], []
        self.closed = set()
        self.f_var = open(os.path.join(self.outdir, 'mw_variants_%s.jsonl' % self.tag), 'a')
        self.f_unit = open(os.path.join(self.outdir, 'mw_units_%s.jsonl' % self.tag), 'a')
        self.last_summary = 0.0

    # ---------------- dispatch
    def est(self):
        return statistics.median(self.vwalls) if len(self.vwalls) >= 3 else self.a.est0

    def west(self):
        return statistics.median(self.wwalls) if self.wwalls else min(self.a.walk_time, self.a.dmax * self.a.gap / 1000.0 + 10)

    def can_start(self):
        return time.time() + self.west() + 1.5 * self.est() <= self.deadline - self.a.reserve

    def dispatch(self):
        while self.free and self.next_unit < len(self.units) and not STOP[0]:
            if not self.can_start():
                return
            pid, seed = self.units[self.next_unit]
            self.next_unit += 1
            slot = self.free.pop(0)
            ud = os.path.join(self.work, '%s_s%d' % (pid, seed))
            os.makedirs(ud, exist_ok=True)
            rp = os.path.join(ud, 'rows.jsonl')
            if os.path.exists(rp):
                os.remove(rp)
            a = self.a
            cmd = [sys.executable, '-u', os.path.abspath(__file__), '--unit', pid, str(seed),
                   '1' if seed == a.seed0 else '0', ud, '--deadline', '%.3f' % self.deadline, '--est', '%.1f' % self.est(), '--west', '%.1f' % self.west(),
                   '--slot', str(slot), '--outdir', self.outdir, '--threads', str(a.threads), '--dmax', str(a.dmax),
                   '--gap', str(a.gap), '--walk-time', '%g' % a.walk_time, '--mincut', str(a.mincut), '--maxk', str(a.maxk),
                   '--tpq', '%g' % a.tpq, '--sched-tl', '%g' % a.sched_tl, '--oracle-start', str(a.oracle_start),
                   '--skip-dump0', str(a.skip_dump0),
                   '--reserve', '%g' % a.reserve, '--est0', '%g' % a.est0, self.tag]
            ulog = open(os.path.join(ud, 'unit.log'), 'a')
            pr = subprocess.Popen(cmd, stdout=ulog, stderr=subprocess.STDOUT, cwd=self.cwd)
            ulog.close()
            self.running[slot] = {'proc': pr, 'pid': pid, 'seed': seed, 'rows': rp, 'off': 0, 'buf': '', 'got_unit': False,
                                  't0': time.time(), 'ud': ud}

    # ---------------- results
    def read_rows(self, r):
        try:
            with open(r['rows']) as f:
                f.seek(r['off'])
                data = f.read()
        except OSError:
            return
        r['off'] += len(data)
        buf = r['buf'] + data
        lines = buf.split('\n')
        r['buf'] = lines.pop()
        for ln in lines:
            if not ln.strip():
                continue
            try:
                d = json.loads(ln)
            except ValueError:
                say('unreadable row from', r['pid'], 's%d' % r['seed'])
                continue
            try:
                self.on_row(d, r)
            except Exception:
                say('row handling error:', traceback.format_exc()[-800:])

    def on_row(self, d, r):
        t = d.get('type')
        k = d.get('pid')
        g = self.agg.get(k)
        if g is None:
            return
        if t == 'variant':
            self.f_var.write(json.dumps(d, separators=(',', ':')) + '\n'); self.f_var.flush()
            if d.get('err'):   # engine / scheduler failure, refused value set, or killed at the deadline
                g['variants_err' if not str(d['err']).startswith('timeout') else 'variants_killed'] += 1
            else:
                g['variants'] += 1
                g['rec'] += d.get('tag') == 'rec'
            for c in d.get('st', ''):   # answered queries (all of them unless the row has an error)
                g['st'][c] = g['st'].get(c, 0) + 1
            if not d.get('err'):
                g['queries'] += d.get('nq', 0)
                for c, n in (d.get('cuts') or {}).items():
                    g['cuts'][c] = g['cuts'].get(c, 0) + n
            g['look'] += d.get('look', 0)
            g['wall'] += d.get('wall', 0) or 0
            g['cpu'] += d.get('cpu', 0) or 0
            g['finds_var'] += 1 if d.get('finds') else 0
            if d.get('wall') and not d.get('err'):
                self.vwalls.append(d['wall'])
            say('V %s s%s %s len %s q %s cuts %s st %s look %.2e wall %.1f cpu %.1f chains %s finds %s%s' % (
                k, d.get('seed'), d.get('tag'), d.get('vlen'), d.get('nq'), json.dumps(d.get('cuts', {}), sort_keys=True),
                d.get('st') or '-', float(d.get('look') or 0), float(d.get('wall') or 0), float(d.get('cpu') or 0),
                len(d.get('found') or []), d.get('finds'), (' ERR ' + str(d['err'])) if d.get('err') else ''))
        elif t == 'find':
            self.on_find(d)
        elif t == 'unit':
            r['got_unit'] = True
            self.f_unit.write(json.dumps(d, separators=(',', ':')) + '\n'); self.f_unit.flush()
            g['units'] += 1
            g['units_cut'] += 1 if d.get('cut') else 0
            g['units_empty'] += 1 if not d.get('variants') else 0
            g['walk_finds'] += d.get('walk_finds', 0)
            g['unit_wall'] += d.get('wall', 0) or 0
            g['unit_cpu'] += d.get('cpu', 0) or 0
            g['errors'] += d.get('errors', 0) if d.get('errors') else 0
            w = d.get('walk') or {}
            if w.get('wall'):
                self.wwalls.append(w['wall'])
            say('U %s s%s done: variants %s dups %s skipped %s cut %s finds %s walk %s wall %s cpu %s' % (
                k, d.get('seed'), d.get('variants'), d.get('dups'), d.get('skipped'), d.get('cut'), d.get('finds'),
                json.dumps(w, sort_keys=True), d.get('wall'), d.get('cpu')))
        elif t == 'error':
            g['errors'] += 1
            say('UNIT ERROR %s s%s: %s' % (k, d.get('seed'), d.get('trace')))

    def on_find(self, d):
        k = d['pid']
        prog = d['prog']
        st = common.load_store()
        old = st[k]['len']
        ok = common.offer(st, self.P[k], prog, 'mitmwalk-%s' % d.get('src'))
        if ok:
            common.save_store(st)
            self.best_len[k] = len(prog)
            self.agg[k]['merged_gain'] = self.start_len[k] - len(prog)
            with open(os.path.join(self.cwd, 'improved_%s.jsonl' % self.tag), 'a') as f:
                f.write(json.dumps([k, prog], separators=(',', ':')) + '\n')
        info = {x: d.get(x) for x in ('seed', 'src', 'tag', 'X', 'cut', 'k', 'ulen', 'newlen', 'vlen')}
        info['merged'] = ok
        with open(os.path.join(self.outdir, 'mw_finds_%s.jsonl' % self.tag), 'a') as f:
            f.write(json.dumps(dict(d, merged=ok, store_before=old), separators=(',', ':')) + '\n')
        self.agg[k]['finds'].append(info)
        say('FIND %s %s -> %s (%s, seed %s, variant %s, X %s cut %s k %s): store %s -> %s, merged %s' % (
            k, d.get('ulen'), d.get('newlen'), d.get('src'), d.get('seed'), d.get('tag'), d.get('X'), d.get('cut'),
            d.get('k'), old, self.best_len[k], ok))

    def poll(self):
        for slot in list(self.running):
            r = self.running[slot]
            self.read_rows(r)
            if r['proc'].poll() is not None:
                self.read_rows(r)
                if not r['got_unit']:
                    say('unit %s s%d ended without a unit row (exit %s); see %s' % (r['pid'], r['seed'], r['proc'].returncode, r['ud']))
                    self.agg[r['pid']]['errors'] += 1
                    self.agg[r['pid']]['unit_wall'] += time.time() - r['t0']
                del self.running[slot]
                self.free.append(slot)
                self.maybe_close(r['pid'])

    def maybe_close(self, k):
        """close a puzzle when no unit of it is left to run or running."""
        if k in self.closed:
            return
        if any(u[0] == k for u in self.units[self.next_unit:]) or any(r['pid'] == k for r in self.running.values()):
            return
        self.close(k)

    def close(self, k):
        g = self.agg[k]
        if k in self.closed or g['variants'] == 0:
            return
        self.closed.add(k)
        small = {'variants': g['variants'], 'variants_err': g['variants_err'], 'rec': g['rec'], 'queries': g['queries'], 'st': g['st'], 'cuts': g['cuts'],
                 'finds_var': g['finds_var'], 'finds': len(g['finds']), 'walk_finds': g['walk_finds'],
                 'merged_gain': g['merged_gain'], 'units': g['units'], 'units_cut': g['units_cut'],
                 'errors': g['errors'], 'cpu_s': round(g['unit_cpu'], 1)}
        with open(os.path.join(self.cwd, 'runs_%s.jsonl' % self.tag), 'a') as f:
            f.write(json.dumps([k, self.start_len[k], self.best_len[k], small, round(g['unit_wall'], 1)]) + '\n')

    # ---------------- summary
    def summary(self, final=False):
        tot = {'variants': 0, 'variants_err': 0, 'variants_killed': 0, 'rec': 0, 'queries': 0, 'st': {}, 'cuts': {}, 'look': 0, 'finds_var': 0, 'finds': 0,
               'walk_finds': 0, 'merged': 0, 'merged_gain': 0, 'units': 0, 'units_cut': 0, 'units_empty': 0, 'errors': 0,
               'variant_wall': 0.0, 'variant_cpu': 0.0, 'unit_wall': 0.0, 'unit_cpu': 0.0}
        for k, g in self.agg.items():
            for x in ('variants', 'variants_err', 'variants_killed', 'rec', 'queries', 'look', 'finds_var', 'walk_finds', 'units', 'units_cut', 'units_empty', 'errors', 'merged_gain'):
                tot[x] += g[x]
            tot['finds'] += len(g['finds'])
            tot['merged'] += sum(1 for f in g['finds'] if f['merged'])
            for c, n in g['st'].items():
                tot['st'][c] = tot['st'].get(c, 0) + n
            for c, n in g['cuts'].items():
                tot['cuts'][c] = tot['cuts'].get(c, 0) + n
            tot['variant_wall'] += g['wall']; tot['variant_cpu'] += g['cpu']
            tot['unit_wall'] += g['unit_wall']; tot['unit_cpu'] += g['unit_cpu']
        nv = max(1, tot['variants'])
        tot['cpu_per_variant'] = round(tot['variant_cpu'] / nv, 1)
        tot['unit_cpu_per_variant'] = round(tot['unit_cpu'] / nv, 1)
        tot['wall_per_variant'] = round(tot['variant_wall'] / nv, 1)
        el = time.time() - self.t0
        s = {'tag': self.tag, 'final': final, 'elapsed_s': round(el, 1), 'budget_s': self.a.budget,
             'workers': self.a.workers, 'threads': self.a.threads, 'ids': self.ids,
             'args': {x: getattr(self.a, x) for x in ('seeds', 'max_seeds', 'seed0', 'dmax', 'gap', 'walk_time', 'mincut',
                                                       'maxk', 'tpq', 'oracle_start', 'skip_dump0', 'reserve')},
             'units_dispatched': self.next_unit, 'units_planned': self.nplanned, 'units_total': len(self.units),
             'totals': tot, 'start_len': self.start_len, 'best_len': self.best_len,
             'per_puzzle': self.agg}
        jdump(os.path.join(self.outdir, 'mw_summary_%s.json' % self.tag), s)
        say('%s: units %d/%d dispatched (%d planned; %d ended, %d cut short, %d with no variant), variants %d (rec %d; plus %d failed, %d killed), queries %d %s, finds in %d variants '
            '(%d programs, %d merged, gain %d, walk %d), errors %d, CPU per variant %.1f s (%.1f with walks), %d puzzles closed' % (
                'FINAL' if final else 'progress', self.next_unit, len(self.units), self.nplanned, tot['units'], tot['units_cut'],
                tot['units_empty'], tot['variants'], tot['rec'], tot['variants_err'], tot['variants_killed'],
                tot['queries'], json.dumps(tot['st'], sort_keys=True), tot['finds_var'], tot['finds'], tot['merged'],
                tot['merged_gain'], tot['walk_finds'], tot['errors'], tot['cpu_per_variant'], tot['unit_cpu_per_variant'],
                len(self.closed)))
        return s

    # ---------------- main loop
    def run(self):
        a = self.a
        say('start: tag %s, %d puzzles, workers %d x %d engine threads, budget %.0f s (deadline in %.1f h), outdir %s, cwd %s' % (
            self.tag, len(self.ids), a.workers, a.threads, a.budget, a.budget / 3600, self.outdir, self.cwd))
        say('plan: %d planned units (%d seeds x %d puzzles), up to %d with extra seeds; walk dmax %d gap %d time %g; '
            'oracle mincut %d maxk %d; oracle on start program %s; first dump of each walk skipped %s' % (
                self.nplanned, a.seeds, len(self.ids), len(self.units), a.dmax, a.gap, a.walk_time, a.mincut, a.maxk,
                bool(a.oracle_start), bool(a.skip_dump0)))
        for k in self.ids:
            say('puzzle %s start length %d' % (k, self.start_len[k]))
        while not STOP[0]:
            self.poll()
            if time.time() > self.deadline - HARD_MARGIN + 10:
                say('deadline: stopping running units')
                break
            self.dispatch()
            if not self.running and (self.next_unit >= len(self.units) or not self.can_start()):
                break
            if time.time() - self.last_summary > a.summary_every:
                self.summary(); self.last_summary = time.time()
            time.sleep(1.0)
        if STOP[0]:
            say('SIGTERM: stopping running units')
        self.finish()

    def finish(self):
        for r in self.running.values():
            try: r['proc'].terminate()
            except OSError: pass
        t = time.time()
        for r in self.running.values():
            try: r['proc'].wait(max(0.1, 8 - (time.time() - t)))
            except subprocess.TimeoutExpired:
                try: r['proc'].kill()
                except OSError: pass
        for slot in list(self.running):
            r = self.running[slot]
            self.read_rows(r)
            if not r['got_unit']:   # stopped at the deadline or by SIGTERM: count its time, mark it cut
                self.agg[r['pid']]['units_cut'] += 1
                self.agg[r['pid']]['unit_wall'] += time.time() - r['t0']
        self.running = {}
        for k in self.ids:
            self.close(k)
        s = self.summary(final=True)
        pend = self.units[self.next_unit:]
        say('end: %d units not started (%d of them planned); %.1f h of %.1f h budget used' % (
            len(pend), sum(1 for i in range(self.next_unit, self.nplanned)), (time.time() - self.t0) / 3600, self.a.budget / 3600))
        for k in self.ids:
            g = self.agg[k]
            say('puzzle %s: %d -> %d, variants %d, queries %d %s, finds %d, walk finds %d, units %d (%d cut), CPU %.0f s' % (
                k, self.start_len[k], self.best_len[k], g['variants'], g['queries'], json.dumps(g['st'], sort_keys=True),
                len(g['finds']), g['walk_finds'], g['units'], g['units_cut'], g['unit_cpu']))
        self.f_var.close(); self.f_unit.close()
        return s


def main():
    a = opts()
    if a.unit:
        unit_main(a)
        return
    if not (a.tag and a.workers and a.idsfile):
        raise SystemExit('usage: mitmdrv.py TAG WORKERS IDSFILE [options]')
    signal.signal(signal.SIGTERM, _mterm)
    for b in ('mw_mitm', 'mw_sched', 'mw_twdump'):
        if not os.access(os.path.join(mw_lib.BIN, b), os.X_OK):
            raise SystemExit('binary %s missing in %s (build it first)' % (b, mw_lib.BIN))
    Driver(a).run()
    sys.stdout.flush()


if __name__ == '__main__':
    main()
