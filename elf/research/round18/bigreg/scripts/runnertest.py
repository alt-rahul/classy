#!/usr/bin/env python3
"""End-to-end test of the patched runner (patch/kaggle/runner.py) with the patched engine sources (engine/), like
kaggle/slowcool/sc.py localtest. usage: runnertest.py TAG PID COOL SEEDS KEEP CUT [cfg_a]"""
import csv, json, os, shutil, subprocess, sys, time
ROOT = '/home/user/classy/elf'; B = ROOT + '/research/round18/bigreg'
tag, pid, cool, seeds, keep, cut = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6])
cfga = sys.argv[7] if len(sys.argv) > 7 else 'big.cfg'
root = B + '/runs/rt_' + tag; shutil.rmtree(root, ignore_errors=True); ds = root + '/ds'; outd = root + '/out'; os.makedirs(ds); os.makedirs(outd)
for f in os.listdir(B + '/engine'):
    p = os.path.join(B + '/engine', f)
    if os.path.isfile(p) and (f.endswith('.h') or f.endswith('.cpp') or f.endswith('.cfg') or f.endswith('.sh') or f == 'LICENSE'): shutil.copy(p, ds)
st = json.load(open(ROOT + '/store/best.json')); prog = st[pid]['prog']
with open(ds + '/programs.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['id', 'program']); w.writerow([pid, json.dumps(prog, separators=(',', ':'))])
e = json.load(open(B + '/patch/profile_tasks_slowcool_big.json'))['tasks_slowcool_big']['engines'][0]
e.update(cool_s_max=cool, cool_s_min=cool, seeds=seeds, keep=keep, cut=cut, cfg_a=cfga, fin_repair_s=10, end_repair_s=30,
         end_margin_s=60, slack_s=10, fin_est_s=15, rep_est_s=10)
per = (seeds * cut * cool + keep * (1 - cut) * cool + seeds * 30)
cfg = {'ids': [pid], 'budget_s': round(per * 1.3 + 300), 'workers': 1, 'engines': [e], 'seed': 1, 'tag': 'rt_' + tag,
       'write_every_s': 30, 'random_engine': True, 'programs': {pid: prog}, 'mode': 'tasks',
       'tasks': [{'k': pid, 'q': 'slowcool', 'e': 'slowcool', 'secs': cool, 'start': prog, 'start_src': 'store'}],
       'lineages': {}, 'min_task_s': 60, 'bindir': root + '/bin', 'build_jobs': 1, 'keep_bindir': True}
json.dump(cfg, open(root + '/cfg.json', 'w'))
t0 = time.time()
with open(root + '/runner.log', 'w') as lf:
    r = subprocess.run(['nice', '-n', '10', sys.executable, B + '/patch/kaggle/runner.py', '--config', root + '/cfg.json', '--input', ds,
                        ROOT + '/data', '--out', outd], stdout=lf, stderr=subprocess.STDOUT)
print('exit', r.returncode, 'after %.0f s' % (time.time() - t0))
s = json.load(open(outd + '/stats.json'))['slowcool']
print(json.dumps({k: v for k, v in s['puzzles'][pid].items()}))
print([x for x in s['runs']])
