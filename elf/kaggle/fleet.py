"""Kaggle compute fleet: private kernels improve shards of our store; results merge through offer + save_store.

  python3 kaggle/fleet.py dataset [--force]   build kaggle/build/dataset from the store, create/version the private dataset
  python3 kaggle/fleet.py poll                one cycle: harvest finished kernels, re-version dataset if due, launch free slots
  python3 kaggle/fleet.py loop [--every 300]  poll forever (run in the background; resumable, state on disk)
  python3 kaggle/fleet.py status              summary of slots, gains and gain per CPU-hour
  python3 kaggle/fleet.py localtest IDS SECS  run the runner locally (1 worker) on a few puzzles
  python3 kaggle/fleet.py localtasks SECS [N] run the runner locally in tasks mode (2 workers, N tasks of <= 60 s)
  python3 -I kaggle/fleet.py lineages NAME=PATH ...  add alternative lineages from program files to the pool
  python3 -I kaggle/fleet.py seed-fresh PATH   puzzles whose program differs from that snapshot become fresh
  python3 kaggle/fleet.py arms                merged gain per CPU-hour per engine@queue
Work queues / allocation for the 'tasks' profile: kaggle/queues.py (fresh, lineage pool store/lineage_pool.jsonl,
converged; Thompson sampling over engine@queue arms on merged gain per CPU-hour).
Config: kaggle/fleet_config.json (read at every cycle; edit it to change engines, budget, shard size, slots).
State:  store/kaggle_state.json.  Log: store/logs/kaggle_compute.md.  Raw kernel outputs: store/kaggle_out/.
Stop:   touch kaggle/STOP (the loop exits after the current cycle; running kernels finish and are harvested
        on the next start).
"""
import csv, json, os, random, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'src'))
sys.path.insert(0, HERE)
import kapi  # noqa: E402
from common import load_puzzles, load_store, save_store, offer, check  # noqa: E402

csv.field_size_limit(10 ** 9)
CFG = os.environ.get('FLEET_CONFIG') or os.path.join(HERE, 'fleet_config.json')   # teammate controller: fleet_config.teammate.json
STATE = os.environ.get('FLEET_STATE') or os.path.join(ROOT, 'store', 'kaggle_state.json')   # teammate: kaggle_state_teammate.json
LOG = os.path.join(ROOT, 'store', 'logs', 'kaggle_compute.md')
# per account: both controllers commit outputs to git and use the same slot names and versions (8 Dec fix)
OUT = os.path.join(ROOT, 'store', 'kaggle_out' if kapi.OWNER == 'ograhulrajkumar' else 'kaggle_out_' + kapi.OWNER)
DSDIR = os.path.join(HERE, 'build', 'dataset')
ENGDIR = os.path.join(HERE, 'engines')
FINISHED = ('complete', 'error', 'cancelAcknowledged', 'cancelRequested', 'cancelled')


def now():
    return time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())


def mlog(msg):
    line = '- %s UTC %s' % (now(), msg)
    print(line, flush=True)
    with open(LOG, 'a') as f:
        f.write(line + '\n')


def load_cfg():
    return json.load(open(CFG))


def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {'dataset': {}, 'slots': {}, 'coverage': {}, 'launches': {}, 'gains': {}, 'history': [],
            'engine_totals': {}, 'total_gain': 0, 'total_cpu_s': 0.0}


def save_state(s):
    tmp = STATE + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(s, f, indent=1)
    os.replace(tmp, STATE)


def store_total(st):
    return sum(v['len'] for v in st.values())


# ------------------------------------------------------------------ dataset
def engine_files():
    """elfopt.cpp plus every file in every subdirectory of kaggle/engines (wj, extra, leverB, tri, rw, ...)."""
    out = [os.path.join(ENGDIR, 'elfopt.cpp')]
    for sub in sorted(os.listdir(ENGDIR)):
        d = os.path.join(ENGDIR, sub)
        if os.path.isdir(d) and not sub.startswith(('.', '_')):
            out += sorted(glob_files(d))
    return out


# lever B (research/round4/beyond deep group rebuild): repo-relative files the kernel rebuilds as a tree
LEVERB_FILES = ['src/common.py', 'src/validate.py', 'src/solver.py', 'src/engine.py', 'src/core.c'] + \
    ['research/round4/beyond/' + f for f in ('wlib.py', 'dagutil.py', 'gcone.py', 'gcone2.py', 'jcone.py', 'grun.py',
                                             'jrun.py', 'wrun.py', 'fam.json', 'wide2.cpp', 'sched.cpp')]


def leverb_tree():
    return {os.path.basename(f): f for f in LEVERB_FILES}


def profile_tree(cfg):
    """File tree a pydriver kernel rebuilds: the profile's own 'tree' (dict basename -> repo path, or a list of repo
    paths; the files must be in the dataset, e.g. snapshot into a kaggle/engines/<dir>), else the lever B tree."""
    t = cfg.get('tree')
    if isinstance(t, dict):
        return dict(t)
    if isinstance(t, list):
        return {os.path.basename(f): f for f in t}
    return leverb_tree()


def cmd_snapshot_leverb():
    """Copy the current lever B sources into kaggle/engines/leverB (after a compile check), so the dataset only
    changes when this is run deliberately."""
    import py_compile
    d = os.path.join(ENGDIR, 'leverB'); tmp = d + '.new'
    if os.path.isdir(tmp): shutil.rmtree(tmp)
    os.makedirs(tmp)
    for f in LEVERB_FILES:
        src = os.path.join(ROOT, f)
        if f.endswith('.py'):
            py_compile.compile(src, cfile=os.path.join(tmp, '.pyc_check'), doraise=True)
        shutil.copy(src, os.path.join(tmp, os.path.basename(f)))
    try: os.remove(os.path.join(tmp, '.pyc_check'))
    except OSError: pass
    if os.path.isdir(d): shutil.rmtree(d)
    os.replace(tmp, d)
    mlog('lever B sources snapshot into kaggle/engines/leverB (%d files)' % len(LEVERB_FILES))


def glob_files(d):
    return [os.path.join(d, f) for f in os.listdir(d) if os.path.isfile(os.path.join(d, f)) and not f.startswith('.')]


def build_dataset_dir(st, state=None):
    if os.path.isdir(DSDIR):
        shutil.rmtree(DSDIR)
    os.makedirs(DSDIR)
    P = load_puzzles()
    with open(os.path.join(DSDIR, 'programs.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['id', 'program'])
        for p in P:
            w.writerow([p.id, json.dumps(st[p.id]['prog'], separators=(',', ':'))])
    names = set()
    for p in engine_files():
        b = os.path.basename(p)
        if b in names:
            raise SystemExit('duplicate engine file name ' + b)
        names.add(b)
        dst = 'NOTICE_wj.md' if b == 'NOTICE.md' else b
        shutil.copy(p, os.path.join(DSDIR, dst))
    shutil.copy(os.path.join(HERE, 'runner.py'), os.path.join(DSDIR, 'runner.py'))
    lp = os.path.join(ROOT, 'store', 'lineage_pool.jsonl')
    if os.path.exists(lp):   # tasks kernels read lineage programs from here (lineages_file)
        shutil.copy(lp, os.path.join(DSDIR, 'lineage_pool.jsonl'))
    if state is not None:    # the fresh queue as of this version: long-queued kernels add it at start (fresh_file)
        with open(os.path.join(DSDIR, 'fresh_queue.json'), 'w') as f:
            json.dump({'at': time.time(), 'fresh': state.get('fresh', {})}, f)
    vp = os.path.join(HERE, 'build', 'variants.csv')
    if os.path.exists(vp):
        shutil.copy(vp, os.path.join(DSDIR, 'variants.csv'))
    with open(os.path.join(DSDIR, 'NOTICE.md'), 'w') as f:
        f.write(open(os.path.join(ENGDIR, 'NOTICE_engines.md')).read())
    return sorted(os.path.join(DSDIR, x) for x in os.listdir(DSDIR))


def cmd_dataset(force=False, state=None, quiet_if_same=True):
    cfg = load_cfg()
    s = state if state is not None else load_state()
    st = load_store()
    tot = store_total(st)
    ds = s.setdefault('dataset', {})
    efp = engine_fingerprint()
    if not force and ds.get('total') == tot and ds.get('engines') == efp:
        if not quiet_if_same:
            print('dataset up to date (total %d)' % tot)
        return False
    paths = build_dataset_dir(st, s)
    slug = cfg['dataset']
    status = kapi.dataset_status(slug)
    if status is None:
        r = kapi.dataset_create(slug, cfg.get('dataset_title', 'elf compute'), paths)
        what = 'created'
    else:
        r = kapi.dataset_version(slug, paths, 'store %d' % tot)
        what = 'versioned'
    err = r.get('error') if isinstance(r, dict) else None
    if err:
        mlog('dataset %s FAILED: %s' % (what, err))
        return False
    ds.update({'slug': slug, 'total': tot, 'engines': efp, 'at': time.time(), 'ref': r.get('ref') or r.get('url')})
    mlog('dataset %s %s/%s with store total %d (%d files)' % (what, kapi.OWNER, slug, tot, len(paths)))
    if state is None:
        save_state(s)
    return True


def engine_fingerprint():
    import hashlib
    h = hashlib.sha1()
    for p in engine_files() + [os.path.join(HERE, 'runner.py')]:
        h.update(os.path.basename(p).encode()); h.update(open(p, 'rb').read())
    return h.hexdigest()[:12]


# ------------------------------------------------------------------ kernels
def profile_cfg(cfg, name):
    pc = dict(cfg)
    pc.update((cfg.get('profiles') or {}).get(name, {}))
    pc['_profile'] = name
    return pc


def slot_profile(cfg, slot):
    return (cfg.get('slot_profiles') or {}).get(slot, cfg.get('default_profile', 'public'))


def kernel_text(cfg, ids, st, tag, seed, extra=None):
    kc = {'ids': ids, 'budget_s': cfg['budget_s'], 'workers': cfg.get('workers', 4), 'engines': cfg['engines'],
          'seed': seed, 'tag': tag, 'write_every_s': cfg.get('write_every_s', 300),
          'random_engine': cfg.get('random_engine', True),
          'programs': {k: st[k]['prog'] for k in ids}}
    if cfg.get('mode') == 'pydriver':
        kc.update({'mode': 'pydriver', 'tree': profile_tree(cfg), 'builds': cfg['builds'], 'driver': cfg['driver'],
                   'driver_tag': 'k', 'engines': []})
    if extra:
        kc.update(extra)
    src = open(os.path.join(HERE, 'runner.py')).read()
    import base64, zlib
    blob = base64.b64encode(zlib.compress(json.dumps(kc, separators=(',', ':')).encode(), 9)).decode()
    lines = [blob[i:i + 100] for i in range(0, len(blob), 100)]
    return ('import base64 as _b, json as _j, zlib as _z\nCONFIG = _j.loads(_z.decompress(_b.b64decode(\n%s\n)))\n' %
            '\n'.join(repr(x) for x in lines)) + src


def choose_shard(cfg, s, st, n, exclude):
    P = load_puzzles()
    minlen, maxlen = cfg.get('min_len', 0), cfg.get('max_len', 10 ** 9)
    only = set(cfg.get('only_ids') or [])
    cand = [p.id for p in P if minlen <= st[p.id]['len'] <= maxlen and p.id not in exclude and (not only or p.id in only)]
    cov = s.get('coverage', {})
    gains = s.get('gains', {})
    # adaptive band weights: merged gains per core-hour by program-length band, with a prior
    edges = cfg.get('band_edges', [60, 100, 140, 180, 220])
    band = lambda L: sum(1 for e in edges if L >= e)
    G, H = {}, {}
    for p in P:
        b = band(st[p.id]['len'])
        G[b] = G.get(b, 0) + gains.get(p.id, 0)
        H[b] = H.get(b, 0.0) + cov.get(p.id, 0.0) / 3600
    a0, h0 = float(cfg.get('band_prior_gain', 1)), float(cfg.get('band_prior_hours', 20))
    w = {b: (G.get(b, 0) + a0) / (H.get(b, 0.0) + h0) for b in range(len(edges) + 1)}
    c0 = float(cfg.get('pseudo_coverage_s', 0))

    # least covered first, relative to priority (length^p, band gain rate, past gains of the puzzle)
    def key(k):
        L = st[k]['len']
        pr = L ** float(cfg.get('len_power', 1.0)) * (1.0 + float(cfg.get('gain_bonus', 0.5)) * gains.get(k, 0))
        if cfg.get('adaptive', False):
            pr *= w[band(L)]
        return ((cov.get(k, 0.0) + c0) / pr, -L, k)
    cand.sort(key=key)
    return cand[:n]


def lever_done(cfg, s):
    """{id: program length when the mode last finished it}; a puzzle whose program changed since is eligible again."""
    done = {}
    for f in cfg.get('skip_runs', []):
        try:
            for l in open(os.path.join(ROOT, f)):
                try: r = json.loads(l); done[r[0]] = int(r[2])
                except (ValueError, IndexError, TypeError): pass
        except OSError:
            pass
    d = s.get('lever_done', {}).get(cfg['lever_key'], {})
    if isinstance(d, list):
        d = {k: None for k in d}
    done.update(d)
    return done


def choose_lever_shard(cfg, s, st, n, exclude):
    ids = []
    for f in cfg['id_lists']:
        ids += [x.strip() for x in open(os.path.join(ROOT, f)).read().split(',') if x.strip()]
    ids = list(dict.fromkeys(ids))
    done = lever_done(cfg, s)
    cand = [k for k in ids if k in st and k not in exclude and (k not in done or (done[k] is not None and done[k] != st[k]['len']))]
    cand.sort(key=lambda k: (-st[k]['len'], k))
    return cand[:n]


def launch_tasks(pc, s, slot, st, busy, busy_lid, budget_s):
    """Launch one kernel of a 'tasks' profile: fresh / lineage / converged work queues, arms engine@queue."""
    import queues
    P = {p.id: p for p in load_puzzles()}
    pc = dict(pc); pc['budget_s'] = budget_s
    if pc.get('portfolio'):
        tasks, progs, lins, fresh_used = queues.build_portfolio(pc, s, st, P, busy, busy_lid, budget_s,
                                                                int(pc.get('auto_workers', 4)))
    else:
        tasks, progs, lins, fresh_used = queues.build_tasks(pc, s, st, P, busy, busy_lid, budget_s)
    if not tasks:
        return False
    ids = sorted(progs)
    seed = random.randrange(1, 2 ** 31)
    tag = '%s_%d' % (slot, int(time.time()))
    extra = {'mode': 'tasks', 'tasks': tasks, 'lineages': lins, 'min_task_s': pc.get('min_task_s', 30)}
    if pc.get('portfolio'):   # big session: best programs from the dataset's programs.csv (fresh ones embedded),
        ids = sorted(progs)    # lineage programs from its lineage_pool.jsonl
        extra.update({'ids': sorted({t['k'] for t in tasks}), 'lineages': {}, 'lineages_file': 'lineage_pool.jsonl',
                      'ht_check': pc.get('ht_check', True), 'lin_rel': pc.get('lin_rel', 0.08),
                      'fresh_file': 'fresh_queue.json', 'pushed_at': time.time(),
                      'fresh_engines': pc['portfolio'][0]['engines'] if 'fresh' in pc['portfolio'][0].get('order', []) else []})
        lins = {t['lid']: None for t in tasks if t.get('lid')}
    if pc.get('local'):
        return launch_local(pc, s, slot, st, ids, tasks, lins, fresh_used, tag, seed, extra, budget_s)
    text = kernel_text(pc, ids, st, tag, seed, extra)
    acc = pc.get('accelerator')
    r = kapi.kernel_push(slot, slot.replace('-', ' '), text, datasets=['%s/%s' % (kapi.OWNER, pc['dataset'])],
                         gpu=(acc == 'gpu'), tpu=(acc == 'tpu'))
    err = r.get('error') if isinstance(r, dict) else None
    if err:
        mlog('push %s FAILED: %s' % (slot, err))
        s['slots'][slot] = {'state': 'push_failed', 'error': err, 'at': time.time()}
        return False
    ver = r.get('versionNumber')
    narm = {}
    for t in tasks:
        a = '%s@%s' % (t['e'], t['q']); narm[a] = narm.get(a, 0) + 1
    if pc.get('portfolio'):
        ids = extra['ids']
    s['slots'][slot] = {'state': 'pushed', 'ids': ids, 'lids': sorted(lins), 'tag': tag, 'version': ver, 'busy_h': {
                            t['k']: queues.phash(st[t['k']]['prog']) for t in tasks if t['q'] not in ('lin', 'build') and t['k'] in st},
                        'pushed_at': time.time(), 'budget_s': budget_s, 'base_total': sum(st[k]['len'] for k in ids),
                        'engines': sorted({t['e'] for t in tasks}), 'url': r.get('url'), 'profile': pc['_profile'],
                        'workers': pc.get('workers', 4), 'mode': 'tasks', 'arms_planned': narm,
                        'fresh': fresh_used, 'accelerator': acc, 'text_kb': len(text) // 1024}
    for k in fresh_used:
        s.get('fresh', {}).pop(k, None)
    for k in ids:
        s['launches'][k] = s['launches'].get(k, 0) + 1
    mlog('launched %s v%s [%s%s]: %d tasks on %d puzzles + %d lineages, budget %.2f h, %d fresh; arms %s (%d KB)' % (
        slot, ver, pc['_profile'], ('/' + acc) if acc else '', len(tasks), len(ids), len(lins), budget_s / 3600,
        len(fresh_used), json.dumps(narm, sort_keys=True), len(text) // 1024))
    return True


def launch_local(pc, s, slot, st, ids, tasks, lins, fresh_used, tag, seed, extra, budget_s):
    """Run a tasks shard on this machine (pc['workers'] cores, niced); harvested by cmd_poll when outdir/EXIT appears."""
    outdir = os.path.join(ROOT, 'store', 'local_out', tag)
    os.makedirs(outdir, exist_ok=True)
    kc = {'ids': ids, 'budget_s': budget_s, 'workers': int(pc.get('workers', 2)), 'engines': pc['engines'], 'seed': seed,
          'tag': tag, 'write_every_s': pc.get('write_every_s', 300), 'programs': {k: st[k]['prog'] for k in ids},
          'bindir': os.path.join(HERE, 'build', 'bin_' + tag), 'build_jobs': 1}
    kc.update(extra)
    json.dump(kc, open(os.path.join(outdir, 'cfg.json'), 'w'))
    cmd = 'nice -n %d %s %s --config %s --input %s %s --out %s > %s 2>&1; echo $? > %s' % (
        int(pc.get('nice', 5)), sys.executable, os.path.join(HERE, 'runner.py'), os.path.join(outdir, 'cfg.json'), ENGDIR,
        os.path.join(ROOT, 'data'), outdir, os.path.join(outdir, 'runner.log'), os.path.join(outdir, 'EXIT'))
    pr = subprocess.Popen(['bash', '-c', cmd], start_new_session=True, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    narm = {}
    for t in tasks:
        a = '%s@%s' % (t['e'], t['q']); narm[a] = narm.get(a, 0) + 1
    import queues
    s['slots'][slot] = {'state': 'running', 'local': True, 'pid': pr.pid, 'outdir': outdir, 'ids': ids, 'lids': sorted(lins),
                        'busy_h': {t['k']: queues.phash(st[t['k']]['prog']) for t in tasks if t['q'] not in ('lin', 'build') and t['k'] in st},
                        'tag': tag, 'version': tag.split('_')[-1], 'pushed_at': time.time(), 'running_at': time.time(),
                        'budget_s': budget_s, 'base_total': sum(st[k]['len'] for k in ids), 'engines': sorted({t['e'] for t in tasks}),
                        'profile': pc['_profile'], 'workers': kc['workers'], 'mode': 'tasks', 'arms_planned': narm,
                        'fresh': fresh_used}
    for k in fresh_used:
        s.get('fresh', {}).pop(k, None)
    for k in ids:
        s['launches'][k] = s['launches'].get(k, 0) + 1
    mlog('launched %s (local, %d cores, pid %d) [%s]: %d tasks on %d puzzles, budget %.2f h, %d fresh; arms %s' % (
        slot, kc['workers'], pr.pid, pc['_profile'], len(tasks), len(ids), budget_s / 3600, len(fresh_used),
        json.dumps(narm, sort_keys=True)))
    return True


def poll_local(cfg, s, slot, sl):
    """A local slot is done when its EXIT marker exists (or its process is gone well past the budget)."""
    done = os.path.exists(os.path.join(sl['outdir'], 'EXIT'))
    if not done:
        try:
            os.waitpid(sl['pid'], os.WNOHANG)
        except (ChildProcessError, OSError):
            pass
        alive = os.path.exists('/proc/%d' % sl['pid'])
        if alive:
            try: alive = open('/proc/%d/stat' % sl['pid']).read().split(')')[-1].split()[0] != 'Z'
            except OSError: alive = False
        done = not alive and time.time() - sl.get('pushed_at', 0) > 120
    if not done:
        return
    P = {p.id: p for p in load_puzzles()}
    stats = {}
    try: stats = json.load(open(os.path.join(sl['outdir'], 'stats.json')))
    except (OSError, ValueError): pass
    harvest_tasks(cfg, s, slot, sl, 'complete' if stats.get('final') else 'ended', sl['outdir'],
                  sorted(os.listdir(sl['outdir'])), stats, P)
    sl['state'] = 'done'; sl['done_at'] = time.time()


def launch(cfg, s, slot, st, budget_s=None, profile=None):
    import queues
    busy, busy_lid = set(), set()
    for sl in s['slots'].values():
        if sl.get('state') in ('running', 'pushed', 'queued'):
            if sl.get('state') != 'running' and time.time() - sl.get('pushed_at', time.time()) > 900:
                continue   # still waiting for capacity (e.g. a TPU queue): it does not hold its puzzles yet
            busy_lid.update(sl.get('lids', []))
            if 'busy_h' in sl:   # busy only while the store still holds the program that kernel started from
                busy.update(k for k, h in sl['busy_h'].items() if k in st and queues.phash(st[k]['prog']) == h)
            else:
                busy.update(sl.get('ids', []))
    name, seen = profile or slot_profile(cfg, slot), set()
    if profile_cfg(cfg, name).get('mode') == 'tasks':
        pc = profile_cfg(cfg, name)
        return launch_tasks(pc, s, slot, st, busy, busy_lid, float(budget_s or pc['budget_s']))
    while True:   # follow the profile's 'then' chain until one has work
        if s.get('profile_fail', {}).get(name, 0) >= 2 and name != 'public':
            name = 'public'   # its last kernels died fast: do not burn slots on it (reset by a healthy harvest)
        pc = profile_cfg(cfg, name); seen.add(name)
        if pc.get('mode') == 'pydriver':
            ids = choose_lever_shard(pc, s, st, int(pc['puzzles_per_kernel']), busy)
        else:
            ids = choose_shard(pc, s, st, int(pc['puzzles_per_kernel']), busy)
        if ids or not pc.get('then') or pc['then'] in seen:
            break
        name = pc['then']
    cfg = pc
    if not ids:
        return False
    seed = random.randrange(1, 2 ** 31)
    tag = '%s_%d' % (slot, int(time.time()))
    text = kernel_text(cfg, ids, st, tag, seed)
    title = slot.replace('-', ' ')
    r = kapi.kernel_push(slot, title, text, datasets=['%s/%s' % (kapi.OWNER, cfg['dataset'])])
    err = r.get('error') if isinstance(r, dict) else None
    if err:
        mlog('push %s FAILED: %s' % (slot, err))
        s['slots'][slot] = {'state': 'push_failed', 'error': err, 'at': time.time()}
        return False
    ver = r.get('versionNumber')
    s['slots'][slot] = {'state': 'pushed', 'ids': ids, 'tag': tag, 'version': ver, 'pushed_at': time.time(),
                        'budget_s': cfg['budget_s'], 'base_total': sum(st[k]['len'] for k in ids),
                        'engines': [e['name'] for e in cfg['engines']] if cfg.get('mode') != 'pydriver' else [cfg['driver']['name']],
                        'url': r.get('url'), 'profile': cfg['_profile'], 'lever_key': cfg.get('lever_key'),
                        'workers': cfg.get('workers', 4)}
    for k in ids:
        s['launches'][k] = s['launches'].get(k, 0) + 1
        # provisional coverage so the next shard picks other puzzles; corrected at harvest
        s['coverage'][k] = s['coverage'].get(k, 0.0) + cfg['budget_s'] * cfg.get('workers', 4) / len(ids)
    mlog('launched %s v%s [%s]: %d puzzles (len %d..%d, %d instr), budget %.1f h, engines %s' % (
        slot, ver, cfg['_profile'], len(ids), min(st[k]['len'] for k in ids), max(st[k]['len'] for k in ids),
        sum(st[k]['len'] for k in ids), cfg['budget_s'] / 3600, ','.join(s['slots'][slot]['engines'])))
    return True


def harvest(cfg, s, slot, sl, status):
    P = {p.id: p for p in load_puzzles()}
    dest = os.path.join(OUT, '%s_v%s' % (slot, sl.get('version')))
    if os.path.isdir(dest) and os.listdir(dest):   # never read files left by an earlier download (8 Dec fix)
        os.replace(dest, '%s.stale.%d' % (dest, int(time.time())))
    try:
        names, _ = kapi.kernel_output(slot, dest)
    except kapi.KaggleError as e:
        mlog('output download %s failed: %s' % (slot, e))
        return False
    imp = os.path.join(dest, 'improved.csv')
    stats = {}
    if os.path.exists(os.path.join(dest, 'stats.json')):
        try:
            stats = json.load(open(os.path.join(dest, 'stats.json')))
        except ValueError:
            stats = {}
    if stats.get('mode') == 'tasks' or sl.get('mode') == 'tasks':
        return harvest_tasks(cfg, s, slot, sl, status, dest, names, stats, P)
    gained, n_imp, n_bad, details = 0, 0, 0, []
    if os.path.exists(imp):
        st = load_store()
        for row in csv.DictReader(open(imp, newline='', encoding='utf-8')):
            k = row['id']
            if k not in P:
                continue
            try:
                prog = json.loads(row['program'])
            except ValueError:
                n_bad += 1; continue
            if check(P[k], prog) is not None:
                n_bad += 1; continue
            old = st[k]['len']
            if offer(st, P[k], prog, 'kg:%s' % (row.get('engine') or 'x')):
                gained += old - len(prog); n_imp += 1
                s['gains'][k] = s['gains'].get(k, 0) + old - len(prog)
                details.append('%s %d->%d %s' % (k, old, len(prog), row.get('engine')))
        if n_imp:
            save_store(st)
    # bookkeeping: real core-seconds per puzzle and per engine
    spent = stats.get('spent_s', {})
    ids = sl.get('ids', [])
    prov = sl.get('budget_s', 0) * sl.get('workers', cfg.get('workers', 4)) / max(1, len(ids))
    for k in ids:
        s['coverage'][k] = max(0.0, s['coverage'].get(k, 0.0) - prov) + float(spent.get(k, 0.0))
    cpu = sum(float(e.get('cpu_s', 0.0)) for e in (stats.get('engines') or {}).values())
    if sl.get('lever_key') and stats.get('finished') is not None:
        ld = s.setdefault('lever_done', {})
        d = ld.get(sl['lever_key'], {})
        if isinstance(d, list):
            d = {k: None for k in d}
        st_now = load_store()
        for k in stats['finished']:
            d[k] = st_now[k]['len'] if k in st_now else None
        ld[sl['lever_key']] = d
    pt = s.setdefault('profile_totals', {}).setdefault(sl.get('profile', 'public'),
                                                       {'kernels': 0, 'cpu_s': 0.0, 'gain_merged': 0, 'gain_kernel': 0})
    pt['kernels'] += 1; pt['cpu_s'] += cpu; pt['gain_merged'] += gained; pt['gain_kernel'] += int(stats.get('gain', 0) or 0)
    pf = s.setdefault('profile_fail', {}); prof = sl.get('profile', 'public')
    if cpu < 600 and sl.get('budget_s', 0) > 3600:
        pf[prof] = pf.get(prof, 0) + 1
        mlog('  %s kernel died fast (%.0f CPU-s); profile %s fail count %d' % (slot, cpu, prof, pf[prof]))
    else:
        pf[prof] = 0
    for name, e in (stats.get('engines') or {}).items():
        t = s['engine_totals'].setdefault(name, {'runs': 0, 'cpu_s': 0.0, 'gain_kernel': 0, 'hits': 0})
        t['runs'] += e.get('runs', 0); t['cpu_s'] += e.get('cpu_s', 0.0)
        t['gain_kernel'] += e.get('gain', 0); t['hits'] += e.get('hits', 0)
    s['total_gain'] += gained
    s['total_cpu_s'] += cpu
    tot = store_total(load_store())
    s['history'].append({'slot': slot, 'version': sl.get('version'), 'status': status, 'gain_store': gained,
                         'gain_kernel': stats.get('gain', 0), 'cpu_s': cpu, 'n': len(ids), 'finished_at': time.time(),
                         'store_total': tot, 'files': names})
    mlog('harvested %s v%s [%s] (%s): kernel gain %s, merged gain %d on %d puzzles (%d rejected), %.1f CPU-h, store now %d%s' % (
        slot, sl.get('version'), sl.get('profile', 'public'), status, stats.get('gain', '?'), gained, n_imp, n_bad, cpu / 3600, tot,
        ('; ' + ', '.join(details[:12])) if details else ''))
    if not stats:
        mlog('  %s produced no stats.json (files: %s); see %s' % (slot, names, dest))
    return True


def harvest_tasks(cfg, s, slot, sl, status, dest, names, stats, P):
    """Merge a tasks kernel: improved programs through offer (merged gain split over arms by the kernel's credits),
    walked / shortened lineages back into the pool, per-arm CPU and gains into s['arms']."""
    import queues
    st = load_store()
    gained, n_imp, n_bad, details, merged_arm = 0, 0, 0, [], {}
    imp = os.path.join(dest, 'improved.csv')
    if os.path.exists(imp):
        for row in csv.DictReader(open(imp, newline='', encoding='utf-8')):
            k = row['id']
            if k not in P: continue
            try: prog = json.loads(row['program']); cred = json.loads(row.get('credits') or '{}')
            except ValueError: n_bad += 1; continue
            if check(P[k], prog) is not None: n_bad += 1; continue
            old = st[k]['len']
            if offer(st, P[k], prog, 'kg:%s' % (row.get('engine') or 'x')):
                g = old - len(prog); gained += g; n_imp += 1
                s['gains'][k] = s['gains'].get(k, 0) + g
                tot = sum(cred.values()) or 1
                for a, c in (cred or {row.get('engine') or 'x': 1}).items():
                    merged_arm[a] = merged_arm.get(a, 0.0) + g * c / tot
                details.append('%s %d->%d %s' % (k, old, len(prog), row.get('engine')))
        if n_imp: save_store(st)
    # lineage pool: shorter or walked lineages replace the pool program; tries counted per lineage run
    lin_upd, lin_gain = 0, 0
    pool = queues.load_pool(); byl = {r['lid']: r for r in pool}
    lp = os.path.join(dest, 'lineages.csv')
    if os.path.exists(lp):
        for row in csv.DictReader(open(lp, newline='', encoding='utf-8')):
            r = byl.get(row['lid'])
            if r is None or row['id'] not in P: continue
            try: prog = json.loads(row['program'])
            except ValueError: continue
            if check(P[row['id']], prog) is not None: n_bad += 1; continue
            if len(prog) < len(r['p']):
                lin_gain += len(r['p']) - len(prog); r['gain'] = r.get('gain', 0) + len(r['p']) - len(prog); r['tries'] = 0
                r['p'] = prog; r['len'] = len(prog); r['at'] = time.time(); lin_upd += 1
                if offer(st, P[row['id']], prog, 'kg:lin'):
                    save_store(st)
            elif len(prog) == len(r['p']) and prog != r['p']:
                r['p'] = prog; r['walks'] = r.get('walks', 0) + 1; lin_upd += 1
    for lid, n in (stats.get('lin_runs') or {}).items():
        if lid in byl: byl[lid]['tries'] = byl[lid].get('tries', 0) + n
    # new lineages from fresh builds: within lin_rel of the best and sharing < 70% of values with it and with the
    # puzzle's other lineages
    new_lin = 0
    np_ = os.path.join(dest, 'newlin.csv')
    if os.path.exists(np_):
        rel = float(profile_cfg(cfg, sl.get('profile', 'tasks')).get('lin_rel', 0.08))
        st = load_store()
        for row in csv.DictReader(open(np_, newline='', encoding='utf-8')):
            k = row['id']
            if k not in P: continue
            try: prog = json.loads(row['program'])
            except ValueError: continue
            if check(P[k], prog) is not None: n_bad += 1; continue
            if len(prog) > st[k]['len'] * (1 + rel) + 1: continue
            m = queues.mids(P[k], prog)
            reps = [queues.mids(P[k], st[k]['prog'])] + [queues.mids(P[k], r['p']) for r in pool if r['k'] == k]
            if all(queues.overlap(m, r) < 0.7 for r in reps):
                lid = '%s:%s' % (k, queues.phash(prog))
                if lid in byl: continue
                r = {'lid': lid, 'k': k, 'p': prog, 'len': len(prog), 'len0': len(prog), 'src': 'build:%s' % row.get('engine', ''),
                     'ov': round(queues.overlap(m, reps[0]), 3), 'tries': 0, 'gain': 0, 'at': time.time()}
                pool.append(r); byl[lid] = r; new_lin += 1
    if new_lin:
        mlog('  %s: %d new lineages from fresh builds added to the pool (now %d)' % (slot, new_lin, len(pool)))
    queues.save_pool(pool)
    # per-arm totals
    cpu = 0.0
    for a, v in (stats.get('arms') or {}).items():
        t = queues.arm_stats(s, a)
        t['runs'] += v.get('runs', 0); t['cpu_s'] += v.get('cpu_s', 0.0); t['kgain'] += v.get('gain', 0)
        t['lin_gain'] += v.get('lin_gain', 0); t['kernels'] += 1; cpu += v.get('cpu_s', 0.0)
    for a, m in merged_arm.items():
        queues.arm_stats(s, a)['merged'] += m
    # per-site totals as well (a local core-hour is a full core; a Kaggle vCPU-hour is a hyperthread, about 0.6 core)
    site = s.setdefault('arms_site', {}).setdefault('local' if sl.get('local') else (sl.get('accelerator') or 'kaggle'), {})
    for a, v in (stats.get('arms') or {}).items():
        t = site.setdefault(a, {'runs': 0, 'cpu_s': 0.0, 'kgain': 0, 'merged': 0.0, 'lin_gain': 0, 'kernels': 0})
        t['runs'] += v.get('runs', 0); t['cpu_s'] += v.get('cpu_s', 0.0); t['kgain'] += v.get('gain', 0)
        t['lin_gain'] += v.get('lin_gain', 0); t['kernels'] += 1; t['merged'] += merged_arm.get(a, 0.0)
    cov2 = s.setdefault('cov2', {})
    for k, sec in (stats.get('spent_s') or {}).items():
        cov2[k] = cov2.get(k, 0.0) + float(sec)
    pt = s.setdefault('profile_totals', {}).setdefault(sl.get('profile', 'tasks'),
                                                       {'kernels': 0, 'cpu_s': 0.0, 'gain_merged': 0, 'gain_kernel': 0})
    pt['kernels'] += 1; pt['cpu_s'] += cpu; pt['gain_merged'] += gained; pt['gain_kernel'] += int(stats.get('gain', 0) or 0)
    pf = s.setdefault('profile_fail', {}); prof = sl.get('profile', 'tasks')
    if cpu < 600 and sl.get('budget_s', 0) > 3600:
        pf[prof] = pf.get(prof, 0) + 1
        mlog('  %s kernel died fast (%.0f CPU-s); profile %s fail count %d' % (slot, cpu, prof, pf[prof]))
    else:
        pf[prof] = 0
    for name, e in (stats.get('engines') or {}).items():
        t = s['engine_totals'].setdefault(name, {'runs': 0, 'cpu_s': 0.0, 'gain_kernel': 0, 'hits': 0})
        t['runs'] += e.get('runs', 0); t['cpu_s'] += e.get('cpu_s', 0.0)
        t['gain_kernel'] += e.get('gain', 0); t['hits'] += e.get('hits', 0)
    if sl.get('accelerator'):
        acc = s.setdefault('accel_hours', {}); wk = time.strftime('%G-W%V', time.gmtime(sl.get('pushed_at', time.time())))
        h = (time.time() - sl.get('running_at', sl.get('pushed_at', time.time()))) / 3600
        acc.setdefault(wk, {}); acc[wk][sl['accelerator']] = acc[wk].get(sl['accelerator'], 0.0) + h
    s['total_gain'] += gained; s['total_cpu_s'] += cpu
    tot = store_total(load_store())
    s['history'].append({'slot': slot, 'version': sl.get('version'), 'status': status, 'gain_store': gained,
                         'gain_kernel': stats.get('gain', 0), 'cpu_s': cpu, 'n': len(sl.get('ids', [])), 'finished_at': time.time(),
                         'store_total': tot, 'files': names, 'mode': 'tasks', 'merged_arm': merged_arm, 'lin_gain': lin_gain})
    arms_txt = ', '.join('%s %d/%.1fh' % (a, v.get('gain', 0), v.get('cpu_s', 0) / 3600) for a, v in sorted((stats.get('arms') or {}).items()))
    mlog('harvested %s v%s [%s] (%s): kernel gain %s, merged gain %d on %d puzzles (%d rejected), lineages %d updated (+%d), '
         '%.1f CPU-h, store now %d; arms %s%s' % (
             slot, sl.get('version'), sl.get('profile'), status, stats.get('gain', '?'), gained, n_imp, n_bad, lin_upd, lin_gain,
             cpu / 3600, tot, arms_txt, ('; ' + ', '.join(details[:15])) if details else ''))
    if not stats:
        mlog('  %s produced no stats.json (files: %s); see %s' % (slot, names, dest))
    return True


def write_arms_table(s, force=False):
    """Append the running table of merged gain per CPU-h per engine and queue to the log (at most hourly)."""
    import queues
    if not s.get('arms'): return
    if not force and time.time() - s.get('table_at', 0) < 3600: return
    sig = round(sum(t.get('cpu_s', 0.0) for t in s['arms'].values()))
    if not force and sig == s.get('table_sig'): return   # nothing harvested since the last table
    s['table_at'] = time.time(); s['table_sig'] = sig
    with open(LOG, 'a') as f:
        f.write('\n#### Arms at %s UTC (store %d), all sites\n%s\n' % (now(), store_total(load_store()), queues.arms_table(s)))
        for site, arms in sorted(s.get('arms_site', {}).items()):
            f.write('\nSite %s:\n%s\n' % (site, queues.arms_table({'arms': arms})))
        f.write('\n')


def account_cpu_sessions(s):
    """Running / queued batch CPU kernels on the whole Kaggle account (ours and other projects'), by checking every
    kernel run in the last 13 h. Accelerator kernels (GPU / TPU, from their metadata) have their own limits and are not
    counted. A kernel whose metadata cannot be read counts as CPU. Returns (count, slugs) or (None, error)."""
    import datetime
    try:
        ks = kapi.list_my_kernels()
    except kapi.KaggleError as e:
        return None, str(e)[:200]
    meta = s.setdefault('kmeta', {})
    cutoff = time.time() - 13 * 3600
    slugs = {}
    for k in ks or []:
        ref = k.get('ref') or ''
        slug = ref.split('/')[-1]
        if not slug or ref.split('/')[0] != kapi.OWNER:
            continue
        try:
            t = datetime.datetime.fromisoformat(k.get('lastRunTime', '').replace('Z', '+00:00')).timestamp()
        except ValueError:
            t = time.time()
        if t >= cutoff:
            slugs[slug] = k.get('lastRunTime', '')
    for slot, sl in s['slots'].items():   # our own pushes that the listing may not show yet
        if sl.get('state') in ('pushed', 'queued', 'running') and not sl.get('local'):
            slugs.setdefault(slot, 'ours-%s' % sl.get('version'))
    n, names = 0, []
    for slug, when in sorted(slugs.items()):
        try:
            stt = kapi.kernel_status(slug).get('status')
        except kapi.KaggleError:
            stt = 'unknown'
        if stt not in ('running', 'queued', 'unknown'):
            continue
        key = '%s@%s' % (slug, when)
        if key not in meta:
            try:
                d = kapi.call('GET', '/kernels/pull?userName=%s&kernelSlug=%s' % (kapi.OWNER, slug)).get('metadata', {})
                meta[key] = 'tpu' if d.get('enableTpu') else 'gpu' if d.get('enableGpu') else 'cpu'
            except kapi.KaggleError:
                meta[key] = 'cpu?'
        if meta[key].startswith('cpu'):
            n += 1; names.append(slug)
    if len(meta) > 400:
        for key in list(meta)[:len(meta) - 300]: meta.pop(key)
    return n, names


def launch_accel(cfg, s, st):
    """Accelerator slots (TPU / GPU sessions used for their host CPUs): own concurrency and weekly-hour caps."""
    # accelerator slots (own concurrency and weekly-hour caps; only when a profile is configured for them)
    if os.path.exists(os.path.join(HERE, 'STOP_ACCEL')):
        return
    for ac in cfg.get('accel_slots', []):
        names = ac.get('slots') or ['%s%02d' % (ac['prefix'], i) for i in range(1, int(ac.get('max', 1)) + 1)]
        for slot in names:
            sl = s['slots'].get(slot, {})
            if sl.get('state') in ('pushed', 'queued', 'running'):
                continue
            if sl.get('state') == 'push_failed' and time.time() - sl.get('at', 0) < (
                    200 if 'Maximum batch' in str(sl.get('error', '')) else 1800):
                continue
            wk = time.strftime('%G-W%V', time.gmtime())
            running = [x for x in s['slots'].values() if x.get('accelerator') == ac['accelerator'] and x.get('state') in ('pushed', 'queued', 'running')]
            try:   # Kaggle's own accounting: GET /kernels/quota (time used / allowed this quota week)
                q = kapi.call('GET', '/kernels/quota').get('%sQuota' % ac['accelerator'], {})
                allowed = q['totalTimeAllowed']['seconds'] / 3600; used = q['timeUsed']['seconds'] / 3600
                used += sum(max(0.0, x.get('budget_s', 0) / 3600 + 0.25 - (time.time() - x.get('running_at', time.time())) / 3600)
                            for x in running)   # the rest of a running session's budget
                s.setdefault('accel_quota', {})[ac['accelerator']] = {'allowed_h': allowed, 'used_h': q['timeUsed']['seconds'] / 3600, 'at': time.time()}
            except (kapi.KaggleError, KeyError, TypeError):
                allowed = float(ac['weekly_hours'])
                used = s.get('accel_hours', {}).get(wk, {}).get(ac['accelerator'], 0.0) + sum(x.get('budget_s', 0) / 3600 + 0.25 for x in running)
            left = min(allowed, float(ac['weekly_hours'])) - float(ac.get('reserve_hours', 1.0)) - used
            if left * 3600 < float(ac.get('min_budget_s', 3600)):
                continue
            budget = min(float(ac.get('budget_s', 4 * 3600)), left * 3600 - 900)
            try:
                launch(cfg, s, slot, st, budget_s=budget, profile=ac['profile'])
            except kapi.KaggleError as e:
                mlog('push %s error: %s' % (slot, e))
                s['slots'][slot] = {'state': 'push_failed', 'error': str(e)[:300], 'at': time.time()}
            save_state(s)


def cmd_poll():
    cfg = load_cfg()
    s = load_state()
    st = load_store()
    # 1. status of every active slot
    for slot, sl in sorted(s['slots'].items()):
        if sl.get('state') not in ('pushed', 'queued', 'running'):
            continue
        if sl.get('local'):
            try:
                poll_local(cfg, s, slot, sl)
            except Exception as e:
                mlog('local slot %s poll error: %r' % (slot, e))
            continue
        try:
            r = kapi.kernel_status(slot)
        except kapi.KaggleError as e:
            mlog('status %s failed: %s' % (slot, e)); continue
        status = r.get('status', '?')
        if status in FINISHED:
            if status != 'complete':
                mlog('%s v%s ended with status %s: %s' % (slot, sl.get('version'), status, r.get('failureMessage', '')))
            if harvest(cfg, s, slot, sl, status):
                sl['state'] = 'done'; sl['status'] = status; sl['done_at'] = time.time()
        else:
            if sl.get('state') != status:
                sl['state'] = status if status in ('queued', 'running') else sl['state']
                if status == 'running':
                    sl['running_at'] = time.time()
            # safety: a kernel far past its budget is reported (Kaggle stops it at 12 h)
            if time.time() - sl.get('pushed_at', time.time()) > sl.get('budget_s', 0) + 4 * 3600:
                sl.setdefault('overdue_logged', False)
                if not sl['overdue_logged']:
                    mlog('%s is %.1f h past push and still %s' % (slot, (time.time() - sl['pushed_at']) / 3600, status))
                    sl['overdue_logged'] = True
    st = load_store()
    try:
        import queues
        for sl in s['slots'].values():   # migration: busy_h for tasks slots launched before it existed
            if sl.get('mode') == 'tasks' and sl.get('state') in ('pushed', 'queued', 'running') and 'busy_h' not in sl:
                sl['busy_h'] = {k: queues.phash(st[k]['prog']) for k in sl.get('ids', []) if k in st}
        new = queues.update_fresh(s, st)
        if new:
            mlog('fresh: %d puzzles changed since last look (%s%s); fresh queue now %d' % (
                len(new), ','.join(new[:12]), '...' if len(new) > 12 else '', len(s.get('fresh', {}))))
    except Exception as e:
        mlog('fresh update error: %r' % (e,))
    write_arms_table(s)
    save_state(s)
    # 2. dataset re-version when the store improved (kernels embed fresh programs, so this is hourly at most)
    ds = s.get('dataset', {})
    if ds.get('total') is None or (store_total(st) < ds['total'] and time.time() - ds.get('at', 0) > cfg.get('dataset_every_s', 3600)) \
            or ds.get('engines') != engine_fingerprint():
        try:
            if cmd_dataset(state=s):
                save_state(s)
                # a kernel pushed before the new version is ready starts without the dataset (8 Dec: elf-t01 v1, c01 v1)
                time.sleep(40)   # the status can still read 'ready' (old version) right after the POST
                for _ in range(30):
                    if str(kapi.dataset_status(cfg['dataset']) or '').lower() == 'ready':
                        break
                    time.sleep(20)
                else:
                    mlog('dataset not ready after 10 min; Kaggle launches wait for the next cycle')
                    return s
        except kapi.KaggleError as e:
            mlog('dataset update failed: %s' % e)
    # 3. launch free slots (local slots on this machine are not affected by STOP_LAUNCH; kaggle/STOP_LOCAL holds them)
    if not os.path.exists(os.path.join(HERE, 'STOP_LOCAL')):
        for ls in cfg.get('local_slots', []):
            for i in range(1, int(ls.get('max', 1)) + 1):
                slot = '%s%02d' % (ls['prefix'], i)
                if s['slots'].get(slot, {}).get('state') in ('pushed', 'queued', 'running'):
                    continue
                prof, bud = ls['profile'], float(ls.get('budget_s', 4 * 3600))
                if ls.get('once') and prof in s.get('local_once', []):   # a one-off pilot: afterwards the 'then' profile
                    prof, bud = ls['then'], float(ls.get('then_budget_s', bud))
                try:
                    if launch(cfg, s, slot, st, budget_s=bud, profile=prof) and ls.get('once') and prof == ls['profile']:
                        s.setdefault('local_once', []).append(prof)
                except Exception as e:
                    mlog('local launch %s error: %r' % (slot, e))
                    s['slots'][slot] = {'state': 'push_failed', 'error': repr(e)[:300], 'at': time.time()}
                save_state(s)
    if os.path.exists(os.path.join(HERE, 'STOP_LAUNCH')):
        return s
    launch_accel(cfg, s, st)
    nslots = int(cfg['max_kernels'])
    ours = sum(1 for sl in s['slots'].values() if sl.get('state') in ('pushed', 'queued', 'running')
               and not sl.get('local') and not sl.get('accelerator'))
    if ours >= nslots:
        return s
    n_acc, names = account_cpu_sessions(s)
    cap = int(cfg.get('account_cpu_sessions', 5))
    if n_acc is None:
        mlog('account session count failed (%s); no launch this cycle' % names); save_state(s); return s
    room = min(nslots - ours, cap - n_acc)
    if room <= 0:
        if s.get('last_full_log', 0) < time.time() - 3600:
            mlog('account batch CPU sessions %d/%d in use (%s); our slots %d/%d; waiting' % (n_acc, cap, ','.join(names), ours, nslots))
            s['last_full_log'] = time.time()
        save_state(s)
        return s
    free = []
    for i in range(1, nslots + 1):
        slot = '%s%02d' % (cfg['slot_prefix'], i)
        sl = s['slots'].get(slot, {})
        if sl.get('state') in ('pushed', 'queued', 'running'):
            continue
        if sl.get('state') == 'push_failed':
            # session-count refusals clear as soon as Kaggle releases a finished session: retry next poll
            wait = 200 if 'Maximum batch' in str(sl.get('error', '')) else 1800
            if time.time() - sl.get('at', 0) < wait:
                continue
        free.append(slot)
    free = free[:room]
    # several free slots at once (a fresh start): stagger the budgets over [budget_min, budget_max] so that later
    # relaunches spread out and a slot frees up about every hour for the fresh queue
    b0, b1 = float(cfg.get('budget_min_s', cfg['budget_s'])), float(cfg.get('budget_max_s', cfg['budget_s']))
    for j, slot in enumerate(free):
        budget = (b0 + (b1 - b0) * j / (len(free) - 1)) if len(free) > 1 else None
        # extra slots (beyond the user's original two) run shorter sessions so that freed account room returns
        # to the user's other project quickly
        budget = (cfg.get('slot_budget_s') or {}).get(slot, budget)
        try:
            launch(cfg, s, slot, st, budget_s=budget)
        except kapi.KaggleError as e:
            mlog('push %s error: %s' % (slot, e))
            s['slots'][slot] = {'state': 'push_failed', 'error': str(e)[:300], 'at': time.time()}
        save_state(s)
        st = load_store()
    return s


def cmd_status():
    s = load_state()
    st = load_store()
    print('store total', store_total(st))
    for slot, sl in sorted(s['slots'].items()):
        age = (time.time() - sl.get('pushed_at', time.time())) / 3600
        print('%-10s %-12s v%-4s %3d puzzles  pushed %.1f h ago  %s' % (slot, sl.get('state'), sl.get('version'),
                                                                     len(sl.get('ids', [])), age, sl.get('error', '')))
    cpu = s.get('total_cpu_s', 0) / 3600
    print('merged gain %d over %.1f CPU-h (%.2f per CPU-h)' % (s.get('total_gain', 0), cpu, s.get('total_gain', 0) / cpu if cpu else 0))
    for name, t in sorted(s.get('profile_totals', {}).items()):
        h = t['cpu_s'] / 3600
        print('  profile %-12s kernels %3d  %7.1f CPU-h  merged gain %4d (%.2f per CPU-h), kernel gain %d' % (
            name, t['kernels'], h, t['gain_merged'], t['gain_merged'] / h if h else 0, t['gain_kernel']))
    for name, t in sorted(s.get('engine_totals', {}).items()):
        h = t['cpu_s'] / 3600
        print('  %-22s runs %6d  %7.1f CPU-h  kernel gain %4d  (%.2f per CPU-h)' % (name, t['runs'], h, t['gain_kernel'],
                                                                                    t['gain_kernel'] / h if h else 0))


def code_mtime():
    return max(os.path.getmtime(p) for p in [os.path.join(HERE, f) for f in ('fleet.py', 'kapi.py', 'queues.py')] + [CFG])


def cmd_loop(every):
    mlog('fleet loop started (pid %d)' % os.getpid())
    t_code = code_mtime()
    while True:
        if code_mtime() != t_code:   # fleet.py / kapi.py edited: restart with the new code (state is on disk)
            mlog('fleet code changed, re-exec')
            os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), 'loop', '--every', str(every)])
        try:
            cmd_poll()
        except Exception as e:  # keep the loop alive; everything is on disk
            mlog('poll error: %r' % (e,))
        if os.path.exists(os.path.join(HERE, 'STOP')):
            mlog('STOP file found, fleet loop exits'); return
        time.sleep(every)


def cmd_localtest(ids, secs):
    cfg = load_cfg()
    st = load_store()
    build_dataset_dir(st)
    ids = ids.split(',')
    kc = {'ids': ids, 'budget_s': float(secs), 'workers': 1, 'engines': cfg['engines'], 'seed': 1, 'tag': 'local',
          'write_every_s': 60, 'bindir': os.path.join(HERE, 'build', 'localbin'), 'build_jobs': 1, 'random_engine': cfg.get('random_engine', True)}
    tdir = os.path.join(HERE, 'build', 'localtest')
    os.makedirs(tdir, exist_ok=True)
    json.dump(kc, open(os.path.join(tdir, 'cfg.json'), 'w'))
    subprocess.run(['nice', '-n', '5', sys.executable, os.path.join(HERE, 'runner.py'), '--config', os.path.join(tdir, 'cfg.json'),
                    '--input', DSDIR, os.path.join(ROOT, 'data'), '--out', tdir], check=True)


def read_program_file(path):
    """{id: program} from a CSV (id,program) or a store-style JSON ({id: {prog}}); untrusted input, parsed as data."""
    if path.endswith('.json'):
        d = json.load(open(path))
        return {k: (v.get('prog') if isinstance(v, dict) else v) for k, v in d.items()}
    out = {}
    with open(path, newline='', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            try: out[r['id']] = json.loads(r['program'])
            except (ValueError, KeyError): pass
    return out


def cmd_lineages(args):
    """lineages NAME=PATH ...: add alternative lineages (within lin_rel of the best, value overlap < 0.7) to the pool."""
    import queues
    cfg = profile_cfg(load_cfg(), 'tasks')
    P = {p.id: p for p in load_puzzles()}
    st = load_store()
    srcs = []
    for a in args:
        name, path = a.split('=', 1)
        srcs.append((name, read_program_file(path)))
    pool, added = queues.build_lineages(P, st, srcs, rel=float(cfg.get('lin_rel', 0.08)), check=check)
    mlog('lineage pool: %d added from %s; pool now %d lineages on %d puzzles' % (
        added, ','.join(n for n, _ in srcs), len(pool), len({r['k'] for r in pool})))


def cmd_seed_fresh(path):
    """seed-fresh PATH: puzzles whose stored program differs from that (recent public) snapshot become fresh."""
    import queues
    s = load_state(); st = load_store()
    queues.update_fresh(s, st)
    snap = read_program_file(path); t = time.time(); n = 0
    for k, v in st.items():
        if snap.get(k) != v['prog'] and v['len'] >= 20:
            s.setdefault('fresh', {})[k] = t; n += 1
    save_state(s)
    mlog('fresh queue seeded: %d puzzles differ from %s; fresh queue now %d' % (n, os.path.basename(path), len(s['fresh'])))


def cmd_localtasks(secs, n=8, workers=2):
    """Run the runner locally in tasks mode on a small task list (each task capped at 60 s), 2 workers."""
    import queues
    cfg = profile_cfg(load_cfg(), 'tasks')
    s = load_state(); st = load_store(); P = {p.id: p for p in load_puzzles()}
    tasks, progs, lins, fr = queues.build_tasks(cfg, s, st, P, set(), set(), 3600)
    pick, seenq = [], {}
    for t in tasks:   # a few of each arm
        a = '%s@%s' % (t['e'], t['q'])
        if seenq.get(a, 0) < 1 and len(pick) < n:
            seenq[a] = seenq.get(a, 0) + 1; pick.append(dict(t, secs=min(60, t['secs'])))
    build_dataset_dir(st)
    kc = dict(cfg, ids=sorted({t['k'] for t in pick}), budget_s=float(secs), workers=workers, seed=1, tag='local',
              write_every_s=30, bindir=os.path.join(HERE, 'build', 'localbin'), build_jobs=1, mode='tasks', tasks=pick,
              lineages={t['lid']: lins[t['lid']] for t in pick if t.get('lid')},
              programs={t['k']: st[t['k']]['prog'] for t in pick})
    tdir = os.path.join(HERE, 'build', 'localtasks')
    os.makedirs(tdir, exist_ok=True)
    json.dump(kc, open(os.path.join(tdir, 'cfg.json'), 'w'))
    print('tasks', [(t['k'], t['e'], t['q'], t['secs']) for t in pick], flush=True)
    subprocess.run(['nice', '-n', '5', sys.executable, os.path.join(HERE, 'runner.py'), '--config', os.path.join(tdir, 'cfg.json'),
                    '--input', DSDIR, os.path.join(ROOT, 'data'), '--out', tdir], check=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(0)
    if a[0] == 'dataset':
        cmd_dataset(force='--force' in a, quiet_if_same=False)
    elif a[0] == 'poll':
        cmd_poll()
    elif a[0] == 'loop':
        cmd_loop(int(a[a.index('--every') + 1]) if '--every' in a else 300)
    elif a[0] == 'status':
        cmd_status()
    elif a[0] == 'snapshot-leverb':
        cmd_snapshot_leverb()
    elif a[0] == 'localtest':
        cmd_localtest(a[1], a[2])
    elif a[0] == 'localtasks':
        cmd_localtasks(a[1], int(a[2]) if len(a) > 2 else 8)
    elif a[0] == 'lineages':
        cmd_lineages(a[1:])
    elif a[0] == 'seed-fresh':
        cmd_seed_fresh(a[1])
    elif a[0] == 'arms':
        import queues; print(queues.arms_table(load_state()))
    else:
        print(__doc__)
