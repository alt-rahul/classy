#!/bin/bash
# after the join kill test: K3 one-shot (cuts 6+, depth 5) on 8 records, then the join on 18 records changed in the last 48 h
cd "$(dirname "$0")"
until grep -q KILLDONE ../runs/alljoin_kill.out; do sleep 10; done
for pid in scored_0815 scored_0258 scored_0265 scored_0217 scored_0117 scored_0146 scored_0788 scored_0698; do
  MITM_ERR=../runs/k3_stderr.log timeout 1200 python3 rebuild.py $pid --mincut 6 --maxdepth 5 --log ../runs/k3.jsonl
done
echo K3DONE
for pid in scored_0634 scored_0979 scored_0991 scored_0083 scored_0520 scored_0411 scored_0224 scored_0257 scored_0273 scored_0671 scored_0481 scored_0098 scored_0265 scored_0508 scored_0117 scored_0815 scored_0217 scored_0258; do
  MITM_ERR=../runs/alljoin_stderr.log timeout 1500 python3 alljoin.py $pid --extra 1 --tries 400 --log ../runs/alljoin_rec.jsonl
done
echo JOINDONE
