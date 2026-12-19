"""Round-3 (and later) harvest by group, the T control, the start test and the round-5 decisions.

  python3 -I research/round16/r4plan/scripts/r3eval.py X/elf [--files kaggle/slowcool/queue_r3,research/round16/r4plan/queue_r4]

X/elf: a fresh `git archive` extract of the teammate branch (store/kaggle_out*/*/stats.json). Kernels of rounds 1-2
(T 3,600 s, no pass rules, read by tag below) are left out; every other slowcool kernel output is counted. A puzzle's
group is the one it has in the queue files (the first file that lists it). Data only; prints the rules of
../NOTES.md section 6 with the numbers filled in."""
import collections, glob, json, os, statistics as S, sys
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
X = sys.argv[1]
A = sys.argv[2:]
FILES = (A[A.index('--files') + 1] if '--files' in A else 'kaggle/slowcool/queue_r3,research/round16/r4plan/queue_r4').split(',')
OLD = {'elf-c01_v14', 'elf-c02_v13', 'elf-c03_v13', 'elf-c04_v13', 'elf-c05_v13', 'elf-c01_v15', 'elf-c02_v14', 'elf-c03_v14', 'elf-c04_v14', 'elf-c05_v14'}
grp = {}
for pre in FILES:
    for f in ('L12', 'L3', 'L3ctl', 'tpu'):
        try: items = json.load(open(os.path.join(ROOT, '%s_%s.json' % (pre, f))))['items']
        except OSError: continue
        for it in items: grp.setdefault(it['k'], it['group'].replace('carried ', '').replace('L3 control', 'L3').replace('L3 rest', 'L3'))
rows, kern, seen = [], [], set()
for fn in sorted(glob.glob(os.path.join(X, 'store/kaggle_out*/*/stats.json'))):
    name = os.path.basename(os.path.dirname(fn))
    try:
        txt = open(fn).read()
        if '"slowcool"' not in txt: continue
        js = json.loads(txt)
    except (OSError, ValueError): continue
    sc = js.get('slowcool') or {}; tag = js.get('tag') or name
    if name in OLD or tag in seen or not sc.get('puzzles'): continue
    seen.add(tag)
    done = set(sc.get('done', [])); cpu = 0.0
    for k, v in sc['puzzles'].items():
        if k not in done: continue
        a = sorted(x for x in (v.get('a') or {}).values() if x is not None); rec = v['record']; h = (js.get('spent_s') or {}).get(k, 0) / 3600
        cpu += h; best = v['best'] if v.get('best') is not None else (a[0] if a else None)
        ast = v.get('a_start') or {}; byst = collections.defaultdict(list)
        for s_, x in (v.get('a') or {}).items():
            if x is not None and str(s_) in ast: byst[ast[str(s_)]].append(x - rec)
        win = None
        if best is not None and best < rec and ast:   # the start index of the seed with the best final value
            fin = dict(v.get('a') or {}); fin.update(v.get('b') or {})
            sw = min((x, s_) for s_, x in fin.items() if x is not None)[1]; win = ast.get(str(sw))
        rows.append(dict(kern=name, T=sc.get('T'), k=k, g=grp.get(k, '?'), far=bool(v.get('start')) and v['start'] > 1.35 * rec, rec=rec, d=None if best is None else best - rec, a=[x - rec for x in a],
                         gated=v.get('state') == 'gated', cpu=h, byst=dict(byst), win=win))
    kern.append((name, sc.get('T'), len(done), len(sc.get('gated', [])), len(sc.get('partial', [])), len(sc.get('not_started', [])),
                 sum(max(0, r['rec'] - (r['rec'] + r['d'])) for r in rows if r['kern'] == name and r['d'] is not None), cpu, js.get('elapsed_s', 0) / 3600))
if not rows: sys.exit('no slowcool kernel outputs after round 2 in ' + X)
print('kernel            T    done gated partial not_started gain CPU-h  wall-h')
for r in kern: print('%-16s %5s %4d %5d %7d %11d %4d %5.1f %6.1f' % r)
def nm(r):
    a = [x for x in r['a'] if x <= r['a'][0] + 10] if r['a'] else []
    return r['d'] is not None and r['d'] <= 1 and len(a) >= 5 and a[-1] - a[0] >= 2 and max(collections.Counter(a).values()) < 6
print('\ngroup (T)                         n gated hits gain CPU-h per-h  per-pass  at-or-below  mean-best  near-misses')
G = collections.defaultdict(list)
for r in rows: G[(r['g'], r['T'])].append(r)
st = {}
for key in sorted(G, key=str):
    v = G[key]; d = [r['d'] for r in v if r['d'] is not None]; gain = sum(max(0, -x) for x in d); cpu = sum(r['cpu'] for r in v)
    st[key] = dict(n=len(v), gain=gain, cpu=cpu, rate=gain / cpu if cpu else 0, atb=sum(x <= 0 for x in d) / max(1, len(d)), mean=S.mean(d) if d else 0,
                   hits=sum(x < 0 for x in d))
    print('%-32s %3d %5d %4d %4d %5.1f %.3f %8.2f %11.2f %+10.2f %6d' % ('%s (%s)' % key, len(v), sum(r['gated'] for r in v), st[key]['hits'], gain, cpu,
          st[key]['rate'], gain / len(v), st[key]['atb'], st[key]['mean'], sum(nm(r) for r in v)))
print('\nstart test (puzzles with two starts): start 0 = the earlier pass\'s start, start 1 = its result or another lineage')
for g in sorted({r['g'] for r in rows if r['byst']}):
    v = [r for r in rows if r['g'] == g and r['byst']]
    m = {i: [min(r['byst'][i]) for r in v if r['byst'].get(i)] for i in (0, 1)}
    print('  %s: %d puzzles; mean best cut value above the record: start 0 %+.2f, start 1 %+.2f; gains won by start 0: %d, start 1: %d' % (
        g, len(v), S.mean(m[0]) if m[0] else 0, S.mean(m[1]) if m[1] else 0, sum(r['win'] == 0 for r in v), sum(r['win'] == 1 for r in v)))
print('\ndecisions (NOTES.md section 6):')
def get(g, T=None):
    ks = [k for k in st if k[0] == g and (T is None or k[1] == T)]
    if not ks: return None
    n = sum(st[k]['n'] for k in ks); gain = sum(st[k]['gain'] for k in ks); cpu = sum(st[k]['cpu'] for k in ks)
    d = [r['d'] for k in ks for r in G[k] if r['d'] is not None]
    return dict(n=n, gain=gain, cpu=cpu, rate=gain / cpu if cpu else 0, hits=sum(x < 0 for x in d), atb=sum(x <= 0 for x in d) / max(1, len(d)), mean=S.mean(d) if d else 0)
def verdict(name, x, extra=0.0, extra_gain=0):
    if x is None: return print('  %s: no data' % name)
    cpu, gain = x['cpu'] + extra, x['gain'] + extra_gain; r = gain / cpu if cpu else 0
    v = 'too little CPU for the kill rule (< 80 h): keep' if cpu < 80 and r < 0.03 else 'DROP (< 0.03 after 80+ h)' if r < 0.03 else \
        'one more round at half share (0.03-0.05)' if r < 0.05 else 'KEEP'
    print('  %s: %d merged-at-kernel / %.1f CPU-h = %.3f per CPU-h -> %s' % (name, gain, cpu, r, v))
for T in (1200, 3600):
    for far in (False, True):
        d = [r['d'] for r in rows if r['g'] == 'L3' and r['T'] == T and r['far'] == far and r['d'] is not None]
        if d: print('  L3 at T %d s, starts %s 35%% above: %d puzzles, %d hits, gain %d, at or below %.2f, mean best %+.2f' % (
            T, 'more than' if far else 'at most', len(d), sum(x < 0 for x in d), sum(max(0, -x) for x in d), sum(x <= 0 for x in d) / len(d), S.mean(d)))
verdict('L1 second passes', get('L1')); verdict('L2 fleongg top cell', get('L2'))
a, b = get('L3', 1200), get('L3', 3600)
verdict('L3 at T 1,200 s', a); verdict('L3 at T 3,600 s', b)
if a and b:
    ha, hb = a['hits'] / a['n'], b['hits'] / b['n']
    longer = (a['mean'] - b['mean'] >= 1) or (hb > 2 * ha and b['hits'] >= 2)
    print('  T control: 1,200 s: %d puzzles, hit rate %.2f, at or below %.2f, mean best %+.2f | 3,600 s: %d puzzles, hit rate %.2f, at or below %.2f, mean best %+.2f'
          % (a['n'], ha, a['atb'], a['mean'], b['n'], hb, b['atb'], b['mean']))
    print('  -> %s' % ('go to T 2,400 s on the l3 profile (short cooling worse by 1+ on the mean, or the long one hits at more than twice the rate)'
                       if longer else 'keep T 1,200 s' + ('; per CPU-h the long cooling is %.1fx the short one' % (b['rate'] / a['rate']) if a['rate'] else '')))
print('  gains count at the kernel; use the fleet\'s merged numbers (history gain_store) for the kill rule if they differ.')
