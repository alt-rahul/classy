#!/bin/bash
# twspare = triwalk + the spare-budget mode, so the candidate twspare_new.cpp is the reference twspare (git $REF) with the
# triwalk diff (reference -> triwalk_new.cpp) applied; only the header hunk is redone by hand (twspare has its own first lines).
set -euo pipefail
REF=${REF:-c25dca7}; P=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$P/../../.." && pwd); T=$(mktemp -d)
git -C "$ROOT" show "$REF:./kaggle/engines/tri/triwalk.cpp" > "$T/tw_ref.cpp"
git -C "$ROOT" show "$REF:./kaggle/engines/tri/twspare.cpp" > "$P/twspare_new.cpp"
diff -u "$T/tw_ref.cpp" "$P/triwalk_new.cpp" > "$T/tw.patch" || true
patch --no-backup-if-mismatch -r "$T/rej.txt" "$P/twspare_new.cpp" < "$T/tw.patch" > "$T/log.txt" || true
grep -q '^1 out of [0-9]* hunks* FAILED' "$T/log.txt" || { cat "$T/log.txt"; exit 1; }   # exactly one failed hunk: the header
python3 -I - "$P" <<'EOF'
import sys
P = sys.argv[1]; s = open(P + '/twspare_new.cpp').read()
a = "// Also modified by us (2026-12-07): the deep step's std::sort is replaced by an equivalent LSD radix sort (radixSort).\n"
assert s.count(a) == 1
t = open(P + '/triwalk_new.cpp').read().split('\n')[1]
assert t.startswith('// Modified by us (2026-12-07): hot-path speed-ups')
open(P + '/twspare_new.cpp', 'w').write(s.replace(a, a + t.replace('// Modified by us', '// Also modified by us') + '\n'))
EOF
rm -rf "$T"; echo "twspare_new.cpp regenerated"
