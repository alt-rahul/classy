#!/bin/bash
cd /home/user/classy/elf/research/round12/speed
echo "== triwalk prod"; nice -n 15 python3 -I bench.py bin --variants ref,new --reps 7 --time 1
echo "== twspare sp40"; nice -n 15 python3 -I bench.py bin --engine twspare --variants ref,new --reps 3 --time 1 --args "--spare 40 --shrink 0.3 --rb 0.85 --deep 0.4"
echo "== tw_rex"; nice -n 15 python3 -I bench.py bin --engine tw_rex --variants ref,new --reps 3 --time 1 --args "--rb 0.85 --deep 0.4 --reps 6 --pmin 0.0003 --pmax 0.03 --xevery 4000 --chkcold 2 --adapt 1"
echo BENCHDONE
