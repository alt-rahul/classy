# All programs we hold per puzzle (store snapshots in git + lineage pool + its git history), as value sets.
from lib import *
import pickle
revs = subprocess.check_output(['git', '-C', R, 'log', '--format=%h %ct', '--', 'store/best.json']).decode().split('\n')
C = collections.defaultdict(dict)   # pid -> frozenset(values) -> (len, first_seen_time, src)
def add(pid, prog, t, src):
    if pid not in P: return
    V = frozenset(vals(P[pid], prog) - set(P[pid].sv))
    cur = C[pid].get(V)
    if cur is None or t < cur[1]: C[pid][V] = (len(V), t, src)
for line in reversed([l for l in revs if l]):
    h, t = line.split()
    try: st = store(h)
    except Exception as e: continue
    for pid, rec in st.items(): add(pid, rec['prog'], int(t), 'store:' + h)
import time
for pid, rec in store('work').items(): add(pid, rec['prog'], int(time.time()), 'store:work')
prevs = subprocess.check_output(['git', '-C', R, 'log', '--format=%h %ct', '--', 'store/lineage_pool.jsonl']).decode().split('\n')
def pool(txt, t, src):
    for l in txt.split('\n'):
        if l.strip():
            try: r = json.loads(l)
            except ValueError: continue
            add(r['k'], r['p'], r.get('t', t) if isinstance(r.get('t'), (int, float)) else t, src + ':' + str(r.get('src', r.get('tag', ''))))
for line in reversed([l for l in prevs if l]):
    h, t = line.split(); pool(subprocess.check_output(['git', '-C', R, 'show', h + ':./store/lineage_pool.jsonl']).decode(), int(t), 'pool')
pool(open(R + '/store/lineage_pool.jsonl').read(), int(time.time()), 'pool')
pickle.dump(dict(C), open('corpus.pkl', 'wb'))
n = sum(len(v) for v in C.values()); print('programs', n, 'puzzles', len(C))
pure = [pid for pid in C if cls(pid) == 'pure']; print('pure programs', sum(len(C[p]) for p in pure))
