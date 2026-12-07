#!/bin/bash
# replication with the real binaries: tw_stock (kaggle triwalk.cpp) vs tw_prod (patched), seed $1, $2 CPU-s, 2 workers, nice 15
cd /home/user/classy/elf/research/round12/regcheck; seed=$1; secs=$2; shift 2; mkdir -p rep/stock rep/prod
one() { arm=$1; k=$2; nice -n 15 ./tw_$arm --cpu --time $secs --seed $seed --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < in/in_$k.txt > rep/$arm/out_${k}_s$seed.txt 2> rep/$arm/log_${k}_s$seed.txt; }
export -f one; export seed secs
for k in "$@"; do echo "stock $k"; echo "prod $k"; done | xargs -P 2 -L 1 bash -c 'one $0 $1'
