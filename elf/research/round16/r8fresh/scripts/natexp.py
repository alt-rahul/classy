"""Natural experiment: python3 -I research/round16/r8fresh/scripts/natexp.py   (needs data/passes.json, data/changes.json)
Every harvested slowcool pass by the age and the source of the record it ran against (at the kernel's push)."""
import os, json, csv, collections
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..')); D = os.path.join(H, '../data')
rows = json.load(open(os.path.join(D, 'passes.json'))); ch = json.load(open(os.path.join(D, 'changes.json')))
ex = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/exclude.json'))); fleo = set(ex.get('fleongg_credited', []))
csv.field_size_limit(10 ** 9)
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
for x in rows:
    t = int(x['tag'].rsplit('_', 1)[1]); c = [e for e in ch[x['k']] if e[0] <= t + 3600] or ch[x['k']][:1]
    e = [e for e in c if e[2] == x['record']]; e = e[0] if e else c[-1]
    x['age_h'] = (t - e[0]) / 3600; tag = e[3]
    x['rsrc'] = 'own slowcool' if 'slowcool' in tag else 'public' if tag.startswith('pub') else 'own other'
    x['rtag'] = tag; x['ipt'] = x['record'] / nt[x['k']]; x['fam'] = fam[x['k']]
    x['top'] = x['fam'] != 'multiplicative' and (x['ipt'] >= 3.9 or x['fam'] == 'independent')
    x['fl'] = x['k'] in fleo
json.dump(rows, open(os.path.join(D, 'passes2.json'), 'w'))


def tab(name, sel):
    r = [x for x in rows if sel(x)]
    if not r: print('%-66s 0 passes' % name); return
    h = sum(x['cpu'] for x in r); g = sum(x['gain'] for x in r); n = sum(x['gained'] for x in r)
    print('%-66s passes %3d gated %3d hits %2d (%2.0f%%) gain %2d CPU-h %6.1f per CPU-h %.3f' % (name, len(r), sum(x['state'] == 'gated' for x in r), n, 100 * n / len(r), g, h, g / h if h else 0))


first = lambda x: x['npass'] == 1
bands = [(0, 24), (24, 72), (72, 168), (168, 1e9)]
print('FIRST passes (no selection by our own earlier result), by the source and age of the record at the push')
for src in ('public', 'own slowcool', 'own other'):
    for lo, hi in bands: tab('%s, record age %g-%g h' % (src, lo, hi), lambda x: first(x) and x['rsrc'] == src and lo <= x['age_h'] < hi)
print('\nFIRST passes, public record, top cells only (T 3,600 s cells)')
for lo, hi in bands: tab('top cell, public record age %g-%g h' % (lo, hi), lambda x: first(x) and x['top'] and x['rsrc'] == 'public' and lo <= x['age_h'] < hi)
print('FIRST passes, public record, the other cells')
for lo, hi in bands: tab('other cells, public record age %g-%g h' % (lo, hi), lambda x: first(x) and not x['top'] and x['rsrc'] == 'public' and lo <= x['age_h'] < hi)
print('\nFIRST passes, public record: fleongg-credited puzzles apart')
for fl in (True, False):
    for lo, hi in ((0, 72), (72, 1e9)): tab('%s, public record age %g-%g h' % ('fleongg credited' if fl else 'not fleongg', lo, hi), lambda x: first(x) and x['fl'] == fl and x['rsrc'] == 'public' and lo <= x['age_h'] < hi)
print('\nALL passes by record source and age')
for src in ('public', 'own slowcool', 'own other'):
    for lo, hi in bands: tab('%s, record age %g-%g h' % (src, lo, hi), lambda x: x['rsrc'] == src and lo <= x['age_h'] < hi)
print('\nLATER passes (2nd and on) against a public record (the record was lowered by the public after our pass, or never ours)')
for lo, hi in ((0, 72), (72, 1e9)): tab('later pass, public record age %g-%g h' % (lo, hi), lambda x: not first(x) and x['rsrc'] == 'public' and lo <= x['age_h'] < hi)
print('\npasses against a public record younger than 72 h:')
for x in sorted((x for x in rows if x['rsrc'] == 'public' and x['age_h'] < 72), key=lambda x: x['age_h']):
    print('  %s %-16s pass %d T %s %-5s %-5s ipt %.2f rec %3d age %5.1f h %-28s start %s best %s %s%s' % (x['k'], x['tag'][4:], x['npass'], x['T'], x['state'], x['fam'][:5], x['ipt'], x['record'], x['age_h'], x['rtag'][:28],
          x['starts'] or x['start'], '%+d' % (x['best'] - x['record']) if x['best'] else '-', 'GAIN' if x['gained'] else '', ' fleongg' if x['fl'] else ''))
