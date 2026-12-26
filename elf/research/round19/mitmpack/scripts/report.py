"""Kill-test report for mitmwalk kernel outputs (round 19 mitmpack). Read-only: never writes the store.
usage: python3 -B report.py DIR [DIR ...]   (each DIR = one harvested kernel output, e.g. store/kaggle_out/elf-c04_v7,
                                            holding mw_variants_k.jsonl, mw_units_k.jsonl, mw_finds_k/, mw_summary_k.json)
Counts (planned = seeds 1-3, the 2,000-variant kill test; extra = seeds 4+ that ran while time remained):
  variants, queries and statuses (f found / n none / t timeout), CPU per variant, strict finds = oracle chains that
  made a valid program shorter than the walk's start program (raw: variants with a find; distinct: (puzzle, X) pairs,
  so neighbouring variants of one walk that repeat a find count once), walk finds (the walk alone) separately.
Every find file is re-checked with the referee (src/common.check) and compared with today's store/best.json.
Kill rule (moves' kill test 3): 0-1 distinct strict oracle finds in the ~2,000 planned variants -> stop the walk-oracle line."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common  # noqa: E402

P = {p.id: p for p in common.load_puzzles()}
st = common.load_store()
T = {}


def add(key, d, n=1):
    T.setdefault(key, {}).setdefault(d, 0)
    T[key][d] += n


allfinds = []
for d in sys.argv[1:]:
    summ = {}
    for f in glob.glob(os.path.join(d, 'mw_summary_*.json')):
        summ = json.load(open(f))
    seed0 = summ.get('args', {}).get('seed0', 1)
    nseeds = summ.get('args', {}).get('seeds', 3)
    planned = lambda s: s < seed0 + nseeds
    rows = []
    for f in glob.glob(os.path.join(d, 'mw_variants_*.jsonl')):
        rows += [json.loads(l) for l in open(f) if l.strip()]
    units = []
    for f in glob.glob(os.path.join(d, 'mw_units_*.jsonl')):
        units += [json.loads(l) for l in open(f) if l.strip()]
    finds, fkeys = [], set()
    cand = []   # the driver's mw_finds_TAG.jsonl, then the units' files (nested, or flat after kapi.kernel_output)
    for f in glob.glob(os.path.join(d, 'mw_finds_*.jsonl')):
        cand += [json.loads(l) for l in open(f) if l.strip()]
    for f in sorted(glob.glob(os.path.join(d, 'mw_finds_*', '*.json')) + glob.glob(os.path.join(d, '*.json'))):
        try:
            x = json.load(open(f))
        except ValueError:
            continue
        if isinstance(x, dict) and x.get('type') == 'find':
            cand.append(x)
    for x in cand:
        key = (x['pid'], x['seed'], x.get('src'), x.get('tag'), len(x['prog']), x.get('X'))
        if key not in fkeys:
            fkeys.add(key)
            finds.append(x)
    print('== %s: elapsed %.2f h, %d puzzles, units %d (cut short %d), variant rows %d' % (
        d, summ.get('elapsed_s', 0) / 3600, len(summ.get('ids', [])), len(units), sum(1 for u in units if u.get('cut')), len(rows)))
    for band in ('planned', 'extra'):
        rr = [r for r in rows if planned(r['seed']) == (band == 'planned')]
        ok = [r for r in rr if not r.get('err')]
        st_ = {}
        for r in rr:
            for c in r.get('st', ''):
                st_[c] = st_.get(c, 0) + 1
        cuts = {}
        for r in ok:
            for c, n in r.get('cuts', {}).items():
                cuts[c] = cuts.get(c, 0) + n
        cpu = sum(r.get('cpu', 0) for r in rr)
        fv = [r for r in ok if r.get('finds')]
        print('  %-7s variants %d (rec %d, failed %d), queries %d %s, cut sizes %s, CPU per variant %.1f s, variants with a strict find %d' % (
            band, len(ok), sum(1 for r in ok if r['tag'] == 'rec'), len(rr) - len(ok), sum(r['nq'] for r in ok),
            json.dumps(st_, sort_keys=True), json.dumps(dict(sorted(cuts.items(), key=lambda x: int(x[0])))),
            cpu / max(1, len(rr)), len(fv)))
        add(band, 'variants', len(ok)); add(band, 'queries', sum(r['nq'] for r in ok)); add(band, 'finds_var', len(fv))
        add(band, 'cpu', cpu)
    for f in finds:
        f['dir'] = d
        f['band'] = 'planned' if planned(f['seed']) else 'extra'
        allfinds.append(f)

print('== finds (re-checked with the referee; "today" = this checkout\'s store/best.json)')
seen = {}
for f in allfinds:
    k = f['pid']
    err = common.check(P[k], f['prog'])
    key = (k, f.get('X')) if f['src'] == 'oracle' else (k, 'walk', len(f['prog']))
    rep = key in seen
    seen.setdefault(key, f)
    print('  %s %-7s %-6s seed %s variant %s: %s -> %d (X %s, cut %s, k %s) referee %s, today %d%s%s' % (
        k, f['band'], f['src'], f['seed'], f.get('tag'), f.get('ulen'), len(f['prog']), f.get('X'), f.get('cut'), f.get('k'),
        'OK' if err is None else err, st[k]['len'], '  BELOW TODAY' if err is None and len(f['prog']) < st[k]['len'] else '',
        '  (repeat)' if rep else ''))
for band in ('planned', 'extra'):
    d = [f for key, f in seen.items() if f['band'] == band and f['src'] == 'oracle']
    w = [f for key, f in seen.items() if f['band'] == band and f['src'] == 'walk']
    t = T.get(band, {})
    print('== %s: %d variants, %d queries, %.1f CPU-h, raw strict oracle finds (variants) %d, distinct (puzzle, X) %d, '
          'distinct walk finds %d' % (band, t.get('variants', 0), t.get('queries', 0), t.get('cpu', 0) / 3600, t.get('finds_var', 0),
                                      len(d), len(w)))
dp = len([1 for key, f in seen.items() if f['band'] == 'planned' and f['src'] == 'oracle'])
print('== kill test (planned variants only): %d distinct strict oracle finds in %d variants -> %s' % (
    dp, T.get('planned', {}).get('variants', 0), 'KILL (0-1)' if dp <= 1 else 'PASS (2+)'))
