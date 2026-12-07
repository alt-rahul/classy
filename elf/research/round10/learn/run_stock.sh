#!/bin/bash
# stock arm (instrumented copy, same search): 200 CPU-s per puzzle from the 28 Nov program
cd /home/user/classy/elf/research/round10/learn; mkdir -p out_stock
for f in in/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  nice -n 15 ./tw_inst --cpu --time ${1:-200} --seed ${2:-1} --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < $f > out_stock/out_${k}_s${2:-1}.txt 2> out_stock/log_${k}_s${2:-1}.txt
done
