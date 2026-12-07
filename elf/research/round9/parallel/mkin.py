# usage: mkin.py <pid> [lineage_index]  -> writes in_<pid>[_lN].txt (value set of the stored / lineage program)
import sys, json
sys.path.insert(0, '/home/user/classy/elf/src')
from common import load_puzzles, load_store
P = {p.id: p for p in load_puzzles('scored')}
pid = sys.argv[1]; p = P[pid]
if len(sys.argv) > 2:
    progs = [json.loads(l) for l in open('/home/user/classy/elf/store/lineage_pool.jsonl')]
    progs = sorted([r['p'] for r in progs if r['k'] == pid], key=len)
    which = sys.argv[2]
    prog = progs[-1] if which == 'worst' else progs[int(which)]
    tag = '_l' + which
    sys.stderr.write('lineages for %s: %s\n' % (pid, [len(x) for x in progs]))
else:
    prog = load_store()[pid]['prog']; tag = ''
regs = list(p.sv) + [0] * (p.nreg - len(p.sv)); vals = []; seen = set(p.sv)
for op, a, b, d in prog:
    x, y = regs[a], regs[b]
    r = x + y if op == '+' else x - y if op == '-' else x * y if op == '*' else x // y
    regs[d] = r
    if r not in seen: seen.add(r); vals.append(r)
T = [t for t in p.targets]
with open('in_%s%s.txt' % (pid, tag), 'w') as f:
    f.write('%d %d %d %d\n' % (p.limit, len(p.sv), len(T), len(vals)))
    f.write(' '.join(map(str, p.sv)) + '\n' + ' '.join(map(str, T)) + '\n' + ' '.join(map(str, vals)) + '\n')
print(pid, 'len', len(prog), 'distinct new values', len(vals), 'targets', len(T), 'bits', max(T).bit_length())
