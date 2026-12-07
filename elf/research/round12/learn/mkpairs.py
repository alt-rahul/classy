# Build (longer, shorter) value-set pairs per puzzle.  Sources: public history (hist.pkl, ishankarnick frontier dataset, Apache 2.0),
# round 10 corpus pairs (store git snapshots + lineage pool).  Output: data/pairs.pkl = list of dict(pid, cls, src, O, N)
import sys, pickle, collections
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import *
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
H = pickle.load(open(S + 'hist.pkl', 'rb'))
out = []; seen = set(); bad = 0
for pid in sorted(P):
    p = P[pid]; sv = set(p.sv); prev = None; c = cls(pid)
    for v, t, progs, src in H:
        pr = progs.get(pid)
        if pr is None or (prev is not None and pr == prev[0]): continue
        if check(p, pr): bad += 1; continue
        V = frozenset(vals(p, pr) - sv)
        if prev is not None and len(V) < len(prev[1]):
            k = (pid, prev[1], V)
            if k not in seen: seen.add(k); out.append(dict(pid=pid, cls=c, src='pub', O=prev[1], N=V, v=v))
        prev = (pr, V)
npub = len(out)
for r in pickle.load(open('/home/user/classy/elf/research/round10/learn/pairs.pkl', 'rb')):
    pid, fam, lb, la, dab, dba, sb, B, A = r
    k = (pid, A, B)
    if k in seen: continue
    seen.add(k); out.append(dict(pid=pid, cls='pure', src='corpus', O=A, N=B, v=0))
pickle.dump(out, open('data/pairs.pkl', 'wb'))
print('pairs', len(out), 'public', npub, 'invalid', bad)
for s in ('pub', 'corpus'):
    for c in ('pure', 'rand', 'small'):
        L = [e for e in out if e['src'] == s and e['cls'] == c]
        if not L: continue
        import statistics as st
        print(s, c, len(L), 'puzzles', len({e['pid'] for e in L}), 'med gain', st.median(len(e['O']) - len(e['N']) for e in L), 'med added', st.median(len(e['N'] - e['O']) for e in L), 'med |O|', st.median(len(e['O']) for e in L))
