#!/bin/bash
# usage: kget.sh <api path after /api/v1/> <outfile>   - one Kaggle API call, logged, refused :05-:30, budget 40
D=/home/user/classy/elf/research/round17/forensics
m=$((10#$(date -u +%M)))
if [ $m -ge 4 ] && [ $m -le 30 ]; then echo "REFUSED: minute $m in quiet window"; exit 3; fi
n=$(wc -l < $D/data/api_calls.log 2>/dev/null || echo 0)
if [ $n -ge 40 ]; then echo "REFUSED: budget"; exit 4; fi
code=$(curl -sS -L --max-time 240 --max-filesize 300000000 -o "$2" -w '%{http_code}' "https://www.kaggle.com/api/v1/$1")
echo "$(date -u +%FT%TZ) $code $1" >> $D/data/api_calls.log
echo "call $((n+1)): HTTP $code $(stat -c %s "$2" 2>/dev/null) bytes"
