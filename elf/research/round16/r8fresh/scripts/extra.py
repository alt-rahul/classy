"""python3 -I research/round16/r8fresh/scripts/extra.py   (needs data/passes2.json from natexp.py)
16-seed passes, and record-start seeds against rough-start seeds inside the passes where both ran."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(os.path.join(H, '../data/passes2.json')))
for x in rows:
    if x['seeds'] == 16: print('16-seed pass %s %s %s cpu %.1f h best %+d %s' % (x['k'], x['tag'][4:], x['state'], x['cpu'], x['best'] - x['record'], 'GAIN' if x['gained'] else ''))
r16 = [x for x in rows if x['seeds'] == 16 and x['state'] != 'gated']
print('16-seed ungated passes: %d, mean CPU-h %.2f, gain %d, per CPU-h %.3f' % (len(r16), sum(x['cpu'] for x in r16) / len(r16), sum(x['gain'] for x in r16), sum(x['gain'] for x in r16) / sum(x['cpu'] for x in r16)))
R = [x for x in rows if x['kind'] == '2nd=record' and x['bys']['1']]


def stat(sel, name):
    r = [x for x in R if sel(x)]
    s0 = [v - x['record'] for x in r for v in x['bys']['0']]; s1 = [v - x['record'] for x in r for v in x['bys']['1']]
    f = lambda s: (len(s), sum(v < 0 for v in s), sum(v <= 0 for v in s), sum(v <= 1 for v in s), sum(s) / len(s))
    print('%-46s passes %2d | rough seeds n %3d below %2d at-or-below %2d within 1 %3d mean %+.2f | record seeds n %3d below %2d at-or-below %2d within 1 %3d mean %+.2f' % ((name, len(r)) + f(s0) + f(s1)))
    print('%-46s passes with a seed below the record at the cut: rough %d, record %d' % ('', sum(any(v < x['record'] for v in x['bys']['0']) for x in r), sum(any(v < x['record'] for v in x['bys']['1']) for x in r)))


stat(lambda x: True, 'all passes where the record seeds ran')
stat(lambda x: x['rsrc'] == 'own slowcool', 'record made by our slowcool')
stat(lambda x: x['rsrc'] == 'public', 'record made by a public source')
stat(lambda x: x['rsrc'] == 'own slowcool' and x['top'], 'own slowcool record, top cell')
stat(lambda x: x['rsrc'] == 'own slowcool' and not x['top'], 'own slowcool record, other cells')
stat(lambda x: x['rsrc'] == 'own slowcool' and x['seeds'] == 8, 'own slowcool record, 8-seed passes')
stat(lambda x: x['rsrc'] == 'own slowcool' and x['seeds'] == 16, 'own slowcool record, 16-seed passes')
stat(lambda x: x['rsrc'] == 'own slowcool' and x['ngain_before'] == 1, 'own slowcool record, after the first gain')
stat(lambda x: x['rsrc'] == 'own slowcool' and x['ngain_before'] >= 2, 'own slowcool record, after 2+ gains')
ts = sorted(int(x['tag'].rsplit('_', 1)[1]) for x in R); mid = ts[len(ts) // 2]
stat(lambda x: int(x['tag'].rsplit('_', 1)[1]) < mid, 'earlier half of the record-start passes')
stat(lambda x: int(x['tag'].rsplit('_', 1)[1]) >= mid, 'later half')
