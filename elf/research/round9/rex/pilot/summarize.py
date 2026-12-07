"""Summarise the pilot A/B (run.sh): final length per engine, puzzle and seed; every output block is validated with
src/common.py check(). usage: python3 research/round9/rex/pilot/summarize.py"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle'))
from common import load_puzzles, check  # noqa: E402
from runner import parse_blocks  # noqa: E402

P = {p.id: p for p in load_puzzles('scored')}
store = json.load(open(os.path.join(ROOT, 'store', 'best.json')))
rows = {}; bad = 0
for err in sorted(glob.glob(os.path.join(HERE, '*_s*.err'))):
    arm, pid, seed = re.match(r'(tw|rex)_(scored_\d+)_s(\d+)\.err', os.path.basename(err)).groups()
    txt = open(err).read(); m = re.search(r'%s (\d+) -> (\d+)' % pid, txt)
    if not m: continue
    n0, n1 = int(m.group(1)), int(m.group(2))
    out = open(err[:-4] + '.out').read(); blocks = parse_blocks(out, pid)
    for b in blocks:
        e = check(P[pid], b)
        if e: bad += 1; print('INVALID', err, e)
    final = min([len(b) for b in blocks] + [n0])
    if final != n1 and not (final == n0 and n1 == n0): print('length mismatch', err, final, n1)
    rec = re.search(r'records(.*?) ->', txt); rec = rec.group(1).strip() if rec else ''
    if arm == 'tw':   # time at which each best first appears in the trace
        seen = {}; [seen.setdefault(int(b), float(t)) for t, b in re.findall(r't ([\d.]+) pUp \S+ cost \d+ best (\d+)', txt)]
        rec = ' '.join('%.0fs:%d' % (t, b) for b, t in sorted(seen.items(), key=lambda x: x[1]) if b < n0)
    rows.setdefault(pid, {}).setdefault(arm, {})[int(seed)] = (n0, final, rec)
print('%-12s %5s %5s | %-14s | %-14s | rex records (time s: length @ ladder index)' % ('puzzle', 'start', 'now', 'triwalk s1/s2', 'tw_rex s1/s2'))
tot = {'tw': 0, 'rex': 0}
for pid in sorted(rows):
    r = rows[pid]; n0 = next(iter(next(iter(r.values())).values()))[0]
    cell = lambda a: '/'.join(str(r.get(a, {}).get(s, (0, '-'))[1]) for s in (1, 2))
    for a in tot: tot[a] += sum(n0 - v[1] for v in r.get(a, {}).values())
    print('%-12s %5d %5d | %-14s | %-14s | %s' % (pid, n0, store[pid]['len'], cell('tw'), cell('rex'),
          ' ; '.join(r.get('rex', {}).get(s, (0, 0, ''))[2] for s in (1, 2))))
print('total gain: triwalk %d, tw_rex %d; invalid blocks %d' % (tot['tw'], tot['rex'], bad))
