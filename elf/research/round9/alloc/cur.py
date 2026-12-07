# what the current fleet policy feeds a TPU session / CPU kernel: class mix of the lineage pool and the fresh queue
import collections
from lib import *
now = snap('HEAD')
st = json.load(open(R + '/store/kaggle_state.json'))
print('state keys', [k for k in st][:30])
fresh = st.get('fresh', {})
pool = [json.loads(l) for l in open(R + '/store/lineage_pool.jsonl')]
close = [r for r in pool if r['k'] in now and 0 <= r['len'] - now[r['k']] <= 1 and r['len'] >= 20 and not r.get('replay')]
def mix(ks):
    c = collections.Counter(pclass(k) for k in ks); n = max(1, sum(c.values()))
    return {a: '%d (%.0f%%)' % (b, 100 * b / n) for a, b in sorted(c.items())}
print('lineage pool', len(pool), 'close (<= +1)', len(close), 'by class', mix([r['k'] for r in close]), 'untried', sum(r.get('tries', 0) == 0 for r in close))
print('  close lineages by tries:', sorted(collections.Counter(min(r.get('tries', 0), 5) for r in close).items()))
print('  replay entries', collections.Counter((r.get('replay'), r.get('secs')) for r in pool if r.get('replay')))
print('fresh queue', len(fresh), mix(fresh))
print('puzzles (len >= 20) by class', mix([k for k in now if now[k] >= 20]), ' instructions', {c: sum(now[k] for k in now if pclass(k) == c) for c in ('rand', 'pure', 'small')})
cov = st.get('cov2', {})
for c in ('rand', 'pure', 'small'):
    ks = [k for k in now if pclass(k) == c and now[k] >= 20]
    print('  coverage so far (CPU-h per puzzle, fleet cov2):', c, '%.2f' % (sum(cov.get(k, 0) for k in ks) / 3600 / len(ks)), 'puzzles', len(ks))
print('arms', {a: (round(v['cpu_s'] / 3600, 1), v.get('merged'), v.get('kgain')) for a, v in st.get('arms', {}).items()})
print('slots', json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ('status', 'profile', 'launched', 'version', 'n_tasks', 'arms')} for k, v in st.get('slots', {}).items()})[:1500])
# class mix of the public's changed puzzles (= what the fresh queue will contain): events 1-4 Dec and the 28 Nov - 7 Dec diff
ev = events()
print('public events 1-4 Dec by class (puzzles):', mix([k for u, k, o, n, a in ev if u >= '2026-12-01']))
