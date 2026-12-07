# 20 Nov control program vs today's store: how much of the shared layer changed (where is the slack?)
import sys, glob, json
sys.path.insert(0, '/home/user/classy/elf/research/round12/decomp/src')
import dlib
st = json.load(open(dlib.ROOT + '/store/best.json')); PZ = dlib.load_puzzles()
for f in sorted(glob.glob('/home/user/classy/elf/research/round12/bigctl/in/*.txt')):
    p, prog = dlib.read_pblock(f); P = dlib.Prog(p, prog)
    Q = dlib.Prog(PZ[p.id], st[p.id]['prog'])
    so, sn = set(P.order), set(Q.order)
    cnt = {}
    for t in P.Tc:
        for v in P.anc[t]: cnt[v] = cnt.get(v, 0) + 1
    sh = {v for v in so if cnt[v] >= 2}
    # targets whose old ancestor set is kept entirely in the new program
    keep = sum(1 for t in P.Tc if P.anc[t] <= sn)
    print(p.id, 'old', P.n, 'new', Q.n, 'J %.2f' % (len(so & sn) / len(so | sn)), 'old shared(fan>=2) %d kept %d' % (len(sh), len(sh & sn)),
          'old private %d kept %d' % (len(so - sh), len((so - sh) & sn)), 'targets with old cone fully kept', keep)
