# Development aid: detailed rdtsc section timers for the reference triwalk (VIRT-patched source). Timers do not call now(),
# so the work is unchanged. Prints "PT <section> <Gcycles>" per puzzle.  usage: python3 -I prof_patch.py src_virt.cpp dst.cpp
import sys
s = open(sys.argv[1]).read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a
    s = s.replace(a, b)
NM = ['tryRemove', 'rebuildMove', 'rb_Rm', 'rb_K', 'rb_S1', 'rb_off1', 'rb_off23', 'deep', 'dp_sort', 'dp_AB', 'dp_chain', 'rb_apply',
      'enumerate', 'pairs', 'run', 'tR_main', 'mainU', 'addLight', 'delLight', 'commitRm', 'pruneZ', 'pruneAll', 'sched', 'hardfilt', 'exactRm']
rep("using namespace std;\n", "using namespace std;\n#include <x86intrin.h>\nstatic unsigned long long PT[32]; struct PTm { int k; unsigned long long t0; PTm(int k_) : k(k_), t0(__rdtsc()) {} ~PTm() { PT[k] += __rdtsc() - t0; } };\n#define TB(k) unsigned long long _t##k = __rdtsc();\n#define TE(k) PT[k] += __rdtsc() - _t##k;\n")
rep("    bool tryRemove(int u) {\n", "    bool tryRemove(int u) { PTm _p(0);\n")
rep("    bool exactRemove(int u) {", "    bool exactRemove(int u) { PTm _p(24);")
rep("    bool rebuildMove() {\n", "    bool rebuildMove() { PTm _p(1);\n")
rep("        pushT(sup[x]);\n", "        pushT(sup[x]); TB(2)\n")
rep("        int f = Rm.size(); bool found", "        TE(2) int f = Rm.size(); bool found")
rep("            memcpy(rem_, tx, sizeof(int16_t) * tHigh); memset(tk, 0, tHigh); memset(vis, 0, sizeof vis); int qh = 0, qt = 0;", "            TB(3) memcpy(rem_, tx, sizeof(int16_t) * tHigh); memset(tk, 0, tHigh); memset(vis, 0, sizeof vis); int qh = 0, qt = 0;")
rep("            nk = qt; for (int i = 0; i < qt; i++)", "            TE(3) TB(4) nk = qt; for (int i = 0; i < qt; i++)")
rep("            u64 X = val[x]; const Dv dX", "            TE(4) TB(5) u64 X = val[x]; const Dv dX")
rep("            if (!found || g > 1) {\n", "            TE(5) TB(6) if (!found || g > 1) {\n")
rep("            int lim = f + (up1 ? 1 : 0); lastF", "            TE(6) int lim = f + (up1 ? 1 : 0); lastF")
rep("                stDeep++; double td0 = now();", "                stDeep++; double td0 = now(); PTm _pd(7);")
rep("radixSort(sorted_);", "{ PTm _ps(8); radixSort(sorted_); }")
rep("                size_t nb = sorted_.size(); size_t st", "                TB(9) size_t nb = sorted_.size(); size_t st")
rep("                // (w1 op w2) op a for sampled a;", "                TE(9) TB(10) // (w1 op w2) op a for sampled a;")
rep("                if (!Wn.empty() && bestN <= lim) {", "                TE(10) if (!Wn.empty() && bestN <= lim) {")
rep("        stRbHit++;\n", "        stRbHit++; PTm _pa(11);\n")
rep("    void enumerate(u64 w) {\n", "    void enumerate(u64 w) { PTm _p(12);\n")
rep("    template <bool ADD> inline void pairs(u64 w) {", "    template <bool ADD> inline void pairs(u64 w) { PTm _p(13);")
rep("    void run(double secs, double resetEvery) {\n", "    void run(double secs, double resetEvery) { PTm _p(14);\n")
rep("if (!U.empty()) { stU++;", "TB(15) if (!U.empty()) { stU++;")
rep("            if (u < 0 && !upOK) { delLight(s);", "            TE(15) if (u < 0 && !upOK) { delLight(s);")
rep("            lst.clear(); U.clear(); ep++;", "            TB(16) lst.clear(); U.clear(); ep++;")
rep("            bool upOK = pu0 > 0 ?", "            TE(16) bool upOK = pu0 > 0 ?")
rep("    int addLight(u64 w) {", "    int addLight(u64 w) { PTm _p(17);")
rep("    void delLight(int s) {\n", "    void delLight(int s) { PTm _p(18);\n")
rep("    void commitRemove(int u) {", "    void commitRemove(int u) { PTm _p(19);")
rep("    int pruneZeroed(int keep) {", "    int pruneZeroed(int keep) { PTm _p(20);")
rep("    int pruneAll(int keep) {\n", "    int pruneAll(int keep) { PTm _p(21);\n")
rep("        stSched++; double t0 = now();", "        stSched++; PTm _p(22); double t0 = now();")
rep("            for (int p : lst) { int c = crit[p];", "            TB(23) for (int p : lst) { int c = crit[p];")
rep("if (c <= 0) U.push_back(p); }\n", "if (c <= 0) U.push_back(p); } TE(23)\n")
rep("        double dt = now() - t0;\n", "        double dt = now() - t0; { const char* nm[] = {%s}; for (int k = 0; k < %d; k++) fprintf(stderr, \"PT %%s %%.3f\\n\", nm[k], PT[k] * 1e-9); memset(PT, 0, sizeof PT); }\n" % (','.join('"%s"' % n for n in NM), len(NM)))
open(sys.argv[2], 'w').write(s)
