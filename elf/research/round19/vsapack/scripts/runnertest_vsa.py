#!/usr/bin/env python3
"""End-to-end local test of the vsa package (round 19 vsapack), like research/round18/bigreg/scripts/runnertest.py.
The kernel path as the fleet would run it: profile JSON -> queues.build_tasks (hot_rand + big_rand / mid_rand, the
queues the profile uses) -> kernel config as fleet.launch_tasks / kernel_text builds it -> the repo's kaggle/runner.py
(unchanged) on a flat dataset dir built like fleet.build_dataset_dir (programs.csv + the engine files) -> outputs.
usage: runnertest_vsa.py TAG BUDGET_S TASK_S [stale] [few]
  stale: one big_rand puzzle starts from an old November store program (35 above today's record), to exercise the
         GAIN path, the hot re-queue and improved.csv."""
import csv, json, os, shutil, subprocess, sys, time
ROOT = '/home/user/classy/elf'; B = ROOT + '/research/round19/vsapack'; PK = B + '/package/kaggle'
sys.path.insert(0, ROOT + '/kaggle'); sys.path.insert(0, ROOT + '/src')
import queues
from common import load_puzzles, check
tag, budget, task_s = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); stale = 'stale' in sys.argv[4:]
P = {p.id: p for p in load_puzzles()}
st = json.load(open(ROOT + '/store/best.json'))
if stale:   # scored_0010: controls.json class A old_prog (201, 20 Nov); today's record 166 -> treated as a 200+ record
    C = json.load(open(ROOT + '/research/round19/moves/data/controls.json'))['controls']
    old = [c for c in C if c['puzzle'] == 'scored_0010' and c['cls'] == 'A'][0]['old_prog']
    st['scored_0010'] = {'len': len(old), 'prog': old, 'tag': 'test-stale'}
gcfg = json.load(open(ROOT + '/kaggle/fleet_config.json'))
prof = json.load(open(PK + '/vsa/profile_tasks_vsa.json'))
name = list(prof)[0]
pc = dict(gcfg); pc.update(prof[name]); pc['_profile'] = name          # fleet.profile_cfg
pc['workers'] = 1                                                    # one local process
now = time.time()
s = {'fresh': {'scored_0634': now - 1800, 'scored_0217': now - 3600, 'scored_0036': now - 60 * 3600},   # 0634 < 200, 0036 too old: not taken
     'cov2': {k: 3600.0 for k in st if k != 'scored_0010'}}         # 0010 least covered: first in big_rand
tasks, progs, lins, fresh_used = queues.build_tasks(pc, s, st, P, set(), set(), budget)
print('tasks from build_tasks:', [(t['k'], t['q'], t['e'], t['secs']) for t in tasks])
assert tasks, 'no tasks'
for t in tasks: t['secs'] = task_s
if 'few' in sys.argv[4:]:   # few: only the first 3 tasks, so the runner exhausts the list and cycles with new seeds
    tasks = tasks[:3]; progs = {t['k']: progs[t['k']] for t in tasks}
ids = sorted(progs)
root = B + '/runs/rt_' + tag; shutil.rmtree(root, ignore_errors=True)
ds, outd = root + '/ds', root + '/out'; os.makedirs(ds); os.makedirs(outd)
with open(ds + '/programs.csv', 'w', newline='') as f:                 # fleet.build_dataset_dir: flat files
    w = csv.writer(f); w.writerow(['id', 'program'])
    for k in sorted(st): w.writerow([k, json.dumps(st[k]['prog'], separators=(',', ':'))])
for fn in os.listdir(PK + '/engines/vsa'): shutil.copy(PK + '/engines/vsa/' + fn, ds)
eng = [dict(e) for e in pc['engines']]
for e in eng: e['secs'] = task_s
kc = {'ids': ids, 'budget_s': budget, 'workers': pc.get('workers', 4), 'engines': eng, 'seed': 12345, 'tag': 'rt_' + tag,
      'write_every_s': 30, 'random_engine': pc.get('random_engine', True), 'programs': {k: st[k]['prog'] for k in ids}}
kc.update({'mode': 'tasks', 'tasks': tasks, 'lineages': lins, 'min_task_s': min(float(pc.get('min_task_s', 30)), task_s)})   # local: short tasks
kc.update({'bindir': root + '/bin', 'build_jobs': 1})                # local only: keep the build next to the test
json.dump(kc, open(root + '/cfg.json', 'w'))
t0 = time.time()
with open(root + '/runner.log', 'w') as lf:
    r = subprocess.run(['nice', '-n', '10', sys.executable, ROOT + '/kaggle/runner.py', '--config', root + '/cfg.json',
                        '--input', ds, ROOT + '/data', '--out', outd], stdout=lf, stderr=subprocess.STDOUT,
                       env=dict(os.environ, VSA_BUILD_SERIAL='1'))
print('runner exit', r.returncode, 'after %.0f s' % (time.time() - t0))
log = open(root + '/runner.log').read()
for ln in log.split('\n'):
    if any(x in ln for x in ('built engines', 'compile', 'VSA', 'GAIN', 'tasks ', 'done', 'error', 'Traceback', 'progress')):
        print('  |', ln[:260])
stats = json.load(open(outd + '/stats.json'))
print('stats engines', json.dumps(stats['engines']), 'final', stats['final'], 'cycle', stats['cycle'], 'arms', list(stats['arms']))
rows = list(csv.DictReader(open(outd + '/improved.csv')))
for row in rows:
    prog = json.loads(row['program'])
    print('improved', row['id'], row['base_len'], '->', row['len'], 'check', check(P[row['id']], prog))
bad = [l for l in log.split('\n') if 'Traceback' in l or 'engine error' in l or 'INVALID' in l]
print('PASS' if r.returncode == 0 and stats['final'] and not bad and stats['engines'].get('vsa', {}).get('invalid', 1) == 0
      else 'FAIL', '| problems:', bad[:5])
