# Insert the VIRT virtual clock into a triwalk-family source (same rewrite as the round-8 patcher's 'virt' mode):
# with -DVIRT every now() call advances 100 us, so two builds do the same work and can be compared byte for byte.
# usage: python3 -I virt_patch.py src.cpp dst.cpp
import sys
CLK = "static inline double now() { timespec t; clock_gettime(CPU_CLOCK ? CLOCK_PROCESS_CPUTIME_ID : CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }"
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()
assert s.count(CLK) == 1, "clock line not found exactly once"
s = s.replace(CLK, "#ifdef VIRT\nstatic long long VCLK = 0; static inline double now() { return (VCLK++) * 1e-4; }\n#else\n" + CLK + "\n#endif")
open(dst, 'w').write(s)
