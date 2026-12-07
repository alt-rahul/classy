#!/bin/bash
# usage: run_arm.sh ARM SECS SEED BIN "extra args" PID...   (2 workers, nice 15, CPU-second budgets)
cd /home/user/classy/elf/research/round12/regcheck
arm=$1; secs=$2; seed=$3; bin=$4; extra=$5; shift 5
mkdir -p out/$arm dumps
run1() { k=$1; nice -n 15 ./$bin --cpu --time $secs --seed $seed --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose $extra \
    --dump dumps/${arm}_${k}_s$seed.txt < in/in_$k.txt > out/$arm/out_${k}_s$seed.txt 2> out/$arm/log_${k}_s$seed.txt; }
export -f run1; export arm secs seed bin extra
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'run1 {}'
