#!/bin/bash
# remaining verification chain, one heavy process at a time
cd /home/user/classy/elf/research/round12/speed
F="-std=c++17 -O3"
echo "== long runs (VIRT --time 10)"; nice -n 15 python3 -I equiv.py --seeds 5 --time 10 --inputs 0496,0691,0006,0012
echo "== ISA builds"
nice -n 15 g++ $F -march=x86-64-v3 -DVIRT -o bin/triwalk_v3 gen/triwalk_newv.cpp
nice -n 15 g++ $F -march=x86-64-v2 -DVIRT -o bin/triwalk_v2 gen/triwalk_newv.cpp
nice -n 15 g++ $F -march=x86-64 -DVIRT -o bin/triwalk_v1 gen/triwalk_newv.cpp
for v in v3 v2 v1; do echo "-- $v"; nice -n 15 python3 -I equiv.py --new $v --seeds 1,2 --time 1 --inputs 0496,0006,0012,0331,multi; done
echo "== twspare CHECKFAST"; ./build.sh twspare -DCHECKFAST; nice -n 15 python3 -I equiv.py --engine twspare --seeds 1,2 --time 1 --argsets sp30,sp40,prod --inputs 0496,0691,0006,0012,0592,0331
echo "== twspare"; ./build.sh twspare; nice -n 15 python3 -I equiv.py --engine twspare --seeds 3,4 --time 2 --argsets sp30,sp40 --inputs 0496,0691,0006,0012,0592,0331,multi
echo "== tw_rex CHECKFAST"; ./build.sh tw_rex -DCHECKFAST; nice -n 15 python3 -I equiv.py --engine tw_rex --seeds 1 --time 2 --argsets rex --inputs 0496,0006,0012,0331
echo "== tw_rex"; ./build.sh tw_rex; nice -n 15 python3 -I equiv.py --engine tw_rex --seeds 2,3 --time 2 --argsets rex --inputs 0496,0691,0006,0012,0592,0331
echo ALLDONE
