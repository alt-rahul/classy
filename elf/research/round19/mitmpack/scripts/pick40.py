"""Pick the kill-test puzzles: the 40 records of 200-300 instructions with the most cuts of 6+ (ties: more cuts of 5,
then longer, then id), and split them into two kernels of 20 with about equal expected oracle cost.
usage: python3 -B pick40.py OUTJSON [N=40]"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'package', 'kaggle', 'engines', 'mitmwalk'))
import mw_lib  # noqa: E402
from mw_lib import common  # noqa: E402

out = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 40
P = {p.id: p for p in common.load_puzzles()}
st = common.load_store()
rows = []
for k, rec in st.items():
    if not 200 <= rec['len'] <= 300:
        continue
    D = mw_lib.Dag(P[k], rec['prog'])
    cs = [len(D.cut(x)) for x in D.order if x in D.needed]
    n6 = sum(1 for c in cs if c >= 6)
    n5 = sum(1 for c in cs if c == 5)
    rows.append({'id': k, 'len': rec['len'], 'n6': n6, 'n5': n5, 'n7': sum(1 for c in cs if c >= 7), 'tag': rec.get('tag')})
rows.sort(key=lambda r: (-r['n6'], -r['n5'], -r['len'], r['id']))
top = rows[:N]
# expected oracle cost per variant ~ (cuts of 6+ at depth 5) * pool size^2-ish; snake split on n6 * len^2
cost = lambda r: (r['n6'] + 0.05 * r['n5']) * r['len'] ** 2
order = sorted(top, key=lambda r: -cost(r))
A, B = [], []
for i, r in enumerate(order):
    (A if i % 4 in (0, 3) else B).append(r)
res = {'n_records_200_300': len(rows), 'top': top, 'kernel_a': [r['id'] for r in A], 'kernel_b': [r['id'] for r in B],
       'cost_a': sum(cost(r) for r in A), 'cost_b': sum(cost(r) for r in B), 'store_total': sum(v['len'] for v in st.values())}
json.dump(res, open(out, 'w'), indent=1)
print('records of 200-300:', len(rows), ' store total', res['store_total'])
for r in top:
    print(r)
print('A', len(A), res['cost_a'], ','.join(res['kernel_a']))
print('B', len(B), res['cost_b'], ','.join(res['kernel_b']))
print('cut of 6+ of the 40th:', top[-1]['n6'], ' 41st:', rows[N]['n6'] if len(rows) > N else None)
