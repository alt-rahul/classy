"""how much of the stored program lies in the universe built around a weak program."""
import sys, collections
from common_lat import *
st = load_store(); wdir = sys.argv[1]
for pid in sys.argv[2:]:
    p = P[pid]; weak = json.load(open('%s/%s.json' % (wdir, pid)))
    hw, _ = lat.hint_of(p, weak); hs, _ = lat.hint_of(p, st[pid]['prog'])
    U, info = lat.build_universe(p, set(hw), cap=10**9)
    Us = set(U)
    S = set(p.sv); T = set(p.targets)
    fac = lat.factorize(T); td = set()
    for t in T: td |= set(lat.divisors(fac[t]))
    C = sorted(set(hw) | S); nb = set()
    for i, a in enumerate(C):
        for b in C[i:]:
            for v in (a + b, b - a, a * b, b // a if b % a == 0 else 0):
                if 1 <= v < 10**5: nb.add(v)
    cat = collections.Counter(); miss = []
    for v in hs:
        if v in T: cat['target'] += 1
        elif v in hw: cat['inweak'] += 1
        elif v in td: cat['tdiv'] += 1
        elif v in nb: cat['pairnb'] += 1
        elif v in Us: cat['tpm/div'] += 1
        else: cat['MISS'] += 1; miss.append(v)
    small_miss = sum(1 for v in miss if v < 10**5)
    print(pid, 'stored vals', len(hs), dict(cat), 'U', len(U), 'miss small', small_miss, 'e.g.', sorted(miss)[:8], flush=True)
