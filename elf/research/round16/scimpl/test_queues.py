#!/usr/bin/env python3
"""Tests for kaggle/queues.py build_slowcool: default behaviour unchanged, skip_first, repeat, and no puzzle in two
slowcool kernels at once across the CPU, GPU and TPU profiles; round 3: the queue files of `sc.py round3` (built here
from our store and the round-1 outputs into the temporary directory), max_passes, fleongg_ok and starts.

Runs against the real queue.json, exclude.json and store/best.json, with queues.ROOT pointed at a temporary directory
(so the harvested kernel outputs are fakes written here) and the Kaggle push replaced by a stub (no API call).
The launches go through fleet.launch, the same path launch_accel and the CPU slots use.
Usage: python3 research/round16/scimpl/test_queues.py
"""
import copy, json, os, random, shutil, subprocess, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
ELF = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
KDIR = os.path.join(ELF, 'kaggle')
sys.path.insert(0, os.path.join(ELF, 'src'))
sys.path.insert(0, KDIR)
import queues, fleet, kapi  # noqa: E402

FAILS = []


def check(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond:
        FAILS.append(msg)


def old_queues():
    """kaggle/queues.py as committed (before this change), as a separate module."""
    src = subprocess.run(['git', '-C', ELF, 'show', 'HEAD:./kaggle/queues.py'], capture_output=True, text=True,
                         check=True).stdout
    m = types.ModuleType('queues_old')
    m.__file__ = os.path.join(KDIR, 'queues.py')
    exec(compile(src, 'queues_old', 'exec'), m.__dict__)
    return m


def profiles():
    out = {}
    for n in ('tasks_slowcool', 'tasks_slowcool_gpu', 'tasks_slowcool_tpu', 'tasks_slowcool_l12', 'tasks_slowcool_l3',
              'tasks_slowcool_l3ctl'):
        out.update(json.load(open(os.path.join(KDIR, 'slowcool', 'profile_%s.json' % n))))
    # sections 2-4 test the TPU profile's options on queue.json (its round-3 queue file is tested in section 6)
    out['tasks_slowcool_tpu49'] = json.loads(json.dumps(out['tasks_slowcool_tpu']))
    out['tasks_slowcool_tpu49']['slowcool'].update(queue_file='kaggle/slowcool/queue.json', per_kernel=49)
    return out


def write_out(root, sub, name, tag, done=(), partial=(), not_started=()):
    d = os.path.join(root, 'store', sub, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'stats.json'), 'w') as f:
        json.dump({'mode': 'tasks', 'tag': tag, 'slowcool': {'done': list(done), 'partial': list(partial),
                                                             'not_started': list(not_started)}}, f)


def slot(state, ids, profile='tasks_slowcool', engines=('slowcool',), arms=None):
    return {'state': state, 'ids': list(ids), 'profile': profile, 'engines': list(engines),
            'arms_planned': arms if arms is not None else {'%s@slowcool' % engines[0]: len(ids)}, 'pushed_at': 0}


def main():
    tmp = tempfile.mkdtemp(prefix='scimpl_q_')
    try:
        run(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('\n%d failed' % len(FAILS) if FAILS else '\nall passed')
    sys.exit(1 if FAILS else 0)


def run(tmp):
    os.makedirs(os.path.join(tmp, 'kaggle', 'slowcool'))
    shutil.copy(os.path.join(KDIR, 'slowcool', 'queue.json'), os.path.join(tmp, 'kaggle', 'slowcool', 'queue.json'))
    excl = json.load(open(os.path.join(KDIR, 'slowcool', 'exclude.json')))
    exf = os.path.join(tmp, 'kaggle', 'slowcool', 'exclude.json')
    json.dump(excl, open(exf, 'w'))
    old = old_queues()
    queues.ROOT = old.ROOT = tmp
    st = fleet.load_store()
    P = {p.id: p for p in fleet.load_puzzles()}
    cfg = {'dataset': 'elf-compute', 'budget_s': 39600, 'workers': 4, 'engines': [], 'profiles': profiles()}
    pc = {n: fleet.profile_cfg(cfg, n) for n in cfg['profiles']}
    big = lambda n, **kw: dict(pc[n], slowcool=dict(pc[n]['slowcool'], per_kernel=10 ** 6, **kw))
    ks = lambda tasks: [t['k'] for t in tasks]
    s0 = {'slots': {}}

    # ---- 1. default options: same tasks as the committed build_slowcool in random states
    queue = [it['k'] for it in json.load(open(os.path.join(tmp, 'kaggle', 'slowcool', 'queue.json')))['items']]
    rng = random.Random(7)
    same = 0
    plain = [('tasks_slowcool', pc['tasks_slowcool']),
             ('per_kernel 49', dict(pc['tasks_slowcool'], slowcool=dict(pc['tasks_slowcool']['slowcool'], per_kernel=49)))]
    for trial in range(40):
        shutil.rmtree(os.path.join(tmp, 'store'), ignore_errors=True)
        for j in range(rng.randrange(0, 6)):
            pick = rng.sample(queue[:150], 12)
            write_out(tmp, 'kaggle_out_' + rng.choice('AB'), 'elf-c0%d_v%d' % (j % 5 + 1, trial * 10 + j), 't%d_%d' % (trial, j),
                      done=pick[:8], partial=pick[8:9], not_started=pick[9:])
        ex = dict(excl, manual=rng.sample(queue[:120], rng.randrange(0, 10)))
        json.dump(ex, open(exf, 'w'))
        s = {'slots': {}}
        for j in range(rng.randrange(0, 5)):
            s['slots']['elf-c0%d' % (j + 1)] = slot(rng.choice(['running', 'queued', 'pushed', 'done']),
                                                   rng.sample(queue[:150], 9))
        for n, p in plain:
            a, b = ks(queues.build_slowcool(p, s, st, P)[0]), ks(old.build_slowcool(p, s, st, P)[0])
            same += a == b
            if a != b:
                print('  differs:', trial, n, a, b)
    check(same == 40 * len(plain), 'without the new options: identical tasks to the committed build_slowcool in %d of %d '
                                   'random states x profiles' % (same, 40 * len(plain)))
    json.dump(excl, open(exf, 'w'))
    shutil.rmtree(os.path.join(tmp, 'store'), ignore_errors=True)

    # ---- 2. skip_first
    E = ks(queues.build_slowcool(big('tasks_slowcool_tpu49'), s0, st, P)[0])
    print('eligible queue items now (no harvested outputs here): %d' % len(E))
    for n in (0, 1, 5, 180, len(E) - 49, len(E) - 10, len(E) + 5):
        p = dict(pc['tasks_slowcool_tpu49'], slowcool=dict(pc['tasks_slowcool_tpu49']['slowcool'], skip_first=n))
        got = ks(queues.build_slowcool(p, s0, st, P)[0])
        check(got == E[n:n + 49], 'skip_first %d: %d items from item %d of the eligible list (strict skip)' % (n, len(got), n))

    # ---- 3. repeat (pass counts from harvested outputs, each kernel counted once by its tag)
    A, B, C, D, F = E[:5]
    write_out(tmp, 'kaggle_out_X', 'elf-c01_v1', 'k1', done=[A, B], partial=[C], not_started=[D])
    write_out(tmp, 'kaggle_out_X', 'elf-c02_v1', 'k2', done=[B])
    write_out(tmp, 'kaggle_out_Y', 'elf-c02_v1', 'k2', done=[B])        # the same kernel output synced twice
    write_out(tmp, 'kaggle_out_X', 'elf-c03_v1', 'k3', done=[F])
    write_out(tmp, 'kaggle_out_X', 'elf-c04_v1', 'k4', done=[F])
    write_out(tmp, 'kaggle_out_X', 'elf-c05_v1', 'k5', done=[F])
    cnt = queues.slowcool_done(count=True)
    check(cnt == {A: 1, B: 2, C: 1, F: 3}, 'slowcool_done(count=True) = passes per puzzle, duplicate output counted once')
    check(set(queues.slowcool_done()) == {A, B, C, F}, 'slowcool_done() unchanged: every passed puzzle')
    for rep, gone in ((None, {A, B, C, F}), (1, {A, B, C, F}), (True, {B, F}), (2, {B, F}), (3, {F}), (4, set())):
        p = big('tasks_slowcool', **({} if rep is None else {'repeat': rep}))
        got = set(ks(queues.build_slowcool(p, s0, st, P)[0]))
        check(got & {A, B, C, D, F} == {A, B, C, D, F} - gone, 'repeat %s: skips %s' % (rep, sorted(gone)))
    p = dict(pc['tasks_slowcool'], slowcool=dict(pc['tasks_slowcool']['slowcool'], repeat=2))
    s1 = {'slots': {'elf-c01': slot('running', [A, C])}}
    got = ks(queues.build_slowcool(p, s1, st, P)[0])
    check(A not in got and C not in got and D in got, 'repeat 2: a puzzle held by a running kernel is still skipped')
    shutil.rmtree(os.path.join(tmp, 'store'), ignore_errors=True)

    # ---- 4. reservation across profiles: one fleet cycle through fleet.launch (accel slots first, as cmd_poll)
    pushed = []

    def push(slug, title, text, datasets=(), competitions=(), kernels=(), gpu=False, tpu=False):
        pushed.append((slug, len(text) // 1024, gpu, tpu))
        return {'versionNumber': 1, 'url': 'stub://' + slug}
    kapi.kernel_push = push
    fleet.mlog = lambda m: print('  fleet:', m[:150])
    cfg0 = cfg
    cfg = copy.deepcopy(cfg); cfg['profiles']['tasks_slowcool_tpu49']['slowcool'].update(skip_first=180)
    cfg['profiles']['tasks_slowcool_gpu']['slowcool']['skip_first'] = 0
    s = {'slots': {}, 'launches': {}, 'fresh': {}}
    plan = [('elf-t01', 'tasks_slowcool_tpu49', 3900), ('elf-g11', 'tasks_slowcool_gpu', 39600)] + \
           [('elf-c0%d' % i, 'tasks_slowcool', 39600) for i in range(1, 6)]
    for sl, prof, bud in plan:
        fleet.launch(cfg, s, sl, st, budget_s=bud, profile=prof)
    ids = {sl: s['slots'][sl]['ids'] for sl, _, _ in plan}
    allids = [k for v in ids.values() for k in v]
    check(len(allids) == len(set(allids)) == 49 + 9 * 6, 'one cycle t01 + g11 + c01..c05: %d puzzles, all distinct'
          % len(allids))
    check(ids['elf-t01'] == sorted(E[180:229]), 'TPU (skip_first 180) holds eligible items 180..228')
    check(ids['elf-g11'] == sorted(E[0:9]) and ids['elf-c01'] == sorted(E[9:18]) and ids['elf-c05'] == sorted(E[45:54]),
          'GPU takes the head, c01..c05 the next 45, in queue order')
    check([x[2:] for x in pushed] == [(False, True), (True, False)] + [(False, False)] * 5,
          'accelerator flags of the pushes: tpu, gpu, then 5 CPU')
    print('  kernel text sizes (KB): %s' % ', '.join('%s %d' % (x[0], x[1]) for x in pushed))
    # second cycle: TPU still queued; c01 harvested (7 done, 1 partial, 1 not started); g11 and c02..c05 running
    c1 = [k for k in E if k in set(ids['elf-c01'])]   # c01's puzzles in queue order
    write_out(tmp, 'kaggle_out_X', 'elf-c01_v2', 'c01_x', done=c1[:7], partial=c1[7:8], not_started=c1[8:])
    s['slots']['elf-c01']['state'] = 'done'
    s['slots']['elf-t01']['state'] = 'queued'
    for x in ('elf-g11', 'elf-c02', 'elf-c03', 'elf-c04', 'elf-c05'):
        s['slots'][x]['state'] = 'running'
    fleet.launch(cfg, s, 'elf-c01', st, budget_s=39600, profile='tasks_slowcool')
    new = s['slots']['elf-c01']['ids']
    others = {k for x, v in ids.items() if x != 'elf-c01' for k in v}
    check(not set(new) & others, 'relaunched c01 shares nothing with the queued TPU, the running GPU and c02..c05')
    check(c1[8] in new and not set(c1[:8]) & set(new), 'relaunched c01 takes back its not-started puzzle, not the passed 8')
    # the TPU relaunch after its harvest keeps away from all running kernels too
    s['slots']['elf-t01']['state'] = 'done'
    write_out(tmp, 'kaggle_out_X', 'elf-t01_v6', 't01_x', done=ids['elf-t01'])
    fleet.launch(cfg, s, 'elf-t01', st, budget_s=3900, profile='tasks_slowcool_tpu49')
    busy = {k for x, sl in s['slots'].items() if x != 'elf-t01' and sl['state'] in ('pushed', 'queued', 'running')
            for k in sl['ids']}
    t2 = s['slots']['elf-t01']['ids']
    check(len(t2) == 49 and not set(t2) & busy and not set(t2) & set(ids['elf-t01']),
          'second TPU kernel: 49 new puzzles, none running elsewhere, none of its first pass')

    # ---- 4b. GPU profile at the quota reset (19 Dec 00:00): round 1 harvested, round 2 running
    shutil.rmtree(os.path.join(tmp, 'store'), ignore_errors=True)
    kout = os.path.join(ELF, 'research', 'round16', 'sccap', 'data', 'kout')
    for fn in sorted(os.listdir(kout)):
        if fn.endswith('__stats.json') and '"slowcool"' in open(os.path.join(kout, fn)).read():
            d = os.path.join(tmp, 'store', 'kaggle_out_T', fn.split('__')[0]); os.makedirs(d)
            shutil.copy(os.path.join(kout, fn), os.path.join(d, 'stats.json'))
    r = subprocess.run(['git', '-C', ELF, 'show', 'origin/claude/teammate-fleet:./store/kaggle_state_teammate.json'],
                       capture_output=True, text=True)
    if r.returncode == 0:
        ts = json.loads(r.stdout)
        r2 = {x: sl for x, sl in ts['slots'].items() if x.startswith('elf-c') and 'slowcool' in (sl.get('engines') or [])}
        s3 = {'slots': {x: dict(sl, state='running') for x, sl in r2.items()}}
        ex_t = subprocess.run(['git', '-C', ELF, 'show', 'origin/claude/teammate-fleet:./kaggle/slowcool/exclude.json'],
                              capture_output=True, text=True).stdout
        json.dump(json.loads(ex_t), open(exf, 'w'))
        qpos = {k: i for i, k in enumerate(queue)}
        g = ks(queues.build_slowcool(pc['tasks_slowcool_gpu'], s3, st, P)[0])
        g0 = ks(queues.build_slowcool(dict(pc['tasks_slowcool_gpu'], slowcool=dict(pc['tasks_slowcool_gpu']['slowcool'],
                                                                                    skip_first=0)), s3, st, P)[0])
        print('  GPU at the reset: without skip_first queue positions %s; with skip_first 6: %s' % (
            [qpos[k] for k in g0], [qpos[k] for k in g]))
        check(len(r2) == 5 and [qpos[k] for k in g0][:6] == list(range(90, 96)) and [qpos[k] for k in g] == list(range(96, 105)),
              'GPU (skip_first 6) passes over queue positions 90-95 and takes 96-104 (round 1 done, round 2 running)')
        json.dump(excl, open(exf, 'w'))
    else:
        print('  (origin/claude/teammate-fleet not fetched: GPU reset test skipped)')
    shutil.rmtree(os.path.join(tmp, 'store'), ignore_errors=True)

    # ---- 5. what counts as a slowcool kernel
    s2 = {'slots': {'x1': slot('running', E[0:3], profile='tasks_other', engines=('slowcool2',)),
                    'x2': slot('queued', E[3:6], profile='tasks_tpu', engines=('tw_live',), arms={'tw_live@conv': 3}),
                    'x3': slot('done', E[6:9]),
                    'x4': slot('push_failed', E[9:12])}}
    got = queues.slowcool_running(s2, 'tasks_slowcool')
    check(got == set(E[0:3]), 'held: a slowcool-queue kernel with another engine name; not held: a non-slowcool kernel, '
                              'a harvested (done) or push_failed slot')

    # ---- 6. round 3: queue files, per-item fields, one fleet cycle with the round-3 slot profiles
    round3(tmp, cfg0, pc, st, P, queue, excl, exf, ks, pushed)


def round3(tmp, cfg, pc, st, P, queue, excl, exf, ks, pushed):
    kout = os.path.join(ELF, 'research', 'round16', 'sccap', 'data', 'kout')
    shutil.rmtree(os.path.join(tmp, 'store'), ignore_errors=True)
    for fn in sorted(os.listdir(kout)):   # round 1 harvested, as the fleet sees it
        if fn.endswith('__stats.json') and '"slowcool"' in open(os.path.join(kout, fn)).read():
            d = os.path.join(tmp, 'store', 'kaggle_out_T', fn.split('__')[0]); os.makedirs(d)
            shutil.copy(os.path.join(kout, fn), os.path.join(d, 'stats.json'))
    # round 2 running on c01-c05 (queue positions 45-89) and g11 on 96-104 (its skip_first 6), as at 02:50 UTC
    qpos = {k: i for i, k in enumerate(queue)}
    elig = [k for k in queue if k not in set(queues.slowcool_done())]
    r2 = {'elf-c0%d' % (i + 1): slot('running', elig[9 * i:9 * i + 9]) for i in range(5)}
    g11 = ks(queues.build_slowcool(pc['tasks_slowcool_gpu'], {'slots': r2}, st, P)[0])
    check([qpos[k] for k in g11] == list(range(96, 105)), 'state: round 2 on positions 45-89, g11 on 96-104')
    state = {'slots': dict(r2, **{'elf-g11': slot('running', g11, profile='tasks_slowcool_gpu')})}
    sf = os.path.join(tmp, 'state.json'); json.dump(state, open(sf, 'w'))
    out = os.path.join(tmp, 'kaggle', 'slowcool')
    r = subprocess.run(['nice', '-n', '10', sys.executable, os.path.join(KDIR, 'slowcool', 'sc.py'), 'round3',
                        '--outputs', kout, '--state', sf, '--out', out], capture_output=True, text=True)
    print('  ' + r.stdout.replace('\n', '\n  ').rstrip())
    check(r.returncode == 0, 'sc.py round3 ran (%s)' % r.stderr[-300:])
    Q = {f: json.load(open(os.path.join(out, 'queue_r3_%s.json' % f)))['items'] for f in ('L12', 'L3', 'L3ctl', 'tpu')}
    plan = json.load(open(os.path.join(ELF, 'research', 'round16', 'scplan', 'data', 'round3_plan.json')))
    l1 = [x['k'] for x in plan if x['group'].startswith('L1')]
    l3 = [x['k'] for x in plan if x['group'].startswith('L3 ')]
    check([it['k'] for it in Q['L12'][:19]] == l1 and len(Q['L12']) == 28
          and all(it['max_passes'] == 2 and len(it['starts']) == 2 for it in Q['L12'][:19])
          and all(it['group'] == 'L2' and it['fleongg_ok'] for it in Q['L12'][19:]),
          'L12 file: the 19 L1 puzzles of the plan (max_passes 2, two starts each), then 9 L2 (fleongg_ok)')
    check(not set(g11) & {it['k'] for v in Q.values() for it in v}, 'puzzles held by g11 are left out (--state)')
    rest = [k for k in l3 if k not in set(g11)]
    check([it['k'] for it in Q['L3']] == rest[:72] and [it['k'] for it in Q['L3ctl']] == rest[72:86]
          and [it['k'] for it in Q['tpu']][:len(rest) - 86] == rest[86:], 'L3 split 72 / 14 / rest in plan order')
    import common
    bad = [(f, it['k']) for f, v in Q.items() for it in v for prog in [it['start']] + it.get('starts', [])
           if common.check(P[it['k']], prog) is not None]
    above = [(f, it['k']) for f, v in Q.items() for it in v if len(it['start']) <= st[it['k']]['len']]
    check(not bad and not above, 'every start valid (common.check), every main start longer than the record')
    ex = json.load(open(exf)); fleo = set(ex['fleongg_tried']) | set(ex['fleongg_credited'])
    check(all(it['k'] in fleo for it in Q['L12'][19:]), 'the L2 puzzles are in the fleongg lists of exclude.json')
    # build_slowcool on the round-3 files: L1 eligible again (round 1 harvested), fleongg_ok, starts passed through
    L12 = ks(queues.build_slowcool(dict(pc['tasks_slowcool_l12']), state, st, P)[0])
    check(L12 == [it['k'] for it in Q['L12'][:14]], 'tasks_slowcool_l12: the first 14 of the L12 file (L1 eligible '
                                                     'for a second pass)')
    p2 = dict(pc['tasks_slowcool_l12'], slowcool=dict(pc['tasks_slowcool_l12']['slowcool'], per_kernel=100))
    t = queues.build_slowcool(p2, state, st, P)[0]
    check([x['k'] for x in t] == [it['k'] for it in Q['L12']] and all(x.get('starts') == it.get('starts') for x, it in
                                                                       zip(t, Q['L12'])),
          'all 28 eligible; the tasks carry the starts of the queue items')
    k2 = Q['L12'][20]['k']
    json.dump(dict(ex, manual=ex.get('manual', []) + [k2]), open(exf, 'w'))
    t = ks(queues.build_slowcool(p2, state, st, P)[0])
    check(k2 not in t and len(t) == 27, 'an L2 puzzle in the manual list is skipped (fleongg_ok does not override it)')
    json.dump(ex, open(exf, 'w'))
    # one fleet cycle: t01 TPU, c01-c02 L12, c03-c04 L3, c05 L3 control (g11 and round 2 harvested meanwhile: still
    # running here, so their puzzles stay held)
    del pushed[:]
    s = {'slots': copy.deepcopy(state['slots']), 'launches': {}, 'fresh': {}}
    for x in r2: s['slots'][x]['state'] = 'done'
    plan3 = [('elf-t01', 'tasks_slowcool_tpu', 3900), ('elf-c01', 'tasks_slowcool_l12', 39600),
             ('elf-c02', 'tasks_slowcool_l12', 39600), ('elf-c03', 'tasks_slowcool_l3', 39600),
             ('elf-c04', 'tasks_slowcool_l3', 39600), ('elf-c05', 'tasks_slowcool_l3ctl', 39600)]
    for sl, prof, bud in plan3:
        fleet.launch(cfg, s, sl, st, budget_s=bud, profile=prof)
    ids = {sl: s['slots'][sl]['ids'] for sl, _, _ in plan3}
    allids = [k for v in ids.values() for k in v] + g11
    want = {'elf-t01': Q['tpu'], 'elf-c01': Q['L12'][:14], 'elf-c02': Q['L12'][14:28], 'elf-c03': Q['L3'][:36],
            'elf-c04': Q['L3'][36:72], 'elf-c05': Q['L3ctl']}
    check(len(allids) == len(set(allids)), 'one cycle: %d puzzles over t01, c01-c05 and g11, all distinct' % len(allids))
    check(all(ids[x] == sorted(it['k'] for it in v) for x, v in want.items()),
          'per slot: t01 the TPU file (%d), c01/c02 14 + 14 of L12, c03/c04 36 + 36 of L3, c05 the 14 of L3ctl' % len(Q['tpu']))
    print('  kernel text sizes (KB): %s' % ', '.join('%s %d' % (x[0], x[1]) for x in pushed))
    check(pushed[0][3] and max(x[1] for x in pushed) < 375, 'TPU push flagged; every kernel text under 375 KB')
    # after the round-3 harvest of c01 (all 14 done) the L1 puzzles do not come back for a third pass
    write_out(tmp, 'kaggle_out_T', 'elf-c01_v20', 'c01_r3', done=ids['elf-c01'])
    s['slots']['elf-c01']['state'] = 'done'
    t = ks(queues.build_slowcool(p2, s, st, P)[0])
    check(not set(t) & set(ids['elf-c01']) and not set(t) & set(ids['elf-c02']), 'after the round-3 harvest of c01: '
          'its puzzles are passed (max_passes reached), c02 still holds its own; %d left' % len(t))


if __name__ == '__main__':
    main()
