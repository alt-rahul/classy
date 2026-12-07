# Development aid: add rdtsc section timers (tryRemove, rebuildMove, S1 build, offers, deep step, sort, enumerate, pairs, run)
# to a VIRT-patched candidate source; prints "PT <section> <Gcycles>" to stderr at the end of each puzzle. Timers do not
# call now(), so the work done is unchanged.  usage: python3 -I prof_patch.py src_virt.cpp dst.cpp
import sys
s = open(sys.argv[1]).read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)
rep("using namespace std;\n", "using namespace std;\n#include <x86intrin.h>\nstatic unsigned long long PT[16]; struct PTm { int k; unsigned long long t0; PTm(int k_) : k(k_), t0(__rdtsc()) {} ~PTm() { PT[k] += __rdtsc() - t0; } };\n")
rep("    bool tryRemove(int u) {\n", "    bool tryRemove(int u) { PTm _p(0);\n")
rep("    bool rebuildMove() {\n", "    bool rebuildMove() { PTm _p(1);\n")
rep("            for (uint32_t i : bitsDirty) bits_[i] = 0;", "            unsigned long long _s1 = __rdtsc(); for (uint32_t i : bitsDirty) bits_[i] = 0;")
rep("            u64 X = val[x]; const Dv dX", "            PT[2] += __rdtsc() - _s1; unsigned long long _of = __rdtsc(); u64 X = val[x]; const Dv dX")
rep("            int lim = f + (up1 ? 1 : 0); lastF", "            PT[3] += __rdtsc() - _of; int lim = f + (up1 ? 1 : 0); lastF")
rep("                stDeep++; double td0 = now();", "                stDeep++; double td0 = now(); PTm _pd(4);")
rep("radixSort(sorted_);", "{ PTm _ps(8); radixSort(sorted_); }")
rep("    void enumerate(u64 w) {\n", "    void enumerate(u64 w) { PTm _p(5);\n")
rep("    template <bool ADD> inline void pairs(u64 w) {", "    template <bool ADD> inline void pairs(u64 w) { PTm _p(6);")
rep("    void run(double secs, double resetEvery) {\n", "    void run(double secs, double resetEvery) { PTm _p(7);\n")
rep("        double dt = now() - t0;\n", "        double dt = now() - t0; { const char* nm[] = {\"tryRemove\",\"rebuildMove\",\"S1build\",\"offers\",\"deep\",\"enumerate\",\"pairs\",\"run\",\"sort\"}; for (int k = 0; k < 9; k++) fprintf(stderr, \"PT %s %.3f\\n\", nm[k], PT[k] * 1e-9); }\n")
open(sys.argv[2], 'w').write(s)
