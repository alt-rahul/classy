# builds src/tw_px.cpp = research/round12/accept/src/tw_acc.cpp (tw_inst + acceptance flags) + the --g1 flag of
# research/round12/gpu/ctl/tw_var.cpp + CPU-time state dumps (D lines every --dgap CPU-s, W + P lines at each new best)
src = open('/home/user/classy/elf/research/round12/accept/src/tw_acc.cpp').read()
def rep(a, b, n=1):
    global src
    assert src.count(a) == n, (a, src.count(a)); src = src.replace(a, b)
rep('// Modified by us (2026-12-07, research/round12/accept)', '// Modified by us (2026-12-07, research/round12/proxy): tw_acc.cpp + --g1 (gpu/ctl/tw_var.cpp) + --dump/--dgap state dumps.\n// Modified by us (2026-12-07, research/round12/accept)')
rep('            if (!found || g > 1) {', '            if (!g1only && (!found || g > 1)) {')
rep('    string ctx; unordered_set<u64> S0;', '    int g1only = 0; FILE* dumpF = nullptr; double dgapT = 0.02, nextDumpT = 0;\n'
    '    void dumpSet(const char* tag, double t) { fprintf(dumpF, "%s %.4f %d %d", tag, t, cost(), best); for (int i = 0; i < nal; i++) fprintf(dumpF, " %llu", (unsigned long long)val[al[i]]); fprintf(dumpF, "\\n"); }\n'
    '    string ctx; unordered_set<u64> S0;')
rep('            { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; }\n',
    '            { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; }\n'
    '            if (dumpF) { dumpSet("W", now() - tStart); fprintf(dumpF, "P"); for (auto& x : out) fprintf(dumpF, " %c %d %d %d", (char)x[0], x[1], x[2], x[3]); fprintf(dumpF, "\\n"); }\n')
rep('            if ((it & 63) == 0) { double t = now(); if (t - t0 > secs) break;\n',
    '            if ((it & 63) == 0) { double t = now(); if (t - t0 > secs) break;\n'
    '                if (dumpF && t >= nextDumpT) { nextDumpT = t + dgapT; dumpSet("D", t - tStart); }\n')
rep('    struct Xo { int ccap = -1;', '    int g1o = 0; string dumpPath; double dgapO = 0.02;\n    struct Xo { int ccap = -1;')
rep('        else if (a == "--ccap") X.ccap', '        else if (a == "--g1") g1o = atoi(argv[++i]); else if (a == "--dump") dumpPath = argv[++i]; else if (a == "--dgap") dgapO = atof(argv[++i]);\n        else if (a == "--ccap") X.ccap')
rep('        E->best = p.prog.size(); E->bestProg = p.prog; E->bestSet = S;\n',
    '        E->best = p.prog.size(); E->bestProg = p.prog; E->bestSet = S;\n'
    '        E->g1only = g1o; if (!dumpPath.empty()) { E->dumpF = fopen((dumpPath + "." + p.id).c_str(), "w"); E->dgapT = dgapO; E->nextDumpT = 0; }\n')
rep('        E->run(tper, reset);\n', '        E->run(tper, reset);\n        if (E->dumpF) { E->dumpSet("E", now() - E->tStart); fclose(E->dumpF); E->dumpF = nullptr; }\n')
open('/home/user/classy/elf/research/round12/proxy/src/tw_px.cpp', 'w').write(src)
print('ok')
