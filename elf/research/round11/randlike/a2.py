# Events (program got shorter between sampled versions) on random-like puzzles in the public frontier dataset history
import sys, pickle, time
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import *
from a1 import peak2
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
H = pickle.load(open(S + 'hist.pkl', 'rb'))
H = [h for h in H if h[0] >= 260]
T0 = 1795827600  # placeholder, recomputed below
ev = []; lat = collections.Counter(); bad = 0
hist = collections.defaultdict(list)   # pid -> [(t, v, len, frozenset, src)]
for pid in sorted(P):
    if cls(pid) != 'rand': continue
    p = P[pid]; prev = None; sv = set(p.sv)
    for v, t, progs, src in H:
        pr = progs.get(pid)
        if pr is None: continue
        if prev is not None and pr == prev[0]: continue
        if check(p, pr): bad += 1; continue
        V = frozenset(vals(p, pr) - sv)
        if prev is not None:
            O = prev[1]
            if len(pr) < len(prev[0]):
                ev.append(dict(pid=pid, v=v, t=t, t0=prev[4], lo=len(prev[0]), ln=len(pr), src=src.get(pid, '?'), src0=prev[2], jac=len(O & V) / len(O | V), rem=len(O - V), add=len(V - O),
                               po=peak2(p, prev[0]), pn=peak2(p, pr), fam=FAM[pid], dig=len(str(max(p.targets))), O=O, N=V, prog=pr, prog0=prev[0]))
            elif len(pr) == len(prev[0]): lat['same set' if O == V else 'diff set'] += 1
            else: lat['longer'] += 1
        prev = (pr, V, src.get(pid, '?'), v, t)
        hist[pid].append((t, v, len(pr), V, src.get(pid, '?')))
pickle.dump((ev, dict(hist)), open(S + 'events.pkl', 'wb'))
print('versions', len(H), time.strftime('%d %b %H:%M', time.gmtime(H[0][1])), '->', time.strftime('%d %b %H:%M', time.gmtime(H[-1][1])), 'invalid', bad)
print('events', len(ev), 'gain', sum(e['lo'] - e['ln'] for e in ev), 'puzzles', len({e['pid'] for e in ev}), 'equal-length swaps', dict(lat))
print('step size hist', sorted(collections.Counter(e['lo'] - e['ln'] for e in ev).items()))
print('events per puzzle hist', sorted(collections.Counter(collections.Counter(e['pid'] for e in ev).values()).items()))
def short(s): return s.split(' (')[0].split(':')[0][:28]
c = collections.defaultdict(lambda: [0, 0, [], collections.Counter()])
for e in ev:
    k = short(e['src']); c[k][0] += 1; c[k][1] += e['lo'] - e['ln']; c[k][2].append(e['jac']); c[k][3][min(e['lo'] - e['ln'], 4)] += 1
import statistics as st
print('%-30s %6s %5s %8s  step1 step2 step3 step4+' % ('credited source of new program', 'events', 'gain', 'med jac'))
for k, x in sorted(c.items(), key=lambda z: -z[1][1]): print('%-30s %6d %5d %8.3f  %5d %5d %5d %5d' % (k, x[0], x[1], st.median(x[2]), x[3][1], x[3][2], x[3][3], x[3][4]))
# timing
d = collections.defaultdict(lambda: collections.Counter())
for e in ev: d[time.strftime('%m-%d', time.gmtime(e['t']))][short(e['src'])] += e['lo'] - e['ln']
srcs = [k for k, x in sorted(c.items(), key=lambda z: -z[1][1])][:6]
print('day    total  ' + '  '.join('%-14s' % s[:14] for s in srcs))
for day in sorted(d): print(day, '%6d  ' % sum(d[day].values()) + '  '.join('%-14d' % d[day][s] for s in srcs))
# jaccard classes
def jc(j): return 'A >=0.9 (local)' if j >= .9 else 'B 0.6-0.9 (descendant)' if j >= .6 else 'C 0.3-0.6' if j >= .3 else 'D <0.3 (different basin)'
c = collections.defaultdict(lambda: [0, 0, [], []])
for e in ev: k = jc(e['jac']); c[k][0] += 1; c[k][1] += e['lo'] - e['ln']; c[k][2].append(e['rem']); c[k][3].append(e['add'])
for k in sorted(c): print('%-26s events %4d gain %5d  median removed %4d added %4d' % (k, c[k][0], c[k][1], st.median(c[k][2]), st.median(c[k][3])))
print('same credited source before and after:', sum(1 for e in ev if short(e['src']) == short(e['src0'])), 'of', len(ev))
c = collections.Counter((short(e['src0']), short(e['src'])) for e in ev)
for k, n in c.most_common(12): print('  ', n, k)
print('jac by same/other source:', st.median([e['jac'] for e in ev if short(e['src']) == short(e['src0'])]), st.median([e['jac'] for e in ev if short(e['src']) != short(e['src0'])] or [0]))
print('subset events (new set is subset of old):', sum(1 for e in ev if e['N'] <= e['O']), ' add<=2:', sum(1 for e in ev if e['add'] <= 2))
print('peak old', sorted(collections.Counter(e['po'][0] for e in ev if e['po'][0] >= 44).items()), 'peak new', sorted(collections.Counter(e['pn'][0] for e in ev if e['pn'][0] >= 44).items()))
