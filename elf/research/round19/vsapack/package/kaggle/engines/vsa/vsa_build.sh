#!/bin/bash
# vsa_build.sh (ours, round 19 vsapack) - build moranzavdi's vsa (vsa.cpp) and register scheduler (vsa_sched.cpp),
# Apache 2.0, unchanged, and install the elf-protocol wrapper vsa_elf.py as the engine executable.
# Called by kaggle/runner.py build_engines through the engine's "compile" entry:  bash {src}/vsa_build.sh {exe} {src}
# Produces EXE (the wrapper, python3), EXE_w3 .. EXE_w6 (-DWW = 64-bit words per bitset: up to 192 / 256 / 320 / 384
# values, as the author's notebook picks them) and EXE_sched. Flags as in the author's notebook: g++ -O3 -march=native.
# If -march=native fails, -march=x86-64-v3 is tried, then plain -O3.
set -u
exec 2>&1
exe=${1:-}; src=${2:-}
if [ -z "$exe" ] || [ -z "$src" ]; then echo "VSA BUILD FAILED: usage vsa_build.sh EXE SRCDIR"; exit 1; fi
fail() { echo "VSA BUILD FAILED: $*"; rm -f "$exe"; exit 1; }
command -v g++ >/dev/null 2>&1 || fail "g++ not found"
command -v python3 >/dev/null 2>&1 || fail "python3 not found"
echo "vsa: $(g++ --version | head -1)"
one() {   # one() OUT SRC [extra flags]: try native, then x86-64-v3, then generic
    local out=$1 s=$2; shift 2
    for m in "-march=native" "-march=x86-64-v3" ""; do
        g++ -O3 $m -std=c++17 "$@" -o "$out" "$s" 2>/dev/null && { echo "  built $(basename "$out") ${m:-generic}"; return 0; }
    done
    return 1
}
ok=1
if [ "${VSA_BUILD_SERIAL:-0}" = 1 ]; then   # local tests on a shared machine: one compiler at a time
    for w in 3 4 5 6; do one "${exe}_w$w" "$src/vsa.cpp" -DWW=$w || ok=0; done
    one "${exe}_sched" "$src/vsa_sched.cpp" || ok=0
else
    pids=()
    for w in 3 4 5 6; do one "${exe}_w$w" "$src/vsa.cpp" -DWW=$w & pids+=($!); done
    one "${exe}_sched" "$src/vsa_sched.cpp" & pids+=($!)
    for p in "${pids[@]}"; do wait $p || ok=0; done
fi
[ $ok = 1 ] || fail "g++ could not build vsa.cpp / vsa_sched.cpp"
for w in 3 4 5 6; do [ -x "${exe}_w$w" ] || fail "missing ${exe}_w$w"; done
[ -x "${exe}_sched" ] || fail "missing ${exe}_sched"
# self-check of the incremental structures (the author's VSA_TEST mode) on a tiny instance: every 'bad' count must be 0
t=$(echo "selftest 100000 2 1 2 2 30 77 12 3 4 5 6 7 9 10 11 15 30 33 77" | VSA_TEST=1 "${exe}_w3" 1 1 1.0 0.1 0.4 3 10 2>&1 | head -1)
case "$t" in *"removable ok"*"wrong 0"*) echo "  self-test ok: $t" ;; *) fail "self-test: $t" ;; esac
cp "$src/vsa_elf.py" "$exe" && chmod +x "$exe" || fail "cannot install the wrapper"
echo "vsa build ok"
