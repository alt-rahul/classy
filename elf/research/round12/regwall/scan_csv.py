#!/usr/bin/env python3
"""Scan a public programs CSV (id,program) for programs shorter than our store that fail only on
the 48-register limit (valid with more registers). Usage: python3 -I scan_csv.py FILE.csv [...]"""
import csv, json, sys, os
ROOT = '/home/user/classy/elf'
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common, validate
csv.field_size_limit(10**9)
P = {p.id: p for p in common.load_puzzles()}
st = common.load_store()
for f in sys.argv[1:]:
    n = shorter = 0
    for row in csv.DictReader(open(f)):
        pid = row['id']; p = P[pid]
        prog = json.loads(row.get('program') or row.get('steps'))
        n += 1
        if not isinstance(prog, list): continue
        L = len(prog)
        if L >= st[pid]['len']: continue
        shorter += 1
        err48 = validate.run(p.sv, p.targets, p.limit, prog, 48)
        hi = max([max(x[1], x[2], x[3]) for x in prog] + [0]) + 1
        errhi = validate.run(p.sv, p.targets, p.limit, prog, max(hi, 48))
        print(f, pid, 'len', L, 'store', st[pid]['len'], 'regs_used', hi, 'err48', err48, 'err_hi', errhi)
    print('#', f, n, 'rows', shorter, 'shorter than store')
