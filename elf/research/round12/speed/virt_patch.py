# Make a deterministic test build of a triwalk-family source: VIRT virtual clock (every now() call advances 100 us, so two
# builds do the same work) plus, at the end of each puzzle, a line "EQ <rng state> <hash of the final value set> <cost>"
# on stderr, so that the rng stream position and the final state are compared too.
# usage: python3 -I virt_patch.py src.cpp dst.cpp
import sys
CLK = "static inline double now() { timespec t; clock_gettime(CPU_CLOCK ? CLOCK_PROCESS_CPUTIME_ID : CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }"
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()
assert s.count(CLK) == 1, "clock line not found exactly once"
s = s.replace(CLK, "#ifdef VIRT\nstatic long long VCLK = 0; static inline double now() { return (VCLK++) * 1e-4; }\n#else\n" + CLK + "\n#endif")
A = "        double dt = now() - t0;\n"
assert s.count(A) == 1
if "vector<unique_ptr<Engine>> E;" in s:   # tw_rex: every replica's rng state, final set hash and cost
    s = s.replace(A, A + "        for (auto& e : E) { vector<u64> cs = e->curSet(); sort(cs.begin(), cs.end()); u64 h = 1469598103934665603ULL; for (u64 v : cs) h = (h ^ v) * 1099511628211ULL;\n"
                  "          cerr << \"EQ \" << e->rng.s << \" \" << h << \" \" << e->cost() << \"\\n\"; }\n")
else:
    s = s.replace(A, A + "        { vector<u64> cs = E->curSet(); sort(cs.begin(), cs.end()); u64 h = 1469598103934665603ULL; for (u64 v : cs) h = (h ^ v) * 1099511628211ULL;\n"
              "          u64 hb = 7; for (u64 v : E->bestSet) hb = (hb ^ v) * 1099511628211ULL; cerr << \"EQ \" << rng.s << \" \" << h << \" \" << E->cost() << \" \" << hb << \"\\n\"; }\n")
# CPU time inside rebuildMove (production gives it rbFrac = 85% of the wall time), appended to the file named by $SECTF
R = "double tb0 = now(); rebuildMove(); rbTime += now() - tb0;"
assert s.count(R) == 1
s = s.replace(R, "double tb0 = now(); { timespec a_, b_; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &a_); rebuildMove(); clock_gettime(CLOCK_THREAD_CPUTIME_ID, &b_); "
              "SECT_RB += (b_.tv_sec - a_.tv_sec) + 1e-9 * (b_.tv_nsec - a_.tv_nsec); SECT_N++; } rbTime += now() - tb0;")
s = s.replace("#ifdef VIRT\n", "#ifdef VIRT\n", 1)
s = s.replace("#ifdef VIRT\nstatic long long VCLK", "static double SECT_RB = 0; static long long SECT_N = 0;\n#ifdef VIRT\nstatic long long VCLK", 1)
s = s.replace(A, A + "        if (getenv(\"SECTF\")) { FILE* f_ = fopen(getenv(\"SECTF\"), \"a\"); if (f_) { fprintf(f_, \"%.6f %lld\\n\", SECT_RB, SECT_N); fclose(f_); } }\n", 1)
open(dst, 'w').write(s)
