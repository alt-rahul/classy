"""Fault-injection stand-in for mw_twdump (round 19 mitmpack tests only). Reads the walker's P block on stdin and its
command line, then, by $FAKE_MODE:
  rblock: writes three dumps (0: the start program's value set, skipped by the driver as dump 0; 1: a non-closed value
          set that SetDag must refuse; 2: the start program's value set again, a real oracle variant), prints an 'R'
          block with the puzzle's program from $FAKE_RPROG (a JSON store file) and the walker's summary line on stderr;
  kill:   kills its parent (the unit process) with SIGKILL.
"""
import json, os, signal, sys

mode = os.environ.get('FAKE_MODE', 'rblock')
argv = sys.argv[1:]
dump = argv[argv.index('--dump') + 1]
lines = sys.stdin.read().split('\n')
head = lines[0].split()
pid, k = head[1], int(head[2])
sv = [int(x) for x in head[3:3 + k]]
nprog = int(head[-1])
if mode == 'kill':
    os.kill(os.getppid(), signal.SIGKILL)
    sys.exit(0)


def values(prog):
    R = [None] * 48
    for i, v in enumerate(sv):
        R[i] = v
    vals = []
    for op, i, j, d in prog:
        a, b = R[i], R[j]
        r = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        R[d] = r
        if r not in sv and r not in vals:
            vals.append(r)
    return vals


start = [[t[0], int(t[1]), int(t[2]), int(t[3])] for t in (ln.split() for ln in lines[1:1 + nprog])]
sval = values(start)
rprog = json.load(open(os.environ['FAKE_RPROG']))[pid]['prog']
with open(dump, 'a') as f:
    f.write('%s b1_0_a1_t0.0 %d %s\n' % (pid, len(sval), ' '.join(map(str, sval))))
    f.write('%s b1_1_a2001_t0.1 3 7 11 13\n' % pid)
    f.write('%s b1_2_a4001_t0.2 %d %s\n' % (pid, len(sval), ' '.join(map(str, sval))))
print('R %s %d %d' % (pid, nprog, len(rprog)))
for op, i, j, d in rprog:
    print('%s %d %d %d' % (op, i, j, d))
sys.stderr.write(' %s %d -> %d dumps 3 dumps1 0 acc 4001 cpu 0.01\n' % (pid, nprog, len(rprog)))
