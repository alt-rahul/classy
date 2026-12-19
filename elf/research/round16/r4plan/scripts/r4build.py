"""Round-4 (and later) slowcool queue files. Read-only on everything but --out.

  python3 research/round16/r4plan/scripts/r4build.py --tree X/elf --out research/round16/r4plan [--prefix queue_r4]
          [--prev kaggle/slowcool/queue_r3] [--ctl-to-l3] [--now EPOCH] [--no-second-pass] [--starts both|first|second] [--no-far]
          [--n-probe 6] [--n-ctl 7] [--n-shared-cpu 60]

X/elf = a `git archive` extract of the teammate branch with store/best.json, store/kaggle_state_teammate.json,
kaggle/slowcool/exclude.json and store/kaggle_out*/*/stats.json. Items have the format of `sc.py round3`
(k, start, src, max_passes, fleongg_ok, starts, plus group / rec / why for the reader). Every start is checked with
common.check and is longer than the record (a second start may equal the record, as in the round-3 files).
The files are supersets of the previous round's files (--prev, default kaggle/slowcool/queue_r3_*.json): a puzzle the
previous round did not reach is still at the head; passed and held puzzles are skipped by queues.build_slowcool.
Groups: see ../NOTES.md section 3."""
import collections, csv, glob, json, os, sys, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle')); sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
import common, sc   # noqa: E402
csv.field_size_limit(10 ** 9)
A = sys.argv[1:]
opt = lambda n, d=None: A[A.index(n) + 1] if n in A else d
X = opt('--tree'); OUT = opt('--out'); PRE = opt('--prefix', 'queue_r4'); NOW = float(opt('--now', time.time()))
PREV = opt('--prev', os.path.join(ROOT, 'kaggle', 'slowcool', 'queue_r3'))
CTL3 = '--ctl-to-l3' in A   # round 4: what the round-3 control kernel did not reach goes to the T 1,200 s file
STARTS = opt('--starts', 'both')   # second passes: both starts (seeds 1-4 / 5-8), or only the first / the second
NSH = int(opt('--n-shared-cpu', 60)); NPROBE = int(opt('--n-probe', 6))
st = json.load(open(os.path.join(X, 'store/best.json')))
state = json.load(open(os.path.join(X, 'store/kaggle_state_teammate.json')))
ex = json.load(open(os.path.join(X, 'kaggle/slowcool/exclude.json')))
tried, cred, manual = set(ex.get('fleongg_tried', [])), set(ex.get('fleongg_credited', [])), set(ex.get('manual', []))
P = {p.id: p for p in common.load_puzzles()}
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
qitems = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue.json')))['items']
q = {it['k']: it for it in qitems}; qpos = {it['k']: i for i, it in enumerate(qitems)}
plan = json.load(open(os.path.join(ROOT, 'research/round16/scplan/data/round3_plan.json')))
prev = {}
for f in ('L12', 'L3', 'L3ctl', 'tpu'):
    try: prev[f] = json.load(open('%s_%s.json' % (PREV, f)))['items']
    except OSError: prev[f] = []
held = {}
for n, sl in (state.get('slots') or {}).items():
    if sl.get('state') in ('pushed', 'queued', 'running') and 'slowcool' in (sl.get('engines') or []):
        for k in sl.get('ids') or []: held[k] = n
outs = sc.kernel_outputs(sorted(glob.glob(os.path.join(X, 'store/kaggle_out*'))))
npass, fin = collections.Counter(), {}
for tag, s in outs:
    for k in s.get('done', []) + s.get('partial', []): npass[k] += 1
    for k in s.get('done', []):
        if s['puzzles'].get(k): fin.setdefault(k, []).append((tag, s['puzzles'][k], s.get('T')))
seen, nrev = sc.history()
for k, v in st.items():
    if isinstance(v, dict) and isinstance(v.get('prog'), list):
        seen.setdefault(k, {}).setdefault(sc.phash(v['prog']), [len(v['prog']), 2 ** 31, v['prog'], 'store', v.get('tag', '')])
ok = lambda k, prog: prog is not None and common.check(P[k], prog) is None
book = {}   # (puzzle, length) -> start program used by an earlier queue file
for it in qitems + [it for v in prev.values() for it in v]:
    for p in [it.get('start')] + list(it.get('starts') or []):
        if isinstance(p, list): book.setdefault((it['k'], len(p)), p)
ipt = lambda k: st[k]['len'] / nt[k]


def find(k, L, commit=None, tag=None):
    if (k, L) in book and ok(k, book[(k, L)]): return book[(k, L)], 'earlier queue start'
    cs = [c for c in seen.get(k, {}).values() if c[0] == L and ok(k, c[2])]
    cs.sort(key=lambda c: (commit is None or c[3] != commit, tag is None or c[4] != tag, c[1]))
    return (cs[0][2], 'git:%s %s' % (cs[0][3], cs[0][4][:30])) if cs else (None, 'no valid program of length %d' % L)


def pick_other(k, avoid, prefer='own'):
    """Another lineage (as scplan/scripts/plan.py): own solver 10-35% above, public 7-16% (oldest), public 16-25%,
    own 35-60%; never the length `avoid`."""
    rec, cs = st[k]['len'], [c for c in seen.get(k, {}).values() if c[0] > st[k]['len'] and c[0] != avoid]
    own = [c for c in cs if not c[4].startswith(('pub', 'peer', 'sample'))]; pub = [c for c in cs if c[4].startswith('pub')]
    e = lambda c: c[0] / rec - 1
    order = [(own, 0.10, 0.35, lambda c: c[0]), (pub, 0.07, 0.16, lambda c: (c[1], -c[0])), (pub, 0.16, 0.25, lambda c: c[0]),
             (own, 0.35, 0.60, lambda c: c[0])]
    if prefer == 'pub': order = [order[1], order[0]] + order[2:]
    for lst, lo, hi, sk in order:
        for c in sorted((c for c in lst if lo <= e(c) <= hi), key=sk):
            if ok(k, c[2]): return c[2], 'git:%s %s +%.1f%%' % (c[3], c[4][:30], 100 * e(c))
    return None, 'no other lineage'


def queue_start(k):
    """A start by the rules of sc.py build over the history (for puzzles that are not in queue.json)."""
    rec = st[k]['len']
    cands = [c for c in seen.get(k, {}).values() if c[0] > rec and c[3] != 'store']
    while cands:
        r = sc.pick_start(cands, rec)
        if r is None: break
        if ok(k, r[1][2]): return r[1][2], 'git:%s rule %d %s +%.1f%%' % (r[1][3], r[0], r[1][4][:30], 100 * (r[1][0] / rec - 1)), r[0]
        cands = [c for c in cands if c is not r[1]]
    return None, 'no start in the history', None


files = {'L12': [], 'L3': [], 'L3ctl': [], 'tpu': []}
skipped = []
placed = collections.defaultdict(set)


def add(fkeys, k, group, start, src, why, starts=None, fleo=False, second=False):
    rec = st[k]['len']
    if start is None or not ok(k, start): return skipped.append((k, group, 'start: %s' % src)) or False
    if len(start) <= rec: return skipped.append((k, group, 'start %d not above the record %d' % (len(start), rec))) or False
    if k in (manual if fleo else (tried | cred | manual)): return skipped.append((k, group, 'in exclude.json')) or False
    if starts and not all(ok(k, p) and len(p) >= rec for p in starts): starts = None
    it = {'k': k, 'group': group, 'fam': fam[k], 'rec': rec, 'ipt': round(ipt(k), 2), 'start_len': len(start),
          'excess': round(len(start) / rec - 1, 4), 'src': src, 'why': why}
    if second: it['max_passes'] = npass[k] + 1
    elif npass[k]: return skipped.append((k, group, 'passed already')) or False
    if fleo: it['fleongg_ok'] = True
    if starts: it['starts'] = starts; it['starts_len'] = [len(p) for p in starts]
    it['start'] = start
    done = False
    for f in fkeys:
        if second and k in placed[f] and any(j['k'] == k and j['group'].startswith('carried ') and not j.get('max_passes') for j in files[f]):
            files[f][:] = [j for j in files[f] if j['k'] != k]; placed[f].discard(k)   # never two items of one puzzle in a file
        if k not in placed[f]: files[f].append(dict(it)); placed[f].add(k); done = True
    return done


def carry(f, src_files):
    """Items of the previous round's files, unchanged (they are skipped while held and once passed)."""
    for sf in src_files:
        for it in prev[sf]:
            k = it['k']
            if not ok(k, it['start']) or len(it['start']) <= st[k]['len']:
                skipped.append((k, 'carried ' + it['group'], 'start %d not above the record %d' % (len(it['start']), st[k]['len']))); continue
            if k in placed[f] or (k not in held and npass[k] >= it.get('max_passes', 1)): continue   # passed: dead
            j = dict(it); j['group'] = 'carried ' + it['group'].replace('carried ', ''); files[f].append(j); placed[f].add(k)


# ---------------------------------------------------------------- near misses (second pass)
def conv(v):
    a = sorted(x for x in v['a'].values() if x is not None)
    return [x for x in a if x <= a[0] + 10] if a else []   # seeds that never converged (far starts) are not a spread


def near_miss(k, v):
    """best at most 1 above the record of the pass; converged cut values spread by 2+; fewer than 6 of them equal."""
    a = conv(v)
    if len(a) < 5 or v.get('best') is None: return False
    return v['best'] - v['record'] <= 1 and a[-1] - a[0] >= 2 and max(collections.Counter(a).values()) < 6


carried = {it['k'] for v in prev.values() for it in v if it.get('max_passes', 1) >= 2} | set(held)   # a second pass is queued or running
allprev = {it['k'] for v in prev.values() for it in v}
nm, l4 = [], []
for k, passes in sorted(fin.items()):
    if npass[k] != 1 or k in carried or k not in st: continue
    tag, v, T = passes[0]
    a = conv(v); d = v['best'] - v['record']
    desc = '%s T %s: best %+d, cut seeds %s' % (tag.split('_')[0][4:] if tag.startswith('elf-') else tag[:12], T, d,
                                                 ' '.join('%+d' % (x - v['record']) for x in sorted(x for x in v['a'].values() if x is not None)))
    if near_miss(k, v): nm.append((k, v, desc))
    elif (ipt(k) >= 4.35 or fam[k] == 'independent') and 2 <= d <= 4 and len(a) >= 5 and a[-1] - a[0] >= 2: l4.append((k, v, desc))


def second_pass(fkeys, group, k, v, desc):
    s0, src0 = find(k, v['start'])
    gained = v['best'] < v['record'] and st[k]['len'] == v['best']
    if gained: b, srcb = st[k]['prog'], 'result %d' % v['best']
    else: b, srcb = pick_other(k, v['start'], 'pub' if 'b4f0c69' in (v.get('src') or '') else 'own')
    if s0 is None or len(s0) <= st[k]['len']:   # the pass's start is gone or no longer above the record
        if b is None or len(b) <= st[k]['len']: b, srcb = pick_other(k, v['start'])
        return add(fkeys, k, group, b, srcb, desc, second=True)
    starts = [s0, b] if b is not None and b != s0 else None
    if STARTS == 'first': starts = None
    if STARTS == 'second' and starts and len(b) > st[k]['len']: return add(fkeys, k, group, b, srcb, desc, second=True)
    return add(fkeys, k, group, s0, '%s +%.1f%% | 2nd: %s' % (v.get('src', src0).split(' +')[0], 100 * (len(s0) / st[k]['len'] - 1), srcb),
               desc, starts=starts, second=True)


short = lambda k: ipt(k) < 3.9   # below 3.9 per target: the T 1,200 s files
# ---------------------------------------------------------------- L12 (T 3,600 s): c01, c02 (and g11)
carry('L12', ['L12'])
if '--no-second-pass' not in A:
    key = lambda x: (x[1]['best'] - x[1]['record'] > 0, not (ipt(x[0]) >= 4.35 or fam[x[0]] == 'independent'), x[1]['best'] - x[1]['record'], -st[x[0]]['len'])
    for k, v, desc in sorted(nm, key=key):
        if not short(k): second_pass(['L12'], 'N second pass', k, v, desc)
l2 = sorted((x for x in plan if x['group'].startswith('L2')), key=lambda x: not x['why'].startswith('tried'))
for x in l2:
    k = x['k']
    if k in allprev: continue
    rt = [c[1] for c in seen.get(k, {}).values() if c[0] <= st[k]['len'] and c[3] != 'store']
    if not rt or NOW - min(rt) < 86400:
        skipped.append((k, 'L2', 'record %d %s' % (st[k]['len'], 'not in the git history' if not rt else 'from %.1f h ago' % ((NOW - min(rt)) / 3600)))); continue
    s0 = x['start']; p, src = find(k, s0['len'], s0.get('commit'), s0.get('tag')) if s0 else (None, 'no start in the plan')
    if p is None or len(p) <= st[k]['len']: p, src = pick_other(k, None)
    add(['L12'], k, 'L2', p, '%s own +%.1f%%' % (src, 100 * (len(p) / st[k]['len'] - 1)) if p else src, x['why'], fleo=True)
# ---------------------------------------------------------------- L3ctl (T 3,600 s): c05. Independent probe first.
carry('L3ctl', [] if CTL3 else ['L3ctl'])
ind = [k for k in st if fam.get(k) == 'independent' and nt[k] >= 10 and 5 <= ipt(k) < 5.3 and not npass[k] and k not in held]
for k in sorted(ind, key=lambda k: (ipt(k), k)):
    p, src, rule = queue_start(k)
    if rule in (4, 5): skipped.append((k, 'L6', 'only a far or a too close start (%s)' % src)); continue
    if sum(1 for it in files['L3ctl'] if it['group'].startswith('L6')) >= NPROBE: break
    add(['L3ctl'], k, 'L6 independent 5-5.3', p, src, 'probe: independent, %d targets, %.2f per target' % (nt[k], ipt(k)))
if '--no-second-pass' not in A:
    for k, v, desc in sorted(l4, key=lambda x: (x[1]['best'] - x[1]['record'], -ipt(x[0]))):
        p, src = pick_other(k, v['start'], 'pub' if 'b4f0c69' in (v.get('src') or '') else 'own')
        if p is None: p, src = find(k, v['start'])
        for f in (['L12'] if not short(k) else ['L3']):
            add([f], k, 'L4 second pass, other lineage', p, src, desc, second=True)
for f in ('L3ctl',):   # tail: whatever the L12 kernels did not take
    for it in files['L12']:
        if it['k'] not in placed[f] and not it['group'].startswith('carried '): files[f].append(dict(it)); placed[f].add(it['k'])
grp = lambda g: [it for it in prev['tpu'] + prev['L3'] if it['group'].replace('carried ', '') == g]
for it in reversed([it for it in grp('L3 rest') if len(it['start']) <= 1.35 * st[it['k']]['len']]):
    add(['L3ctl'], it['k'], 'L3 rest', it['start'], it['src'], it.get('why', ''))   # the control goes on, close starts only, from the end
# ---------------------------------------------------------------- L3 (T 1,200 s): c03, c04; and the TPU
if '--no-second-pass' not in A:   # near misses below 3.9 per target (round-3 first passes, from round 5 on): first
    for k, v, desc in sorted(nm, key=lambda x: (x[1]['best'] - x[1]['record'], -st[x[0]]['len'])):
        if short(k): second_pass(['L3', 'tpu'], 'N second pass', k, v, desc)
carry('L3', ['L3', 'L3ctl'] if CTL3 else ['L3'])
def fresh(fkeys, items, group=None):
    for it in items:
        k = it['k']
        add(fkeys, k, group or it['group'], it['start'], it['src'], it.get('why', ''))
NCTL = int(opt('--n-ctl', 7))   # the last NCTL close-start puzzles of the L3 rest are the control kernel's
close = lambda it: len(it['start']) <= 1.35 * st[it['k']]['len']   # far starts (0 in 9 passes in round 2) go last
l3r = [it for it in grp('L3 rest') if close(it)]; l3far = [it for it in grp('L3 rest') if not close(it)]
l5c = [it for it in grp('L5') if close(it)]; l5far = [it for it in grp('L5') if not close(it)]
fresh(['L3'], l3r[:len(l3r) - NCTL])
mf = [k for k in st if fam.get(k) == 'multiplicative' and nt[k] >= 10 and k in (tried | cred) and not npass[k]]
for k in sorted(mf, key=lambda k: -st[k]['len']):
    p, src = pick_other(k, None)
    if p is None and k in q: p, src = q[k]['start'], q[k]['src']
    add(['L3', 'tpu'], k, 'L2m fleongg multiplicative', p, src, 'credited to fleongg' if k in cred else 'tried by fleongg without a gain', fleo=True)
indq = [it for it in qitems if it['fam'] == 'independent' and it['k'] in st and ipt(it['k']) < 3.9]
shq = [it for it in qitems if it['fam'] == 'shared' and it['k'] in st and ipt(it['k']) < 3.9 and it['rule'] in (1, 2, 3)]
shq.sort(key=lambda it: -ipt(it['k']))
ind_items = [dict(it, why='queue position %d' % qpos[it['k']]) for it in indq]
sh_items = []
for it in shq:   # a rule-3 start (3-7% above: 2 instructions in 19 passes) is replaced by another lineage where one exists
    j = dict(it, why='%.2f per target, queue rule %d' % (ipt(it['k']), it['rule']))
    if it['rule'] == 3:
        p, src = pick_other(it['k'], None)
        if p is not None and len(p) <= 1.35 * st[it['k']]['len']: j.update(start=p, src=src, why=j['why'] + ' replaced')   # never a far start
    sh_items.append(j)
fresh(['L3'], ind_items, 'L6b independent <3.9'); fresh(['L3'], grp('L3b')); fresh(['L3'], l5c)
fresh(['L3'], l3r)                                              # the control's share, if the control did not take it
if '--no-far' in A: l3far, l5far = [], []
fresh(['L3'], l3far, 'L3 rest far start'); fresh(['L3'], l5far, 'L5 far start')
fresh(['L3'], sh_items[::-1][:NSH], 'L7 shared <3.9')           # fallback only: from the far end of the TPU's list
tpu_first = [it for it in files['tpu']]; files['tpu'][:] = []; placed['tpu'].clear()   # (L2m, N below 3.9: after L7)
fresh(['tpu'], sh_items, 'L7 shared <3.9')                      # the TPU's own group, closest to 3.9 per target first
for it in tpu_first: files['tpu'].append(it); placed['tpu'].add(it['k'])
fresh(['tpu'], ind_items, 'L6b independent <3.9'); fresh(['tpu'], grp('L3b')); fresh(['tpu'], l5c)
fresh(['tpu'], l3r)   # late: the CPU kernels should have them first
fresh(['tpu'], l3far, 'L3 rest far start'); fresh(['tpu'], l5far, 'L5 far start')
carry('tpu', ['tpu'])
# ---------------------------------------------------------------- write
head = {'built_at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'store': 'teammate store (git archive)',
        'store_total': sum(v['len'] for v in st.values()), 'history_versions': nrev, 'outputs': {'kernels': len(outs)},
        'note': 'research/round16/r4plan/scripts/r4build.py (NOTES.md section 3)'}
os.makedirs(OUT, exist_ok=True)
for f, v in files.items():
    fn = os.path.join(OUT, '%s_%s.json' % (PRE, f))
    with open(fn + '.tmp', 'w') as fh:
        json.dump(dict(head, file=f, items=v, skipped=skipped), fh, separators=(',', ':'))
    os.replace(fn + '.tmp', fn)
    g = collections.OrderedDict()
    for it in v: g[it['group']] = g.get(it['group'], 0) + 1
    print('%s: %d items; %s; two starts %d; max_passes %s; fleongg_ok %d; held now %d; passed %d' % (
        os.path.basename(fn), len(v), ', '.join('%s %d' % x for x in g.items()), sum(1 for it in v if it.get('starts')),
        dict(collections.Counter(it.get('max_passes', 1) for it in v)), sum(1 for it in v if it.get('fleongg_ok')),
        sum(1 for it in v if it['k'] in held), sum(1 for it in v if npass[it['k']] >= it.get('max_passes', 1))))
print('kernel outputs read: %d; puzzles with a harvested pass: %d; held: %d' % (len(outs), len(npass), len(held)))
print('near misses (second pass):')
for k, v, desc in nm: print('   %s %s %.2f rec %d | %s' % (k, fam[k][:5], ipt(k), st[k]['len'], desc))
print('L4 (ended 2-4 above, top cell or independent):')
for k, v, desc in l4: print('   %s %s %.2f rec %d | %s' % (k, fam[k][:5], ipt(k), st[k]['len'], desc))
for f in files:
    print(f)
    for it in files[f]:
        if not it['group'].startswith('carried '):
            print('   %-28s %s %s %.2f nt %d rec %d start %s%s%s | %s | %s' % (it['group'], it['k'], it['fam'][:5], it['ipt'], nt[it['k']], it['rec'], it['start_len'],
                  ' ' + str(it['starts_len']) if it.get('starts') else '', ' mp%d' % it['max_passes'] if it.get('max_passes') else '', it['src'][:60], it['why'][:70]))
for s in sorted(set(skipped)): print('  skipped %s (%s): %s' % s)
