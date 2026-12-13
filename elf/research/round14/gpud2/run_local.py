"""Local end-to-end test of the gpud2 fleet profile (round 14). Reads the repo (store, puzzles, state) without writing it.

  python3 research/round14/gpud2/run_local.py plan --tm-cfg TM.json
      merge profile_tasks_gpud2.json into the teammate config, build the task list of a 9 h kernel with the real
      kaggle/queues.build_tasks and check it (queue, engine, class, length band, parity, task length).
  python3 research/round14/gpud2/run_local.py run --tm-cfg TM.json --out DIR [--ntasks 5] [--secs 40] [--budget 240]
          [--build cpu|gpu] [--pad]
      run the real kaggle/runner.py in tasks mode on the first tasks of that list, the way a Kaggle kernel does (dataset
      dir with the engine files and programs.csv, CONFIG with embedded programs). --build cpu swaps the engine's compile
      command for the CPU-oracle build (gpud2_build.sh cpu); --build gpu keeps the profile's command unchanged. --pad
      appends two dead instructions to the first task's start program (a protocol check: the engine must return a
      strictly shorter valid program and the runner must log it as a gain). Afterwards every program in improved.csv is
      re-validated with src/common.check.
"""
import argparse, csv, json, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle'))
from common import load_puzzles, load_store, check  # noqa: E402
import queues  # noqa: E402

PROFILE = os.path.join(HERE, 'profile_tasks_gpud2.json')
ENGDIR = os.path.join(ROOT, 'kaggle', 'engines', 'gpud2')


def profile(tm_cfg):
    cfg = json.load(open(tm_cfg))
    cfg.setdefault('profiles', {}).update(json.load(open(PROFILE)))
    pc = dict(cfg); pc.update(cfg['profiles']['tasks_gpud2']); pc['_profile'] = 'tasks_gpud2'   # as fleet.profile_cfg
    return pc


def plan(pc, budget_s):
    st = load_store(); P = {p.id: p for p in load_puzzles()}
    sp = os.path.join(ROOT, 'store', 'kaggle_state.json')
    s = json.load(open(sp)) if os.path.exists(sp) else {}
    fresh_before = dict(s.get('fresh', {}))
    tasks, progs, lins, fresh_used = queues.build_tasks(pc, s, st, P, set(), set(), budget_s)
    fam = queues.families()
    bad = [t for t in tasks if t['q'] != 'mid_rand' or t['e'] != 'gpud2' or not 150 <= st[t['k']]['len'] < 180
           or queues.pclass(P[t['k']], fam.get(t['k'])) != 'rand']
    nums = [int(t['k'].rsplit('_', 1)[-1]) for t in tasks]
    print('plan: %d tasks (%d puzzles), budget %.1f h, %.0f task-s; queues %s; engines %s; lengths %d..%d; '
          'even/odd puzzle numbers %d/%d; lineages %d; fresh_used %d (fresh queue untouched: %s); off-spec tasks %d' % (
              len(tasks), len({t['k'] for t in tasks}), budget_s / 3600, sum(t['secs'] for t in tasks),
              sorted({t['q'] for t in tasks}), sorted({t['e'] for t in tasks}),
              min(st[t['k']]['len'] for t in tasks), max(st[t['k']]['len'] for t in tasks),
              sum(1 for n in nums if n % 2 == 0), sum(1 for n in nums if n % 2), len(lins), len(fresh_used),
              s.get('fresh', {}) == fresh_before, len(bad)))
    return tasks, st, P


def run(pc, a):
    tasks, st, P = plan(pc, 32400)
    pick = [dict(t, secs=float(a.secs)) for t in tasks[:a.ntasks]]
    out = os.path.abspath(a.out); inp = os.path.join(out, 'input'); res = os.path.join(out, 'out')
    for d in (inp, res, os.path.join(out, 'bin')):   # bin too: the runner keeps an existing bin/src copy
        if os.path.isdir(d): shutil.rmtree(d)
        os.makedirs(d)
    for f in sorted(os.listdir(ENGDIR)):   # the dataset holds the engine files flat, as fleet.engine_files ships them
        shutil.copy(os.path.join(ENGDIR, f), os.path.join(inp, f))
    progs = {t['k']: st[t['k']]['prog'] for t in pick}
    if a.pad:
        k0 = pick[0]['k']; progs[k0] = progs[k0] + [['/', 0, 0, 0], ['+', 0, 0, 0]]
        assert check(P[k0], progs[k0]) is None
        print('padded start program for %s: %d -> %d instructions' % (k0, len(st[k0]['prog']), len(progs[k0])))
    with open(os.path.join(inp, 'programs.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'program'])
        for k, q in progs.items(): w.writerow([k, json.dumps(q, separators=(',', ':'))])
    engines = json.loads(json.dumps(pc['engines']))
    if a.build == 'cpu':
        for e in engines: e['compile'] = ['bash', '{src}/gpud2_build.sh', 'cpu', '{exe}', '{src}']
    kc = {'ids': sorted(progs), 'budget_s': float(a.budget), 'workers': int(pc['workers']), 'engines': engines,
          'seed': 1, 'tag': 'gpud2_local', 'write_every_s': 60, 'random_engine': True, 'programs': progs,
          'mode': 'tasks', 'tasks': pick, 'lineages': {}, 'min_task_s': 30, 'bindir': os.path.join(out, 'bin')}
    json.dump(kc, open(os.path.join(out, 'cfg.json'), 'w'), indent=1)
    print('tasks', [(t['k'], st[t['k']]['len'], t['q'], t['e'], t['secs']) for t in pick], flush=True)
    t0 = time.time()
    with open(os.path.join(out, 'runner.log'), 'w') as lf:
        r = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'kaggle', 'runner.py'), '--config', os.path.join(out, 'cfg.json'),
                            '--input', inp, os.path.join(ROOT, 'data'), '--out', res], stdout=lf, stderr=subprocess.STDOUT)
    print('runner exit %d after %.0f s; log %s' % (r.returncode, time.time() - t0, os.path.join(out, 'runner.log')))
    print(open(os.path.join(out, 'runner.log')).read()[-6000:])
    imp = os.path.join(res, 'improved.csv')
    if os.path.exists(imp):
        rows = list(csv.DictReader(open(imp, newline='')))
        for row in rows:
            q = json.loads(row['program']); err = check(P[row['id']], q)
            print('improved.csv %s: %s -> %s (store %d), common.check: %s' % (
                row['id'], row['base_len'], row['len'], st[row['id']]['len'], 'valid' if err is None else err))
        print('improved.csv rows: %d' % len(rows))
    sp = os.path.join(res, 'stats.json')
    if os.path.exists(sp):
        stt = json.load(open(sp)); print('stats arms', json.dumps(stt.get('arms')), 'gain', stt.get('gain'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['plan', 'run']); ap.add_argument('--tm-cfg', required=True)
    ap.add_argument('--out', default=os.path.join(HERE, 'e2e')); ap.add_argument('--ntasks', type=int, default=5)
    ap.add_argument('--secs', type=float, default=40); ap.add_argument('--budget', type=float, default=240)
    ap.add_argument('--build', choices=['cpu', 'gpu'], default='cpu'); ap.add_argument('--pad', action='store_true')
    a = ap.parse_args()
    pc = profile(a.tm_cfg)
    if a.cmd == 'plan': plan(pc, float(pc['budget_s']))
    else: run(pc, a)
