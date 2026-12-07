#!/bin/bash
# Build VIRT binaries of the reference engines (git revision $REF, default c25dca7 = round-8 radix version) and of the
# working-tree engines, plus warning-checked real-clock builds of the working tree.
# usage: research/round8/port/build.sh OUT_DIR      (binaries go to OUT_DIR, never into the repo)
set -euo pipefail
OUT=${1:?out dir}; REF=${REF:-c25dca7}
ROOT=$(cd "$(dirname "$0")/../../.." && pwd); P="$ROOT/research/round8/port"
mkdir -p "$OUT"
for e in triwalk twspare; do
  git -C "$ROOT" show "$REF:kaggle/engines/tri/$e.cpp" > "$OUT/${e}_ref.cpp"
  python3 -I "$P/virt_patch.py" "$OUT/${e}_ref.cpp" "$OUT/${e}_refv.cpp"
  python3 -I "$P/virt_patch.py" "$ROOT/kaggle/engines/tri/$e.cpp" "$OUT/${e}_newv.cpp"
  g++ -std=c++17 -O3 -march=native -DVIRT -o "$OUT/${e}_ref" "$OUT/${e}_refv.cpp"
  g++ -std=c++17 -O3 -march=native -DVIRT -o "$OUT/${e}_new" "$OUT/${e}_newv.cpp"
  g++ -std=c++17 -O3 -march=native -Wall -Wextra -o "$OUT/${e}_real" "$ROOT/kaggle/engines/tri/$e.cpp" 2> "$OUT/${e}_warn.txt" || { cat "$OUT/${e}_warn.txt"; exit 1; }
done
echo built in "$OUT"
