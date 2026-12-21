#!/bin/bash
# The whole r8fresh pipeline on one extract of the teammate branch:
#   bash research/round16/r8fresh/scripts/run.sh X/elf          (from /home/user/classy/elf; X/elf from `git archive FETCH_HEAD elf`)
# Needs FETCH_HEAD = the fetched teammate branch (the record history is read from HEAD and FETCH_HEAD).
set -e
X=$1; R=research/round16/r8fresh; S=$R/scripts
mkdir -p $R/data
python3 -I $S/lead.py $X > $R/data/lead.log
python3 $S/hist.py > $R/data/hist.log
python3 -I $S/natexp.py > $R/data/natexp.log
python3 -I $S/extra.py > $R/data/extra.log
python3 -I $S/cands.py $X 72 > $R/data/cands.log
python3 $S/build.py --tree $X --out $R > $R/build.log 2>&1
python3 $S/mkprofile.py
python3 $S/plan.py $X $R > $R/plan.log
(python3 research/round16/r4plan/scripts/verify.py $X/store/best.json $R/queue_r8_p16.json; python3 research/round16/r4plan/scripts/verify.py store/best.json $R/queue_r8_p16.json) > $R/verify.log
head -2 $R/build.log; cat $R/plan.log $R/verify.log
