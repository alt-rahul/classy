"""degraded stored programs (sanity control): k random targets get a 2-value detour, e.g. t = a + b becomes
t = (a + s) + (b - s) with s a start value. usage: degrade.py frac id... -> degr/<id>.json"""
import random
from common_lat import *
st = load_store(); frac = float(sys.argv[1]); os.makedirs('degr', exist_ok=True)
for pid in sys.argv[2:]:
    p = P[pid]; prog = st[pid]['prog']
    rec = lat.prune_needed(p, lat.value_dag(p, prog)[0])
    rng = random.Random(7); S = sorted(set(p.sv))
    T = [t for t in dict.fromkeys(p.targets) if t in rec]
    rng.shuffle(T); added = 0; goal = int(round(frac * len(prog)))
    for t in T:
        if added >= goal: break
        op, a, b = rec[t]
        for s in rng.sample(S, len(S)):
            if op == '+' and b > s: w1, w2, r1, r2, r = a + s, b - s, ('+', a, s), ('-', b, s), ('+', a + s, b - s)
            elif op == '-': w1, w2, r1, r2, r = a + s, b + s, ('+', a, s), ('+', b, s), ('-', a + s, b + s)
            elif op == '*': w1, w2, r1, r2, r = a * s, b * s, ('*', a, s), ('*', b, s), ('/', a * s * b * s // (s * s) * s, 1)
            else: continue
            if op == '*':   # t = (a*s) * b / s needs w1*b = t*s
                w1 = a * s; w2 = w1 * b; r1 = ('*', a, s); r2 = ('*', w1, b); r = ('/', w2, s)
            if max(w1, w2) > p.limit or min(w1, w2) < 1 or w1 in rec or w2 in rec or w1 in S or w2 in S or w1 == w2: continue
            rec[w1] = r1; rec[w2] = r2; rec[t] = r; added += 2; break
    pr = lat.schedule_many(p, rec, {}, tries=200)
    assert pr is not None and pcheck(p, pr) is None, pid
    json.dump(pr, open('degr/%s.json' % pid, 'w'))
    print(pid, 'stored', len(prog), 'degraded', len(pr), flush=True)
