"""One bench arm. usage: bench.py <engine: tri|lns> <start: cur|old> <secs per puzzle> <npuz> <seed>
Sequentially runs the engine on a fixed sample of the puzzles improved by the 12-13 Dec public merge (new length 100-199).
Writes research/round14/frontier/bench/<arm>/log.jsonl and any validated shorter program to found.jsonl. Never touches the store."""
import sys, os, json, random, subprocess, time
ROOT = '/home/user/classy/elf'; F = ROOT + '/research/round14/frontier'
sys.path.insert(0, ROOT + '/src'); sys.path.insert(0, ROOT + '/kaggle')
import common
eng, start, secs, npuz, seed = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
old = json.load(open(F + '/data/store_43c95b1.json')); cur = common.load_store()
P = {p.id: p for p in common.load_puzzles()}
imp = json.load(open(F + '/data/improved.json'))
ids = sorted(k for k, a, b in imp if 100 <= b <= 199)
random.Random(14).shuffle(ids); ids = ids[:npuz]
src = cur if start == 'cur' else old
arm = '%s_%s' % (eng, start); d = F + '/bench/' + arm; os.makedirs(d, exist_ok=True)
OPS = {'+': lambda a, b: a + b, '-': lambda a, b: a - b, '*': lambda a, b: a * b, '/': lambda a, b: a // b}
def enc_elf(p, prog):
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets]
    s += [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'
def parse_elf(text):
    lines = text.split('\n'); best = None; k = 0
    while k < len(lines):
        ln = lines[k].split()
        if ln and ln[0] == 'R' and len(ln) >= 4:
            n = int(ln[3]); prog = [[t[0], int(t[1]), int(t[2]), int(t[3])] for t in (l.split() for l in lines[k + 1:k + 1 + n])]
            if best is None or len(prog) < len(best): best = prog
            k += n
        k += 1
    return best
def values(p, prog):
    R = list(p.sv) + [0] * (p.nreg - len(p.sv)); out = []
    for op, i, j, dd in prog: v = OPS[op](R[i], R[j]); R[dd] = v; out.append(v)
    return out
def lns_line(p, prog):
    v = values(p, prog)
    return ' '.join(map(str, [p.id, len(p.sv), *p.sv, len(p.targets), *p.targets, p.limit, len(v), *v])) + '\n'
def lns_prog(p, toks):
    S = p.sv; ns = len(S); n = len(toks) // 4
    steps = [(int(toks[4*i]), toks[4*i+1], int(toks[4*i+2]), int(toks[4*i+3])) for i in range(n)]
    T = set(p.targets); last = {}
    for i, (v, op, x, y) in enumerate(steps): last[x] = last[y] = i
    reg = {i: i for i in range(ns)}; free = list(range(p.nreg - 1, ns - 1, -1))
    for i in range(ns):
        if i not in last: free.append(reg.pop(i))
    prog = []
    for i, (v, op, x, y) in enumerate(steps):
        rx, ry = reg[x], reg[y]
        for z in {x, y}:
            if last[z] == i: free.append(reg.pop(z))
        if not free: return None
        dd = free.pop(); prog.append([op, rx, ry, dd])
        if last.get(ns + i, -1) > i: reg[ns + i] = dd
        else: free.append(dd)
    return prog
log = open(d + '/log.jsonl', 'a'); t00 = time.time()
for n, k in enumerate(ids):
    p = P[k]; prog0 = src[k]['prog']; t0 = time.time(); new = None
    try:
        if eng == 'tri':
            r = subprocess.run([F + '/bench/bin/triwalk', '--time', '%.1f' % secs, '--seed', str(seed + n), '--rb', '0.85', '--deep', '0.4', '--pu0', '0.02', '--pu1', '0.0005'],
                               input=enc_elf(p, prog0), capture_output=True, text=True, timeout=secs * 3 + 60)
            new = parse_elf(r.stdout)
        else:
            r = subprocess.run([F + '/bench/bin/lns', '%.1f' % secs, str(seed + n)], input=lns_line(p, prog0), capture_output=True, text=True, timeout=secs * 3 + 60, cwd=d)
            for ln in r.stdout.splitlines():
                t = ln.split()
                if len(t) >= 2 and t[0] == k and int(t[1]) < len(prog0): new = lns_prog(p, t[2:])
    except Exception as e:
        log.write(json.dumps({'id': k, 'err': repr(e)}) + '\n'); log.flush(); continue
    L1 = len(prog0)
    if new is not None and len(new) < len(prog0) and common.check(p, new) is None:
        L1 = len(new)
        open(d + '/found.jsonl', 'a').write(json.dumps({'id': k, 'len': L1, 'from': len(prog0), 'cur_store': cur[k]['len'], 'prog': new, 'tag': 'r14bench:' + arm}) + '\n')
    log.write(json.dumps({'id': k, 'start': len(prog0), 'end': L1, 'cur_store': cur[k]['len'], 'old_store': old[k]['len'], 'wall': round(time.time() - t0, 1)}) + '\n'); log.flush()
log.write(json.dumps({'done': True, 'wall': round(time.time() - t00, 1)}) + '\n')
