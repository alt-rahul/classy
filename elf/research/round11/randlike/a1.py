# Q1/Q2: random-like gains 28 Nov (1d32806) -> now: source, size, Jaccard, peak registers of given order
import sys, pickle
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import *
def peak(p, prog):
    # exact model: value alive from creation to last read as operand, per register
    n = len(prog); last = {}
    r = list(range(len(p.sv))) + [None] * (p.nreg - len(p.sv))  # register -> def id
    defs = [[-1, -1] for _ in p.sv]  # [born, lastuse]
    for k, (op, i, j, d) in enumerate(prog):
        defs[r[i]][1] = k; defs[r[j]][1] = k
        defs.append([k, -1]); r[d] = len(defs) - 1
    ev = [0] * (n + 2)
    for b, l in defs:
        if l < 0: continue
        # alive across steps b+1..l (as operand source); occupies during steps (b, l]
        ev[b + 1] += 1; ev[l + 1] -= 1
    pk = 0; c = 0; cnt = 0
    for k in range(n):
        c += ev[k]
        # at step k: values read at k still alive (counted), result may reuse a reg freed at k
        dying = sum(1 for _ in ())
        pk = max(pk, c)
    # precise: step k needs (#alive across k, i.e. lastuse > k and born < k) + 1
    need = []
    import bisect
    for k in range(n):
        pass
    return pk
def peak2(p, prog):
    r = list(range(len(p.sv))) + [None] * (p.nreg - len(p.sv)); born = [-1] * len(p.sv); lu = [-1] * len(p.sv)
    for k, (op, i, j, d) in enumerate(prog):
        lu[r[i]] = k; lu[r[j]] = k; born.append(k); lu.append(-1); r[d] = len(born) - 1
    n = len(prog); diff = [0] * (n + 2)
    for b, l in zip(born, lu):
        if l > b + 1 or (b == -1 and l >= 1):   # alive across steps b+1 .. l-1
            diff[b + 1] += 1; diff[l] -= 1
    c = 0; need = []
    for k in range(n):
        c += diff[k]; need.append(c + 1)
    m = max(need); return m, sum(1 for x in need if x == m)
if __name__ == '__main__':
    old = store('1d32806'); new = store('work'); rows = []
    for pid in sorted(P):
        if cls(pid) != 'rand': continue
        p = P[pid]; o = old[pid]; nw = new[pid]
        O = vals(p, o['prog']) - set(p.sv); N = vals(p, nw['prog']) - set(p.sv)
        rows.append(dict(pid=pid, fam=FAM[pid], nt=len(p.targets), dig=len(str(max(p.targets))), lo=o['len'], ln=nw['len'], to=o.get('tag'), tn=nw.get('tag'),
                         jac=len(O & N) / len(O | N), rem=len(O - N), add=len(N - O), po=peak2(p, o['prog']), pn=peak2(p, nw['prog']), dupo=o['len'] - len(O), dupn=nw['len'] - len(N)))
    pickle.dump(rows, open('a1.pkl', 'wb'))
    g = [r for r in rows if r['lo'] > r['ln']]
    print('rand puzzles', len(rows), 'improved', len(g), 'gain', sum(r['lo'] - r['ln'] for r in g))
    print('gain size hist', sorted(collections.Counter(r['lo'] - r['ln'] for r in g).items()))
    c = collections.defaultdict(lambda: [0, 0])
    for r in g: c[r['tn']][0] += 1; c[r['tn']][1] += r['lo'] - r['ln']
    for k, v in sorted(c.items(), key=lambda x: -x[1][1]): print('  %-70s puzzles %3d gain %4d' % (k, *v))
    import statistics as S
    print('jaccard quartiles', [round(x, 3) for x in S.quantiles([r['jac'] for r in g], n=10)])
    for lo_, hi_ in ((1, 1), (2, 3), (4, 6), (7, 99)):
        s = [r for r in g if lo_ <= r['lo'] - r['ln'] <= hi_]
        if s: print('gain %d-%d: n %d  median jac %.3f  median removed %d added %d' % (lo_, hi_, len(s), S.median(r['jac'] for r in s), S.median(r['rem'] for r in s), S.median(r['add'] for r in s)))
    print('peak old', sorted(collections.Counter(r['po'][0] for r in g).items())); print('peak new', sorted(collections.Counter(r['pn'][0] for r in g).items()))
    print('peak all rand now', sorted(collections.Counter(r['pn'][0] for r in rows).items()))
    print('unchanged rand: n', len(rows) - len(g), 'same set', sum(1 for r in rows if r['lo'] == r['ln'] and r['jac'] == 1))
    print('by family/digits:'); c = collections.defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        k = (r['fam'], r['dig']); c[k][0] += 1; c[k][1] += r['lo'] > r['ln']; c[k][2] += r['lo'] - r['ln']; c[k][3] += r['ln']
    for k in sorted(c): print('  ', k, 'n %d improved %d gain %d len_now %d (%.2f%%)' % (*c[k], 100 * c[k][2] / (c[k][3] + c[k][2])))
