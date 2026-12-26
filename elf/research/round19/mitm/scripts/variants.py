"""Walk test: exact depth-5 rebuild on at-best plateau variants of today's records.

1. pick puzzles (records of 150-300 that changed in the last ~48 h, random-like), write P blocks;
2. plateau walk with research/round11/xcone's tw_dump (our triwalk derivative, Apache 2.0 base by goodpjw2008):
   stock moves, up-move probability 2e-5, cap 0, dump the value set at cost == record every >= GAP accepted moves;
3. every variant: value set -> derivation DAG (closure order) -> every cut of >= 6 -> engine at depth min(cut-1, 5);
   any strict gain is spliced, scheduled into 48 registers and checked with the referee. A strict gain on an at-best
   variant is a program shorter than the record.

usage: python3 variants.py OUTDIR --ids a,b,c | --pick N  [--time 45] [--dmax 20] [--gap 2000] [--seed 1] [--threads 2]
"""
import sys, os, json, subprocess, argparse, time
from progdag import Dag, common
import rebuild

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, '..', 'runs')
OPS = '+-*/'


def ev(op, a, b, L):
    if op == '+': r = a + b
    elif op == '-':
        if a <= b: return None
        r = a - b
    elif op == '*': r = a * b
    else:
        if a % b: return None
        r = a // b
    return r if 1 <= r <= L else None


class SetDag(Dag):
    """Dag from a value set: derivations chosen in closure order (first available, earlier values preferred)."""
    def __init__(self, p, vals):
        self.p = p
        self.starts = list(dict.fromkeys(p.sv))
        self.sset = set(self.starts)
        V = [v for v in vals if v not in self.sset]
        Vs = set(V)
        allv = self.starts + V
        ders = {}   # operand -> list of (result, op, a, b)
        for i, a in enumerate(allv):
            for b in allv[i:]:
                hi, lo = max(a, b), min(a, b)
                for op, x, y in (('+', a, b), ('*', a, b), ('-', hi, lo), ('/', hi, lo)):
                    r = ev(op, x, y, p.limit)
                    if r is not None and r in Vs:
                        d = (r, op, x, y)
                        ders.setdefault(x, []).append(d)
                        if y != x:
                            ders.setdefault(y, []).append(d)
        avail = set(self.starts)
        self.der = {}
        self.order = []
        queue = list(self.starts)
        while queue:
            nxt = []
            for o in queue:
                for (r, op, x, y) in ders.get(o, ()):
                    if r in avail or x not in avail or y not in avail:
                        continue
                    avail.add(r)
                    self.der[r] = (op, x, y)
                    self.order.append(r)
                    nxt.append(r)
            queue = nxt
        if len(self.der) != len(Vs):
            raise ValueError('set not closed: %d left' % (len(Vs) - len(self.der)))
        self.targets = set(p.targets)
        self.users = {}
        for v, (op, a, b) in self.der.items():
            for o in {a, b}:
                self.users.setdefault(o, []).append(v)
        self.needed = self._needed(None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('outdir')
    ap.add_argument('--ids')
    ap.add_argument('--time', type=float, default=45)
    ap.add_argument('--dmax', type=int, default=20)
    ap.add_argument('--gap', type=int, default=2000)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--threads', type=int, default=2)
    ap.add_argument('--maxk', type=int, default=5)
    ap.add_argument('--mincut', type=int, default=6)
    ap.add_argument('--dumps', default='', help='comma list of dump indices to use (default all)')
    ap.add_argument('--sub', type=int, default=0, help='also query sub-cuts freeing >= this many values')
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    P = {p.id: p for p in common.load_puzzles()}
    st = common.load_store()
    ids = a.ids.split(',')
    log = os.path.join(a.outdir, 'variants.jsonl')
    for pid in ids:
        rec = st[pid]
        inf = os.path.join(a.outdir, 'in_%s.txt' % pid)
        subprocess.run(['python3', '-I', os.path.join(HERE, '..', '..', '..', 'round11', 'xcone', 'src', 'mkin.py'), inf, 'work', pid], check=True, capture_output=True)
        bf = os.path.join(a.outdir, 'b_%s.txt' % pid)
        if not os.path.exists(bf):
            t0 = time.time()
            subprocess.run('nice -n 10 %s --cpu --time %g --seed %d --rb 0.85 --deep 0.4 --pu0 0.00002 --pu1 0.00002 --cap 0 --dump %s --dgap %d --dmax %d < %s > %s 2> %s'
                           % (os.path.join(RUNS, 'tw_dump'), a.time, a.seed, bf, a.gap, a.dmax, inf, os.path.join(a.outdir, 'out_%s.txt' % pid), os.path.join(a.outdir, 'log_%s.txt' % pid)), shell=True)
            print(pid, 'walk %.1f s' % (time.time() - t0), flush=True)
        lines = open(bf).read().split('\n') if os.path.exists(bf) else []
        seen = set()
        sel = set(int(t) for t in a.dumps.split(',')) if a.dumps else None
        done = set()
        if os.path.exists(log):
            for l in open(log):
                r = json.loads(l); done.add((r['pid'], r['tag']))
        for di, ln in enumerate(lines):
            if sel is not None and di not in sel:
                continue
            f = ln.split()
            if len(f) < 3:
                continue
            tag = f[1]
            if (pid, tag) in done:
                continue
            vals = [int(x) for x in f[3:]]
            key = frozenset(vals)
            if key in seen:
                continue
            seen.add(key)
            try:
                D = SetDag(P[pid], vals)
            except ValueError as e:
                print(pid, tag, 'skip', e)
                continue
            qs = rebuild.queries(D, a.mincut, a.maxk, sub=bool(a.sub), minfree=a.sub or None)
            row = dict(pid=pid, tag=tag, rec=rec['len'], nvals=len(D.needed), nq=len(qs))
            if qs:
                res, err, wall = rebuild.run_engine(D, qs, a.threads, 0, 900)
                row['wall'] = round(wall, 1)
                row['found'] = []
                for i, (x, K, nc, pool, c) in enumerate(qs):
                    r = res[i]
                    if r['status'] == 'found' and r['k'] < nc:
                        newp, nval, info = rebuild.try_chain(D, x, c, r['chain'], tl=30)
                        row['found'].append(dict(X=x, cut=nc, k=r['k'], newvals=nval, sched=info, newlen=len(newp) if newp else None))
                        if newp is not None and len(newp) < rec['len'] and common.check(P[pid], newp) is None:
                            out = os.path.join(HERE, '..', 'finds', '%s_%d.json' % (pid, len(newp)))
                            json.dump({pid: {'len': len(newp), 'prog': newp}}, open(out, 'w'))
                            print('JACKPOT', pid, rec['len'], '->', len(newp), flush=True)
                        elif newp is None:
                            json.dump({'pid': pid, 'X': x, 'chain': r['chain'], 'vals': vals}, open(os.path.join(a.outdir, 'unsched_%s_%s_%d.json' % (pid, tag, x)), 'w'))
                    row.setdefault('st', []).append(r['status'][0])
            with open(log, 'a') as fo:
                fo.write(json.dumps(row) + '\n')
            print(json.dumps(row), flush=True)


if __name__ == '__main__':
    main()
