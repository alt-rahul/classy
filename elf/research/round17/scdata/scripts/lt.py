"""Local slowcool run, all files under research/round17/scdata/runs/ (a copy of sc.py cmd_localtest's set-up).
python3 scripts/lt.py NAME COOL SEEDS SEED ID:COMMIT ...   - start = record = the store program of ID at git COMMIT;
all seeds start from it; no resume (resume_above -99), no reheat. Prints the cut values minus the record."""
import sys, os, json, csv, subprocess, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..')); KDIR = os.path.join(ROOT, 'kaggle')
name, cool, seeds, seed = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
root = os.path.join(H, '..', 'runs', name); ds = os.path.join(root, 'ds'); outd = os.path.join(root, 'out')
os.makedirs(ds); os.makedirs(outd)
edir = os.path.join(KDIR, 'engines', 'slowcool')
for f in os.listdir(edir):
    if os.path.isfile(os.path.join(edir, f)):
        with open(os.path.join(edir, f), 'rb') as a, open(os.path.join(ds, f), 'wb') as b: b.write(a.read())
base = {}
for a in sys.argv[5:]:
    k, c = a.split(':')
    d = json.loads(subprocess.run(['git', '-C', os.path.dirname(ROOT), 'show', '%s:elf/store/best.json' % c], capture_output=True, text=True, check=True).stdout)
    base[k] = d[k]['prog']
ids = list(base)
with open(os.path.join(ds, 'programs.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['id', 'program'])
    for k, prog in base.items(): w.writerow([k, json.dumps(prog, separators=(',', ':'))])
pn = 'tasks_slowcool_p8b'
e = dict(json.load(open(os.path.join(KDIR, 'slowcool', 'profile_%s.json' % pn)))[pn]['engines'][0], cool_s_max=cool, cool_s_min=cool, fin_repair_s=10,
         end_repair_s=30, end_margin_s=60, reheat_s=0, reheat_lo=1, reheat_hi=0, slack_s=10, fin_est_s=15, rep_est_s=10, seeds=seeds, keep=1, resume_above=-99,
         seeds_first=None, gate_above=None)
workers = 4
per = (seeds * e['cut'] * cool + seeds * 40) / workers
budget = round(len(ids) * (seeds * cool + seeds * 60) / workers * 1.5 + 900)   # generous: the planner counts a full pass per puzzle
tasks = [{'k': k, 'q': 'slowcool', 'e': 'slowcool', 'secs': cool, 'start': base[k], 'start_src': 'record at launch', 'starts': [base[k], base[k]]} for k in ids]
cfg = {'ids': ids, 'budget_s': budget, 'workers': workers, 'engines': [e], 'seed': seed, 'tag': 'local_' + name, 'write_every_s': 30, 'random_engine': True,
       'programs': base, 'mode': 'tasks', 'tasks': tasks, 'lineages': {}, 'min_task_s': 60, 'bindir': os.path.join(root, 'bin'), 'build_jobs': 1, 'keep_bindir': True}
json.dump(cfg, open(os.path.join(root, 'cfg.json'), 'w'))
t0 = time.time()
with open(os.path.join(root, 'runner.log'), 'w') as lf:
    r = subprocess.run(['nice', '-n', '10', sys.executable, os.path.join(KDIR, 'runner.py'), '--config', os.path.join(root, 'cfg.json'), '--input', ds, os.path.join(ROOT, 'data'), '--out', outd],
                       stdout=lf, stderr=subprocess.STDOUT)
s = json.load(open(os.path.join(outd, 'stats.json')))['slowcool']
cpu = sum(x[3] for x in s['runs'])
print('%s: T %g s, exit %d, wall %.0f s, engine CPU %.0f s (%.2f h)' % (name, cool, r.returncode, time.time() - t0, cpu, cpu / 3600), flush=True)
for k, v in s['puzzles'].items():
    a = sorted(x - v['record'] for x in v['a'].values() if x is not None)
    adds = [x[4] for x in s['runs'] if x[0] == k and x[1] == 'A']
    print('  %s state %s record %d start %s cut values minus record: %s | below %d of %d | runs %s' % (k, v.get('state'), v['record'], v.get('starts') or v.get('start'), ' '.join('%+d' % x for x in a), sum(x < 0 for x in a), len(a), [x[3:] for x in s['runs'] if x[0] == k][:2]), flush=True)
