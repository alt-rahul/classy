"""Round-9 TPU queue (22 Dec): puzzles the slowcool annealer has never run (no harvested pass), below 5 instructions
per target, not on the exclude list; two starts each, as in the P test (r8fresh): the shortest program of the store's
git history that is longer than the record (the record before the last change), and the record itself.
Order: most recently changed record first (freshness, r8fresh NOTES). Read-only on everything but --out.
  python3 research/round16/r9tpu/scripts/build.py --tree X/elf --out FILE.json
X/elf = a `git archive` extract of the teammate branch (store/best.json, kaggle_out*, exclude.json). The record is
the shorter of ours (store/best.json here) and the teammate's; the first start must beat both."""
import collections, csv, glob, json, os, sys, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle')); sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
import common, sc   # noqa: E402
A = sys.argv[1:]
opt = lambda n, d=None: A[A.index(n) + 1] if n in A else d
X, OUT, NOW = opt('--tree'), opt('--out'), time.time()
ours = json.load(open(os.path.join(ROOT, 'store/best.json'))); theirs = json.load(open(os.path.join(X, 'store/best.json')))
ex = json.load(open(os.path.join(X, 'kaggle/slowcool/exclude.json')))
exc = {k for key in ('fleongg_tried', 'fleongg_credited', 'manual') for k in ex.get(key, [])}
P = {p.id: p for p in common.load_puzzles()}
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
npass = collections.Counter()
for tag, s in sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*')))):
    for k in set(s.get('done', []) + s.get('partial', [])): npass[k] += 1
held = set()
for n, sl in (json.load(open(os.path.join(X, 'store/kaggle_state_teammate.json'))).get('slots') or {}).items():
    if sl.get('state') in ('pushed', 'queued', 'running') and 'slowcool' in (sl.get('engines') or []): held |= set(sl.get('ids') or [])
seen, nrev = sc.history()
items, skipped = [], []
for k in sorted(P):
    if k not in ours or k not in theirs or k not in nt: continue
    rec_o, rec_t = ours[k]['len'], theirs[k]['len']; rec = min(rec_o, rec_t)
    recprog = ours[k]['prog'] if rec_o <= rec_t else theirs[k]['prog']
    ipt = rec / nt[k]
    if npass[k] or k in exc or k in held or ipt >= 5 or fam.get(k) == 'tiny': continue
    h = seen.get(k, {})
    longer = sorted((v for v in h.values() if v[0] > max(rec_o, rec_t) and common.check(P[k], v[2]) is None), key=lambda v: (v[0], -v[1]))
    if not longer:
        skipped.append([k, 'no valid history program longer than the record']); continue
    s0 = longer[0]
    rt = min((v[1] for v in h.values() if v[0] == rec), default=None)   # first commit time of a program at the record length
    age = (NOW - rt) / 3600 if rt else 1e9
    if common.check(P[k], recprog) is not None:
        skipped.append([k, 'record program invalid']); continue
    items.append({'k': k, 'group': 'T9 never slowcooled, %s, %.2f per target' % (fam.get(k), ipt), 'fam': fam.get(k), 'rec': rec,
                  'ipt': round(ipt, 2), 'nt': nt[k], 'start_len': s0[0], 'excess': round(s0[0] / rec - 1, 4),
                  'src': 'git:%s %s +%.1f%% (shortest history program above the record) | 2nd: the record %d' % (s0[3], s0[4], 100 * (s0[0] / rec - 1), rec),
                  'why': 'never slowcooled; record age %.0f h' % age, 'rec_age_h': round(age, 1),
                  'start': s0[2], 'starts': [s0[2], recprog]})
items.sort(key=lambda it: (it['rec_age_h'], it['k']))
json.dump({'built_at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'store_total_ours': sum(v['len'] for v in ours.values()),
           'store_total_teammate': sum(v['len'] for v in theirs.values()), 'history_versions': nrev, 'file': 'tpu r9',
           'note': 'research/round16/r9tpu/scripts/build.py: never-slowcooled puzzles below 5 per target, 8 seeds (4 from the record before the last change, 4 from the record), gate off, profile tasks_slowcool_tpu, T 1,200 s',
           'skipped': skipped, 'items': items}, open(OUT, 'w'), indent=1)
c = collections.Counter(it['fam'] for it in items)
print('%d items (%s); %d skipped; record age h: first 100 max %.0f, all median %.0f' % (len(items), dict(c), len(skipped),
      max(it['rec_age_h'] for it in items[:100]), sorted(it['rec_age_h'] for it in items)[len(items) // 2]))
print('first 100 by family:', dict(collections.Counter(it['fam'] for it in items[:100])), 'excess median %.3f' % sorted(it['excess'] for it in items[:100])[50])
