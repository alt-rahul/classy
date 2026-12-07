from lib import *
S='/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/'
rows = {r['id']: r for r in json.load(open('rows.json'))}
old = json.load(open(S+'best_1d32806.json')); new = load_store()
P = {p.id: p for p in load_puzzles('scored')}
A = collections.defaultdict(list)
for i, p in P.items():
    r = rows[i]
    if not r['hard']: continue
    a = set(v[0] for v in ssa(p, old[i]['prog'])); b = set(v[0] for v in ssa(p, new[i]['prog']))
    g = len(a) - len(b)
    A[r['fam']].append((g, len(a - b), len(b - a), len(a)))
for fam, L in sorted(A.items()):
    imp = [x for x in L if x[0] > 0]; same = [x for x in L if x[0] == 0]
    import statistics as st
    fr = [x[2] / x[3] for x in imp]
    print(fam, 'improved', len(imp), 'median gain', st.median(x[0] for x in imp), 'median new values %d (%.0f%% of program)' % (st.median(x[2] for x in imp), 100*st.median(fr)),
          '| share with <=10%% new values: %.2f, >=50%% new: %.2f' % (sum(f <= .1 for f in fr)/len(fr), sum(f >= .5 for f in fr)/len(fr)),
          '| unchanged-length puzzles with changed set: %d of %d' % (sum(1 for x in same if x[2] > 0), len(same)))
    # gain vs turnover
    lo = [x[0] for x in imp if x[2]/x[3] <= .15]; hi = [x[0] for x in imp if x[2]/x[3] > .15]
    print('    gain total from low-turnover (<=15%% new) programs: %d (%d puzzles); from high-turnover: %d (%d puzzles)' % (sum(lo), len(lo), sum(hi), len(hi)))
