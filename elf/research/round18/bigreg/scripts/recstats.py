#!/usr/bin/env python3
"""Per-puzzle stats of the store records: length, distinct non-start values (the engine's cost), duplicates,
peak live registers in the record's own order (a register is live from its write to its last read)."""
import csv, json, os, sys
ROOT = '/home/user/classy/elf'
csv.field_size_limit(10 ** 9)
pz = {r['id']: r for r in csv.DictReader(open(os.path.join(ROOT, 'data', 'puzzles.csv')))}
st = json.load(open(os.path.join(ROOT, 'store', 'best.json')))
rows = []
for k, rec in st.items():
    p = pz[k]; sv = json.loads(p['starting_values']); tg = set(json.loads(p['targets']))
    prog = rec['prog']; reg = [None] * 48
    for i, v in enumerate(sv): reg[i] = v
    vals = []
    for op, a, b, d in prog:
        x, y = reg[a], reg[b]
        r = x + y if op == '+' else x - y if op == '-' else x * y if op == '*' else x // y
        reg[d] = r; vals.append(r)
    S = set(sv); new = [v for v in vals if v not in S]; dist = len(set(new))
    # peak live in program order: register-level (read positions)
    n = len(prog); last_read = {}
    writes = {}
    # liveness: for each register, intervals from write (or start) to last read before next write
    live_at = [0] * (n + 1)
    cur_w = {r: -1 for r in range(len(sv))}  # register -> write index (-1 = start)
    intervals = []
    lastr = {}
    for i, (op, a, b, d) in enumerate(prog):
        for r in (a, b):
            lastr[r] = i
        # write d: close previous interval of d
        if d in cur_w:
            w0 = cur_w[d]
            if d in lastr and lastr[d] >= w0 + 0 and lastr.get(d, -2) > w0: intervals.append((w0, lastr[d]))
        cur_w[d] = i; lastr.pop(d, None) if lastr.get(d, -2) <= i and d not in (a, b) else None
        if d in (a, b): lastr.pop(d, None)
    for r, w0 in cur_w.items():
        if r in lastr and lastr[r] > w0: intervals.append((w0, lastr[r]))
    # peak: at instruction i, live = intervals with w0 < i <= end (operands read at i) plus the destination
    peak = 0
    for i in range(n):
        c = sum(1 for (w0, e) in intervals if w0 < i <= e and e > i) + 1   # values still needed after i, plus the result
        peak = max(peak, c)
    rows.append({'id': k, 'len': len(prog), 'distinct': dist, 'dup': len(prog) - dist, 'ntarget': len(tg), 'nstart': len(sv), 'peak': peak, 'L': int(p['value_limit'])})
rows.sort(key=lambda r: -r['len'])
json.dump(rows, open(os.path.join(ROOT, 'research/round18/bigreg/data/recstats.json'), 'w'))
big = [r for r in rows if r['len'] >= 200]
print('200+:', len(big), 'with dup>0:', sum(1 for r in big if r['dup'] > 0), 'sum dup', sum(r['dup'] for r in big))
for r in big[:10] + [r for r in rows if r['id'][-4:] in ('0748', '0840', '0581', '0992', '0580', '0993')]:
    print(r)
import collections
print(collections.Counter(r['peak'] for r in big).most_common())
