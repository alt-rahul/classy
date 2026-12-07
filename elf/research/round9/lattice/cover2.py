"""control diagnostics: overlap of the stored program with the weak program and with the universe around it.
usage: cover2.py weakdir id..."""
from common_lat import *
st = load_store(); wdir = sys.argv[1]
print('id stored weak | stored non-target values: shared with weak, in U(weak) pairs, in U(weak) full | U pairs, U full')
for pid in sys.argv[2:]:
    p = P[pid]; weak = json.load(open('%s/%s.json' % (wdir, pid)))
    hw, _ = lat.hint_of(p, weak); hs, _ = lat.hint_of(p, st[pid]['prog'])
    T = set(p.targets); nt = [v for v in hs if v not in T]
    Up = set(lat.build_universe(p, set(hw), mode='pairs')[0]); Uf = set(lat.build_universe(p, set(hw), mode='full')[0])
    print(pid, st[pid]['len'], len(weak), '|', len(nt), sum(1 for v in nt if v in hw), sum(1 for v in nt if v in Up),
          sum(1 for v in nt if v in Uf), '|', len(Up), len(Uf), flush=True)
