"""Validate every R block (program) in the given tw_d2 output files with src/validate.py (via common.check).
Planted inputs (s1/plant/) get their extra target from s1/plant/meta.json."""
import sys, json, os
from mkin import P, st, D
sys.path.insert(0, '/home/user/classy/elf/src'); from common import check
meta = json.load(open(D + '/s1/plant/meta.json')) if os.path.exists(D + '/s1/plant/meta.json') else {}
tot = ok = 0
for fn in sys.argv[1:]:
    L = open(fn).read().split('\n'); i = 0
    while i < len(L):
        t = L[i].split(); i += 1
        if not t or t[0] not in ('R', 'V'): continue
        pid, old, new = t[1], int(t[2]), int(t[3]); prog = []
        for _ in range(new): op, a, b, d = L[i].split(); i += 1; prog.append([op, int(a), int(b), int(d)])
        p = P[pid]
        class Q: pass
        q = Q(); q.sv = p.sv; q.targets = list(p.targets); q.limit = p.limit; q.nreg = p.nreg
        if '/plant/' in fn: q.targets.append(meta[pid]['T'])
        err = check(q, prog); tot += 1; ok += err is None
        print(fn, t[0], pid, old, '->', new, 'store', st[pid]['len'], 'VALID' if err is None else 'INVALID ' + err)
print('validated', ok, 'of', tot)
