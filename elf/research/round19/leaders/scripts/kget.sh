#!/bin/bash
# kget.sh <api path> <out file>  - one Kaggle API call, logged; refuses between :05 and :30
D=/home/user/classy/elf/research/round19/leaders
m=$((10#$(date -u +%M)))
if [ $m -ge 5 ] && [ $m -lt 30 ]; then echo "REFUSED window"; exit 3; fi
n=$(wc -l < $D/data/api_calls.log 2>/dev/null || echo 0)
if [ "$n" -ge 40 ]; then echo "REFUSED cap"; exit 4; fi
mkdir -p "$(dirname "$2")"
code=$(curl -s -L --proto '=https' --max-time 900 --max-filesize 1500000000 -o "$2" -w '%{http_code}' "https://www.kaggle.com/api/v1/$1")
echo "$(date -u +%FT%TZ) $code $1" >> $D/data/api_calls.log
echo "$code $1 $(stat -c %s "$2" 2>/dev/null)"
