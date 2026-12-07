# Output test: today's store program plus K junk instructions at the end (new values, written over a dead register), so the
# engine's first pruneAll finds a strictly shorter set and onState must schedule it. On register-tight 60-bit programs the
# normal schedule (3 x 60,000 steps) often fails there, which fires the P1 heavy rescue. Every R block is checked with
# src/validate.py's rules.  usage: python3 -I test_emit.py BIN K pid [pid ...]
import sys, os, json, csv, subprocess, random
sys.path.insert(0, '/home/user/classy/elf/src')
from validate import run as vrun
R = '/home/user/classy/elf'; csv.field_size_limit(10**9)
binp, K, ids = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
st = json.load(open(R + '/store/best.json')); P = {r['id']: r for r in csv.DictReader(open(R + '/data/puzzles.csv'))}
OPF = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b}
for pid in ids:
    p = P[pid]; sv = json.loads(p['starting_values']); t = json.loads(p['targets']); lim = int(p['value_limit']); nreg = int(p['registers'])
    prog = [list(x) for x in st[pid]['prog']]; regs = list(sv) + [None] * (nreg - len(sv)); seen = set(sv)
    for op, i, j, d in prog: regs[d] = OPF[op](regs[i], regs[j]); seen.add(regs[d])
    rnd = random.Random(7); added = 0
    while added < K:   # junk: a + b of two live registers, new value, written over a register that no later instruction reads
        i, j = rnd.randrange(nreg), rnd.randrange(nreg)
        if regs[i] is None or regs[j] is None: continue
        v = regs[i] + regs[j]
        if v > lim or v in seen: continue
        d = rnd.randrange(nreg); prog.append(['+', i, j, d]); regs[d] = v; seen.add(v); added += 1
    assert vrun(sv, t, lim, prog, nreg) is None
    txt = ' '.join(['P', pid, str(len(sv))] + [str(x) for x in sv] + [str(len(t))] + [str(x) for x in t] + [str(lim), str(nreg), str(len(prog))]) + '\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in prog)
    r = subprocess.run(['nice', '-n', '15', binp, '--cpu', '--time', '1', '--seed', '1', '--verbose', '--bestlog'], input=txt.encode(), capture_output=True)
    out = r.stdout.decode().splitlines(); err = r.stderr.decode()
    ev = [l for l in err.splitlines() if l.startswith('P1EV') or l.startswith('P1BEST')]
    res = 'no R block'
    if out and out[0].startswith('R '):
        np_ = [[l.split()[0]] + [int(x) for x in l.split()[1:]] for l in out[1:]]
        e = vrun(sv, t, lim, np_, nreg); res = 'R %d -> %d valid' % (len(prog), len(np_)) if e is None else 'R block INVALID: ' + e
    print(pid, 'store', len(st[pid]['prog']), 'input', len(prog), '|', res, '|', ' ; '.join(ev), flush=True)
