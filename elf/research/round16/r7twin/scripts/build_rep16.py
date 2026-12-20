"""kaggle/slowcool/queue_r7_rep16.json for profile tasks_slowcool_rep16 (16 seeds per pass), from the round-7 list.

  python3 research/round16/r7twin/scripts/build_rep16.py [--src research/round16/r7plan/queue_r7_L12.json]
          [--out kaggle/slowcool/queue_r7_rep16.json]

Takes the repeat items of the round-7 file (groups R, R2, carried, E; K is left out) in the same order, unchanged
except max_passes:
- R, R2 and carried: their round-7 pass (8 seeds) is already committed to a kernel (g11 at 00:00 UTC 21 Dec, c05 v19
  now). max_passes + 1, so the 16-seed pass here becomes eligible once that pass is harvested, and never runs while
  that kernel holds the puzzle (the fleet's held set). After it, the puzzle is dead in every file.
- E (0708): its round-7 pass is not committed (c01 takes it at its 07:30 relaunch). max_passes unchanged: whichever
  slot gets there first runs the second pass; never a third (rule 2: two passes in a row without a gain).
Every other field is copied as it is (start, starts, src, why, fleongg_ok)."""
import json, os, sys, time
A = sys.argv[1:]
opt = lambda n, d=None: A[A.index(n) + 1] if n in A else d
SRC = opt('--src', 'research/round16/r7plan/queue_r7_L12.json')
OUT = opt('--out', 'kaggle/slowcool/queue_r7_rep16.json')
d = json.load(open(SRC))
items = []
for it in d['items']:
    g = it['group']
    if g.startswith(('R repeat', 'R2 repeat', 'carried ')):
        j = dict(it); j['max_passes'] = int(it['max_passes']) + 1
        j['rep16'] = 'one 16-seed pass after the round-7 pass (max_passes %d -> %d)' % (it['max_passes'], j['max_passes'])
    elif g.startswith('E near miss'):
        j = dict(it); j['rep16'] = 'the round-7 second pass itself, if this profile gets there first (max_passes %d)' % it['max_passes']
    else:
        continue
    items.append(j)
head = {'built_at': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'source': SRC, 'source_built_at': d.get('built_at'),
        'store_total': d.get('store_total'), 'file': 'rep16',
        'note': 'research/round16/r7twin/scripts/build_rep16.py (research/round16/r7twin/NOTES.md); profile tasks_slowcool_rep16, 16 seeds',
        'items': items, 'skipped': [[it['k'], it['group'], 'not a repeat item (K)'] for it in d['items'] if it['group'].startswith('K ')]}
with open(OUT + '.tmp', 'w') as f: json.dump(head, f, separators=(',', ':'))
os.replace(OUT + '.tmp', OUT)
for it in items:
    print('%s %-42s max_passes %d starts %s' % (it['k'], it['group'][:42], it['max_passes'], it.get('starts_len')))
print('%s: %d items' % (OUT, len(items)))
