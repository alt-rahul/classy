#!/bin/bash
# section profile (rdtsc) of a VIRT source over the 6 benchmark puzzles; usage: prof.sh gen/xxx_v.cpp TAG
D=$(cd "$(dirname "$0")" && pwd); cd "$D"
python3 -I prof_patch.py "$1" gen/prof_$2.cpp && nice -n 15 g++ -std=c++17 -O3 -march=native -DVIRT -o bin/prof_$2 gen/prof_$2.cpp || exit 1
for k in 0496 0691 0006 0012 0592 0331; do nice -n 15 bin/prof_$2 --time 2 --seed 1 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 < in/in_$k.txt 2>&1 >/dev/null | grep "^PT" > prof/pt_$2_$k.txt; done
python3 - $2 <<'PY'
import sys
t=sys.argv[1]; ks=['0496','0691','0006','0012','0592','0331']
d={k:dict((l.split()[1],float(l.split()[2])) for l in open('prof/pt_%s_%s.txt'%(t,k))) for k in ks}
print('%-12s'%'sect'+''.join('%8s'%k for k in ks))
for n in d[ks[0]]: print('%-12s'%n+''.join('%8.3f'%d[k][n] for k in ks))
print('%-12s'%'run-rb'+''.join('%8.3f'%(d[k]['run']-d[k]['rebuildMove']) for k in ks))
PY
