# Aggregate the xcone kill test: variant generation (var*/), scans (scan*/), wins validated with src/validate.py.
# Valid strictly shorter programs are written to found/ (puzzle id -> store-format record); nothing is written to store/.
# usage: python3 -I summ.py [SUFFIX ...]   (SUFFIX "" = var/ + scan/, "2" = var2/ + scan2/, ...)
import csv, glob, hashlib, json, os, re, sys, collections, statistics
R = '/home/user/classy/elf'; X = R + '/research/round11/xcone'
sys.path.insert(0, R + '/src')
from validate import run as vrun
csv.field_size_limit(10**9)
P = {r['id']: r for r in csv.DictReader(open(R + '/data/puzzles.csv'))}
st = json.load(open(R + '/store/best.json'))
pick = json.load(open(X + '/pick.json')); cls = {p: k for k in pick for p in pick[k]}
sufs = sys.argv[1:] or ['']
def progvals(pid, prog):
    sv = json.loads(P[pid]['starting_values']); r = list(sv) + [None] * 48; out = set()
    for op, i, j, d in prog:
        a, b = r[i], r[j]; v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; r[d] = v; out.add(v)
    return out - set(sv)
def valid(pid, prog):
    p = P[pid]; return vrun(json.loads(p['starting_values']), json.loads(p['targets']), int(p['value_limit']), prog, int(p['registers']))
G = collections.defaultdict(collections.Counter); found_x, found_t = {}, {}; winrows = []; seen = collections.defaultdict(set)
dist = collections.defaultdict(list)
for suf in sufs:
    V, S = X + '/var' + suf, X + '/scan' + suf
    for done in sorted(glob.glob(S + '/done_*')):
        pid = done.split('done_')[1]; c = cls[pid]; g = G[c]; g['puzzles'] += 1
        log = open('%s/log_%s.txt' % (V, pid)).read()
        m = re.search(r' (scored_\d+) (\d+) -> (\d+) dumps (\d+) dumps1 (\d+) acc (\d+) cpu (\S+)', log)
        g['gen_cpu'] += float(m.group(7)); g['dumps'] += int(m.group(4)); g['dumps1'] += int(m.group(5)); g['acc'] += int(m.group(6))
        if int(m.group(3)) < int(m.group(2)): g['tw_gain'] += int(m.group(2)) - int(m.group(3))
        s0 = progvals(pid, st[pid]['prog'])
        for k in ('b', 'u'):
            for l in open('%s/%s_%s.txt' % (V, k, pid)):
                f = l.split(); vals = frozenset(int(x) for x in f[3:])
                h = hashlib.sha1(' '.join(map(str, sorted(vals))).encode()).hexdigest()
                if h not in seen[(pid, k)]: seen[(pid, k)].add(h); g['distinct_' + k] += 1
                if k == 'b': dist[c].append(len(s0 - vals))
            for row in csv.DictReader(open('%s/s%s_%s.tsv' % (S, k, pid)), delimiter='\t'):
                for col in ('cones', 'qtasks', 'sols', 'tested', 'closfail', 'eq', 'eqdistinct', 'below', 'strict', 'sched', 'selfpruned'):
                    g['%s_%s' % (k, col)] += int(row[col])
                g['%s_items' % k] += 1; g['%s_withcones' % k] += int(row['cones']) > 0; g['scan_cpu'] += float(row['cpusec'])
            for l in open('%s/w%s_%s.jsonl' % (S, k, pid)):
                w = json.loads(l); err = valid(pid, w['prog']) if w['prog'] else 'no 48-register schedule'
                ok = err is None and len(w['prog']) < st[pid]['len']
                winrows.append((pid, c, k, w['tag'], st[pid]['len'], w['new'], len(w['prog']), 'valid' if err is None else err))
                if ok and (pid not in found_x or len(w['prog']) < found_x[pid]['len']):
                    found_x[pid] = {'len': len(w['prog']), 'prog': w['prog'], 'tag': 'xcone:%s' % w['tag']}
        out = open('%s/out_%s.txt' % (V, pid)).read().split('\n')
        for i, l in enumerate(out):   # triwalk's own strictly shorter programs (R blocks), kept apart from xcone hits
            if l.startswith('R '):
                _, _, n0, n1 = l.split(); prog = [[a[0], int(a[1]), int(a[2]), int(a[3])] for a in (x.split() for x in out[i + 1:i + 1 + int(n1)])]
                if valid(pid, prog) is None and len(prog) < st[pid]['len']: found_t[pid] = {'len': len(prog), 'prog': prog, 'tag': 'xcone-walk'}
tot = collections.Counter()
for c in ('rand', 'pure'):
    g = G[c]; tot.update(g)
    if not g['puzzles']: continue
    d = dist[c]
    print('%s: puzzles %d | gen CPU %.0f s, accepted %d | best variants %d (distinct %d), best+1 variants %d (distinct %d) | values differing from store set: median %s, max %s'
          % (c, g['puzzles'], g['gen_cpu'], g['acc'], g['dumps'], g['distinct_b'], g['dumps1'], g['distinct_u'], statistics.median(d) if d else '-', max(d) if d else '-'))
    for k in ('b', 'u'):
        print('   scan %s: items %d, with cones %d, cones %d, qtasks %d, raw sols %d, tested %d, closure fails %d, equal-length rewrites %d (distinct %d), below variant only %d, strict %d (scheduled %d), self-pruned %d'
              % (k, g[k + '_items'], g[k + '_withcones'], g[k + '_cones'], g[k + '_qtasks'], g[k + '_sols'], g[k + '_tested'], g[k + '_closfail'], g[k + '_eq'], g[k + '_eqdistinct'], g[k + '_below'], g[k + '_strict'], g[k + '_sched'], g[k + '_selfpruned']))
    print('   scan CPU %.0f s; triwalk walk gains %d' % (g['scan_cpu'], g['tw_gain']))
cpu_h = (tot['gen_cpu'] + tot['scan_cpu']) / 3600
print('TOTAL: puzzles %d, best variants %d (distinct %d), best+1 %d (distinct %d), CPU %.3f h (gen %.0f s, scan %.0f s)'
      % (tot['puzzles'], tot['dumps'], tot['distinct_b'], tot['dumps1'], tot['distinct_u'], cpu_h, tot['gen_cpu'], tot['scan_cpu']))
print('xcone strict valid programs: %d puzzles, %d instructions; per CPU-h %.2f (incl. generation) | walk gains %d' %
      (len(found_x), sum(st[p]['len'] - r['len'] for p, r in found_x.items()), len(found_x) / cpu_h if cpu_h else 0, len(found_t)))
for r in winrows: print('  WIN', *r)
os.makedirs(X + '/found', exist_ok=True)
tag = '_'.join(s or 'main' for s in sufs)
if found_x: json.dump(found_x, open(X + '/found/xcone_found_%s.json' % tag, 'w'), separators=(',', ':')); print('wrote found/xcone_found_%s.json' % tag)
if found_t: json.dump(found_t, open(X + '/found/walk_found_%s.json' % tag, 'w'), separators=(',', ':')); print('wrote found/walk_found_%s.json' % tag)
