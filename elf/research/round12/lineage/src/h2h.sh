#!/bin/bash
# Head-to-head at equal CPU. Arm F: stock tw_anneal (tw_inst, production flags) runs of R CPU-s from the frontier snapshot,
# seeds 1..NR. Arm L: one generator run of G CPU-s (tw_lin --gen, settings GEN) from the frontier snapshot, then stock runs
# of R CPU-s from the selected lineages (src/sel.py: best length first, then lowest Jaccard), seeds 1..NR-1; with G = R both
# arms spend NR * R CPU-s per puzzle. Interleaved: round r, puzzle p: F(r) then L(r). One process at a time, nice 15.
# Resumable: a step is skipped when its log has the final " -> " line. CPU of every step is appended to h2h/cpu.tsv.
# usage: src/h2h.sh OUTDIR   (env R, G, NR, GEN, NSEL)
cd /home/user/classy/elf/research/round12/lineage
O=${1:-h2h}; R=${R:-180}; G=${G:-180}; NR=${NR:-4}; NSEL=${NSEL:-$((NR-1))}
FL="--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose --cpu"
mkdir -p $O/F $O/L
TIMEFORMAT="%U %S"
step() {   # step NAME LOG CMD... (stdin/stdout handled by caller through env IN/OUT)
  local name=$1 log=$2; shift 2
  grep -q " -> " $log 2>/dev/null && return 0
  local t; t=$( { time nice -n 15 "$@" < $IN > $OUT 2> $log ; } 2>&1 )
  echo -e "$name\t$t\t$(date +%H:%M:%S)" >> $O/cpu.tsv
}
PIDS=$(python3 -I -c "import json; print(' '.join(json.load(open('pick.json'))))")
for r in $(seq 0 $((NR-1))); do
  for pid in $PIDS; do
    IN=in/F_$pid.txt OUT=$O/F/out_${pid}_$r.txt step F_${pid}_$r $O/F/log_${pid}_$r.txt ./tw_inst --time $R --seed $((r+1)) $FL
    if [ $r -eq 0 ]; then
      IN=in/F_$pid.txt OUT=$O/L/gout_$pid.txt step G_$pid $O/L/glog_$pid.txt ./tw_lin2 --cpu --time $G --seed 1 --rb 0.85 --deep 0.4 --gen --verbose $GEN --lin $O/L/lin_$pid.txt
      [ -f in/L_${pid}_1.txt ] || python3 -I src/sel.py $pid $O/L/lin_$pid.txt $NSEL >> $O/sel.out
    else
      LIN=in/L_${pid}_$r.txt; S=$r; [ -f $LIN ] || { LIN=in/F_$pid.txt; S=$((100+r)); }   # no lineage: the frontier, other seeds
      IN=$LIN OUT=$O/L/out_${pid}_$r.txt step L_${pid}_$r $O/L/log_${pid}_$r.txt ./tw_inst --time $R --seed $S $FL
    fi
  done
done
echo ALLDONE
