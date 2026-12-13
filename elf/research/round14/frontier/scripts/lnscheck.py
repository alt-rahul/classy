import sys, json, subprocess
sys.argv = ['x', 'lns', 'old', '1', '3', '1']
ROOT = '/home/user/classy/elf'; F = ROOT + '/research/round14/frontier'
src = open(F + '/scripts/bench.py').read().split("log = open(")[0]
exec(src)
for k in ids[:3]:
    p = P[k]; r = subprocess.run([F + '/bench/bin/lns', '4', '7'], input=lns_line(p, old[k]['prog']), capture_output=True, text=True, cwd=d)
    t = r.stdout.split(); prog = lns_prog(p, t[2:])
    print(k, 'in', len(old[k]['prog']), 'out', t[1], 'converted', None if prog is None else len(prog), 'check', prog and common.check(p, prog), '|', r.stderr.strip()[-80:])
