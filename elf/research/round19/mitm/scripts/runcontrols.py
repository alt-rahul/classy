"""K2: run the engine on the positive controls (moves agent's data/controls.json and our git controls).

For each control: old program, X = the control's target (the engine is NOT told the chain), K = min(|cut| - 1, MAXK).
Rediscovered = the engine finds a chain of <= |cut| - 1 instructions (a strict gain), it is spliced, scheduled into 48
registers and passes common.check.

usage: python3 runcontrols.py OUT.jsonl [--mindepth 1] [--maxdepth 5] [--maxk 5] [--tpq 1800] [--threads 2] [--src moves|git]
"""
import sys, os, json, ast, time, argparse
from progdag import Dag, common
import rebuild

HERE = os.path.dirname(os.path.abspath(__file__))


def load(src):
    if src == 'moves':
        d = json.load(open(os.path.join(HERE, '..', '..', 'moves', 'data', 'controls.json')))
        out = []
        for c in d['controls']:
            prog = c['old_prog']
            if isinstance(prog, str):
                prog = ast.literal_eval(prog)
            out.append(dict(cid=c['cid'], puzzle=c['puzzle'], cls=c['cls'], X=c['target'], depth=c['depth'],
                            removed=c['removed'], old=prog, shape=c.get('shape')))
        return out
    C = json.load(open(os.path.join(HERE, '..', 'data', 'controls_git.json')))
    return [dict(cid='g%02d' % i, puzzle=c['puzzle'], cls='G', X=c['X'], depth=c['depth'], removed=c['freed'],
                 old=c['oldprog'], shape=None) for i, c in enumerate(C)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--mindepth', type=int, default=1)
    ap.add_argument('--maxdepth', type=int, default=5)
    ap.add_argument('--maxk', type=int, default=5)
    ap.add_argument('--tpq', type=float, default=1800)
    ap.add_argument('--threads', type=int, default=2)
    ap.add_argument('--src', default='moves')
    ap.add_argument('--only')
    a = ap.parse_args()
    P = {p.id: p for p in common.load_puzzles()}
    done = set()
    if os.path.exists(a.out):
        for ln in open(a.out):
            done.add(json.loads(ln)['cid'])
    C = [c for c in load(a.src) if a.mindepth <= c['depth'] <= a.maxdepth and c['cid'] not in done]
    if a.only:
        C = [c for c in C if c['cid'] in a.only.split(',')]
    C.sort(key=lambda c: (c['depth'], c['cid']))
    for c in C:
        p = P[c['puzzle']]
        D = Dag(p, c['old'])
        x = c['X']
        cut = D.cut(x)
        pool = D.pool(x, cut)
        K = min(len(cut) - 1, a.maxk)
        rec = dict(cid=c['cid'], puzzle=c['puzzle'], cls=c['cls'], depth=c['depth'], removed=c['removed'], cut=len(cut),
                   K=K, n=len(pool), oldlen=len(c['old']), shape=c['shape'])
        t0 = time.time()
        res, err, wall = rebuild.run_engine(D, [(x, K, len(cut), pool, cut)], a.threads, 0, a.tpq)
        r = res[0]
        rec.update(status=r['status'], k=r['k'], secs=r['secs'], look=r['look'], wall=round(wall, 2))
        if r['status'] == 'found' and r['k'] < len(cut):
            newp, nval, info = rebuild.try_chain(D, x, cut, r['chain'])
            rec.update(newvals=nval, sched=info, newlen=len(newp) if newp else None)
        with open(a.out, 'a') as f:
            f.write(json.dumps(rec) + '\n')
        print(json.dumps(rec), flush=True)


if __name__ == '__main__':
    main()
