"""Never-slowcooled puzzles (no harvested pass), by family and instructions per target; and how many have a start
program in the git history of store/best.json between +5% and +20% above the current record.
  python3 research/round16/r9tpu/scripts/count.py X/elf"""
import collections, csv, glob, json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle')); sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
import common, sc   # noqa: E402
X = sys.argv[1]
st = json.load(open(os.path.join(X, 'store/best.json')))
ex = json.load(open(os.path.join(X, 'kaggle/slowcool/exclude.json')))
exc = {k for key in ('fleongg_tried', 'fleongg_credited', 'manual') for k in ex.get(key, [])}
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
npass = collections.Counter()
for tag, s in sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*')))):
    for k in set(s.get('done', []) + s.get('partial', [])): npass[k] += 1
seen, _ = sc.history()
c = collections.Counter(); cs = collections.Counter()
for k in st:
    if k not in nt: continue
    r = st[k]['len']; b = 'pass%d' % min(npass[k], 3)
    band = 'ipt<3.9' if r / nt[k] < 3.9 else ('ipt<5' if r / nt[k] < 5 else 'ipt>=5')
    key = (b, 'excl' if k in exc else 'ok', fam.get(k, '?'), band)
    c[key] += 1
    if any(1.05 * r <= v[0] <= 1.20 * r for v in seen.get(k, {}).values()): cs[key] += 1
for key in sorted(c): print(key, c[key], 'with start', cs[key])
