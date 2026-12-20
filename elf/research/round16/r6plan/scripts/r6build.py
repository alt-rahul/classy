"""Round-6 slowcool queue files. Read-only on everything but --out.

  python3 research/round16/r6plan/scripts/r6build.py --tree X/elf --out research/round16/r6plan [--prefix queue_r6]
          [--prev kaggle/slowcool/queue_r5] [--open-l6] [--now EPOCH]

X/elf = a `git archive` extract of the teammate branch (store/best.json, store/kaggle_state_teammate.json,
kaggle/slowcool/exclude.json, store/kaggle_out*/*/stats.json). Every rule is taken against the CURRENT record of
X/elf/store/best.json, so the script can be run again on a fresher extract (after the g11 or the c01 / c02 harvest)
and gives the round-6 lists for that state. Item format as r4build.py / `sc.py round3`.

One T 3,600 s list (files L12 and L3ctl, same order) and one T 2,400 s list (file L3); groups in NOTES.md section 3.
--open-l6 puts the 22 large independent 5-5.3 puzzles at the head of the L3ctl file (NOTES rule 10 read literally)."""
import collections, csv, glob, json, os, sys, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle')); sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
import common, sc   # noqa: E402
csv.field_size_limit(10 ** 9)
A = sys.argv[1:]
opt = lambda n, d=None: A[A.index(n) + 1] if n in A else d
X = opt('--tree'); OUT = opt('--out'); PRE = opt('--prefix', 'queue_r6'); NOW = float(opt('--now', time.time()))
LAUNCH = NOW + 3600 * float(opt('--launch-in-h', 9))   # the 24 h rule of L2 is taken at the round-6 launch
PREV = opt('--prev', os.path.join(ROOT, 'kaggle', 'slowcool', 'queue_r5'))
st = json.load(open(os.path.join(X, 'store/best.json')))
state = json.load(open(os.path.join(X, 'store/kaggle_state_teammate.json')))
ex = json.load(open(os.path.join(X, 'kaggle/slowcool/exclude.json')))
fleo = set(ex.get('fleongg_tried', [])) | set(ex.get('fleongg_credited', [])); manual = set(ex.get('manual', []))
P = {p.id: p for p in common.load_puzzles()}
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
plan = json.load(open(os.path.join(ROOT, 'research/round16/scplan/data/round3_plan.json')))
prev = {f: json.load(open('%s_%s.json' % (PREV, f)))['items'] for f in ('L12', 'L3', 'L3ctl', 'tpu')}
qitems = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue.json')))['items']
held = {}
for n, sl in (state.get('slots') or {}).items():
    if sl.get('state') in ('pushed', 'queued', 'running') and 'slowcool' in (sl.get('engines') or []):
        for k in sl.get('ids') or []: held[k] = n
passes = collections.defaultdict(list)   # harvested passes per puzzle, oldest first
for tag, s in sorted(sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*')))), key=lambda x: int(x[0].rsplit('_', 1)[1])):
    for k in s.get('done', []) + s.get('partial', []):
        v = dict(s['puzzles'].get(k) or {}); v.update(tag=tag, T=s.get('T'), done=k in s.get('done', []))
        passes[k].append(v)
npass = {k: len(v) for k, v in passes.items()}
seen, nrev = sc.history()
for k, v in st.items():
    if isinstance(v, dict) and isinstance(v.get('prog'), list):
        seen.setdefault(k, {}).setdefault(sc.phash(v['prog']), [len(v['prog']), 2 ** 31, v['prog'], 'store', v.get('tag', '')])
ok = lambda k, prog: prog is not None and common.check(P[k], prog) is None
book = {}   # (puzzle, length) -> start program used by an earlier queue file
for pre in ('queue_r3', 'queue_r4', 'queue_r5'):
    for f in ('L12', 'L3', 'L3ctl', 'tpu'):
        for it in json.load(open(os.path.join(ROOT, 'kaggle/slowcool/%s_%s.json' % (pre, f))))['items']:
            for p in [it.get('start')] + list(it.get('starts') or []):
                if isinstance(p, list): book.setdefault((it['k'], len(p)), p)
for it in qitems:
    if isinstance(it.get('start'), list): book.setdefault((it['k'], len(it['start'])), it['start'])
rec = lambda k: st[k]['len']
ipt = lambda k: rec(k) / nt[k]
small = lambda k: nt[k] <= 20
top = lambda k: fam[k] != 'multiplicative' and (ipt(k) >= 3.9 or fam[k] == 'independent')   # the T 3,600 s cells
REPM = '--repeat-multi' in sys.argv   # 20 Dec 05:10: repeats after a gain also for multiplicative puzzles (g11 v8 gained on 0879 and 0078 at T 3,600 s)
topr = lambda k: top(k) or (REPM and fam[k] == 'multiplicative')


def find(k, L):
    if (k, L) in book and ok(k, book[(k, L)]): return book[(k, L)], 'earlier queue start'
    cs = sorted((c for c in seen.get(k, {}).values() if c[0] == L and ok(k, c[2])), key=lambda c: c[1])
    return (cs[0][2], 'git:%s %s' % (cs[0][3], cs[0][4][:30])) if cs else (None, 'no valid program of length %d' % L)


def pick_other(k, avoid, prefer='own'):
    """Another lineage (r4build.py): own solver 10-35% above, public 7-16% (oldest), public 16-25%, own 35-60%."""
    cs = [c for c in seen.get(k, {}).values() if c[0] > rec(k) and c[0] != avoid]
    own = [c for c in cs if not c[4].startswith(('pub', 'peer', 'sample'))]; pub = [c for c in cs if c[4].startswith('pub')]
    e = lambda c: c[0] / rec(k) - 1
    order = [(own, 0.10, 0.35, lambda c: c[0]), (pub, 0.07, 0.16, lambda c: (c[1], -c[0])), (pub, 0.16, 0.25, lambda c: c[0]),
             (own, 0.35, 0.60, lambda c: c[0])]
    if prefer == 'pub': order = [order[1], order[0]] + order[2:]
    for lst, lo, hi, sk in order:
        for c in sorted((c for c in lst if lo <= e(c) <= hi), key=sk):
            if ok(k, c[2]): return c[2], 'git:%s %s +%.1f%%' % (c[3], c[4][:30], 100 * e(c))
    return None, 'no other lineage'


def queue_start(k):
    """A start by the rules of sc.py build over the history."""
    cands = [c for c in seen.get(k, {}).values() if c[0] > rec(k) and c[3] != 'store']
    while cands:
        r = sc.pick_start(cands, rec(k))
        if r is None: break
        if ok(k, r[1][2]): return r[1][2], 'git:%s rule %d %s +%.1f%%' % (r[1][3], r[0], r[1][4][:30], 100 * (r[1][0] / rec(k) - 1)), r[0]
        cands = [c for c in cands if c is not r[1]]
    return None, 'no start in the history', None


files = {'L12': [], 'L3': [], 'L3ctl': [], 'tpu': []}
placed = collections.defaultdict(set); skipped = []


def add(fkeys, k, group, start, src, why, starts=None, repeat=False):
    if k in held: return skipped.append((k, group, 'held by %s' % held[k])) or False
    if start is None or not ok(k, start): return skipped.append((k, group, 'start: %s' % src)) or False
    if len(start) <= rec(k): return skipped.append((k, group, 'start %d not above the record %d' % (len(start), rec(k)))) or False
    if k in manual: return skipped.append((k, group, 'manual exclusion')) or False
    if starts and not (len(starts) == 2 and starts[0] == start and all(ok(k, p) and len(p) >= rec(k) for p in starts)): starts = None
    it = {'k': k, 'group': group, 'fam': fam[k], 'rec': rec(k), 'ipt': round(ipt(k), 2), 'start_len': len(start),
          'excess': round(len(start) / rec(k) - 1, 4), 'src': src, 'why': why}
    if repeat: it['max_passes'] = npass.get(k, 0) + 1
    elif npass.get(k): return skipped.append((k, group, 'passed already')) or False
    if k in fleo: it['fleongg_ok'] = True
    if starts: it['starts'] = starts; it['starts_len'] = [len(p) for p in starts]
    it['start'] = start
    done = False
    for f in fkeys:
        if k not in placed[f]: files[f].append(dict(it)); placed[f].add(k); done = True
    return done


def carry(fkeys, items, only=None):
    """Items of the round-5 files, unchanged: skipped by the fleet while held and once passed."""
    for it in items:
        k = it['k']
        if only and not only(it): continue
        if k not in held and npass.get(k, 0) >= it.get('max_passes', 1): continue   # passed: dead
        if not ok(k, it['start']) or len(it['start']) <= rec(k): continue
        for f in fkeys:
            if k not in placed[f]:
                j = dict(it); j['group'] = 'carried ' + it['group'].replace('carried ', ''); files[f].append(j); placed[f].add(k)


# ---------------------------------------------------------------- the last pass of every puzzle against today's record
def conv(v):
    a = sorted(x for x in (v.get('a') or {}).values() if x is not None)
    return [x for x in a if x <= a[0] + 10] if a else []


def last(k):
    """(d, gained, live, desc) of the last harvested pass; d = its best minus today's record; live = the near-miss
    rule of r4plan section 2 against today's record."""
    v = passes[k][-1]
    if not v.get('done') or v.get('best') is None or v.get('state') == 'gated': return None
    a = conv(v); d = v['best'] - rec(k)
    live = len(a) >= 5 and d <= 1 and a[-1] - a[0] >= 2 and max(collections.Counter(a).values()) < 6
    desc = '%s T %s: best %+d, cut seeds %s (against the record %d of today)' % (v['tag'].split('_')[0][4:], v['T'], d, ' '.join('%+d' % (x - rec(k)) for x in sorted(
        x for x in v['a'].values() if x is not None)), rec(k))
    return d, v['best'] < v['record'], live, desc


def repeat(fkeys, group, k):
    """Another pass: seeds 1-4 from the last pass's start, seeds 5-8 from the record (if that pass gained and its
    result is the record) or from another lineage."""
    v = passes[k][-1]; d, gained, live, desc = last(k)
    s0, src0 = find(k, v['start'])
    if gained and d == 0: b, srcb = st[k]['prog'], 'the record %d' % rec(k)
    else: b, srcb = pick_other(k, v['start'], 'pub' if 'b4f0c69' in (v.get('src') or '') else 'own')
    if s0 is None or len(s0) <= rec(k):
        if b is None or len(b) <= rec(k): b, srcb = pick_other(k, v['start'])
        return add(fkeys, k, group, b, srcb, desc, repeat=True)
    if b is not None and len(b) > 1.35 * rec(k): b, srcb = None, 'none within 35%'   # never a far second start
    starts = [s0, b] if b is not None and b != s0 else None
    return add(fkeys, k, group, s0, '%s +%.1f%% | 2nd: %s' % ((v.get('src') or src0).split(' +')[0], 100 * (len(s0) / rec(k) - 1), srcb), desc, starts=starts, repeat=True)


def first(fkeys, group, k, why, own=False, prefer='own'):
    p, src = pick_other(k, None, prefer) if own else (None, '')
    if p is None: p, src, rule = queue_start(k)
    return add(fkeys, k, group, p, src, why)


cand = {k: last(k) for k in passes if k in st and k not in held}
cand = {k: v for k, v in cand.items() if v}
ngain = lambda k: sum(1 for v in passes[k] if v.get('best') is not None and v['best'] < v['record'])
T36 = ['L12', 'L3ctl']
# ---------------------------------------------------------------- the T 3,600 s list (L12 = c01, c02; L3ctl = c05)
if '--open-l6' in A:
    for k in sorted((k for k in st if fam.get(k) == 'independent' and nt.get(k, 0) >= 28 and 5 <= ipt(k) < 5.3 and not npass.get(k) and k not in fleo), key=lambda k: (ipt(k), k)):
        first(['L3ctl'], 'L6 independent 5-5.3', k, 'independent, %d targets, %.2f per target' % (nt[k], ipt(k)))
key = lambda k: (-ngain(k), not small(k), -ipt(k))
# A: gained on two passes or more, last pass gained and its result is still within 1 of the record
for k in sorted((k for k, c in cand.items() if topr(k) and c[1] and c[2] and ngain(k) >= 2), key=key): repeat(T36, 'A repeat, gained twice', k)
# the round-5 third passes (g11): only if g11 did not reach them
carry(T36, prev['L12'], lambda it: it['group'] == 'L1 third pass')
# B: first pass gained (L2, L6), second pass
for k in sorted((k for k, c in cand.items() if topr(k) and c[1] and c[2] and ngain(k) == 1 and npass[k] == 1), key=key): repeat(T36, 'B second pass after a gain', k)
# C: L2, the rest of fleongg's top cell (record older than 24 h), and fleongg's small independent puzzles at 3.9+
for x in [x for x in plan if x['group'].startswith('L2')] + [{'k': k, 'why': 'small independent, in exclude.json'} for k in sorted(st) if k in nt and fam.get(k) == 'independent'
                                                                and small(k) and nt[k] >= 10 and 3.9 <= ipt(k) < 5 and k in fleo]:
    k = x['k']
    if npass.get(k) or k in held or k in placed['L12']: continue
    rt = [c[1] for c in seen.get(k, {}).values() if c[0] <= rec(k) and c[3] != 'store']
    if not rt or LAUNCH - min(rt) < 86400:
        skipped.append((k, 'C L2', 'record %d %s' % (rec(k), 'not in the git history' if not rt else '%.1f h old at the launch' % ((LAUNCH - min(rt)) / 3600)))); continue
    first(T36, 'C L2 rest', k, x['why'], own=True)
# D: gained on the second pass only: third pass
for k in sorted((k for k, c in cand.items() if topr(k) and c[1] and c[2] and ngain(k) == 1 and npass[k] >= 2), key=key): repeat(T36, 'D repeat after a gain', k)
# E: near misses with one pass (paying groups: L2, L6, top cell)
for k in sorted((k for k, c in cand.items() if top(k) and not c[1] and c[2] and npass[k] == 1), key=lambda k: (cand[k][0], not small(k), -ipt(k))): repeat(T36, 'E near miss, second pass', k)
# what c05 holds of the paying groups (N second passes, L2, L6 probes): only if c05 did not reach them
carry(T36, prev['L3ctl'], lambda it: it['k'] in held and top(it['k']) and (it.get('max_passes') or it['group'].replace('carried ', '') == 'L2'))
# S: probes, small independent puzzles without a pass (free ones first, then fleongg's)
sm = [k for k in st if k in nt and fam.get(k) == 'independent' and small(k) and nt[k] >= 8 and ipt(k) >= 3.9 and not npass.get(k) and k not in held]
tried = set(ex.get('fleongg_tried', []))
for k in sorted((k for k in sm if k not in tried), key=lambda k: (k in fleo, ipt(k))):
    first(T36, 'S small independent probe', k, 'probe: independent, %d targets, %.2f per target%s' % (nt[k], ipt(k), ', credited to fleongg' if k in fleo else ''), own=k in fleo)
# F: near misses with two passes or more that did not gain on the last one
for k in sorted((k for k, c in cand.items() if top(k) and not c[1] and c[2] and npass[k] == 2), key=lambda k: (cand[k][0], not small(k), -ipt(k))): repeat(T36, 'F near miss, third pass', k)
for k in sorted((k for k in sm if k in tried), key=ipt):
    first(T36, 'S2 small independent probe, in exclude.json', k, 'probe: independent, %d targets, %.2f per target' % (nt[k], ipt(k)), own=True)
# ---- from here on: filler without evidence, cheapest information first
# G: fleongg's puzzles at 3.9-4.35 (28+ targets), own-solver starts
for k in sorted((k for k in st if k in nt and k in fleo and nt[k] >= 28 and 3.9 <= ipt(k) < 4.35 and fam.get(k) in ('mixed', 'shared') and not npass.get(k)), key=lambda k: -ipt(k)):
    first(T36, 'G fleongg 3.9-4.35', k, 'in exclude.json; %s, %.2f per target' % (fam[k], ipt(k)), own=True, prefer='pub')
# H: last pass ended 2 above today's record with a spread (third passes)
for k in sorted((k for k, c in cand.items() if top(k) and c[0] == 2 and npass[k] == 2 and len(conv(passes[k][-1])) >= 5 and conv(passes[k][-1])[-1] - conv(passes[k][-1])[0] >= 2),
                key=lambda k: (not small(k), -ipt(k))): repeat(T36, 'H ended 2 above, third pass', k)
# ---------------------------------------------------------------- the T 2,400 s list (L3 = c03, c04)
low = lambda k: not top(k)
# M: multiplicative (and L2m) near misses, second pass; the ones g11 / c01 hold come back only if not reached
for k in sorted((k for k, c in cand.items() if fam[k] == 'multiplicative' and c[2] and npass[k] == 1), key=lambda k: (not cand[k][1], cand[k][0], -rec(k))):
    repeat(['L3'], 'M multiplicative near miss, second pass', k)
carry(['L3'], prev['L12'] + prev['L3'], lambda it: it['k'] in held and fam[it['k']] == 'multiplicative' and it.get('max_passes'))
# N5: mixed below 3.9 (L5) near misses of the T 1,200 s pass
for k in sorted((k for k, c in cand.items() if low(k) and fam[k] != 'multiplicative' and c[2] and npass[k] == 1), key=lambda k: (cand[k][0], -ipt(k))):
    repeat(['L3'], 'N5 near miss below 3.9, second pass', k)
# L7h: shared below 3.9 from the 3.9 end (the head of the TPU list, which no CPU kernel has run)
l7 = [it for it in prev['tpu'] if it['group'].replace('carried ', '') == 'L7 shared <3.9' and not npass.get(it['k']) and it['k'] not in held and ipt(it['k']) < 3.9]
l7.sort(key=lambda it: -ipt(it['k']))
NL7 = int(opt('--n-l7', 45))
for it in l7[:NL7]: add(['L3'], it['k'], 'L7h shared 3.5-3.9', it['start'], it['src'], it.get('why', ''))
# ---------------------------------------------------------------- tails: no slot may run dry
for k in [it['k'] for it in files['L3'] if it['group'].startswith(('N5', 'L7h'))]:      # T 3,600 s slots after their own list
    it = next(i for i in files['L3'] if i['k'] == k)
    for f in T36:
        if k not in placed[f]: files[f].append(dict(it)); placed[f].add(k)
if '--open-l6' not in A:   # the large independent 5-5.3 puzzles: fallback only (5 of 5 gated at +7 and more)
    for k in sorted((k for k in st if fam.get(k) == 'independent' and nt.get(k, 0) >= 28 and 5 <= ipt(k) < 5.3 and not npass.get(k) and k not in fleo), key=lambda k: (ipt(k), k)):
        first(T36, 'L6 independent 5-5.3, 28+ targets', k, 'independent, %d targets, %.2f per target' % (nt[k], ipt(k)))
carry(T36, prev['L12'] + prev['L3ctl']); carry(['L3'], prev['L3'])
for f in ('L12', 'L3', 'L3ctl'):
    for it in l7[NL7:]:
        if it['k'] not in placed[f]: add([f], it['k'], 'L7 shared <3.9', it['start'], it['src'], it.get('why', ''))
# TPU: its own L7 list minus the head that the CPU slots take, then the rest of its round-5 file
for it in l7[NL7:]: add(['tpu'], it['k'], 'L7 shared <3.9', it['start'], it['src'], it.get('why', ''))
carry(['tpu'], [it for it in prev['tpu'] if it['k'] not in {i['k'] for i in l7[:NL7]}])
carry(['tpu'], prev['tpu'])
# ---------------------------------------------------------------- write
head = {'built_at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'store': 'teammate store (git archive)',
        'store_total': sum(v['len'] for v in st.values()), 'history_versions': nrev, 'note': 'research/round16/r6plan/scripts/r6build.py (NOTES.md section 3)'}
os.makedirs(OUT, exist_ok=True)
for f, v in files.items():
    fn = os.path.join(OUT, '%s_%s.json' % (PRE, f))
    with open(fn + '.tmp', 'w') as fh: json.dump(dict(head, file=f, items=v, skipped=skipped), fh, separators=(',', ':'))
    os.replace(fn + '.tmp', fn)
    g = collections.OrderedDict()
    for it in v: g[it['group']] = g.get(it['group'], 0) + 1
    print('%s: %d items; %s; two starts %d; max_passes %s; fleongg_ok %d; held now %d' % (
        os.path.basename(fn), len(v), ', '.join('%s %d' % x for x in g.items()), sum(1 for it in v if it.get('starts')),
        dict(collections.Counter(it.get('max_passes', 1) for it in v)), sum(1 for it in v if it.get('fleongg_ok')), sum(1 for it in v if it['k'] in held)))
for f in ('L12', 'L3'):
    print(f)
    for i, it in enumerate(files[f]):
        if not it['group'].startswith(('carried ', 'L7 shared')) or it['k'] in held:
            print('  %3d %-34s %s %s %.2f nt %d rec %d start %s%s%s%s | %s | %s' % (i, it['group'][:34], it['k'], fam[it['k']][:5], ipt(it['k']), nt[it['k']], rec(it['k']), it['start_len'],
                  ' ' + str(it['starts_len']) if it.get('starts') else '', ' mp%d' % it['max_passes'] if it.get('max_passes') else '', ' held:' + held[it['k']][4:] if it['k'] in held else '',
                  it['src'][:58], it['why'][:90]))
for s in sorted(set(skipped)): print('  skipped %s (%s): %s' % s)
