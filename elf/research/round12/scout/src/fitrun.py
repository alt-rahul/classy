"""Fit a near-miss value set into 48 registers with rajakalavala's fit.cpp (bin/fit_rk), then allocate, validate, save.

usage: nice -n 15 python3 fitrun.py PID STEPS.json [--tmax S] [--seed N] [--args "..."] [--tag T]
STEPS.json: {pid: [[value, op, a, b], ...]} (operands by value; research/round12/regwall/logs/best_*_xwalk2.json).
The steps are given as the hint program (H line, their order and recipes) and the value set (S line).
Output: runs/fit/<tag>.out/.err; prints peak of the given order, fit result, and the over-limit cost of the best order.
A fitted order is register-allocated (regwall land.py alloc), validated with src/validate.py at 48 registers and written
to found/<pid>_fit.json ({pid: program}) only if strictly shorter than the store.
"""
import argparse, json, os, resource, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(BASE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'research', 'round12', 'regwall'))
import common, validate  # noqa: E402
from land import alloc, peak_of, check_steps  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('pid'); ap.add_argument('steps'); ap.add_argument('--tmax', type=float, default=120)
ap.add_argument('--seed', type=int, default=1); ap.add_argument('--args', default='--lns'); ap.add_argument('--tag', default='')
a = ap.parse_args()
P = {p.id: p for p in common.load_puzzles()}; p = P[a.pid]
st = common.load_store(); store_len = st[a.pid]['len'] if isinstance(st[a.pid], dict) else len(st[a.pid])
d = json.load(open(a.steps)); steps = d[a.pid] if isinstance(d, dict) else d
steps = [tuple(s) for s in steps]
check_steps(p, steps)
print(a.pid, 'steps', len(steps), 'store', store_len, 'peak of given order', peak_of(p.sv, steps), flush=True)
H = 'H %s %d %s' % (a.pid, len(steps), ' '.join('%s %d %d %d' % (op, x, y, v) for v, op, x, y in steps))
S = 'S %s %d %d %s %d %s %d %s' % (a.pid, p.limit, len(p.sv), ' '.join(map(str, p.sv)), len(p.targets),
                                    ' '.join(map(str, p.targets)), len(steps), ' '.join(str(v) for v, *_ in steps))
tag = a.tag or '%s_s%d' % (a.pid[-4:], a.seed)
os.makedirs(os.path.join(BASE, 'runs', 'fit'), exist_ok=True)
outp, errp = os.path.join(BASE, 'runs', 'fit', tag + '.out'), os.path.join(BASE, 'runs', 'fit', tag + '.err')
cmd = ['nice', '-n', '15', os.path.join(BASE, 'bin', 'fit_rk'), '--tmax', str(a.tmax), '--seed', str(a.seed)] + a.args.split()
t0 = time.time(); r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
with open(outp, 'w') as fo, open(errp, 'w') as fe:
    subprocess.run(cmd, input=H + '\n' + S + '\n', text=True, stdout=fo, stderr=fe)
r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
cpu = (r1.ru_utime - r0.ru_utime) + (r1.ru_stime - r0.ru_stime)
out = open(outp).read().split('\n'); err = open(errp).read().strip().split('\n')
print('cmd', ' '.join(cmd[3:]), '| cpu %.1f wall %.1f' % (cpu, time.time() - t0))
print('stderr tail:', ' | '.join(err[-2:]))
print('stdout head:', out[0])
k = next((i for i, l in enumerate(out) if l.startswith('OK ') or l.startswith('PART ')), None)
if k is None:
    print('no order returned'); sys.exit(0)
n = int(out[k].split()[2])
order = []
for l in out[k + 1:k + 1 + n]:
    op, x, y, v = l.split(); order.append((int(v), op, int(x), int(y)))
check_steps(p, order)
pk = peak_of(p.sv, order)
print('returned order: %d values (%s), peak %d' % (len(order), out[k].split()[0], pk))
if out[k].startswith('OK '):
    prog = alloc(p.sv, order, 48)
    err = validate.run(p.sv, p.targets, p.limit, prog, 48) if prog else 'alloc failed'
    print('alloc at 48:', 'ok' if prog else 'failed', '| validate:', err or 'VALID', '| length', len(prog) if prog else None)
    if prog and not err and len(prog) < store_len:
        os.makedirs(os.path.join(BASE, 'found'), exist_ok=True)
        fn = os.path.join(BASE, 'found', '%s_fit.json' % a.pid)
        json.dump({a.pid: prog}, open(fn, 'w'))
        print('STRICTLY SHORTER than store (%d < %d): saved %s' % (len(prog), store_len, fn))
