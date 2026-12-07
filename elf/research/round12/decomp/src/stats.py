# Window statistics on the bigctl control programs: |X| (sub-problem size) as a function of |W| for selection rules,
# and the encoding exactness check (sub length + |F| == program length).
import sys, random, glob, os
sys.path.insert(0, '/home/user/classy/elf/research/round12/decomp/src')
import dlib
IN = '/home/user/classy/elf/research/round12/bigctl/in/'
for f in sorted(glob.glob(IN + '*.txt')):
    p, prog = dlib.read_pblock(f)
    P = dlib.Prog(p, prog)
    assert P.n == len(prog), (P.n, len(prog))
    # fan-out of each target's private cone
    cnt = {}
    for t in P.Tc:
        for v in P.anc[t]: cnt[v] = cnt.get(v, 0) + 1
    priv = sorted([sum(1 for v in P.anc[t] if cnt[v] == 1) for t in P.Tc], reverse=True)
    rng = random.Random(1)
    res = {}
    for k in (1, 2, 4, 8, 12, 16, 20):
        xs = []
        for r in range(20):
            W = rng.sample(P.Tc, k); F, X = P.split(W)
            txt, info = P.sub_pblock(W)
            assert len(X) + len(F) == P.n
            xs.append(len(X))
        res[k] = sum(xs) / len(xs)
    print(p.id, 'n', P.n, 'T', len(P.Tc), 'anc mean %.0f' % (sum(len(a) for a in P.anc.values()) / len(P.Tc)), 'priv', priv[:5], 'sum priv', sum(priv),
          ' |X| by |W|:', ' '.join('%d:%.0f' % (k, v) for k, v in res.items()))
