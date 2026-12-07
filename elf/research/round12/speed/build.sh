#!/bin/bash
# Build the deterministic (VIRT + EQ line) and real-clock binaries of the reference and the candidate.
# usage: research/round12/speed/build.sh [ENGINE=triwalk] [EXTRA flags for the candidate VIRT build, e.g. -DCHECKFAST]
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); E=${1:-triwalk}; shift || true
mkdir -p "$D/bin" "$D/gen"
python3 -I "$D/virt_patch.py" "$D/src/${E}_ref.cpp" "$D/gen/${E}_refv.cpp"
python3 -I "$D/virt_patch.py" "$D/src/${E}_new.cpp" "$D/gen/${E}_newv.cpp"
F="-std=c++17 -O3 -march=native"
[ "$D/bin/${E}_ref" -nt "$D/src/${E}_ref.cpp" ] && [ "$D/bin/${E}_ref" -nt "$D/virt_patch.py" ] || nice -n 15 g++ $F -DVIRT -o "$D/bin/${E}_ref" "$D/gen/${E}_refv.cpp"
nice -n 15 g++ $F -DVIRT "$@" -o "$D/bin/${E}_new" "$D/gen/${E}_newv.cpp"
nice -n 15 g++ $F -Wall -Wextra -o "$D/bin/${E}_newreal" "$D/src/${E}_new.cpp" 2> "$D/gen/${E}_warn.txt" || { cat "$D/gen/${E}_warn.txt"; exit 1; }
grep -c warning "$D/gen/${E}_warn.txt" || true
