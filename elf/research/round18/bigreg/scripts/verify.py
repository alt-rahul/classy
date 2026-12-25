#!/usr/bin/env python3
"""Check program files with the repo's own checker (src/common.check -> src/validate.run).
usage: verify.py PID FILE.json [...]   (a bare program list, or {pid: {len, prog}})"""
import json, sys
sys.path.insert(0, '/home/user/classy/elf/src')
from common import load_puzzles, check, load_store
P = {p.id: p for p in load_puzzles()}; st = load_store()
pid = sys.argv[1]
for f in sys.argv[2:]:
    d = json.load(open(f)); prog = d[pid]['prog'] if isinstance(d, dict) else d
    err = check(P[pid], prog); cell = len(json.dumps(prog, separators=(',', ':')).encode())
    print('%s %s len %d record %d -> %s, cell %d bytes' % (pid, f.split('/')[-1], len(prog), st[pid]['len'], 'VALID' if err is None else 'INVALID: ' + err, cell))
