#!/bin/bash
# The whole round-7 plan on one extract: bash research/round16/r7plan/scripts/run.sh X/elf [r7build options]
# Run from the elf directory. Writes only under research/round16/r7plan (and the git-ignored kaggle/build/slowcool_dryrun).
set -e
X=$1; shift; D=research/round16/r7plan
python3 -I research/round16/r4plan/scripts/r3eval.py $X --files kaggle/slowcool/queue_r3,kaggle/slowcool/queue_r4,kaggle/slowcool/queue_r5,kaggle/slowcool/queue_r6 > $D/data/r3eval.log
python3 -I $D/scripts/table.py $X $D/data/table.json
python3 -I $D/scripts/extra.py $D/data/table.json > $D/data/extra.log
python3 -I $D/scripts/r7eval.py $D/data/table.json > $D/data/r7eval.log
python3 $D/scripts/r7build.py --tree $X --out $D --repeat-multi "$@" > $D/build.log 2>&1
python3 research/round16/r4plan/scripts/verify.py $X/store/best.json $D/queue_r7_L12.json $D/queue_r7_L3.json $D/queue_r7_L3ctl.json $D/queue_r7_tpu.json > $D/verify.log 2>&1
{ echo "### dry7.py --per-gpu 11 --per-l12 11 (profiles as they are)"; python3 $D/scripts/dry7.py --tree $X --dir $D --per-gpu 11 --per-l12 11
  echo; echo "### the same with --unreached 3"; python3 $D/scripts/dry7.py --tree $X --dir $D --per-gpu 11 --per-l12 11 --unreached 3; } 2>&1 | grep -v "^profile from\|^kernel texts written" | cut -c1-600 > $D/dry7.log
cat $D/verify.log; grep -c "invalid starts 0" $D/dry7.log; grep "invalid starts" $D/dry7.log | grep -vc "invalid starts 0" || true
