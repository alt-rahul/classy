# How far the window drift moved each program at equal or lower length: Jaccard of value sets (final vs start), shared-layer
# (fan-out >= 2 in the start program) values replaced, and validity of the final program.
import sys, glob, os, json
sys.path.insert(0, '/home/user/classy/elf/research/round12/decomp/src')
import dlib
B = '/home/user/classy/elf/research/round12/decomp/'
pre = sys.argv[1] if len(sys.argv) > 1 else 'ab_dec'
for f in sorted(glob.glob(B + 'out/%s*.final.json' % pre)):
    tag = os.path.basename(f)[:-11]
    summ = [json.loads(l)['summary'] for l in open(B + 'out/' + tag + '.jsonl') if '"summary"' in l]
    if not summ: continue
    s = summ[0]; pid = s['pid']
    inp = s['args']['inp']
    if inp: p, prog = dlib.read_pblock(inp)
    else: p = dlib.load_puzzles()[pid]; prog = json.load(open(dlib.ROOT + '/store/best.json'))[pid]['prog']
    P0 = dlib.Prog(p, prog); fin = json.load(open(f))[pid]; P1 = dlib.Prog(p, fin)
    a, b = set(P0.order), set(P1.order)
    cnt = {}
    for t in P0.Tc:
        for v in P0.anc[t]: cnt[v] = cnt.get(v, 0) + 1
    sh = {v for v in a if cnt[v] >= 2}
    print('%-22s %4d -> %4d  drifts %3d  windows %3d  J %.2f  shared kept %3d of %3d  valid %s' % (tag, len(prog), len(fin), s['drifts'], s['windows'],
          len(a & b) / len(a | b), len(sh & b), len(sh), dlib.check(p, fin) is None))
