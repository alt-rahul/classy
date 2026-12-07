# Q2/Q3: closeness of each new program to everything seen earlier (public history + what we held), recombination and near-set tests
import sys, pickle, time, statistics as st
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import *
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
ev, hist = pickle.load(open(S + 'events.pkl', 'rb'))
Hall = pickle.load(open(S + 'hist.pkl', 'rb'))
C = pickle.load(open('/home/user/classy/elf/research/round10/learn/corpus.pkl', 'rb'))   # pid -> set -> (len, t, src); what we held (store snapshots + pool)
# public history incl. versions 100..259 (25-27 Nov)
pub = collections.defaultdict(dict)
for v, t, progs, src in Hall:
    for pid in {e['pid'] for e in ev}:
        pr = progs.get(pid)
        if pr is None: continue
        key = json.dumps(pr)
        if key in pub[pid]: continue
        pub[pid][key] = (t, frozenset(vals(P[pid], pr) - set(P[pid].sv)), len(pr))
def jac(a, b): return len(a & b) / len(a | b)
def short(s): return s.split(' (')[0].split(':')[0][:28]
rows = []
for e in ev:
    N = e['N']; pid = e['pid']
    earlier_pub = [(V, L) for (t, V, L) in pub[pid].values() if t < e['t'] and V != N]
    held = [(V, x[0]) for V, x in C.get(pid, {}).items() if x[0] > e['ln'] and V != N]     # longer programs we hold/held: cannot be the new one or its descendants
    held_old = [(V, x[0]) for V, x in C.get(pid, {}).items() if x[0] > e['ln'] and x[1] < e['t'] and V != N]
    jp = max((jac(N, V) for V, L in earlier_pub), default=0); jh = max((jac(N, V) for V, L in held), default=0); jho = max((jac(N, V) for V, L in held_old), default=0)
    U = set().union(*[V for V, L in earlier_pub + held_old]) if earlier_pub or held_old else set()
    best1 = max((len(N & V) for V, L in earlier_pub + held_old), default=0)
    near = min((len(N - V) for V, L in earlier_pub + held_old), default=999)   # values of N missing from the closest earlier set
    rows.append(dict(e, jp=jp, jh=jh, jho=jho, cov_union=len(N & U) / len(N), cov_best=best1 / len(N), near=near, novel=len(N - U), nheld=len(held_old), npub=len(earlier_pub)))
pickle.dump([{k: v for k, v in r.items() if k not in ('O', 'N', 'prog', 'prog0')} for r in rows], open('a3.pkl', 'wb'))
q = lambda xs: [round(x, 3) for x in st.quantiles(xs, n=4)]
print('events', len(rows))
print('Jaccard new vs immediate predecessor   quartiles', q([r['jac'] for r in rows]))
print('max Jaccard new vs any earlier public   quartiles', q([r['jp'] for r in rows]))
print('max Jaccard new vs any longer set we hold quartiles', q([r['jh'] for r in rows]), ' (held before the event:', q([r['jho'] for r in rows]), ')')
print('earlier sets per event: public median', st.median(r['npub'] for r in rows), 'held median', st.median(r['nheld'] for r in rows))
for lab, f in (('all', lambda r: True), ('alexchilton 30 Nov dump', lambda r: r['v'] == 436 and r['src'].startswith('alex')), ('goodpjw2008', lambda r: r['src'].startswith('goodpjw')), ('others', lambda r: not r['src'].startswith(('alex', 'goodpjw'))), ('after 1 Dec', lambda r: r['t'] > 1796083200)):
    s = [r for r in rows if f(r)]
    if not s: continue
    g = sum(r['lo'] - r['ln'] for r in s)
    print('\n%s: events %d gain %d' % (lab, len(s), g))
    print('  jac to predecessor median %.3f | max jac to any earlier public %.3f | to any set we held before %.3f' % (st.median(r['jac'] for r in s), st.median(r['jp'] for r in s), st.median(r['jho'] for r in s)))
    print('  share of new values present in ANY earlier program (union): median %.3f ; in the single closest: %.3f ; novel values per event median %d' % (st.median(r['cov_union'] for r in s), st.median(r['cov_best'] for r in s), st.median(r['novel'] for r in s)))
    print('  events with <=2 values missing from the closest earlier set (same/near set, i.e. schedule or local win): %d (gain %d); fully covered by union of earlier sets (pure recombination possible): %d (gain %d)' % (
        sum(1 for r in s if r['near'] <= 2), sum(r['lo'] - r['ln'] for r in s if r['near'] <= 2), sum(1 for r in s if r['novel'] == 0), sum(r['lo'] - r['ln'] for r in s if r['novel'] == 0)))
    print('  near (values missing from closest earlier set) quartiles', q([r['near'] for r in s]), ' held-close (jho>=0.6): %d events' % sum(1 for r in s if r['jho'] >= .6), ' jho>=0.9: %d' % sum(1 for r in s if r['jho'] >= .9))
    print('  dup instructions (len - distinct values): old programs with any %d, new %d' % (sum(1 for r in s if r['lo'] > len(r['O'])), sum(1 for r in s if r['ln'] > len(r['N']))))
