"""distinct target divisors per multiplicative / shared hard puzzle -> divcount.json"""
import csv, json
from common_lat import *
st = load_store()
rows = [r for r in csv.DictReader(open(os.path.join(ROOT, 'research/round9/theory/puzzle_table.csv')))]
out = []
for r in rows:
    if r['family'] not in ('multiplicative', 'shared') or r['hard'] != '1': continue
    p = P[r['id']]
    fac = lat.factorize(p.targets)
    ds = set()
    for t in p.targets:
        d = lat.divisors(fac[t], cap=200000)
        if d: ds.update(d)
    hrec, _ = lat.hint_of(p, st[p.id]['prog'])
    isdiv = sum(1 for v in hrec if v in ds)
    out.append({'id': p.id, 'fam': r['family'], 'ndiv': len(ds), 'len': st[p.id]['len'], 'vals': len(hrec), 'isdiv': isdiv,
                'targets': len(p.targets), 'digits': int(r['digits'])})
json.dump(out, open('divcount.json', 'w'), indent=0)
for fam in ('multiplicative', 'shared'):
    o = sorted([x for x in out if x['fam'] == fam], key=lambda x: x['ndiv'])
    print(fam, len(o), 'isdiv frac %.2f' % (sum(x['isdiv'] for x in o) / sum(x['vals'] for x in o)))
    for x in o[:40]: print(' ', x)
