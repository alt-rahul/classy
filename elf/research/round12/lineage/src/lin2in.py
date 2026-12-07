# Parse "L" blocks of tw_lin (--lin FILE), validate each program with src/validate.py (via src/common.check), compute the
# value-set Jaccard to the frontier program, write JSON summary lines and (optionally) P blocks.
# usage: python3 -I lin2in.py LINFILE [OUTJSONL]
import csv, json, sys
sys.path.insert(0, '/home/user/classy/elf/src')
import common
R = '/home/user/classy/elf'; D = R + '/research/round12/lineage'
PZ = {p.id: p for p in common.load_puzzles()}
front = json.load(open(D + '/front.json'))
def vals(p, prog):
    r = list(p.sv) + [0] * (p.nreg - len(p.sv)); out = set(); S = set(p.sv)
    for op, i, j, d in prog:
        a, b = r[i], r[j]; v = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b
        r[d] = v
        if v not in S: out.add(v)
    return out
def jac(a, b): return len(a & b) / len(a | b)
def parse(fn):
    L = open(fn).read().split('\n'); i = 0; res = []
    while i < len(L):
        if L[i].startswith('L '):
            h = L[i].split(); pid, n = h[1], int(h[2]); prog = []
            for k in range(n): op, a, b, d = L[i + 1 + k].split(); prog.append([op, int(a), int(b), int(d)])
            res.append({'pid': pid, 'len': n, 'cyc': int(h[3]), 'J_eng': float(h[4]), 't': float(h[7]), 'prog': prog}); i += n + 1
        else: i += 1
    return res
if __name__ == '__main__':
    res = parse(sys.argv[1]); out = open(sys.argv[2], 'w') if len(sys.argv) > 2 else None; bad = 0
    for r in res:
        p = PZ[r['pid']]; e = common.check(p, r['prog'])
        if e: bad += 1; continue
        f = vals(p, [tuple(x) for x in front[r['pid']]]); v = vals(p, [tuple(x) for x in r['prog']])
        r['J'] = round(jac(v, f), 4); r['share'] = round(len(v & f) / len(f), 4); r['ex'] = r['len'] - len(front[r['pid']])
        if out: out.write(json.dumps(r) + '\n')
    print(len(res), 'lineages,', bad, 'invalid')
