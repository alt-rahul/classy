#!/usr/bin/env python3
"""Write schedtest input: mkin.py OUT PID [rec] [ck:PATH ...] [prog:JSON]"""
import json, sys
ROOT = '/home/user/classy/elf'
out, pid = sys.argv[1], sys.argv[2]
st = json.load(open(ROOT + '/store/best.json'))
with open(out, 'w') as f:
    for a in sys.argv[3:]:
        if a == 'rec' or a.startswith('prog:'):
            prog = st[pid]['prog'] if a == 'rec' else json.load(open(a[5:]))
            f.write('P %d\n' % len(prog))
            for o, x, y, z in prog: f.write('%s %d %d %d\n' % (o, x, y, z))
        elif a.startswith('ck:'):
            t = open(a[3:]).read().split()
            if t[-1] != 'END': continue
            n = int(t[1]) if '.' in t[0] else int(t[0]); vals = t[2:2 + n] if '.' in t[0] else t[1:1 + n]
            f.write('S %d %s\n' % (n, ' '.join(vals)))
