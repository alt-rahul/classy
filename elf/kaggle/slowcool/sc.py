"""Slowcool (fleongg's slow-cooling annealer) on the Kaggle CPU fleet: queue, exclusion, status, dry run, local test.

  python3 kaggle/slowcool/sc.py build                 rebuild queue.json from the store and its git history (main session only; refuses with < 50 store versions unless --force)
  python3 kaggle/slowcool/sc.py exclude [--zip PATH]  refresh exclude.json from ishankarnick's sources.csv (1 Kaggle API
                                                      call; or from a local copy of the dataset zip / sources.csv)
  python3 kaggle/slowcool/sc.py status                queue, exclusion, done / running puzzles, harvests and the kill test
  python3 kaggle/slowcool/sc.py dryrun [--slots 5] [--profile tasks_slowcool_tpu] [--workers 224]
                                                      package the dataset and plan + write the next kernels' texts (no push)
  python3 kaggle/slowcool/sc.py localtest [--ids a,b] [--cool 300] [--budget S] [--workers 3] [--reheat-any]
                                          [--set key=value,...]
                                                      run kaggle/runner.py locally in slowcool mode (nice 10); --set
                                                      overrides engine keys (e.g. reheat_lo=1,skip_b_agree=false)
Files: queue.json (ordered puzzles with their rough start programs), exclude.json (puzzles never queued),
profile_tasks_slowcool.json (the fleet profile), profile_tasks_slowcool_gpu.json / _tpu.json (accelerator slots).
Operator steps: kaggle/requests/slowcool_trial.md, kaggle/requests/slowcool_accel.md.
FLEET_CONFIG / FLEET_STATE / KAGGLE_OWNER are honoured as in kaggle/fleet.py.

Queue (build): every puzzle with >= 10 targets and fewer than 5 instructions per target at the current record, minus
fleongg's own (exclude.json). Tier 1 = research/round15/jump/data/untried_zone_3.9-5.json (the 3.9-5 zone, best yield),
tier 2 = the rest; inside a tier by a relative yield score E = zone rate x length x family factor x length factor from
fleongg's production tables (research/round15/jump/NOTES.md section 2): own-construction wins per instruction tried
0.89% (3.9-5) and 0.38% (< 3.9); family factors from runs below the record (shrunk to the 9.4% mean with 10 pseudo-runs):
mixed 1.34, multiplicative 2.62, shared 0.32, independent 0.74; length < 150: 1.26, 150+: 0.44.
Start (one per puzzle, all 8 seeds): a distinct program from the git history of store/best.json (108 versions since
18 Nov: our own solver's programs of 18-20 Nov and older public lineages), valid under common.check, chosen as
  1. the oldest one 7-16% above the current record (bench arm B, research/round15/jump/NOTES.md section 4), else
  2. the shortest one 16-25% above (fleongg's own starts: median +12.7%, 90% below +20%, max +39%), else
  3. the longest one 3-7% above (older lineage, as scored_0769 in arm B), else
  4. the shortest one more than 25% above (our own constructor, independent), else
  5. the longest one 0-3% above.
Build of 17 Dec: rule 1 for 235 puzzles (194 of them the store_531da57 program, the bench arm B start), 2 for 66,
3 for 89, 4 for 119 (118 = submissions/submission_own_162003.csv); median start +12.6%. Starts more than 30% above
the record (outside anything benched) go to the end of their tier.
"""
import collections, copy, csv, hashlib, io, json, os, re, subprocess, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
KDIR = os.path.dirname(HERE)
ROOT = os.path.dirname(KDIR)
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, KDIR)
csv.field_size_limit(10 ** 9)
QUEUE = os.path.join(HERE, 'queue.json')
EXCL = os.path.join(HERE, 'exclude.json')
PROFILE = os.path.join(HERE, 'profile_tasks_slowcool.json')
JUMP = os.path.join(ROOT, 'research', 'round15', 'jump')
PNAME = 'tasks_slowcool'
ZONE_RATE = {'<3.9': 0.0038, '3.9-5': 0.0089}
FAM_F = {'mixed': 1.34, 'multiplicative': 2.62, 'shared': 0.32, 'independent': 0.74}
ISHAN = 'ishankarnick/santa-2026-frontier-programs'


def zone(rec, nt):
    x = rec / nt
    return '<3.9' if x < 3.9 else '3.9-5' if x < 5 else '5+'


def score(rec, nt, fam):
    return ZONE_RATE.get(zone(rec, nt), 0.0) * rec * FAM_F.get(fam, 1.0) * (1.26 if rec < 150 else 0.44)


def phash(prog):
    return hashlib.sha1(json.dumps(prog, separators=(',', ':')).encode()).hexdigest()[:12]


def load_excl():
    try:
        return json.load(open(EXCL))
    except (OSError, ValueError):
        return {}


def excl_ids(d=None):
    d = load_excl() if d is None else d
    return {k for key in ('fleongg_tried', 'fleongg_credited', 'manual') for k in d.get(key, [])}


# ------------------------------------------------------------------ build
def history():
    """{id: {hash: [len, first commit time, program, commit]}} over every git version of store/best.json."""
    revs = subprocess.run(['git', '-C', ROOT, 'log', '--format=%H %ct', '--', 'store/best.json'], capture_output=True,
                          text=True, check=True).stdout.split('\n')
    seen = {}
    for r in reversed([r.split() for r in revs if r.strip()]):
        txt = subprocess.run(['git', '-C', ROOT, 'show', '%s:./store/best.json' % r[0]], capture_output=True, text=True).stdout
        try:
            d = json.loads(txt)
        except ValueError:
            continue
        for k, v in d.items():
            prog = v.get('prog') if isinstance(v, dict) else None
            if isinstance(prog, list):
                seen.setdefault(k, {}).setdefault(phash(prog), [len(prog), int(r[1]), prog, r[0][:7]])
    return seen, len(revs)


def pick_start(cands, rec):
    """cands: [len, first time, prog, commit] programs longer than the record. Returns (rule, candidate) or None."""
    ex = lambda c: c[0] / rec - 1
    rules = [(1, lambda c: 0.07 <= ex(c) <= 0.16, lambda c: (c[1], -c[0])),
             (2, lambda c: 0.16 < ex(c) <= 0.25, lambda c: (c[0], c[1])),
             (3, lambda c: 0.03 <= ex(c) < 0.07, lambda c: (-c[0], c[1])),
             (4, lambda c: ex(c) > 0.25, lambda c: (c[0], c[1])),
             (5, lambda c: 0 < ex(c) < 0.03, lambda c: (-c[0], c[1]))]
    for rule, ok, key in rules:
        sel = sorted((c for c in cands if ok(c)), key=key)
        if sel:
            return rule, sel[0]
    return None


def cmd_build():
    import common
    P = {p.id: p for p in common.load_puzzles()}
    st = common.load_store()
    fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(KDIR, 'families.csv')))}
    ex = load_excl()
    if not ex.get('fleongg_tried'):
        ex['fleongg_tried'] = sorted(json.load(open(os.path.join(JUMP, 'data', 'fleongg_tried.json'))))
        ex.setdefault('fleongg_credited', []); ex.setdefault('manual', [])
        json.dump(ex, open(EXCL, 'w'), indent=1)
    skip = excl_ids(ex)
    tier1 = [x['id'] for x in json.load(open(os.path.join(JUMP, 'data', 'untried_zone_3.9-5.json')))]
    seen, nrev = history()
    if nrev < 50 and '--force' not in sys.argv:   # a clone without store history would rebuild a tiny queue
        raise SystemExit('sc.py build: only %d git versions of store/best.json here (need >= 50); this rebuilds '
                         'queue.json from history and belongs to the main session. Use the committed queue.json '
                         '(or pass --force).' % nrev)
    items, rules, nostart = [], collections.Counter(), []
    for k, p in P.items():
        nt, rec = len(p.targets), st[k]['len']
        if nt < 10 or rec / nt >= 5 or k in skip:
            continue
        cands = [c for c in seen.get(k, {}).values() if c[0] > rec and common.check(p, c[2]) is None]
        got = pick_start(cands, rec)
        if not got:
            nostart.append(k); continue
        rule, c = got; rules[rule] += 1
        items.append({'k': k, 'tier': 1 if k in tier1 else 2, 'zone': zone(rec, nt), 'fam': fam.get(k, '?'), 'rec': rec,
                      'targets': nt, 'E': round(score(rec, nt, fam.get(k)), 3), 'start_len': c[0],
                      'excess': round(c[0] / rec - 1, 4), 'rule': rule,
                      'src': 'git:%s %s +%.1f%%' % (c[3], time.strftime('%Y-%m-%d', time.gmtime(c[1])), 100 * (c[0] / rec - 1)),
                      'start': c[2]})
    # starts more than 30% above the record are outside what the bench and fleongg's starts.csv cover (max +38.7%,
    # 90th percentile +20%): those puzzles go to the end of their tier
    items.sort(key=lambda it: (it['tier'], it['excess'] > 0.30, -it['E'], it['k']))
    q = {'built_at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'store_total': sum(v['len'] for v in st.values()),
         'history_versions': nrev, 'rules': {str(r): n for r, n in sorted(rules.items())}, 'no_start': nostart,
         'excluded': len(skip), 'note': __doc__.split('Queue (build):')[1].strip(), 'items': items}
    with open(QUEUE + '.tmp', 'w') as f:
        json.dump(q, f, separators=(',', ':'))
    os.replace(QUEUE + '.tmp', QUEUE)
    t1 = [it for it in items if it['tier'] == 1]
    print('queue: %d puzzles (tier 1: %d, tier 2: %d), %d without a start, %d excluded; start rules %s' % (
        len(items), len(t1), len(items) - len(t1), len(nostart), len(skip), dict(sorted(rules.items()))))
    print('sum of E: tier 1 %.1f, tier 2 %.1f; start excess median %.1f%%' % (
        sum(it['E'] for it in t1), sum(it['E'] for it in items if it['tier'] == 2),
        100 * sorted(it['excess'] for it in items)[len(items) // 2]))
    print('first 12:', ', '.join('%s %s %s %d E%.2f +%.0f%%' % (it['k'], it['zone'], it['fam'][:5], it['rec'], it['E'],
                                                                 100 * it['excess']) for it in items[:12]))


# ------------------------------------------------------------------ exclusion
def credited_from_csv(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or 'id' not in rows[0] or 'source' not in rows[0]:
        raise SystemExit('sources.csv: unexpected header %s' % (list(rows[0]) if rows else None))
    return sorted({r['id'] for r in rows if r['source'].strip().lower() in ('fleongg', 'fle3n')}), len(rows)


def read_sources(raw):
    """sources.csv text from raw bytes: a zip (dataset or single-file download) or the CSV itself. Data only."""
    if raw[:2] == b'PK':
        z = zipfile.ZipFile(io.BytesIO(raw))
        names = [n for n in z.namelist() if os.path.basename(n) == 'sources.csv']
        if not names:
            raise SystemExit('no sources.csv in the zip: %s' % z.namelist()[:10])
        raw = z.read(names[0])
    return raw.decode('utf-8', 'replace')


def cmd_exclude(args):
    if '--zip' in args:
        path = args[args.index('--zip') + 1]
        raw, src = open(path, 'rb').read(), 'file %s' % path
    else:
        m = time.gmtime().tm_min
        if 14 <= m <= 26 and '--force' not in args:
            raise SystemExit('minute %d: the hourly job uses the Kaggle API between :14 and :26; run again after :26' % m)
        tmp = os.path.join(ROOT, 'kaggle', 'build', 'slowcool_sources.bin')
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        url = 'https://www.kaggle.com/api/v1/datasets/download/%s/sources.csv' % ISHAN   # one call; the proxy adds auth
        r = subprocess.run(['curl', '-s', '-L', '--max-time', '120', '--max-filesize', str(64 << 20), '-D', tmp + '.hdr',
                            '-o', tmp, '-w', '%{http_code}', url], capture_output=True, text=True)
        code = r.stdout.strip()[-3:]
        if code == '429':
            hdr = open(tmp + '.hdr').read() if os.path.exists(tmp + '.hdr') else ''
            ra = re.findall(r'(?im)^retry-after:\s*(\S+)', hdr)
            raise SystemExit('HTTP 429: wait %s s (Retry-After) before trying again; exclude.json unchanged' % (ra[-1] if ra else '?'))
        if code != '200':
            raise SystemExit('download failed (HTTP %s, curl exit %d); exclude.json unchanged' % (code, r.returncode))
        raw, src = open(tmp, 'rb').read(), '%s sources.csv (Kaggle API)' % ISHAN
    ids, n = credited_from_csv(read_sources(raw))
    ex = load_excl()
    old = set(ex.get('fleongg_credited', []))
    ex.update({'fleongg_credited': ids, 'credited_at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()),
               'credited_source': src, 'credited_rows': n, 'credited_sha1': hashlib.sha1(raw).hexdigest()[:12]})
    ex.setdefault('fleongg_tried', sorted(json.load(open(os.path.join(JUMP, 'data', 'fleongg_tried.json')))))
    ex.setdefault('manual', [])
    with open(EXCL + '.tmp', 'w') as f:
        json.dump(ex, f, indent=1)
    os.replace(EXCL + '.tmp', EXCL)
    new = sorted(set(ids) - old)
    print('exclude.json: %d puzzles credited to fleongg in %d rows (%d new: %s), %d tried, %d manual; from %s' % (
        len(ids), n, len(new), ','.join(new[:20]), len(ex['fleongg_tried']), len(ex['manual']), src))
    q = json.load(open(QUEUE))['items'] if os.path.exists(QUEUE) else []
    hit = [it['k'] for it in q if it['k'] in set(new)]
    if hit:
        print('  now skipped from the queue: %s' % ','.join(hit))


# ------------------------------------------------------------------ status
def fleet_files():
    cfgp = os.environ.get('FLEET_CONFIG') or os.path.join(KDIR, 'fleet_config.json')
    statep = os.environ.get('FLEET_STATE') or os.path.join(ROOT, 'store', 'kaggle_state.json')
    return cfgp, statep


def profile_cfg(name=PNAME):
    """The fleet config with profile `name` from it, else from profile_<name>.json here; and the merged profile."""
    import fleet
    cfg = fleet.load_cfg()
    if name not in (cfg.get('profiles') or {}):
        cfg.setdefault('profiles', {}).update(json.load(open(os.path.join(HERE, 'profile_%s.json' % name))))
        src = 'profile_%s.json (not in %s yet)' % (name, os.path.basename(fleet_files()[0]))
    else:
        src = os.path.basename(fleet_files()[0])
    return cfg, fleet.profile_cfg(cfg, name), src


def cmd_status():
    import queues
    q = json.load(open(QUEUE)); items = q['items']
    ex = load_excl(); skip = excl_ids(ex)
    done = queues.slowcool_done()
    statep = fleet_files()[1]
    s = json.load(open(statep)) if os.path.exists(statep) else {'slots': {}}
    run = queues.slowcool_running(s, PNAME)
    left = [it for it in items if it['k'] not in skip and it['k'] not in done and it['k'] not in run]
    print('queue built %s: %d puzzles; excluded now %d (credited to fleongg %d as of %s); done %d; running %d; left %d '
          '(tier 1 left %d)' % (q['built_at'], len(items), len([it for it in items if it['k'] in skip]),
                                len(ex.get('fleongg_credited', [])), ex.get('credited_at', '?'), len(done), len(run),
                                len(left), len([it for it in left if it['tier'] == 1])))
    for slot, sl in sorted(s.get('slots', {}).items()):
        if sl.get('profile') == PNAME or 'slowcool' in (sl.get('engines') or []):
            print('  %s v%s %-8s pushed %.1f h ago: %s' % (slot, sl.get('version'), sl.get('state'),
                                                          (time.time() - sl.get('pushed_at', time.time())) / 3600,
                                                          ','.join(sl.get('ids', []))))
    # harvests: fleet history entries whose downloaded stats.json has a 'slowcool' section
    import glob
    outs = {}
    for fn in glob.glob(os.path.join(ROOT, 'store', 'kaggle_out*', '*', 'stats.json')):
        try:
            d = json.load(open(fn))
        except (OSError, ValueError):
            continue
        if isinstance(d.get('slowcool'), dict):
            outs[os.path.basename(os.path.dirname(fn))] = d
    hv = []
    for h in s.get('history', []):
        key = '%s_v%s' % (h.get('slot'), h.get('version'))
        if key in outs:
            hv.append((h.get('finished_at', 0), key, h.get('gain_store', 0), h.get('gain_kernel', 0), h.get('cpu_s', 0.0), outs[key]))
    hv.sort()
    print('slowcool harvests: %d' % len(hv))
    for i, (t, key, gm, gk, cpu, d) in enumerate(hv):
        sc = d['slowcool']
        print('  %d. %s %s: merged %d, kernel gain %d, %.1f CPU-h, T %s s, done %d / partial %d / not started %d' % (
            i + 1, time.strftime('%m-%d %H:%M', time.gmtime(t)), key, gm, gk, cpu / 3600, sc.get('T'), len(sc.get('done', [])),
            len(sc.get('partial', [])), len(sc.get('not_started', []))))
    if hv:
        r1 = hv[:5]; g1 = sum(x[2] for x in r1)
        verdict = ('KILL (gross merged %d <= 5)' % g1 if g1 <= 5 else 'CONTINUE (gross merged %d > 5)' % g1) if len(r1) == 5 \
            else 'round 1 incomplete (%d of 5 kernels harvested, gross merged so far %d)' % (len(r1), g1)
        print('kill test, round 1 (first 5 slowcool harvests): %s; all rounds: merged %d over %.1f CPU-h' % (
            verdict, sum(x[2] for x in hv), sum(x[4] for x in hv) / 3600))
    a = s.get('arms', {}).get('slowcool@slowcool')
    if a:
        print('arm slowcool@slowcool: %d kernels, %.1f CPU-h, merged %.1f, kernel gain %d' % (
            a.get('kernels', 0), a.get('cpu_s', 0) / 3600, a.get('merged', 0), a.get('kgain', 0)))
    print('next: %s' % ', '.join('%s(%s %d +%.0f%%)' % (it['k'], it['zone'], it['rec'], 100 * it['excess']) for it in left[:9]))


# ------------------------------------------------------------------ dry run (no push)
def cmd_dryrun(args):
    import fleet, queues, common
    n = int(args[args.index('--slots') + 1]) if '--slots' in args else 5
    pname = args[args.index('--profile') + 1] if '--profile' in args else PNAME
    cfg, pc, src = profile_cfg(pname)
    nw = pc.get('workers', 4)   # 'auto' (TPU): the kernel takes os.cpu_count(); plan with auto_workers or --workers
    nw = int(args[args.index('--workers') + 1]) if '--workers' in args else int(pc.get('auto_workers', 4) if nw == 'auto' else nw)
    st = common.load_store(); P = {p.id: p for p in common.load_puzzles()}
    s = copy.deepcopy(fleet.load_state())
    out = os.path.join(KDIR, 'build', 'slowcool_dryrun'); os.makedirs(out, exist_ok=True)
    fleet.DSDIR = os.path.join(out, 'dataset')   # private copy: never touches kaggle/build/dataset of a live fleet
    files = fleet.build_dataset_dir(st)   # the packaging step of `fleet.py dataset`, without the upload
    sc_files = [os.path.basename(f) for f in files if os.path.basename(f) in set(os.listdir(os.path.join(KDIR, 'engines', 'slowcool')))]
    print('profile from %s; dataset dir %s: %d files, slowcool files %d (%s); engine fingerprint %s' % (
        src, os.path.relpath(fleet.DSDIR, ROOT), len(files), len(sc_files), ','.join(sorted(sc_files)), fleet.engine_fingerprint()))
    import importlib.util
    spec = importlib.util.spec_from_file_location('runner_mod', os.path.join(KDIR, 'runner.py'))
    rm = importlib.util.module_from_spec(spec); spec.loader.exec_module(rm)
    e = pc['engines'][0]
    prefix = {'tpu': 'elf-t', 'gpu': 'elf-g'}.get(pc.get('accelerator'), cfg.get('slot_prefix', 'elf-c'))   # names only
    for i in range(1, n + 1):
        slot = '%s%02d' % (prefix, i)
        tasks, progs, lins, fr = queues.build_tasks(pc, s, st, P, set(), set(), float(pc['budget_s']))
        if not tasks:
            print('%s: no tasks (queue exhausted)' % slot); continue
        ids = sorted(progs)
        extra = {'mode': 'tasks', 'tasks': tasks, 'lineages': lins, 'min_task_s': pc.get('min_task_s', 30)}
        text = fleet.kernel_text(pc, ids, st, '%s_dryrun' % slot, 1, extra)
        with open(os.path.join(out, slot + '.py'), 'w') as f:
            f.write(text)
        s['slots'][slot] = {'state': 'pushed', 'ids': ids, 'profile': pname, 'engines': ['slowcool'], 'pushed_at': time.time()}
        avail = float(pc['budget_s']) - e.get('end_margin_s', 300) - 120 - 120
        T = rm.sc_fit(len(tasks), avail, nw, e)
        bad = [t['k'] for t in tasks if common.check(P[t['k']], t['start']) is not None]
        print('%s: %d tasks %s; starts +%s%%; invalid starts %d; T %.0f s (x%.2f) on %d workers; kernel text %d KB' % (
            slot, len(tasks), ','.join(t['k'] for t in tasks),
            '/'.join('%.0f' % (100 * (len(t['start']) / st[t['k']]['len'] - 1)) for t in tasks), len(bad), T, T / 1500,
            nw, len(text) // 1024))
    print('kernel texts written to %s (nothing pushed, fleet state not saved)' % os.path.relpath(out, ROOT))


# ------------------------------------------------------------------ local end-to-end test
def cmd_localtest(args):
    import common, queues
    opt = lambda name, d: args[args.index(name) + 1] if name in args else d
    P = {p.id: p for p in common.load_puzzles()}; st = common.load_store()
    q = {it['k']: it for it in json.load(open(QUEUE))['items']}
    ids = opt('--ids', '').split(',') if '--ids' in args else sorted(q, key=lambda k: q[k]['rec'])[:2]
    cool, workers = float(opt('--cool', 300)), int(opt('--workers', 3))
    base_mode = opt('--base', 'start')   # 'start': the kernel's record = the start (exercises improved.csv); 'store'
    tag = time.strftime('%m%d_%H%M%S', time.gmtime())
    root = os.path.join(KDIR, 'build', 'slowcool_local', tag); ds = os.path.join(root, 'ds'); outd = os.path.join(root, 'out')
    os.makedirs(ds); os.makedirs(outd)
    edir = os.path.join(KDIR, 'engines', 'slowcool')
    for f in os.listdir(edir):
        if os.path.isfile(os.path.join(edir, f)):
            with open(os.path.join(edir, f), 'rb') as a, open(os.path.join(ds, f), 'wb') as b: b.write(a.read())
    base = {k: (q[k]['start'] if base_mode == 'start' else st[k]['prog']) for k in ids}
    with open(os.path.join(ds, 'programs.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'program'])
        for k, prog in base.items(): w.writerow([k, json.dumps(prog, separators=(',', ':'))])
    e = dict(json.load(open(PROFILE))[PNAME]['engines'][0], cool_s_max=cool, cool_s_min=cool, fin_repair_s=10,
             end_repair_s=30, end_margin_s=float(opt('--margin', 60)), reheat_s=float(opt('--reheat', 120)), slack_s=10,
             fin_est_s=15, rep_est_s=10)
    if '--reheat-any' in args:
        e.update(reheat_lo=-10 ** 6, reheat_hi=10 ** 6)
    for kv in filter(None, opt('--set', '').split(',')):   # engine overrides, values as JSON (else strings)
        key, val = kv.split('=', 1)
        try: e[key] = json.loads(val)
        except ValueError: e[key] = val
    per = (e['seeds'] * e['cut'] * cool + e['keep'] * (1 - e['cut']) * cool + e['seeds'] * 30) / workers
    budget = float(opt('--budget', round(len(ids) * per * 1.25 + 300)))
    tasks = [{'k': k, 'q': 'slowcool', 'e': 'slowcool', 'secs': cool, 'start': q[k]['start'], 'start_src': q[k]['src']} for k in ids]
    cfg = {'ids': ids, 'budget_s': budget, 'workers': workers, 'engines': [e], 'seed': 1, 'tag': 'local_' + tag,
           'write_every_s': 30, 'random_engine': True, 'programs': base, 'mode': 'tasks', 'tasks': tasks, 'lineages': {},
           'min_task_s': 60, 'bindir': os.path.join(root, 'bin'), 'build_jobs': 1, 'keep_bindir': True}
    json.dump(cfg, open(os.path.join(root, 'cfg.json'), 'w'))
    print('localtest %s: %s, T %.0f s, %d workers, budget %.0f s, base=%s; dir %s' % (
        tag, ','.join('%s(start %d, record %d)' % (k, len(q[k]['start']), st[k]['len']) for k in ids), cool, workers, budget,
        base_mode, os.path.relpath(root, ROOT)), flush=True)
    t0 = time.time()
    with open(os.path.join(root, 'runner.log'), 'w') as lf:
        r = subprocess.run(['nice', '-n', '10', sys.executable, os.path.join(KDIR, 'runner.py'), '--config',
                            os.path.join(root, 'cfg.json'), '--input', ds, os.path.join(ROOT, 'data'), '--out', outd],
                           stdout=lf, stderr=subprocess.STDOUT)
    print('runner exit %d after %.0f s; log %s' % (r.returncode, time.time() - t0, os.path.relpath(os.path.join(root, 'runner.log'), ROOT)))
    check_outputs(outd, P, st)


def check_outputs(outd, P, st):
    """What fleet.harvest_tasks would read: improved.csv rows (validated by common.check) and stats.json."""
    import common
    stats = json.load(open(os.path.join(outd, 'stats.json')))
    n = bad = below = 0
    for row in csv.DictReader(open(os.path.join(outd, 'improved.csv'), newline='', encoding='utf-8')):
        prog = json.loads(row['program']); json.loads(row.get('credits') or '{}'); n += 1
        err = common.check(P[row['id']], prog)
        bad += err is not None
        below += err is None and len(prog) < st[row['id']]['len']
        print('  improved.csv %s len %s (kernel base %s, store %d) engine %s: %s' % (
            row['id'], row['len'], row['base_len'], st[row['id']]['len'], row['engine'], 'valid' if err is None else 'INVALID ' + err))
    sc = stats.get('slowcool', {})
    print('harvest check: mode %s, %d rows, %d invalid, %d strictly below the current store; arms %s; slowcool T %s, '
          'done %s, partial %s, not started %s' % (stats.get('mode'), n, bad, below,
                                                   {a: (v['runs'], round(v['cpu_s']), v['gain'], v['invalid']) for a, v in stats.get('arms', {}).items()},
                                                   sc.get('T'), sc.get('done'), sc.get('partial'), sc.get('not_started')))
    for k, v in sc.get('puzzles', {}).items():
        print('  %s: %s record %s start %s | at cut %s | kept %s | end %s | reheat %s | best %s' % (
            k, v['state'], v['record'], v['start'], sorted(x for x in v['a'].values() if x is not None), v['kept'],
            v['b'], v['reheat'], v['best']))
    adds = [(r[0], r[1], r[3], r[4]) for r in sc.get('runs', []) if r[4]]
    if adds:
        print('  add events per second (engine telemetry): %s' % ', '.join('%s %s %.0fk/s' % (k, ph, a / s / 1e3, ) for k, ph, s, a in adds[:12]))


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(0)
    {'build': lambda: cmd_build(), 'exclude': lambda: cmd_exclude(a[1:]), 'status': lambda: cmd_status(),
     'dryrun': lambda: cmd_dryrun(a[1:]), 'localtest': lambda: cmd_localtest(a[1:])}.get(a[0], lambda: print(__doc__))()
