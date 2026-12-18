"""Local start-type experiment with the slowcool engine (nice 10, at most 4 processes, one engine process per run).
python3 research/round16/scplan/scripts/exp.py run NAME HIST.json T NSEEDS PUZZLE:LEN[,LEN..] [PUZZLE:LEN,..]
python3 research/round16/scplan/scripts/exp.py show NAME
Arms are programs of the given lengths from HIST.json (scripts/hist.py output). Each run: full cooling of T seconds
(anneal.cfg, --rb 0.5, --repair 300), trace every 2% (--trace). Results are checked with common.check."""
import json, os, subprocess, sys, glob, re, collections, statistics as S
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
SP = os.path.join(ROOT, 'research/round16/scplan'); ENG = os.path.join(ROOT, 'kaggle/engines/slowcool')
sys.path.insert(0, os.path.join(ROOT, 'src'))

def run(name, histp, T, ns, specs):
    hist = json.load(open(histp)); d = os.path.join(SP, 'exp', name); os.makedirs(d, exist_ok=True)
    st = json.load(open(os.path.join(ROOT, 'store/best.json')))
    import csv
    with open(os.path.join(d, 'best.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'program'])
        for sp in specs: k = sp.split(':')[0]; w.writerow([k, json.dumps(st[k]['prog'])])
    cmds = []
    for j in range(ns):
        for sp in specs:
            k, lens = sp.split(':')
            for L in lens.split(','):
                c = [c for c in hist[k].values() if c[0] == int(L)][0]
                tag = '%s_L%s_s%d' % (k, L, j); seed = 1000 + 17 * j + int(L)
                jf = os.path.join(d, tag + '.job')
                with open(jf, 'w') as f:
                    f.write('J %s %d %d %d\n' % (k, T, seed, len(c[4])))
                    for op, a, b, dd in c[4]: f.write('%s %d %d %d\n' % (op, a, b, dd))
                if os.path.exists(os.path.join(d, tag + '.log')) and 'TOTAL' in open(os.path.join(d, tag + '.log')).read(): continue
                cmds.append('nice -n 10 %s --puzzles %s --best %s --jobs %s --threads 1 --secs %d --cyc %d --rb 0.5 --cfg %s --out %s --repair 300 --trace %s > %s 2>&1' % (
                    os.path.join(SP, 'bin/anneal'), os.path.join(ROOT, 'data/puzzles.csv'), os.path.join(d, 'best.csv'), jf, T, T,
                    os.path.join(ENG, 'anneal.cfg'), os.path.join(d, tag + '.out'), os.path.join(d, tag + '.tr'), os.path.join(d, tag + '.log')))
    open(os.path.join(d, 'cmds.txt'), 'w').write('\n'.join(cmds) + '\n')
    print(len(cmds), 'runs of', T, 's ->', d)
    subprocess.run('cd %s && xargs -P 4 -I{} sh -c "{}" < cmds.txt' % d, shell=True)

def parse(path, pid):
    out = []; L = open(path).read().split('\n'); i = 0
    while i < len(L):
        t = L[i].split()
        if len(t) == 4 and t[0] == 'R' and t[1] == pid:
            n = int(t[3]); out.append([[o, int(a), int(b), int(x)] for o, a, b, x in (L[i + 1 + j].split() for j in range(n))]); i += n + 1; continue
        i += 1
    return out

def show(name):
    import common
    P = {p.id: p for p in common.load_puzzles()}; st = common.load_store()
    d = os.path.join(SP, 'exp', name); res = collections.defaultdict(list); tr = collections.defaultdict(list)
    for lp in sorted(glob.glob(os.path.join(d, '*.log'))):
        tag = os.path.basename(lp)[:-4]; k = tag[:11]; arm = tag.split('_')[2]
        txt = open(lp).read(); m = re.search(r'start (\d+) end (\d+) best (\d+).*add (\d+) .*miss (\d+)', txt)
        if not m: continue
        progs = parse(os.path.join(d, tag + '.out'), k) if os.path.exists(os.path.join(d, tag + '.out')) else []
        ok = [len(q) for q in progs if common.check(P[k], q) is None]
        res[(k, arm)].append((min(ok) if ok else None, int(m.group(2)), int(m.group(4)), len(progs) - len(ok)))
        if os.path.exists(os.path.join(d, tag + '.tr.nm')):
            t = [l.split() for l in open(os.path.join(d, tag + '.tr.nm'))]
            tr[(k, arm)].append([(float(x[2]), int(x[4]), int(x[5])) for x in t])
    for (k, arm), v in sorted(res.items()):
        ends = sorted(x[0] if x[0] is not None else x[1] for x in v)
        print(k, arm, 'store', st[k]['len'], 'n', len(v), 'ends', ends, 'mean %.1f' % S.mean(ends), 'adds/s(M) %.0f' % (S.mean(x[2] for x in v) / 1e6), 'invalid', sum(x[3] for x in v))
        for t in tr[(k, arm)]:
            fin = min(x[2] for x in t); first = min(x[0] for x in t if x[2] == fin)
            at = {p: min(x[2] for x in t if x[0] <= p + 1e-9) for p in (0.2, 0.4, 0.6, 0.8)}
            print('     trace: max size %d, shrunk best %d first at %.2f; best so far at 20/40/60/80%%: %s' % (max(x[1] for x in t), fin, first, list(at.values())))

if __name__ == '__main__':
    if sys.argv[1] == 'run': run(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6:])
    else: show(sys.argv[2])
