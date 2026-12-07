# Make window sub-problem P-blocks for the tuning runs: 12 control puzzles x NW windows per size (random selection, fixed seeds)
import sys, random, glob, json
sys.path.insert(0, '/home/user/classy/elf/research/round12/decomp/src')
import dlib
IN = '/home/user/classy/elf/research/round12/bigctl/in/'
OUT = '/home/user/classy/elf/research/round12/decomp/tmp/sub/'
NW = int(sys.argv[1]); sizes = [int(x) for x in sys.argv[2].split(',')]
meta = {}
for f in sorted(glob.glob(IN + '*.txt')):
    p, prog = dlib.read_pblock(f); P = dlib.Prog(p, prog)
    for ws in sizes:
        for w in range(NW):
            rng = random.Random(1000 * ws + w + 7)
            T = list(P.Tc); rng.shuffle(T); W = []
            for t in T:
                W.append(t)
                if len(P.split(W)[1]) >= ws: break
            txt, info = P.sub_pblock(W)
            name = '%s_w%d_%d' % (p.id[-4:], ws, w)
            open(OUT + name + '.txt', 'w').write(txt)
            meta[name] = dict(pid=p.id, nW=len(W), nX=len(info['X']), nF=len(info['F']))
json.dump(meta, open(OUT + 'meta.json', 'w'), indent=0)
print(len(meta), 'windows')
