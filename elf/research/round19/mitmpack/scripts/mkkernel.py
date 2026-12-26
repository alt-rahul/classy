"""Local Kaggle-kernel mimic for the mitmwalk pydriver profile (round 19 mitmpack). Writes nothing outside OUT.

- Builds the kernel CONFIG exactly as the fleet would (fleet.profile_cfg + fleet.kernel_text with our profile merged
  into an in-memory copy of kaggle/fleet_config.json), decodes it, then applies test overrides (ids, budget,
  workers, driver args, repo_root under OUT; repo_root is the only field a real kernel does not get).
- Builds OUT/ds: the flat dataset as fleet.build_dataset_dir would (every file of kaggle/engines/*, elfopt.cpp,
  plus the package's kaggle/engines/mitmwalk, runner.py, programs.csv, NOTICE.md), with its duplicate-name check.
- OUT/comp/puzzles.csv stands for the competition mount.
- Checks fleet.choose_lever_shard on the profile's id list (pointed at the package copy).
usage: python3 -B mkkernel.py OUT --profile mitmwalk_a --ids a,b --budget S --workers N
       [--arg --dmax=3 ...] [--plant ID=PROGJSON ...] [--write-every 60]
"""
import argparse, base64, csv, json, os, shutil, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.abspath(os.path.join(HERE, '..'))
ROOT = os.path.abspath(os.path.join(PACK, '..', '..', '..'))
PKG = os.path.join(PACK, 'package', 'kaggle', 'engines', 'mitmwalk')
sys.path.insert(0, os.path.join(ROOT, 'kaggle'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import fleet  # noqa: E402  (no side effects at import; nothing here calls Kaggle)
import common  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('--profile', default='mitmwalk_a')
ap.add_argument('--ids', required=True)
ap.add_argument('--budget', type=float, required=True)
ap.add_argument('--workers', type=int, default=2)
ap.add_argument('--arg', action='append', default=[], help='driver flag override, e.g. --arg=--dmax=3')
ap.add_argument('--plant', action='append', default=[], help='ID=program.json: start this puzzle from that program')
ap.add_argument('--write-every', type=float, default=60)
a = ap.parse_args()
out = os.path.abspath(a.out)
os.makedirs(out, exist_ok=True)

prof = json.load(open(os.path.join(PACK, 'profile_mitmwalk.json')))['profiles']
cfg = fleet.load_cfg()
cfg.setdefault('profiles', {}).update(prof)
pc = fleet.profile_cfg(cfg, a.profile)

# --- the fleet's shard choice on the profile's own id list (package copy of the file)
pc_chk = dict(pc)
pc_chk['id_lists'] = [os.path.relpath(os.path.join(PKG, os.path.basename(f)), ROOT) for f in pc['id_lists']]
st = common.load_store()
shard = fleet.choose_lever_shard(pc_chk, {'lever_done': {}}, st, int(pc['puzzles_per_kernel']), set())
want = [x for x in open(os.path.join(PKG, os.path.basename(pc['id_lists'][0]))).read().strip().split(',') if x]
print('choose_lever_shard: %d ids, same set as the list: %s' % (len(shard), sorted(shard) == sorted(want)))
assert sorted(shard) == sorted(want)

# --- start programs (current store, or planted older programs)
st = json.loads(json.dumps(st))
for pl in a.plant:
    k, f = pl.split('=', 1)
    prog = json.load(open(f))
    if isinstance(prog, dict):
        prog = prog[k]['prog'] if k in prog else prog['prog']
    P = {p.id: p for p in common.load_puzzles()}
    assert common.check(P[k], prog) is None, 'planted program invalid'
    print('planted %s: %d instructions (store record %d)' % (k, len(prog), st[k]['len']))
    st[k] = {'len': len(prog), 'prog': prog, 'tag': 'planted'}

ids = a.ids.split(',')
text = fleet.kernel_text(pc, ids, st, 'mwtest', 12345)
head = text.split('\n"""Elf compute runner')[0]
ns = {}
exec(head, ns)   # our own generated header: CONFIG = json.loads(zlib.decompress(b64decode(...)))
C = ns['CONFIG']
assert C['mode'] == 'pydriver' and C['tree'] == pc['tree'] and C['driver']['args'] == pc['driver']['args']
C['budget_s'] = a.budget
C['workers'] = a.workers
C['write_every_s'] = a.write_every
C['repo_root'] = os.path.join(out, 'elfrepo')
args = list(C['driver']['args'])
for ov in a.arg:
    flag, val = ov.split('=', 1)
    if flag in args:
        args[args.index(flag) + 1] = val
    else:
        args += [flag, val]
C['driver']['args'] = args
json.dump(C, open(os.path.join(out, 'config.json'), 'w'), indent=1)
print('config: ids %s budget %s workers %s driver args %s' % (C['ids'], C['budget_s'], C['workers'], ' '.join(args)))

# --- flat dataset mimic (fleet.build_dataset_dir naming, with the package added as kaggle/engines/mitmwalk)
ds = os.path.join(out, 'ds')
if os.path.isdir(ds):
    shutil.rmtree(ds)
os.makedirs(ds)
files = fleet.engine_files() + sorted(fleet.glob_files(PKG))
names = set()
for p in files:
    b = os.path.basename(p)
    if b in names:
        raise SystemExit('duplicate engine file name ' + b)
    names.add(b)
    shutil.copy(p, os.path.join(ds, 'NOTICE_wj.md' if b == 'NOTICE.md' else b))
extra = {'programs.csv', 'runner.py', 'lineage_pool.jsonl', 'fresh_queue.json', 'variants.csv', 'NOTICE.md', 'NOTICE_wj.md'}
clash = sorted(set(os.path.basename(p) for p in fleet.glob_files(PKG)) & (extra | (names - set(os.path.basename(p) for p in fleet.glob_files(PKG)))))
assert not clash, clash
shutil.copy(os.path.join(ROOT, 'kaggle', 'runner.py'), os.path.join(ds, 'runner.py'))
with open(os.path.join(ds, 'programs.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['id', 'program'])
    for p in common.load_puzzles():
        w.writerow([p.id, json.dumps(st[p.id]['prog'], separators=(',', ':'))])
shutil.copy(os.path.join(ROOT, 'kaggle', 'engines', 'NOTICE_engines.md'), os.path.join(ds, 'NOTICE.md'))
comp = os.path.join(out, 'comp')
os.makedirs(comp, exist_ok=True)
shutil.copy(os.path.join(ROOT, 'data', 'puzzles.csv'), os.path.join(comp, 'puzzles.csv'))
for b in C['tree']:
    assert os.path.exists(os.path.join(ds, b)), b
print('dataset mimic: %d engine files, no duplicate names; package files %s' % (
    len(names), sorted(os.path.basename(p) for p in fleet.glob_files(PKG))))
print('run: cd %s && nice -n 10 python3 %s --config %s --input %s %s --out %s' % (
    out, os.path.join(ds, 'runner.py'), os.path.join(out, 'config.json'), ds, comp, os.path.join(out, 'kout')))
