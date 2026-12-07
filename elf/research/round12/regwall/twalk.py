#!/usr/bin/env python3
"""twalk.py - register-guided walk over equal-length value sets.

Each iteration:
  1. tw_dump (research/round11/xcone/src/tw_dump: stock triwalk moves plus set dumps) walks from the
     current set with the register limit relaxed to 64, dumping the set at cost == start length every
     --dgap accepted moves (a trajectory of --dmax sets);
  2. land48_bin --mode batch scores every dumped set with the order + recipe annealer (chained warm
     start from the previous set's schedule, plus demand-driven cold starts);
  3. the walk moves to the best set of the trajectory (Metropolis on the annealer energy vs the current).
Stops when a set fits 48 registers with at most --lt values; validates and saves found/<pid>.json.
A strictly shorter set found by tw_dump itself (cost < start, at 64 registers) is landed right away
(land.py remat path) - reported as SHORTER.

usage: nice -n 15 python3 twalk.py PID --steps FILE [--lt N] [--hours H] [--dgap 10] [--dmax 40] [--eval 0.6]
"""
import argparse, json, math, os, random, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import land, batch, common, validate

TW = os.path.join(land.ROOT, 'research', 'round11', 'xcone', 'src', 'tw_dump')


def tw_input(p, steps, path, nreg=64):
    prog = land.alloc(p.sv, steps, nreg)
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets] + \
        [str(p.limit), str(nreg), str(len(prog))]
    open(path, 'w').write('\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n')
    return len(prog)


def cpu_children():
    t = os.times()
    return t.children_user + t.children_system


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pid')
    ap.add_argument('--steps', required=True)
    ap.add_argument('--lt', type=int)
    ap.add_argument('--hours', type=float, default=0.5, help='CPU hours (children)')
    ap.add_argument('--dgap', type=int, default=2)
    ap.add_argument('--dmax', type=int, default=40)
    ap.add_argument('--twtime', type=float, default=10)
    ap.add_argument('--pu', type=float, default=0.00002)
    ap.add_argument('--cap', type=int, default=0)
    ap.add_argument('--eval', type=float, default=0.6)
    ap.add_argument('--first', type=float, default=20)
    ap.add_argument('--Tw', type=float, default=60)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--work', default=None)
    ap.add_argument('--extra', default='')
    a = ap.parse_args()
    P = {q.id: q for q in common.load_puzzles()}; p = P[a.pid]
    st = common.load_store(); store_len = st[p.id]['len']
    lt = a.lt or store_len - 1
    work = a.work or os.path.join('/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rw12/twalk', p.id)
    os.makedirs(work, exist_ok=True)
    rnd = random.Random(a.seed)
    d = json.load(open(a.steps))
    if isinstance(d, dict):
        d = d.get(p.id, d); d = d['steps'] if isinstance(d, dict) else d
    steps = [tuple(s) for s in d]
    land.check_steps(p, steps)
    n0 = len({s[0] for s in steps} - set(p.sv))
    S0 = {s[0] for s in steps}
    # first: a good schedule of the start set (fixed set annealer)
    pk, M, cur, err, _ = land.run(p, steps, lt, ['--mode', 'super', '--spares', '0', '--secs', a.first, '--round', a.first,
                                                 '--seed', a.seed, '--cycles', 4])
    # energy of the start schedule: score it through batch with itself as the reference
    def write_ref(stp):
        fn = os.path.join(work, 'ref.txt')
        open(fn, 'w').write('\n'.join('%d %s %d %d' % tuple(s) for s in stp) + '\n')
        return fn
    def write_sets(stp):
        fn = os.path.join(work, 'self.txt')
        open(fn, 'w').write('%s self %d %s\n' % (p.id, len(stp), ' '.join(str(s[0]) for s in stp)))
        return fn
    rows, best, bsteps, _ = batch.run_batch(p, write_sets(cur), lt, a.eval * 4, extra=['--ref', write_ref(cur), '--chain', '1'] + a.extra.split())
    curE = rows[0]['E'] if rows else 1e9
    if best and bsteps:
        cur = bsteps
    print('%s: start %d values (cap %d, store %d): peak %d, E %.1f' % (p.id, n0, lt, store_len, rows[0]['peak'] if rows else -1, curE), flush=True)
    c0 = cpu_children(); t0 = time.time(); it = 0; nsets = 0; bestE = curE; nacc = 0
    log = open(os.path.join(work, 'walk.log'), 'a')
    while cpu_children() - c0 < a.hours * 3600:
        it += 1
        inp = os.path.join(work, 'in.txt'); dmp = os.path.join(work, 'dump.txt')
        L = tw_input(p, cur, inp)
        if os.path.exists(dmp):
            os.remove(dmp)
        seed = rnd.randrange(1, 10 ** 9)
        r = subprocess.run([TW, '--cpu', '--time', str(a.twtime), '--seed', str(seed), '--rb', '0.85', '--deep', '0.4', '--pu0', str(a.pu),
                            '--pu1', str(a.pu), '--cap', str(a.cap), '--dump', dmp, '--dgap', str(a.dgap), '--dmax', str(a.dmax)],
                           stdin=open(inp), capture_output=True, text=True)
        # a strictly shorter set (at 64 registers) from the walk itself
        for ln in r.stdout.split('\n'):
            f = ln.split()
            if f and f[0] == 'R' and int(f[3]) < L:
                print('  SHORTER set from tw_dump: %s -> %s (64 registers)' % (f[2], f[3]), flush=True)
                log.write('SHORTER %s\n' % ln)
                rp = os.path.join(work, 'shorter_%d.txt' % it)
                open(rp, 'w').write(r.stdout)
        if not os.path.exists(dmp):
            continue
        nd = sum(1 for _ in open(dmp))
        rows, best, bsteps, berr = batch.run_batch(p, dmp, lt, a.eval, extra=['--ref', write_ref(cur), '--chain', '1', '--seed', str(seed)] + a.extra.split())
        nsets += len(rows)
        if not rows:
            continue
        bi = min(range(len(rows)), key=lambda i: (rows[i]['peak'], rows[i]['over'], rows[i]['npeak'], rows[i]['E']))
        b = rows[bi]
        shared = None
        if bsteps:
            shared = len({s[0] for s in bsteps} & S0)
        traj = ' '.join('%d/%d' % (r_['peak'], r_['over']) for r_ in rows)
        log.write('  traj %s\n' % traj)
        msg = '[it %d cpu %.0fs] %d dumps, best of trajectory: #%d peak %d over %d np %d E %.1f (cur E %.1f) shared-with-start %s' % (
            it, cpu_children() - c0, nd, bi, b['peak'], b['over'], b['npeak'], b['E'], curE, shared)
        if best and best[0] <= 48 and best[1] <= lt:
            prog = land.alloc(p.sv, bsteps, 48)
            e = validate.run(p.sv, p.targets, p.limit, prog, 48)
            print(msg, flush=True)
            print('FIT: validate %s, length %d (store %d)' % (e or 'OK', len(prog), store_len), flush=True)
            log.write(msg + '\nFIT %s %d\n' % (e, len(prog)))
            json.dump({p.id: [list(s) for s in bsteps]}, open(os.path.join(work, 'fit_steps.json'), 'w'))
            if not e and len(prog) < store_len:
                os.makedirs(os.path.join(HERE, 'found'), exist_ok=True)
                json.dump({p.id: prog}, open(os.path.join(HERE, 'found', p.id + '.json'), 'w'))
                print('PASS: saved found/%s.json' % p.id, flush=True)
            return 0
        if bsteps and (b['E'] <= curE or rnd.random() < math.exp(-(b['E'] - curE) / a.Tw)):
            cur = bsteps; curE = b['E']; nacc += 1
            msg += ' -> moved'
        bestE = min(bestE, curE)
        print(msg, flush=True)
        log.write(msg + '\n'); log.flush()
        json.dump({p.id: [list(s) for s in cur]}, open(os.path.join(work, 'cur_steps.json'), 'w'))
    print('%s: no fit; %d iterations, %d sets scored, %d moves, best E %.1f, cpu %.0f s' % (p.id, it, nsets, nacc, bestE, cpu_children() - c0))
    return 1


if __name__ == '__main__':
    sys.exit(main())
