"""Window driver (round 12 decomp): windowed large-neighbourhood search with the unmodified triwalk engine.

python3 -I drive.py --pid ID (--in PBLOCKFILE | --store) --budget CPU_S --seed S --wsize N --select rand|clus|priv
                    --tw SECS [--drift 0|1] [--eargs "..."] --tag TAG
Per window: pick targets W (until the sub-problem has >= wsize values), build the sub-problem (starts B + F), run the engine
for tw CPU-s, decode its R (or V, with --drift) block, splice S' = F + new window values, re-schedule into 48 registers with
the engine's scheduler + strong retry (bin/sched), validate with src/validate.py, accept if shorter (or equal and different
with --drift). Logs one JSON line per window to out/TAG.jsonl and the final program to out/TAG.final.json.
CPU = engine + scheduler children + this process (os.times).
"""
import sys, os, json, random, time, argparse, hashlib
sys.path.insert(0, '/home/user/classy/elf/research/round12/decomp/src')
import dlib  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--pid', required=True); ap.add_argument('--in', dest='inp'); ap.add_argument('--store', action='store_true')
ap.add_argument('--budget', type=float, default=600); ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--wsize', default='70'); ap.add_argument('--select', default='rand')
ap.add_argument('--tw', default='10'); ap.add_argument('--drift', type=int, default=0)
ap.add_argument('--eargs', default=''); ap.add_argument('--tag', required=True)
ap.add_argument('--schedreps', type=int, default=3)
a = ap.parse_args()

OUT = dlib.D + '/out/'
if a.inp:
    p, prog = dlib.read_pblock(a.inp)
else:
    P_ = dlib.load_puzzles(); p = P_[a.pid]
    prog = json.load(open(dlib.ROOT + '/store/best.json'))[a.pid]['prog']
assert dlib.check(p, prog) is None, 'input invalid'
start_len = len(prog)
rng = random.Random(a.seed * 1000003 + int(hashlib.md5(a.pid.encode()).hexdigest()[:8], 16))
meter = dlib.CpuMeter()
logf = open(OUT + a.tag + '.jsonl', 'w')
cur, curP = prog, dlib.Prog(p, prog)
assert curP.n == len(cur)
eargs = a.eargs.split()
WS = [int(x) for x in a.wsize.split(',')]; SEL = a.select.split(','); TWS = [float(x) for x in a.tw.split(',')]


def pick_window(P, sel, wsize):
    T = list(P.Tc)
    if sel == 'rand':
        rng.shuffle(T); W = []
        for t in T:
            W.append(t)
            if len(P.split(W)[1]) >= wsize: break
        return W
    if sel == 'clus':
        W = [rng.choice(T)]; U = set(P.anc[W[0]])
        while len(P.split(W)[1]) < wsize and len(W) < len(T):
            best, bs = None, -1
            for t in T:
                if t in W: continue
                s = len(P.anc[t] & U) / len(P.anc[t]) + 1e-3 * rng.random()
                if s > bs: best, bs = t, s
            W.append(best); U |= P.anc[best]
        return W
    if sel == 'priv':
        cnt = {}
        for t in T:
            for v in P.anc[t]: cnt[v] = cnt.get(v, 0) + 1
        wt = {t: 1 + sum(1 for v in P.anc[t] if cnt[v] == 1) for t in T}
        W = []
        while len(P.split(W)[1]) < wsize and len(W) < len(T):
            rest = [t for t in T if t not in W]; tot = sum(wt[t] ** 2 for t in rest); r = rng.random() * tot
            for t in rest:
                r -= wt[t] ** 2
                if r <= 0: break
            W.append(t)
        return W
    raise ValueError(sel)


def setkey(P):
    return hashlib.md5(','.join(map(str, sorted(P.order))).encode()).hexdigest()[:10]


wi = 0; accepted = 0; drifts = 0
while True:
    left = a.budget - meter.used()
    if left < 3: break
    sel, wsize, tw = rng.choice(SEL), rng.choice(WS), rng.choice(TWS)
    W = pick_window(curP, sel, wsize)
    txt, info = curP.sub_pblock(W)
    if not info['targets']: continue
    secs = min(tw, left - 1)
    eseed = rng.randrange(1 << 30)
    c0 = meter.used()
    out, err = dlib.run_engine(txt, secs, eseed, eargs)
    c1 = meter.used()
    blocks = dlib.parse_blocks(out)
    rec = dict(w=wi, sel=sel, ws=wsize, tw=tw, nW=len(W), nX=len(info['X']), nF=len(info['F']), cur=len(cur), ecpu=round(c1 - c0, 2), blocks=[(k, len(b)) for k, b in blocks])
    for kind, sp in blocks:
        if kind == 'V' and not a.drift: continue
        st = dlib.steps_of(info['starts'], sp, info['nregs'])
        newset = set(info['F']) | {s[3] for s in st}
        if kind == 'V' and newset == set(curP.order):
            rec['res'] = 'same'; continue
        order = dlib.splice_order(curP, st, info['F'])
        np_ = dlib.schedule_set(p, order, seed=eseed, reps=a.schedreps)
        if np_ is None:
            order2 = [v for v in curP.order if v in info['F']] + [s[3] for s in st]
            np_ = dlib.schedule_set(p, order2, seed=eseed + 1, reps=a.schedreps)
            rec['sched2'] = np_ is not None
        if np_ is None:
            rec['res'] = 'schedfail_%s_%d' % (kind, len(info['F']) + len(st))
            if kind == 'R':
                with open(OUT + a.tag + '.walls', 'a') as fw: fw.write('%s w%d %d %s\n' % (p.id, len(info['F']) + len(st), len(order), ' '.join(map(str, order))))
            continue
        err_ = dlib.check(p, np_)
        if err_:
            rec['res'] = 'invalid:' + err_; continue
        if len(np_) < len(cur) or (a.drift and len(np_) == len(cur)):
            nP = dlib.Prog(p, np_)
            if len(np_) == len(cur) and set(nP.order) == set(curP.order):
                rec['res'] = 'same'; continue
            rec['res'] = 'acc %d -> %d' % (len(cur), len(np_))
            if len(np_) < len(cur): accepted += len(cur) - len(np_)
            else: drifts += 1
            cur, curP = np_, nP
            break
        rec['res'] = 'longer %d' % len(np_)
    rec['scpu'] = round(meter.used() - c1, 2); rec['t'] = round(meter.used(), 1); rec['len'] = len(cur)
    logf.write(json.dumps(rec) + '\n'); logf.flush()
    wi += 1

summary = dict(pid=a.pid, tag=a.tag, start=start_len, final=len(cur), gain=start_len - len(cur), windows=wi, drifts=drifts,
               cpu=round(meter.used(), 1), args=vars(a))
logf.write(json.dumps(dict(summary=summary)) + '\n'); logf.close()
json.dump({a.pid: cur}, open(OUT + a.tag + '.final.json', 'w'))
print(json.dumps(summary), flush=True)
