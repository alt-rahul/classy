# Summarise a head-to-head directory: per arm, runs, CPU, strict improvements below the frontier-snapshot length.
# win = a run whose best is shorter than the store length; instr = sum over runs of (store - best) for wins;
# puzzles / best-gain = per puzzle the shortest program the arm found. Valid strictly shorter programs -> found/h2h_<arm>.json.
# usage: python3 -I summ.py DIR
import collections, glob, json, os, re, sys
sys.path.insert(0, '/home/user/classy/elf/research/round12/lineage/src')
import lin2in
D = '/home/user/classy/elf/research/round12/lineage'; O = sys.argv[1] if len(sys.argv) > 1 else D + '/h2h'
front = lin2in.front; n0 = {k: len(v) for k, v in front.items()}
cpu = collections.defaultdict(float); armcpu = collections.defaultdict(float); nsteps = collections.Counter()
for l in open(O + '/cpu.tsv'):
    name, t, _ = l.rstrip('\n').split('\t'); u, s = map(float, t.split())
    armcpu['L' if name[0] in 'GL' else 'F'] += u + s; cpu[name[0]] += u + s; nsteps[name[0]] += 1
def prog_blocks(fn):
    L = open(fn).read().split('\n'); out = []
    for i, l in enumerate(L):
        if l.startswith('R '):
            h = l.split(); n = int(h[3]); out.append((h[1], [[x.split()[0]] + list(map(int, x.split()[1:])) for x in L[i + 1:i + 1 + n]]))
    return out
res = {}
for arm, pat in (('F', '/F/log_*_*.txt'), ('L', '/L/log_*_*.txt'), ('G', '/L/glog_*.txt')):
    runs = 0; wins = 0; instr = 0; ev = 0; best = {}; rows = []; found = {}
    for fn in sorted(glob.glob(O + pat)):
        t = open(fn).read(); m = re.search(r' (scored_\d+) (\d+) -> (\d+)', t)
        if not m: continue
        pid, s0, b = m.group(1), int(m.group(2)), int(m.group(3)); runs += 1; ref = n0[pid]
        ev += sum(1 for c in re.findall(r'^BEST (\d+)', t, re.M) if int(c) < ref)
        if b < ref:
            wins += 1; instr += ref - b; rows.append('%s:%d(%+d)' % (pid[-4:], ref - b, s0 - ref))
            outf = fn.replace('/log_', '/out_').replace('/glog_', '/gout_')
            for k, prog in prog_blocks(outf):
                if len(prog) < ref and not lin2in.common.check(lin2in.PZ[k], prog) and (k not in found or len(prog) < len(found[k])): found[k] = prog
        best[pid] = min(best.get(pid, ref), b)
    gain = {k: n0[k] - v for k, v in best.items() if v < n0[k]}
    res[arm] = dict(runs=runs, wins=wins, instr=instr, events=ev, puzzles=len(gain), best_gain=sum(gain.values()), rows=rows)
    if found:
        os.makedirs(D + '/found', exist_ok=True); fn = D + '/found/%s_%s.json' % (os.path.basename(O.rstrip('/')), arm)
        json.dump(found, open(fn, 'w')); res[arm]['found'] = {k: len(v) for k, v in found.items()}
for arm in ('F', 'L', 'G'):
    r = res[arm]; c = cpu[arm]
    print('%s runs %3d cpu %.2f h  wins %d instr %d BEST-events %d puzzles %d best-gain %d  per CPU-h: wins %.2f instr %.2f  %s' % (
        arm, r['runs'], c / 3600, r['wins'], r['instr'], r['events'], r['puzzles'], r['best_gain'], r['wins'] / max(c / 3600, 1e-9), r['instr'] / max(c / 3600, 1e-9), ' '.join(r['rows'])))
print('arm F total: cpu %.2f h' % (armcpu['F'] / 3600))
print('arm L total (generation G + lineage runs): cpu %.2f h, wins %d (G %d + runs %d), instr %d' % (armcpu['L'] / 3600, res['L']['wins'] + res['G']['wins'], res['G']['wins'], res['L']['wins'], res['L']['instr'] + res['G']['instr']))
print('steps', dict(nsteps))
