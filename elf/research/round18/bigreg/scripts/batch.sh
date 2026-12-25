#!/bin/bash
# batch.sh MAXPAR JOBFILE : run lines of JOBFILE (shell commands) with at most MAXPAR in parallel, nice 10
MAX=$1; JF=$2
while read -r line; do
  [ -z "$line" ] && continue
  while [ $(jobs -rp | wc -l) -ge $MAX ]; do sleep 2; done
  nice -n 10 bash -c "$line" &
  sleep 1
done < $JF
wait
