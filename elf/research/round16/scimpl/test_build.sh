#!/bin/bash
# Tests for kaggle/engines/slowcool/slowcool_build.sh: the g++ path as before, and the clang++ fallback when g++ fails
# or is missing. g++ failure is simulated with a wrapper earlier in PATH. Each built binary gets an 8 s self-checked
# smoke cooling (as the runner's smoke test) by smoke.py. Usage: bash research/round16/scimpl/test_build.sh
set -u
here=$(cd "$(dirname "$0")" && pwd)
elf=$(cd "$here/../../.." && pwd)
src=$elf/kaggle/engines/slowcool
tmp=$(mktemp -d /tmp/scimpl_build.XXXXXX)
fails=0; NICE=$(command -v nice)
ok()   { echo "ok   $*"; }
bad()  { echo "FAIL $*"; fails=$((fails + 1)); }
mkdir -p "$tmp/failgxx" "$tmp/failboth" "$tmp/nogxx"
printf '#!/bin/sh\necho "fake g++: internal compiler error" >&2\nexit 1\n' > "$tmp/failgxx/g++"
cp "$tmp/failgxx/g++" "$tmp/failboth/g++"
printf '#!/bin/sh\necho "fake clang++: error" >&2\nexit 1\n' > "$tmp/failboth/clang++"
chmod +x "$tmp/failgxx/g++" "$tmp/failboth/g++" "$tmp/failboth/clang++"
# a PATH without g++: only the tools the script and clang++ need
for t in bash sh grep cut head rm clang++ ld as; do p=$(command -v $t) && ln -s "$p" "$tmp/nogxx/$t"; done

run() {   # name, PATH, extra args -> output in $tmp/$name.log, exe $tmp/$name/slowcool
    mkdir -p "$tmp/$1"
    PATH="$2" "$NICE" -n 10 "$BASH" "$src/slowcool_build.sh" "$tmp/$1/slowcool" "$src" ${3:-} > "$tmp/$1.log" 2>&1
    echo $? > "$tmp/$1.rc"
}

run gxx "$PATH"
if [ "$(cat $tmp/gxx.rc)" = 0 ] && grep -q '^slowcool build ok (-march=x86-64-v[34])$' "$tmp/gxx.log" \
   && ! grep -q clang "$tmp/gxx.log" && grep -q '^g++ ' "$tmp/gxx/slowcool.cxx"; then
    ok "g++ path: built with g++, same log lines as before ($(tail -1 $tmp/gxx.log)); .cxx: $(cat $tmp/gxx/slowcool.cxx)"
else bad "g++ path"; cat "$tmp/gxx.log"; fi
python3 "$here/smoke.py" "$tmp/gxx/slowcool" && ok "g++ binary passes the smoke cooling" || bad "g++ binary smoke"

run clang "$tmp/failgxx:$PATH"
if [ "$(cat $tmp/clang.rc)" = 0 ] && grep -q '^slowcool build ok (clang++, -march=x86-64-v[34])$' "$tmp/clang.log" \
   && grep -q 'clang' "$tmp/clang/slowcool.cxx"; then
    ok "g++ failing: clang++ fallback built it; .cxx: $(cat $tmp/clang/slowcool.cxx)"
else bad "clang++ fallback"; cat "$tmp/clang.log"; fi
echo "     log: $(tr '\n' '|' < $tmp/clang.log | cut -c1-400)"
python3 "$here/smoke.py" "$tmp/clang/slowcool" && ok "clang++ binary passes the smoke cooling" || bad "clang++ binary smoke"

run clangv3 "$tmp/failgxx:$PATH" v3
grep -q '^slowcool build ok (clang++, -march=x86-64-v3)$' "$tmp/clangv3.log" && [ "$(cat $tmp/clangv3.rc)" = 0 ] \
    && ok "runner's AVX2 rebuild (v3) with g++ failing: clang++ -march=x86-64-v3" || { bad "clang++ v3"; cat "$tmp/clangv3.log"; }

run nogxx "$tmp/nogxx"
if [ "$(cat $tmp/nogxx.rc)" = 0 ] && grep -q '^slowcool: g++ not found$' "$tmp/nogxx.log" \
   && grep -q '^slowcool build ok (clang++' "$tmp/nogxx.log"; then
    ok "g++ missing: clang++ built it"
else bad "g++ missing"; cat "$tmp/nogxx.log"; fi

run none "$tmp/failboth:$PATH"
if [ "$(cat $tmp/none.rc)" = 1 ] && grep -q '^SLOWCOOL BUILD FAILED: g++ (and clang++ if present)' "$tmp/none.log" \
   && [ ! -e "$tmp/none/slowcool" ]; then
    ok "both failing: exit 1, SLOWCOOL BUILD FAILED line, no binary left"
else bad "both failing"; cat "$tmp/none.log"; fi

rm -rf "$tmp"
[ $fails = 0 ] && echo "all passed" || { echo "$fails failed"; exit 1; }
