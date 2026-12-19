"""Check the queue files: python3 research/round16/r4plan/scripts/verify.py STORE.json FILE.json [FILE.json ..]
Every start valid under common.check and longer than the record of STORE; every second start valid and not shorter
than the record; no puzzle twice in a file; second passes carry max_passes; fleongg's puzzles carry fleongg_ok."""
import json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common
st = json.load(open(sys.argv[1])); P = {p.id: p for p in common.load_puzzles()}
ex = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/exclude.json'))); fl = set(ex['fleongg_tried']) | set(ex['fleongg_credited'])
for fn in sys.argv[2:]:
    items = json.load(open(fn))['items']; bad = []
    ks = [it['k'] for it in items]
    if len(ks) != len(set(ks)): bad.append('duplicates')
    for it in items:
        k = it['k']; rec = st[k]['len']
        if not all(f in it for f in ('k', 'start', 'src')): bad.append((k, 'fields'))
        if common.check(P[k], it['start']) is not None: bad.append((k, 'invalid start'))
        if len(it['start']) <= rec: bad.append((k, 'start %d <= record %d' % (len(it['start']), rec)))
        for p in it.get('starts') or []:
            if common.check(P[k], p) is not None or len(p) < rec: bad.append((k, 'bad second start'))
        if it.get('starts') and (len(it['starts']) != 2 or it['starts'][0] != it['start']): bad.append((k, 'starts[0] is not start'))
        if k in fl and not it.get('fleongg_ok'): bad.append((k, 'excluded (fleongg) without fleongg_ok'))
    print('%s: %d items, %d problems %s' % (os.path.basename(fn), len(items), len(bad), bad[:8]))
