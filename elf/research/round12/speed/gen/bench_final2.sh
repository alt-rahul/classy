#!/bin/bash
cd /home/user/classy/elf/research/round12/speed
echo "== startup cost (VIRT --time 0.01)"; for k in 0496 0331; do for v in ref new; do /usr/bin/time -f "$k $v %U+%S s" nice -n 15 bin/triwalk_$v --time 0.01 --seed 1 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 < in/in_$k.txt > /dev/null 2> gen/st_$k_$v.txt; tail -1 gen/st_$k_$v.txt; done; done
echo "== triwalk prod VIRT --time 3"; nice -n 15 python3 -I bench.py bin --variants ref,new --reps 5 --time 3
echo "== real clock --time 5"; nice -n 15 python3 -I realtp.py --time 5 --reps 3 --ref bin/triwalk_refreal
echo BENCH2DONE
