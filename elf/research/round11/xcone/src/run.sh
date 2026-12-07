#!/bin/bash
# Round 11 xcone kill test, main run. Strictly sequential (one heavy process at a time), nice 19.
# Per puzzle: (1) plateau walk = stock triwalk moves (--rb 0.85 --deep 0.4) at a constant low up-move probability PU and
# rebuild up-move cap CAP, dumping the set at cost == best every >= GAP accepted moves (max DMAX, <= TIME CPU-s) and at
# best + 1 (secondary); (2) cross-cone scan (notebook settings: min-mffc 6, cap 40) of both dumps.
# First attempt (var_p05/, scan_p05/): PU 0.0005 (the stock schedule's floor), CAP 2 (default), TIME 60: the walk drifts to
# best + 1..2 and yields ~15 at-best variants per puzzle, so the main run uses PU 0.00002, CAP 0.
# usage: src/run.sh [GAP] [DMAX] [TIME] [SEED] [OUTSUFFIX] [PU] [CAP]
cd /home/user/classy/elf/research/round11/xcone
GAP=${1:-2000}; DMAX=${2:-50}; TIME=${3:-60}; SEED=${4:-1}; SUF=${5:-}; PU=${6:-0.00002}; CAP=${7:-0}
V=var$SUF; S=scan$SUF; mkdir -p $V $S
for pid in $(python3 -I -c "import json; p=json.load(open('pick.json')); print(' '.join(p['rand']+p['pure']))"); do
  [ -f $S/done_${pid} ] && continue
  python3 -I src/mkin.py $V/in_${pid}.txt work $pid > /dev/null
  rm -f $V/b_${pid}.txt $V/u_${pid}.txt
  nice -n 19 src/tw_dump --cpu --time $TIME --seed $SEED --rb 0.85 --deep 0.4 --pu0 $PU --pu1 $PU --cap $CAP --verbose \
    --dump $V/b_${pid}.txt --dump1 $V/u_${pid}.txt --dgap $GAP --dmax $DMAX < $V/in_${pid}.txt > $V/out_${pid}.txt 2> $V/log_${pid}.txt
  touch $V/b_${pid}.txt $V/u_${pid}.txt
  for k in b u; do
    nice -n 19 src/xcone --puz $V/in_${pid}.txt --var $V/${k}_${pid}.txt --out $S/w${k}_${pid}.jsonl --stats $S/s${k}_${pid}.tsv --cap 40 2> $S/log${k}_${pid}.txt
  done
  touch $S/done_${pid}
done
echo ALLDONE
