# diag.py NAME=GLOB ... : aggregate --diag / --verbose counters of runs (out/<tag>.err) per group
import sys, glob, re, collections
H = '/home/user/classy/elf/research/round13/rtune/out/'
def parse(f):
    r = {'X': collections.defaultdict(lambda: [0.0] * 11), 'E': []}
    for l in open(f):
        if l.startswith('D '):
            t = l.split(); r['D'] = t
        elif l.startswith('X ') and not l.split()[2] == 'ex':
            t = l.split(); b = int(t[2]); r["X"][b] = [float(x) for x in t[3:14]] + [0.0] * (14 - len(t))
        elif l.startswith('Q '):
            t = l.split(); r.setdefault('Q', {})[int(t[2])] = [float(x) for x in t[3:]]
        elif l.startswith('E '):
            t = l.split(); r['E'].append((float(t[1]), int(t[2]), int(t[3]), int(t[4])))
        elif ' prog ' in l and ' prop/s ' in l:
            r['V'] = l
            m = re.search(r'(scored_\d+) (\d+) -> (\d+)\s*$', l); r['rec'] = int(m.group(2)) - int(m.group(3))
    return r
def dget(t, key):
    i = t.index(key); return t[i + 1]
def vget(l, key):
    m = re.search(r' ' + re.escape(key) + r' (\S+)', l); return m.group(1)
for arg in sys.argv[1:]:
    name, pat = arg.split('=')
    fs = sorted(glob.glob(H + pat)); R = [parse(f) for f in fs]; R = [r for r in R if 'D' in r]
    if not R: print(name, 'no runs'); continue
    n = len(R); rec = sum(r['rec'] for r in R)
    X = collections.defaultdict(lambda: [0.0] * 11)
    for r in R:
        for b, v in r['X'].items():
            for i in range(11): X[b][i] += v[i]
    T = sum(v[0] for v in X.values())
    prop = sum(v[2] for v in X.values()); swap = sum(v[4] for v in X.values()); up = sum(v[5] for v in X.values()); rb = sum(v[6] for v in X.values()); rba = sum(v[7] for v in X.values()); dpa = sum(v[8] for v in X.values())
    sn = [0] * 4; rn = [0] * 4; dn = [0] * 4; bests = [0] * 3; drop = [0] * 3; pre = [0] * 3; rbg = [0] * 3; cand = 0; rel = 0; usz = 0; K = 0; S1 = 0; s1b = 0
    rbx = [[0] * 5, [0] * 5]; nrbx = 0
    back = 0; rbT = 0; deepT = 0; deep = [0, 0, 0]; strongT = 0
    for r in R:
        t = r['D']
        for i, x in enumerate(dget(t, 'swapNet0..3').split(',')): sn[i] += int(x)
        for i, x in enumerate(dget(t, 'rbNet(-2,-1,0,+1)').split(',')): rn[i] += int(x)
        for i, x in enumerate(dget(t, 'deepNet').split(',')): dn[i] += int(x)
        for i, x in enumerate(dget(t, 'bests(swap,rb,deep)').split(',')): bests[i] += int(x)
        for i, x in enumerate(dget(t, 'drop').split(',')): drop[i] += int(x)
        for i, x in enumerate(dget(t, 'preEx').split(',')): pre[i] += int(x)
        for i, x in enumerate(dget(t, 'rbG').split(',')): rbg[i] += int(x)
        cand += int(dget(t, 'cand')); rel += float(dget(t, 'rel/prop')); usz += float(dget(t, 'Usz')); K += int(dget(t, 'K')); S1 += int(dget(t, 'S1')); s1b += int(dget(t, 'S1builds'))
        if 'rbx(calls,builds,hits,acc,down)' in t:
            nrbx += 1
            for i, x in enumerate(dget(t, 'nt').split(',')): rbx[0][i] += int(x)
            for i, x in enumerate(dget(t, 'tg').split(',')): rbx[1][i] += int(x)
        v = r['V']; back += int(vget(v, 'back')); rbT += float(vget(v, 'rbT')); deepT += float(vget(v, 'deepT')); strongT += float(vget(v, 'strongT'))
        for i, x in enumerate(vget(v, 'deep').split('/')): deep[i] += int(x)
    print('== %s: %d runs, recovered %d, CPU %.0f s' % (name, n, rec, T))
    print('  per run: cand %.0f rel/prop %.2f Usz %.2f | K %.0f S1 %.0f S1builds %.0f | rbT %.1f s deepT %.1f s strongT %.2f s back %.1f' % (cand / n, rel / n, usz / n, K / n, S1 / n, s1b / n, rbT / n, deepT / n, strongT / n, back / n))
    print('  rates per CPU-s: prop %.0f swap %.0f up %.0f rb %.0f rbacc %.1f deepacc %.2f | swap/prop %.4f up/prop %.4f rbacc/rb %.4f' % (prop / T, swap / T, up / T, rb / T, rba / T, dpa / T, swap / prop, up / prop, rba / max(rb, 1)))
    print('  swap net 0/-1/-2/-3+: %s  rebuild found g=1/2/deep: %s  rb net -2/-1/0/+1: %s  deep net: %s  deep tried/hit/acc: %s' % (sn, rbg, rn, dn, deep))
    print('  new bests swap/rb/deep: %s (drop %s, mean excess before %s)' % (bests, drop, ['%.1f' % (pre[i] / bests[i]) if bests[i] else '-' for i in range(3)]))
    if nrbx:
        for j, nm in ((0, 'non-target x'), (1, 'target x')):
            c = rbx[j]; print('  rebuild %s (%d runs): calls %d builds %d (%.1f%%) hits %d acc %d downs %d | hits/build %.3f downs/build %.4f' % (nm, nrbx, c[0], c[1], 100 * c[1] / max(c[0], 1), c[2], c[3], c[4], c[2] / max(c[1], 1), c[4] / max(c[1], 1)))
    QQ = [[0.0] * 18 for _ in range(4)]; nq = 0
    for r in R:
        if 'Q' in r:
            nq += 1
            for q in range(4):
                for i, x in enumerate(r['Q'][q]): QQ[q][i] += x
    if nq:
        for q in range(4):
            tq = sum(QQ[q]) or 1; mean = sum((i - 1) * x for i, x in enumerate(QQ[q])) / tq
            print('  Q%d excess share (<0,0,1,2,3,4,5,6-8,9+): %s mean %.1f' % (q, ' '.join('%.0f' % (100 * x / tq) for x in QQ[q][:7] + [sum(QQ[q][7:10]), sum(QQ[q][10:])]), mean))
    ev = collections.Counter()
    for r in R:
        for e in r['E']: ev[min(3, int(4 * e[0] / 60.0001)) if True else 0] += 1
    tl = sorted(X)
    print('  time share by excess: ' + ' '.join('%d:%.1f%%' % (b - 1 if False else b, 100 * X[b][0] / T) for b in tl if X[b][0] / T > 0.003))
    # downhill efficiency per excess: (swaps with net<0 unknown per excess) -> show swap/prop and up/prop per excess
    print('  per excess (ex: prop/s swap/prop up/prop rbacc/rb):', ' '.join('%d:%.0f/%.3f/%.4f/%.3f' % (b, X[b][2] / max(X[b][0], 1e-9), X[b][4] / max(X[b][2], 1), X[b][5] / max(X[b][2], 1), X[b][7] / max(X[b][6], 1)) for b in tl if X[b][0] / T > 0.01))
