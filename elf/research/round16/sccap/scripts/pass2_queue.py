# pass2_queue.py - prototype of a second-pass queue for slowcool: puzzles whose first pass ended close to (or below)
# the record and whose seeds had not all converged to one value, best first. Same file format as
# kaggle/slowcool/queue.json (items copied from it, 'rec' replaced by the bar to beat, 'pass1' added), so
# queues.build_slowcool can read it through slowcool.queue_file once it has a "repeat" switch (NOTES change C3).
# Rank: bar - median of the 8 values at the cut is no use (all above); used instead:
#   gap = pass-1 best - bar (0 for a tie or a gain, 1 = one above), spread = second best cut value - best cut value.
#   keep gap <= 1 and not (all 8 cut values equal); order by (gap, -number of seeds within 2 of the best cut value... )
# Usage: pass2_queue.py KOUT_DIR OUT.json
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
Q = {it['k']: it for it in json.load(open(os.path.join(ROOT, 'kaggle', 'slowcool', 'queue.json')))['items']}
D, out = sys.argv[1], sys.argv[2]
rows = []
for fn in sorted(os.listdir(D)):
    if not fn.endswith('stats.json'): continue
    sc = json.load(open(os.path.join(D, fn))).get('slowcool')
    if not sc: continue
    for k in sc['done']:
        v = sc['puzzles'][k]; a = sorted(x for x in v['a'].values() if x)
        if k not in Q or not a or v['best'] is None: continue
        bar = min(v['record'], v['best']); gap = v['best'] - bar
        if v['best'] - v['record'] > 1 or a[0] == a[-1]: continue
        near = sum(1 for x in a if x - a[0] <= 2)
        rows.append(((v['best'] - v['record'], -near, k), k, bar, v, a, fn.split('__')[0]))
rows.sort()
items = []
for key, k, bar, v, a, kn in rows:
    it = dict(Q[k]); it['rec'] = bar; it['pass1'] = {'kernel': kn, 'record': v['record'], 'best': v['best'], 'cut': a}
    items.append(it)
    print('%s bar %d (record %d, pass 1 best %d) cut values %s' % (k, bar, v['record'], v['best'], a))
json.dump({'note': 'second pass, prototype (research/round16/sccap/scripts/pass2_queue.py)', 'items': items}, open(out, 'w'))
print('%d puzzles -> %s' % (len(items), out))
