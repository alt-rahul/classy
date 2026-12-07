# Chained engine runs on one puzzle, like the fleet: run k starts from the best program so far (R blocks only), seed = base + k.
# Every returned program is re-validated with src/validate.py's rules before it is used. One process at a time, nice 15.
# usage: python3 -I chain.py BIN IN_FILE OUT_DIR TAG --runs N --secs S --seed BASE -- engine args...
# Writes OUT_DIR/TAG_k.err / TAG_k.out per run and appends one summary line per run to OUT_DIR/TAG.sum.
import sys, os, subprocess, re
sys.path.insert(0, '/home/user/classy/elf/src')
from validate import run as vrun
binp, inp, outd, tag = sys.argv[1:5]; rest = sys.argv[5:]
i = rest.index('--'); opts, eargs = rest[:i], rest[i + 1:]
o = dict(zip(opts[0::2], opts[1::2])); runs, secs, seed0 = int(o.get('--runs', 1)), o.get('--secs', '600'), int(o.get('--seed', 1))
os.makedirs(outd, exist_ok=True)
def parse(txt):
    tok = txt.split(); pid = tok[1]; k = int(tok[2]); sv = [int(x) for x in tok[3:3 + k]]; m = int(tok[3 + k]); t = [int(x) for x in tok[4 + k:4 + k + m]]
    lim, nreg, n = int(tok[4 + k + m]), int(tok[5 + k + m]), int(tok[6 + k + m]); return pid, sv, t, lim, nreg, txt.splitlines()[0]
cur = open(inp).read(); pid, sv, t, lim, nreg, head = parse(cur)
for k in range(runs):
    n0 = len(cur.strip().splitlines()) - 1; base = '%s/%s_%d' % (outd, tag, k)
    src = inp
    if k: src = base + '.in'; open(src, 'w').write(cur)
    with open(src) as fi, open(base + '.out', 'w') as fo, open(base + '.err', 'w') as fe:
        subprocess.run(['nice', '-n', '15', binp, '--cpu', '--time', secs, '--seed', str(seed0 + k), '--verbose', '--bestlog'] + eargs, stdin=fi, stdout=fo, stderr=fe)
    out = open(base + '.out').read().splitlines(); err = open(base + '.err').read()
    new = None
    if out and out[0].startswith('R '):
        prog = [[l.split()[0]] + [int(x) for x in l.split()[1:]] for l in out[1:]]
        e = vrun(sv, t, lim, prog, nreg)
        if e: print('INVALID', base, e, flush=True)
        else: new = prog
    ev = re.search(r'P1SUM \S+ events (\d+) dup (\d+) rescued (\d+) skipped (\d+) heavyT (\S+)', err)
    evs = ev.groups() if ev else ('0', '0', '0', '0', '0')
    back = re.search(r' sched (\d+) fail (\d+) .* back (\d+) ', err)
    n1 = len(new) if new else n0
    line = '%s run %d seed %d start %d end %d events %s dup %s rescued %s skipped %s heavyT %s sched/fail/back %s' % (tag, k, seed0 + k, n0, n1, *evs, '/'.join(back.groups()) if back else '-')
    open('%s/%s.sum' % (outd, tag), 'a').write(line + '\n'); print(line, flush=True)
    if new: cur = '\n'.join([head.rsplit(' ', 1)[0] + ' %d' % len(new)] + ['%s %d %d %d' % tuple(x) for x in new]) + '\n'
