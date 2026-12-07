# builds dump-enabled copies of the production engines (kaggle/engines/tri/, goodpjw2008 triwalk, Apache 2.0; read-only):
#   src/tw_fpx.cpp    = triwalk.cpp   + D lines every --dgap CPU-s, W + P lines at each new best, E line at the end
#   src/twspare_px.cpp = twspare.cpp  + the same
#   src/tw_rexpx.cpp  = tw_rex_fast.cpp + the same (D<k>, k = ladder position of the replica that is running; one global clock)
# The search itself is unchanged (no rng use; only extra clock reads and file writes).
K = '/home/user/classy/elf/kaggle/engines/tri/'; O = '/home/user/classy/elf/research/round12/proxy/src/'
HDR = '// Modified by us (2026-12-07, research/round12/proxy): state dumps for the shared-layer turnover proxy (--dump PATH --dgap S); search unchanged.\n'
DS = ('    FILE* dumpF = nullptr; double dgapT = 0.02, nextDumpT = 0, tStart = 0;\n'
      '    void dumpSet(const char* tag, double t) { fprintf(dumpF, "%s %.4f %d %d", tag, t, cost(), best); for (int i = 0; i < nal; i++) fprintf(dumpF, " %llu", (unsigned long long)val[al[i]]); fprintf(dumpF, "\\n"); }\n')
WP = 'if (dumpF) { dumpSet("W", now() - tStart); fprintf(dumpF, "P"); for (auto& x : out) fprintf(dumpF, " %c %d %d %d", (char)x[0], x[1], x[2], x[3]); fprintf(dumpF, "\\n"); }'
def rep(src, a, b):
    assert src.count(a) == 1, (a[:80], src.count(a)); return src.replace(a, b)
def walk(name, out):
    s = open(K + name).read(); s = HDR + s
    s = rep(s, 'if (schedule(out, 3, 60000)) { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; }',
            'if (schedule(out, 3, 60000)) { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; ' + WP + ' }')
    s = rep(s, '    double pu0 = 0, pu1 = 0; int cycles = 1, trace = 0, chkEvery = 0, chkIters = 4000; ll stBack = 0;\n',
            DS + '    double pu0 = 0, pu1 = 0; int cycles = 1, trace = 0, chkEvery = 0, chkIters = 4000; ll stBack = 0;\n')
    s = rep(s, '            if ((it & 63) == 0) { double t = now(); if (t - t0 > secs) break;\n',
            '            if ((it & 63) == 0) { double t = now(); if (t - t0 > secs) break;\n                if (dumpF && t >= nextDumpT) { nextDumpT = t + dgapT; dumpSet("D", t - tStart); }\n')
    s = rep(s, 'int main(int argc, char** argv) {\n', 'int main(int argc, char** argv) {\n    string dumpPath; double dgapO = 0.02;\n')
    s = rep(s, 'else if (a == "--trace") trace = atoi(argv[++i]);', 'else if (a == "--trace") trace = atoi(argv[++i]); else if (a == "--dump") dumpPath = argv[++i]; else if (a == "--dgap") dgapO = atof(argv[++i]);')
    s = rep(s, '        E->loadSet(S);\n        if (!E->closureOK(-1))', '        if (!dumpPath.empty()) { E->dumpF = fopen((dumpPath + "." + p.id).c_str(), "w"); E->dgapT = dgapO; E->tStart = now(); }\n        E->loadSet(S);\n        if (!E->closureOK(-1))')
    s = rep(s, '        E->run(tper, reset);\n', '        E->run(tper, reset);\n        if (E->dumpF) { E->dumpSet("E", now() - E->tStart); fclose(E->dumpF); E->dumpF = nullptr; }\n')
    open(O + out, 'w').write(s)
walk('triwalk.cpp', 'tw_fpx.cpp'); walk('twspare.cpp', 'twspare_px.cpp')
s = HDR + open(K + 'tw_rex_fast.cpp').read()
s = rep(s, 'if (schedule(out, 3, 60000)) { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; }',
        'if (schedule(out, 3, 60000)) { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; ' + WP + ' }')
s = rep(s, '    ll stRecFail = 0; int dumpFail = 0;\n', '    FILE* dumpF = nullptr; double tStart = 0; int ladK = 0;\n'
        '    void dumpSet(const char* tag, double t) { fprintf(dumpF, "%s %.4f %d %d", tag, t, cost(), best); for (int i = 0; i < nal; i++) fprintf(dumpF, " %llu", (unsigned long long)val[al[i]]); fprintf(dumpF, "\\n"); }\n'
        '    ll stRecFail = 0; int dumpFail = 0;\n')
s = rep(s, '            if ((it & 63) == 0) { if (STOP || now() > deadline) break; probe(); }\n',
        '            if ((it & 63) == 0) { if (STOP || now() > deadline) break; probe();\n'
        '                if (dumpF) { double t = now(); if (t >= gNextDump) { gNextDump = t + gDgap; char tg[8]; snprintf(tg, sizeof tg, "D%d", ladK); dumpSet(tg, t - tStart); } } }\n')
s = rep(s, 'int main(int argc, char** argv) {\n', 'int main(int argc, char** argv) {\n    string dumpPath; double dgapO = 0.02; FILE* dumpF = nullptr;\n')
s = rep(s, '        else if (a == "--dumpfail") dumpFail = atoi(nx());', '        else if (a == "--dump") dumpPath = nx(); else if (a == "--dgap") dgapO = atof(nx());\n        else if (a == "--dumpfail") dumpFail = atoi(nx());')
s = rep(s, '        vector<unique_ptr<Engine>> E;\n', '        vector<unique_ptr<Engine>> E;\n        if (!dumpPath.empty()) { dumpF = fopen((dumpPath + "." + p.id).c_str(), "w"); gDgap = dgapO; gNextDump = 0; }\n')
s = rep(s, '            e->loadSet(S);\n', '            e->dumpF = dumpF; e->tStart = t0; e->ladK = r;\n            e->loadSet(S);\n')
s = rep(s, '                e.best = best; e.chkOn = k < chkCold;', '                e.ladK = k; e.best = best; e.chkOn = k < chkCold;')
s = rep(s, '        // ---- equal-length end state (as triwalk)', '        if (dumpF) { E[rep[0]]->dumpSet("E", now() - t0); fclose(dumpF); dumpF = nullptr; for (auto& e : E) e->dumpF = nullptr; }\n        // ---- equal-length end state (as triwalk)')
# globals for the shared dump clock
s = rep(s, 'static bool CPU_CLOCK = false;\n', 'static bool CPU_CLOCK = false;\nstatic double gNextDump = 0, gDgap = 0.02;\n')
open(O + 'tw_rexpx.cpp', 'w').write(s)
print('ok')
