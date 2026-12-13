#!/bin/bash
# usage: pull.sh owner slug  - saves kernel JSON + extracted source text under dl/nb_<owner>__<slug>/
d=/home/user/classy/elf/research/round14/frontier/dl/nb_$1__$2
mkdir -p "$d"
curl -sS "https://www.kaggle.com/api/v1/kernels/pull?userName=$1&kernelSlug=$2" -o "$d/pull.json"
python3 -I /home/user/classy/elf/research/round14/frontier/scripts/extract.py "$d"
