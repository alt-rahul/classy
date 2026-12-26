"""Positive control: planted joint moves. From record N make N' (1 longer) by deleting a value q with 2-3 users and
re-deriving every user through its own fresh value. Going back needs all users to switch to the hub q at once
(each switch alone is equal-length). Then run the same sweep as the kill test on N'."""
import sys, json, time, pickle, random
sys.path.insert(0, '/home/user/classy/elf/research/round19/multi/scripts')
import jln
from dag import load_puzzles, defs_of, gc, users_of
P = load_puzzles(); pid = 'scored_0857'
mode = sys.argv[1]; nplant = int(sys.argv[2])
for l in open('/home/user/classy/elf/research/round19/moves/runs/events.jsonl'):
    e = json.loads(l)
    if e['pid'] == pid and e['date'] >= '2026-12-22' and e['old']['len'] - e['new']['len'] >= 3: break
p = P[pid]; S = set(p['sv']); T = set(p['targets'])
D, order = defs_of(e['old']['prog'], p['sv'], p['nreg']); D = gc(D, p['targets'], S)
rec = pickle.load(open('runs/uni_0857.pkl', 'rb'))
U = users_of(D)
def acyclic(DD):
    state = {}
    def visit(v):
        if v in S: return True
        if state.get(v) == 2: return True
        if state.get(v) == 1 or v not in DD: return False
        state[v] = 1
        ok = all(visit(x) for x in DD[v][1:])
        state[v] = 2
        return ok
    import sys as _s; _s.setrecursionlimit(10000)
    return all(visit(v) for v in list(DD))
plants = []
rng = random.Random(1)
qs = [q for q in sorted(D) if q not in T and 2 <= len(U.get(q, ())) <= 3]
rng.shuffle(qs)
for q in qs:
    users = sorted(U[q]); alts = []
    for t in users:
        a = []
        for r in sorted(rec[t]):
            fresh = [x for x in r[1:] if x not in D and x not in S]
            if len(fresh) != 1 or q in r[1:]: continue
            u = fresh[0]
            ur = [rr for rr in rec.get(u, ()) if all(x in S or (x in D and x != q and x != t) for x in rr[1:])]
            if ur: a.append((r, u, sorted(ur)[0]))
        alts.append(a)
    if not all(alts): continue
    for _ in range(20):
        ch = [rng.choice(a) for a in alts]
        if len({c[1] for c in ch}) < len(ch): continue
        DD = {v: tuple(d) for v, d in D.items() if v != q}
        for t, (r, u, ur) in zip(users, ch): DD[t] = r; DD[u] = ur
        if not acyclic(DD): continue
        DD = gc(DD, p['targets'], S)
        if len(DD) != len(D) - 1 + len(users) or not all(x in S or x in DD for x in D[q][1:]): continue
        plants.append(dict(q=q, users=users, DD=DD)); break
    if len(plants) >= nplant: break
print('plants', len(plants), [(pl['q'].bit_length(), len(pl['users'])) for pl in plants], flush=True)
if mode == 'list': sys.exit()
res = []
for pl in plants:
    DD = pl['DD']; t0 = time.time()
    rec2 = jln.build_universe(p['sv'], DD, p['targets'], p['limit'], 150, 150, lambda s: None)
    cs = sorted(DD)[::2]
    newD, stats = jln.sweep(p['sv'], DD, p['targets'], rec2, 20, 5, None, centres=cs, stop_first=True)
    r = dict(q_bits=pl['q'].bit_length(), users=len(pl['users']), planted_len=len(DD), base_len=len(D),
             found_len=len(newD) if newD else None, hub_back=bool(newD and pl['q'] in newD), stats=stats, secs=round(time.time() - t0))
    print(r, flush=True); res.append(r)
    json.dump(res, open('data/plant_control.json', 'w'), indent=1)
