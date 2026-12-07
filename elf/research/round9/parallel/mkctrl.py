# positive controls: planted instances in the value-set model (starts = a random pool; no program needed)
import random, sys
rnd = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1); kind = sys.argv[1]
L = 1 << 42
k = [rnd.randrange(1 << 18, 1 << 20) for _ in range(40)]
w = k[0] + k[1]; y1 = w * k[2]; X1 = y1 + k[3]; y2 = w * k[4]; X2 = y2 - k[5]      # optimal: 5 values (w, y1, X1, y2, X2)
vals = []; starts = list(k)
def alt(X, depth):   # a private chain of `depth` intermediates ending in X, closed by a fresh start value
    a, b, c = rnd.sample(k[6:], 3); v = a * b; out = [v]
    for _ in range(depth - 1): v = v + rnd.choice(k[6:]); out.append(v)
    s = X - v; assert 0 < s
    starts.append(s); return out + [X]
if kind == 'hub':      # each target alone: f=2, rebuild needs 2 new (neutral); jointly f12=4, hub needs 3 -> win 6 -> 5
    vals = alt(X1, 2) + alt(X2, 2)
elif kind == 'single':  # X1 has a 3-chain, a 2-new rebuild exists -> single win
    vals = alt(X1, 3)
    X2 = None
T = [X1] + ([X2] if X2 else [])
print(L, len(starts), len(T), len(vals)); print(*starts); print(*T); print(*vals)
