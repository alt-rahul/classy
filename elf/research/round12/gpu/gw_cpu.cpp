// gw_cpu.cpp - CPU reference of the GPU walk: the same gw.h code with a one-lane warp, one chain at a time.
// Input: P blocks on stdin (triwalk format). Output: R blocks for strictly shorter register-feasible programs (stdout),
// a triwalk-style summary line per puzzle and BEST lines (stderr).
// Usage: gw_cpu [--props N] [--runs R] [--propmap FILE] [--time CPUSEC] [--seed S] [--pu0 x] [--pu1 y] [--check K] [--verbose]
#define main triwalk_main
#include "../../../kaggle/engines/tri/triwalk.cpp"
#undef main
#include "gwhost.h"
using namespace gw; using namespace gwh;

int main(int argc, char** argv) {
    i64 props = 5000000; int runs = 1; u64 seed = 1; int check = 0; double tcpu = 0; float pu0 = 0.02f, pu1 = 0.0005f; int verbose = 0, critFull = 64, rbEvery = 16, g2 = 1, offCap = 400, dscan = 16384; float deep = 0.4f; i64 feas = 0;
    std::map<std::string, i64> pmap;
    for (int i = 1; i < argc; i++) { std::string a = argv[i];
        if (a == "--props") props = atoll(argv[++i]); else if (a == "--runs") runs = atoi(argv[++i]); else if (a == "--seed") seed = atoll(argv[++i]);
        else if (a == "--check") check = atoi(argv[++i]); else if (a == "--time") tcpu = atof(argv[++i]); else if (a == "--pu0") pu0 = atof(argv[++i]);
        else if (a == "--pu1") pu1 = atof(argv[++i]); else if (a == "--verbose") verbose = 1; else if (a == "--crit") critFull = atoi(argv[++i]); else if (a == "--rbe") rbEvery = atoi(argv[++i]); else if (a == "--g2") g2 = atoi(argv[++i]); else if (a == "--offcap") offCap = atoi(argv[++i]); else if (a == "--deep") deep = atof(argv[++i]); else if (a == "--dscan") dscan = atoi(argv[++i]); else if (a == "--feas") feas = atoll(argv[++i]);
        else if (a == "--propmap") { std::ifstream f(argv[++i]); std::string id; i64 n; while (f >> id >> n) pmap[id] = n; } }
    CPU_CLOCK = true;
    Puzzle p; int idx = 0;
    while (readPuzzle(std::cin, p)) {
        idx++;
        ChainParams cp; cp.runLen = pmap.count(p.id) ? pmap[p.id] : props; cp.pu0 = pu0; cp.pu1 = pu1; cp.critFull = critFull; cp.rbEvery = rbEvery; cp.g2 = g2; cp.offCap = offCap; cp.deep = deep; cp.dscan = dscan;
        auto C = std::make_unique<Chain>();
        u64 hs = std::hash<std::string>{}(p.id);
        if (!setupChain(*C, p, cp, seed * 1000003ULL + hs)) { std::cerr << p.id << " skipped\n"; continue; }
        std::vector<u64> pkv(1u << C->pbits); std::vector<u32> pcv(1u << C->pbits); std::vector<u64> clv(C->clcap);
        std::vector<u64> svv(C->svcap), sv2v(C->svcap);
        C->pk = pkv.data(); C->pc = pcv.data(); C->cl = clv.data(); C->sv = svv.data(); C->sv2 = sv2v.data();
        auto S = std::make_unique<Scr>(); Eng E;
        E.attach(C.get(), S.get(), C->bloom, C->degw, C->sup, C->flag);
        double t0 = now(); int lastSeq = 0, bestFeas = C->progLen, regFail = 0; std::vector<std::array<int, 4>> bestProg;
        i64 budget = (i64)runs * cp.runLen; i64 nextFeas = feas; int fOK = 0, fBad = 0;
        for (;;) {
            E.runSlice(check ? check : 2048);
            if (check) { E.detach(); std::string e = gwh::checkChain(*C); if (!e.empty()) { std::cerr << p.id << " CHECK FAIL after " << E.prop << " props: " << e << "\n"; return 1; } E.attach(C.get(), S.get(), C->bloom, C->degw, C->sup, C->flag); }
            if (C->repSeq != lastSeq) { lastSeq = C->repSeq;
                if (C->repCost < bestFeas) {
                    std::vector<u64> set(C->rep, C->rep + C->repN); std::vector<std::array<int, 4>> out;
                    if (gwh::schedSet(p, set, out, seed + lastSeq) && (int)out.size() < bestFeas && gwh::referee(p, out)) {
                        bestFeas = out.size(); bestProg = out;
                        std::cerr << "BEST " << bestFeas << " t " << now() - t0 << " prop " << E.prop << " run " << E.runs << "\n";
                    } else regFail++;
                } }
            if (feas > 0 && E.prop >= nextFeas) {   // is the current set schedulable in the register limit?
                nextFeas += feas; E.detach();
                std::vector<u64> cur; for (int i = 0; i < C->nal; i++) if (!(C->flag[C->al[i]] & F_START)) cur.push_back(C->av[i]);
                std::vector<std::array<int, 4>> out; bool ok = gwh::schedSet(p, cur, out, seed + nextFeas) && gwh::referee(p, out);
                (ok ? fOK : fBad)++;
                E.attach(C.get(), S.get(), C->bloom, C->degw, C->sup, C->flag); }
            if (tcpu > 0 ? now() - t0 >= tcpu : E.prop >= budget) break;
        }
        E.detach();
        double dt = now() - t0;
        if (verbose) std::cerr << p.id << " prog " << p.prog.size() << " n " << C->ninit << " | prop " << E.prop << " prop/s " << (i64)(E.prop / dt) << " swap/s " << (i64)(E.swaps / dt)
            << " up/s " << (i64)(E.ups / dt) << " tryRem/prop " << std::fixed << std::setprecision(2) << (double)E.tryRem / std::max<i64>(1, E.prop)
            << " rb " << E.rbCalls << "/" << E.rbPh2 << "/" << E.rbHit << "(" << E.rbW1 << "," << E.rbG2 << ")/" << E.rbAcc << "/" << E.rbGain << " deep " << E.dCalls << "/" << E.dHit << "/" << E.dAcc << " avgcost " << (double)E.costSum / std::max<i64>(1, E.prop) << " fH " << E.fH[0] << "," << E.fH[1] << "," << E.fH[2] << "," << E.fH[3] << "," << E.fH[4] << " pruned " << E.pruned << " rebuilds " << E.rebuilds << " runs " << E.runs << " relOvf " << E.relOvf << " regfail " << regFail << " err " << C->err << " cpu " << std::setprecision(1) << dt << " ->";
        if (feas > 0) std::cerr << " feasible " << fOK << "/" << fOK + fBad;
        std::cerr << " " << p.id << " " << p.prog.size() << " -> " << bestFeas << "\n";
        if (bestFeas < (int)p.prog.size()) {
            std::cout << "R " << p.id << " " << p.prog.size() << " " << bestProg.size() << "\n";
            for (auto& x : bestProg) std::cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n";
            std::cout.flush();
        }
    }
}
