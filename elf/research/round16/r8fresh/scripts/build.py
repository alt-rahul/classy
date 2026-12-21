"""P-class test queue (NOTES.md section 4). Read-only on everything but --out.

  python3 research/round16/r8fresh/scripts/build.py --tree X/elf --out research/round16/r8fresh
          [--hours 72] [--np 16] [--nc 4] [--spare 4] [--ipt-max 5.0] [--ctl-age 168] [--revs HEAD,FETCH_HEAD] [--seed 8]

X/elf = a `git archive` extract of the teammate branch (store, fleet state, exclude list, kernel outputs).
P item: the record of X/elf/store/best.json was last lowered by a public source (tag pub*) at most --hours ago,
top cell (not multiplicative; ipt 3.9 or more, or independent), ipt below --ipt-max, 28+ targets or a small
independent one, not held by a kernel, not in exclude.json `manual`, not in queue_r7_rep64.json.
C item (control): the same cell, record made by a public source and not changed for --ctl-age hours or more, never
gained by slowcool, at least one harvested pass without a gain, not in fleongg's lists, ipt inside the range of the
P items. Drawn with random.Random(--seed).
Both: starts = [the record before the last change, the record]; seeds 1-8 run the first, 9-16 the second.
Order: blocks of 5 = one kernel (per_kernel 5): P P C P P; P is dealt freshest-first across the blocks."""
import collections, csv, glob, json, os, random, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle')); sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
import common, sc   # noqa: E402
csv.field_size_limit(10 ** 9)
A = sys.argv[1:]
opt = lambda n, d=None: A[A.index(n) + 1] if n in A else d
X, OUT = opt('--tree'), opt('--out')
HRS, NP, NC, NS = float(opt('--hours', 72)), int(opt('--np', 16)), int(opt('--nc', 4)), int(opt('--spare', 4))
IMAX, CAGE, SEED = float(opt('--ipt-max', 5.0)), float(opt('--ctl-age', 168)), int(opt('--seed', 8))
st = json.load(open(os.path.join(X, 'store/best.json')))
state = json.load(open(os.path.join(X, 'store/kaggle_state_teammate.json')))
ex = json.load(open(os.path.join(X, 'kaggle/slowcool/exclude.json')))
fleo = set(ex.get('fleongg_tried', [])) | set(ex.get('fleongg_credited', [])); manual = set(ex.get('manual', []))
exm = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/exclude.json')))   # verify.py reads the main copy
fleo |= set(exm.get('fleongg_tried', [])) | set(exm.get('fleongg_credited', [])); manual |= set(exm.get('manual', []))
P = {p.id: p for p in common.load_puzzles()}
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
q64 = set(it['k'] for it in json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue_r7_rep64.json')))['items'])
q64 |= set(it['k'] for it in json.load(open(os.path.join(X, 'kaggle/slowcool/queue_r7_rep64.json')))['items'])
held = {}
for n, sl in (state.get('slots') or {}).items():
    if sl.get('state') in ('pushed', 'queued', 'running') and 'slowcool' in (sl.get('engines') or []):
        for k in sl.get('ids') or []: held[k] = n
passes = collections.defaultdict(list)
for tag, s in sorted(sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*')))), key=lambda x: int(x[0].rsplit('_', 1)[1])):
    for k in s.get('done', []) + s.get('partial', []):
        v = dict(s['puzzles'].get(k) or {}); v.update(tag=tag, T=s.get('T')); passes[k].append(v)
npass = {k: len(v) for k, v in passes.items()}
gainp = lambda v: v.get('best') is not None and v.get('record') is not None and v['best'] < v['record']
ngain = lambda k: sum(1 for v in passes[k] if gainp(v))
# ---------------------------------------------------------------- record history with programs (both branches)
revs = {}
for R in opt('--revs', 'HEAD,FETCH_HEAD').split(','):
    for l in subprocess.run(['git', '-C', ROOT, 'log', '--format=%H %ct', R, '--', 'store/best.json'], capture_output=True, text=True, check=True).stdout.split('\n'):
        if l.strip(): revs[l.split()[0]] = int(l.split()[1])
ch = {}   # puzzle -> [[time, commit, len, tag, prog]] at each lowering of the record
for h, t in sorted(revs.items(), key=lambda x: x[1]):
    try: d = json.loads(subprocess.run(['git', '-C', ROOT, 'show', '%s:./store/best.json' % h], capture_output=True, text=True).stdout)
    except ValueError: continue
    for k, v in d.items():
        if isinstance(v, dict) and isinstance(v.get('prog'), list):
            c = ch.setdefault(k, [])
            if not c or len(v['prog']) < c[-1][2]: c.append([t, h[:7], len(v['prog']), v.get('tag', ''), v['prog']])
NOW = float(opt('--now', max(revs.values())))   # ages are taken at the last store version
ok = lambda k, prog: prog is not None and common.check(P[k], prog) is None
rec = lambda k: st[k]['len']
ipt = lambda k: rec(k) / nt[k]
top = lambda k: fam[k] != 'multiplicative' and (ipt(k) >= 3.9 or fam[k] == 'independent')
cell = lambda k: top(k) and ipt(k) < IMAX and (nt[k] >= 28 or fam[k] == 'independent')
skipped = []


def info(k):
    c = ch.get(k) or []
    if len(c) < 2 or c[-1][2] != rec(k): return None
    return dict(age=(NOW - c[-1][0]) / 3600, tag=c[-1][3], prev=c[-2], pub=c[-1][3].startswith('pub'))


def start0(k):
    """The record before the last change; else the shortest valid program of the history above the record."""
    for e in reversed(ch[k][:-1]):
        if e[2] > rec(k) and ok(k, e[4]): return e[4], 'git:%s %s' % (e[1], e[3][:40])
    return None, 'no valid program above the record in the history'


def free(k, group):
    if k in held: skipped.append((k, group, 'held by %s' % held[k])); return False
    if k in manual: skipped.append((k, group, 'manual exclusion')); return False
    if k in q64: skipped.append((k, group, 'in queue_r7_rep64.json')); return False
    return True


def last_desc(k):
    if not passes[k]: return 'no slowcool pass yet'
    v = passes[k][-1]
    a = sorted(x for x in (v.get('a') or {}).values() if x is not None)
    return 'last pass %s T %s %s from %s: best %s, cut seeds %s (against the record %d of today)' % (
        v['tag'].split('_')[0][4:], v['T'], v.get('state'), v.get('starts') or v.get('start'), '-' if v.get('best') is None else '%+d' % (v['best'] - rec(k)),
        ' '.join('%+d' % (x - rec(k)) for x in a), rec(k))


def item(k, group, i):
    s0, src0 = start0(k)
    if s0 is None: skipped.append((k, group, src0)); return None
    r = st[k]['prog']
    if not ok(k, r) or len(s0) <= rec(k): skipped.append((k, group, 'start check')); return None
    it = {'k': k, 'group': group, 'fam': fam[k], 'rec': rec(k), 'ipt': round(ipt(k), 2), 'nt': nt[k], 'start_len': len(s0), 'excess': round(len(s0) / rec(k) - 1, 4),
          'src': '%s +%.1f%% (the record before the last change) | 2nd: the record %d' % (src0, 100 * (len(s0) / rec(k) - 1), rec(k)),
          'why': 'record %d by %s, %.1f h before the store version of %s UTC; %s' % (rec(k), i['tag'][:40], i['age'], time.strftime('%d %b %H:%M', time.gmtime(NOW)), last_desc(k)),
          'rec_age_h': round(i['age'], 1), 'rec_tag': i['tag'], 'npass_before': npass.get(k, 0), 'max_passes': npass.get(k, 0) + 1}
    if k in fleo: it['fleongg_ok'] = True
    it['starts'] = [s0, r]; it['starts_len'] = [len(s0), len(r)]; it['start'] = s0
    return it


inf = {k: info(k) for k in st if k in nt}
pc = sorted((k for k, i in inf.items() if i and i['pub'] and i['age'] <= HRS and cell(k)), key=lambda k: (inf[k]['age'], k))
out_cell = sorted(k for k, i in inf.items() if i and i['pub'] and i['age'] <= HRS and not cell(k))
for k in out_cell: skipped.append((k, 'P', 'outside the test cell: %s %d targets, %.2f per target' % (fam[k], nt[k], ipt(k))))
pit = []
for k in pc:
    if not free(k, 'P'): continue
    it = item(k, 'P record lowered by a public source %s%s' % ('under 24 h ago' if inf[k]['age'] < 24 else '24-%g h ago' % HRS, ', fleongg list' if k in fleo else ''), inf[k])
    if it: pit.append(it)
rng = random.Random(SEED)
plo, phi = min(it['ipt'] for it in pit[:NP]) - 0.005, max(it['ipt'] for it in pit[:NP]) + 0.005   # controls from the ipt range of the P items
cc = sorted(k for k, i in inf.items() if i and i['pub'] and i['age'] >= CAGE and cell(k) and nt[k] >= 28 and plo <= ipt(k) <= phi and k not in fleo and ngain(k) == 0 and npass.get(k, 0) >= 1)
print('control pool: %d puzzles (public record at least %g h old, test cell, 28+ targets, %.2f-%.2f per target as the P items, passed without a gain, not fleongg)' % (len(cc), CAGE, plo, phi))
rng.shuffle(cc); cit = []
for k in cc:
    if len(cit) >= NC: break
    if not free(k, 'C'): continue
    it = item(k, 'C control: converged public record (%d days old), the same two starts' % (inf[k]['age'] // 24), inf[k])
    if it: cit.append(it)
main, spare = pit[:NP], pit[NP:NP + NS]
for it in pit[NP + NS:]: skipped.append((it['k'], 'P', 'candidate beyond the %d + %d taken (age %.1f h)' % (NP, NS, it['rec_age_h'])))
nb = max(1, len(cit)); blocks = [[] for _ in range(nb)]
for j, it in enumerate(main): blocks[j % nb].append(it)
items = []
for b, bl in enumerate(blocks):
    bl = bl[:2] + cit[b:b + 1] + bl[2:]
    for it in bl: it['kernel_block'] = b + 1
    items += bl
for it in spare: it['group'] = 'spare ' + it['group']; it['kernel_block'] = 0
items += spare
head = {'built_at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'store': 'teammate store (git archive)', 'store_total': sum(v['len'] for v in st.values()),
        'store_version_at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(NOW)), 'history_versions': len(revs), 'file': 'p16',
        'note': 'research/round16/r8fresh/scripts/build.py (NOTES.md): P-class test, 16 seeds (8 from the record before the last change, 8 from the record), gate off, profile tasks_slowcool_p16, per_kernel 5; blocks of 5 = P P C P P; the last %d items are spares' % len(spare)}
os.makedirs(OUT, exist_ok=True); fn = os.path.join(OUT, 'queue_r8_p16.json')
with open(fn + '.tmp', 'w') as fh: json.dump(dict(head, items=items, skipped=skipped), fh, separators=(',', ':'))
os.replace(fn + '.tmp', fn)
print('%s: %d items (P %d, control %d, spare %d); fleongg_ok %d; two starts %d; P candidates in the cell %d, outside the cell %d' % (
    os.path.basename(fn), len(items), len(main), len(cit), len(spare), sum(1 for it in items if it.get('fleongg_ok')), sum(1 for it in items if it.get('starts')), len(pc), len(out_cell)))
for i, it in enumerate(items):
    print('  %2d b%d %-62s %s %-5s nt %2d ipt %.2f rec %3d starts %s mp%d age %5.1f h %-26s | %s' % (i, it['kernel_block'], it['group'][:62], it['k'], it['fam'][:5], it['nt'], it['ipt'], it['rec'], it['starts_len'],
          it['max_passes'], it['rec_age_h'], it['rec_tag'][:26], it['why'].split('; ', 1)[1][:110]))
for s in sorted(set(skipped)): print('  skipped %s (%s): %s' % s)
