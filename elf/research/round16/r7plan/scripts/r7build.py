"""Round-7 slowcool queue files (r6build.py adapted to the rules decided in NOTES.md section 2). Read-only on
everything but --out.

  python3 research/round16/r7plan/scripts/r7build.py --tree X/elf --out research/round16/r7plan [--prefix queue_r7]
          [--prev kaggle/slowcool/queue_r6] [--repeat-multi] [--l7h N] [--n5] [--now EPOCH]

X/elf = a `git archive` extract of the teammate branch. Every rule is taken against the record of
X/elf/store/best.json. Differences from r6build.py:
- a gain on a PARTIAL pass counts as a gain for the repeat rule (r6build.py read completed passes only: 0078);
- the repeat rule is taken for every cell (with --repeat-multi also multiplicative): 0093 is shared at 3.1 per target;
- closed groups are not queued: C, S, S2, F, G, H, L6, M, the far L7 list on the CPU files, carried round-5 items;
- K / E: one more pass for a live near miss whose LAST pass is its only pass without a gain since its last gain
  (never after two passes in a row without a gain), not multiplicative;
- --l7h N: the next N shared 3.5-3.9 puzzles on the L3 file (rule 5, only if L7h measured 0.03 per CPU-h or more);
- --n5: second passes for mixed-below-3.9 near misses on the L3 file (off: closed).
The L3 file starts with the same rule-backed list as L12 / L3ctl (the fleet's held set keeps one kernel per puzzle),
so any CPU slot that relaunches takes rule-backed work first."""
import collections, csv, glob, json, os, sys, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle')); sys.path.insert(0, os.path.join(ROOT, 'kaggle', 'slowcool'))
import common, sc   # noqa: E402
csv.field_size_limit(10 ** 9)
A = sys.argv[1:]
opt = lambda n, d=None: A[A.index(n) + 1] if n in A else d
X = opt('--tree'); OUT = opt('--out'); PRE = opt('--prefix', 'queue_r7'); NOW = float(opt('--now', time.time()))
PREV = opt('--prev', os.path.join(ROOT, 'kaggle', 'slowcool', 'queue_r6'))
st = json.load(open(os.path.join(X, 'store/best.json')))
state = json.load(open(os.path.join(X, 'store/kaggle_state_teammate.json')))
ex = json.load(open(os.path.join(X, 'kaggle/slowcool/exclude.json')))
fleo = set(ex.get('fleongg_tried', [])) | set(ex.get('fleongg_credited', [])); manual = set(ex.get('manual', []))
P = {p.id: p for p in common.load_puzzles()}
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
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
for pre in ('queue_r3', 'queue_r4', 'queue_r5', 'queue_r6'):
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


def lp(k):
    """The pass that the rules read: the last one that completed, or a later partial one if it gained (round-7 fix:
    r6build.py read completed passes only, so a gain on a partial pass was lost). A partial pass without a gain is
    passed over; it still counts in npass (the fleet counts it as a pass)."""
    for v in reversed(passes[k]):
        if v.get('done') or (v.get('best') is not None and v.get('record') is not None and v['best'] < v['record']): return v
    return None


def last(k):
    """(d, gained, live, desc) of the last harvested pass; d = its best minus today's record; live = the near-miss
    rule of r4plan section 2 against today's record."""
    v = lp(k)
    if v is None or v.get('best') is None or v.get('state') == 'gated': return None
    a = conv(v); d = v['best'] - rec(k)
    live = len(a) >= 5 and d <= 1 and a[-1] - a[0] >= 2 and max(collections.Counter(a).values()) < 6 * max(1, len(v.get('a') or {}) // 8)   # 21 Dec: scaled for 16-seed passes (r7twin NOTES section 8)
    desc = '%s T %s%s: best %+d, cut seeds %s (against the record %d of today)' % (v['tag'].split('_')[0][4:], v['T'], '' if v.get('done') else ' (partial pass)', d, ' '.join('%+d' % (x - rec(k)) for x in sorted(
        x for x in v['a'].values() if x is not None)), rec(k))
    return d, v['best'] < v['record'], live, desc


def repeat(fkeys, group, k):
    """Another pass: seeds 1-4 from the last pass's start, seeds 5-8 from the record (if that pass gained and its
    result is the record) or from another lineage."""
    v = lp(k); d, gained, live, desc = last(k)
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
gainp = lambda v: v.get('best') is not None and v['best'] < v['record']
ngain = lambda k: sum(1 for v in passes[k] if gainp(v))
def streak(k):
    """Completed passes without a gain at the end of the puzzle's history (gated passes count)."""
    n = 0
    for v in reversed(passes[k]):
        if gainp(v): break
        if v.get('done'): n += 1
    return n
T36 = ['L12', 'L3ctl']; ALL = ['L12', 'L3ctl', 'L3']
key = lambda k: (-ngain(k), not small(k), -ipt(k))
multi = lambda k: fam[k] == 'multiplicative'
# R: the last pass gained (completed or partial) and its result is at most 1 above today's record. Every cell.
# R2: the same, but the cut seeds of that pass had converged (not "live"): literal rule 1, behind R.
rset = sorted((k for k, c in cand.items() if c[1] and c[0] <= 1 and (REPM or not multi(k))), key=key)
conv_ = lambda k: lp(k).get('done') and not cand[k][2]
for k in [k for k in rset if not conv_(k)]: repeat(ALL, 'R repeat after a gain (%d gains, pass %d)' % (ngain(k), npass[k] + 1), k)
for k in [k for k in rset if conv_(k)]: repeat(ALL, 'R2 repeat after a gain, converged seeds', k)
for k, c in sorted(cand.items()):
    if c[1] and not (c[0] <= 1 and (REPM or not multi(k))): skipped.append((k, 'R', 'last pass gained but ended %+d against today\'s record%s' % (c[0], ', multiplicative' if multi(k) else '')))
# the repeats that a running kernel holds: only if it did not reach them
carry(ALL, prev['L12'] + prev['L3ctl'], lambda it: it['k'] in held and it.get('max_passes') and it['group'].replace('carried ', '').startswith(('A repeat', 'B second', 'D repeat', 'manual R', 'R repeat', 'R2 repeat')))
# K: gained before, then one pass without a gain that ended as a live near miss. E: one pass, live near miss, top cell.
for k in sorted((k for k, c in cand.items() if not multi(k) and not c[1] and c[2] and ngain(k) >= 1 and streak(k) == 1), key=lambda k: (cand[k][0], -ngain(k), not small(k), -ipt(k))):
    repeat(ALL, 'K near miss right after a gain', k)
g6 = {}
for f in ('L12', 'L3', 'L3ctl'):
    for it in prev[f]: g6.setdefault(it['k'], it['group'].replace('carried ', ''))
probe = lambda k: g6.get(k, '').startswith(('S small', 'S2 small', 'G fleongg', 'L6 '))   # cells closed by rules 3, 4, 8
for k in sorted((k for k, c in cand.items() if top(k) and not probe(k) and not c[1] and c[2] and ngain(k) == 0 and npass[k] == 1), key=lambda k: (cand[k][0], not small(k), -ipt(k))):
    repeat(ALL, 'E near miss, second pass', k)
for k, c in sorted(cand.items()):
    if not c[1] and c[2] and k not in placed['L12']:
        skipped.append((k, 'closed', 'live near miss, not queued: %s' % ('multiplicative (rule 6)' if multi(k) else 'probe of a closed cell (rules 3, 4, 8)' if probe(k) and ngain(k) == 0 else '%d passes in a row without a gain (rule 2)' % streak(k) if streak(k) >= 2 else 'below the top cells, no gain (rule 5 / N5)')))
# ---------------------------------------------------------------- the T 2,400 s extras (L3 = c03, c04), off by default
low = lambda k: not top(k)
if '--n5' in A:
    for k in sorted((k for k, c in cand.items() if low(k) and not multi(k) and c[2] and not c[1] and npass[k] == 1), key=lambda k: (cand[k][0], -ipt(k))):
        repeat(['L3'], 'N5 near miss below 3.9, second pass', k)
l7 = [it for it in prev['tpu'] + prev['L3'] if it['group'].replace('carried ', '') in ('L7 shared <3.9', 'L7h shared 3.5-3.9') and not npass.get(it['k']) and it['k'] not in held and ipt(it['k']) < 3.9]
l7 = list({it['k']: it for it in reversed(l7)}.values()); l7.sort(key=lambda it: -ipt(it['k']))
NL7 = int(opt('--l7h', 0))
if NL7:   # rule 5 kept: the list from the 3.9 end; puzzles without an item get a start by the rules of sc.py build
    have = {it['k']: it for it in l7}
    pool = sorted((k for k in st if k in nt and fam.get(k) == 'shared' and nt[k] >= 10 and ipt(k) < 3.9 and not npass.get(k) and k not in held and k not in fleo), key=lambda k: -ipt(k))
    n = 0
    for k in pool:
        if n >= NL7: break
        if k in have: n += bool(add(['L3'], k, 'L7h shared below 3.9, from the 3.9 end', have[k]['start'], have[k]['src'], have[k].get('why', '')))
        else: n += bool(first(['L3'], 'L7h shared below 3.9, from the 3.9 end', k, 'shared, %d targets, %.2f per target' % (nt[k], ipt(k))))
    l7 = [it for it in l7 if it['k'] not in placed['L3']]; NL7 = 0
# ---------------------------------------------------------------- TPU: its own L7 list (the CPU verdict of rule 5 does not bind it)
for it in l7[NL7:]: add(['tpu'], it['k'], 'L7 shared <3.9', it['start'], it['src'], it.get('why', ''))
carry(['tpu'], [it for it in prev['tpu'] if it['group'].replace('carried ', '') == 'L7 shared <3.9'])
# ---------------------------------------------------------------- write
head = {'built_at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'store': 'teammate store (git archive)',
        'store_total': sum(v['len'] for v in st.values()), 'history_versions': nrev, 'note': 'research/round16/r7plan/scripts/r7build.py (NOTES.md sections 2-3)'}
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
for f in ('L12', 'L3', 'tpu'):
    print(f)
    for i, it in enumerate(files[f]):
        if not it['group'].startswith(('carried ', 'L7 shared')) or it['k'] in held:
            print('  %3d %-34s %s %s %.2f nt %d rec %d start %s%s%s%s | %s | %s' % (i, it['group'][:34], it['k'], fam[it['k']][:5], ipt(it['k']), nt[it['k']], rec(it['k']), it['start_len'],
                  ' ' + str(it['starts_len']) if it.get('starts') else '', ' mp%d' % it['max_passes'] if it.get('max_passes') else '', ' held:' + held[it['k']][4:] if it['k'] in held else '',
                  it['src'][:58], it['why'][:90]))
for s in sorted(set(skipped)): print('  skipped %s (%s): %s' % s)
