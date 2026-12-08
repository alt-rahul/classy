# validate every R / V block in out/*.out with src/validate.run (48 registers); report invalid ones and any shorter than today
import sys, glob, json
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import P
sys.path.insert(0, '/home/user/classy/elf/src')
from validate import run
st = json.load(open('/home/user/classy/elf/store/best.json'))
nb = bad = short = 0
for f in sorted(glob.glob('/home/user/classy/elf/research/round13/rtune/out/*.out')):
    L = open(f).read().split('\n'); i = 0
    while i < len(L):
        t = L[i].split()
        if t and t[0] in ('R', 'V') and len(t) == 4:
            k, n = t[1], int(t[3]); prog = []
            for l in L[i + 1:i + 1 + n]:
                a = l.split(); prog.append([a[0], int(a[1]), int(a[2]), int(a[3])])
            p = P[k]; e = run(list(p.sv), list(p.targets), p.limit, prog, p.nreg); nb += 1
            if e: bad += 1; print('INVALID', f, k, e)
            if not e and n < st[k]['len']: short += 1; print('SHORTER THAN STORE', f, k, n, st[k]['len'])
            i += 1 + n
        else: i += 1
print('blocks', nb, 'invalid', bad, 'shorter than today', short)
