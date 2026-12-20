"""Interim round-6 v3 (20 Dec ~21:00 UTC): put the repeats after a gain at the head of the T 3,600 s queue files.
python3 research/round16/r7i/prepend.py X/elf R7I_DIR OUT_DIR
X/elf = git archive extract of the teammate branch; R7I_DIR = r6build.py output (prefix queue_r7i) on that extract.
Items: the A/D repeats of the r6build run (0336, 0193, 0588) and two manual repeats that the builder rules leave out:
0078 (gained on a partial g11 v8 pass, which r6build does not count) and 0093 (gained 96 -> 95 on its first pass at
T 2,400 s, a shared puzzle below 3.9 per target, outside the top cells). Each manual item: starts [the last pass's
start, today's record], max_passes = harvested passes + 1. Prepended to queue_r6_L3ctl (c05, ~22:50) and
queue_r6_L12 (c01 / c02 / g11); the fleet's held-set keeps one kernel per puzzle."""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common   # noqa: E402
X, R, OUT = sys.argv[1:4]
st = json.load(open(os.path.join(X, 'store/best.json'))); P = {p.id: p for p in common.load_puzzles()}
r7 = json.load(open(os.path.join(R, 'queue_r7i_L12.json')))['items']
head = [dict(it) for it in r7 if it['group'] in ('A repeat, gained twice', 'D repeat after a gain')]
def prev_item(k):
    for pre in ('queue_r6', 'queue_r5'):
        for f in ('L12', 'L3', 'L3ctl', 'tpu'):
            for it in json.load(open(os.path.join(ROOT, 'kaggle/slowcool/%s_%s.json' % (pre, f))))['items']:
                if it['k'] == k: return it
manual = {'scored_0078': (2, 'manual R: gained 97 -> 96 on the partial g11 v8 pass (T 3,600 s); third pass'),
          'scored_0093': (1, 'manual R: gained 96 -> 95 on its first pass (c03 v17, T 2,400 s); second pass at T 3,600 s')}
for k, (n, why) in manual.items():
    it = dict(prev_item(k)); s0 = it['start']; rec = st[k]['prog']
    assert common.check(P[k], s0) is None and common.check(P[k], rec) is None and len(s0) > len(rec)
    it.update(group='R repeat after a gain (manual)', rec=len(rec), start_len=len(s0), excess=round(len(s0) / len(rec) - 1, 4),
              why=why, max_passes=n + 1, starts=[s0, rec], starts_len=[len(s0), len(rec)], start=s0)
    head.append(it)
keys = {it['k'] for it in head}
for f in ('L3ctl', 'L12'):
    q = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue_r6_%s.json' % f)))
    q['items'] = head + [it for it in q['items'] if it['k'] not in keys]
    q['interim_v3'] = 'head: ' + ' '.join(it['k'][-4:] for it in head)
    json.dump(q, open(os.path.join(OUT, 'queue_r6_%s.json' % f), 'w'), indent=1)
    print(f, len(q['items']), q['interim_v3'])
for it in head: print(it['k'], it['group'], it['rec'], it['start_len'], it.get('starts_len'), it.get('max_passes'))
