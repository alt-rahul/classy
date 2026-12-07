# Register need of old and new programs at public gain events: given-order peak, and best peak fit48 reaches with a 44-register cap (3 s)
import sys, pickle, random, time, statistics as st
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn'); sys.path.insert(0, '/home/user/classy/elf/research/round9/regwall')
from lib import *
import fit48, valueset
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
ev, hist = pickle.load(open(S + 'events.pkl', 'rb'))
rnd = random.Random(11)
groups = {'alex_dump': [e for e in ev if e['v'] == 436 and e['src'].startswith('alex')], 'goodpjw': [e for e in ev if e['src'].startswith('goodpjw')], 'other': [e for e in ev if not e['src'].startswith(('alex', 'goodpjw'))]}
N = {'alex_dump': 24, 'goodpjw': 20, 'other': 12}
def need(p, prog):
    steps = valueset.prog_values(p.sv, prog, p.nreg); vals_, rec = valueset.steps_to_valueset(p.sv, steps)
    pk, o, rc = fit48.fit(p, vals_, rec, nreg=44, secs=3, rounds=1, seed=1, log=lambda *a: None)
    return pk
out = []; t0 = time.time()
for g, L in groups.items():
    for e in rnd.sample(L, min(N[g], len(L))):
        p = P[e['pid']]
        r = dict(g=g, pid=e['pid'], lo=e['lo'], ln=e['ln'], po=e['po'][0], pn=e['pn'][0], fo=need(p, e['prog0']), fn=need(p, e['prog']))
        out.append(r); print(r, flush=True)
pickle.dump(out, open('reg.pkl', 'wb'))
print('secs', time.time() - t0)
for g in groups:
    s = [r for r in out if r['g'] == g]
    print(g, 'n', len(s), 'given peak old', sorted(collections.Counter(r['po'] for r in s).items()), 'new', sorted(collections.Counter(r['pn'] for r in s).items()))
    print('   fit48 best peak (cap 44, 3 s) old', sorted(collections.Counter(r['fo'] for r in s).items()), 'new', sorted(collections.Counter(r['fn'] for r in s).items()))
