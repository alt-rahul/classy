// simt_test.cpp - runs the WW = 32 (CUDA) code path of gw.h on the CPU with 32 lane threads per warp (simt_cuda.h)
// and checks every chain exhaustively (gwhost.h checkChain) after each slice. Tests the multi-lane logic that the
// one-lane CPU reference cannot: ballot ranking / compaction, warp sums / scans / min, lane-0 writes, collectives.
// Build: g++ -O2 -g -std=c++17 -pthread -w -I.. -o simt_test simt_test.cpp -ldl   (add -DGW_UNICHECK for warp-uniformity
// assertions; -DONELANE -DGW_DEBUG without -pthread runs the same harness on the one-lane path)
// Usage: simt_test [--slices N] [--iters K] [--deep p] [--puzzles M] [--seed S] [--hot 0|1] < P-blocks
#define main triwalk_main
#include "../../../../kaggle/engines/tri/triwalk.cpp"
#undef main
#ifndef ONELANE
#include "simt_cuda.h"
#endif
#include "../gwhost.h"
#ifndef ONELANE
#include <thread>
thread_local FakeDim threadIdx;
namespace simt { thread_local Warp* W; }
#endif
using namespace gw; using namespace gwh;

int main(int argc, char** argv) {
    int slices = 4, puzzles = 3, hot = 0, skip = 0; long long iters = 300; float deep = 0.4f; u64 seed = 1;
    for (int i = 1; i < argc; i++) { std::string a = argv[i];
        if (a == "--slices") slices = atoi(argv[++i]); else if (a == "--iters") iters = atoll(argv[++i]); else if (a == "--deep") deep = atof(argv[++i]);
        else if (a == "--puzzles") puzzles = atoi(argv[++i]); else if (a == "--seed") seed = atoll(argv[++i]); else if (a == "--hot") hot = atoi(argv[++i]); else if (a == "--skip") skip = atoi(argv[++i]); }
    Puzzle p; int np = 0, bad = 0;
    while (np < puzzles && readPuzzle(std::cin, p)) {
        np++; if (np <= skip) { puzzles++; continue; }
        ChainParams cp; cp.runLen = iters * slices / 2; cp.deep = deep;   // two runs, so loadInit and the pUp schedule run twice
        auto C = std::make_unique<Chain>();
        if (!setupChain(*C, p, cp, seed * 7919 + np)) { printf("%s skipped\n", p.id.c_str()); continue; }
        size_t PT = (size_t)1 << C->pbits;
        std::vector<u64> pk(PT), cl(C->clcap), sv(C->svcap), sv2(C->svcap); std::vector<u32> pc(PT);
        C->pk = pk.data(); C->pc = pc.data(); C->cl = cl.data(); C->sv = sv.data(); C->sv2 = sv2.data();
        auto S = std::make_unique<Scr>(); std::vector<u32> bloom(BLW), degw(NV / 2); std::vector<u16> sup(NV); std::vector<u8> flag(NV);
#ifndef ONELANE
        simt::Warp warp;
#else
        struct { unsigned long long calls = 0; } warp;   // -DONELANE -DGW_DEBUG: the same harness on the one-lane (WW = 1) path
#endif
        double t0 = now();
        for (int sl = 0; sl < slices; sl++) {
#ifdef ONELANE
            { Eng E;
                if (hot) E.attach(C.get(), S.get(), C->bloom, C->degw, C->sup, C->flag);
                else E.attach(C.get(), S.get(), bloom.data(), degw.data(), sup.data(), flag.data());
                E.runSlice(iters, 0); E.detach(); }
#else
            std::vector<std::thread> th;
            for (int l = 0; l < 32; l++) th.emplace_back([&, l] {
                threadIdx.x = l; simt::W = &warp; Eng E;
                if (hot) E.attach(C.get(), S.get(), C->bloom, C->degw, C->sup, C->flag);
                else E.attach(C.get(), S.get(), bloom.data(), degw.data(), sup.data(), flag.data());
                E.runSlice(iters, 0); E.detach(); });
            for (auto& t : th) t.join();
#endif
            std::string e = checkChain(*C);
            printf("%s slice %d: prop %lld swaps %lld ups %lld rb %lld/%lld/%lld deep %lld/%lld/%lld runs %lld best %d (prog %zu) err %d collectives %llu  %s\n",
                   p.id.c_str(), sl, (long long)C->prop, (long long)C->swaps, (long long)C->ups, (long long)C->rbCalls, (long long)C->rbHit, (long long)C->rbAcc,
                   (long long)C->dCalls, (long long)C->dHit, (long long)C->dAcc, (long long)C->runs, C->best, p.prog.size(), C->err, warp.calls, e.empty() ? "CHECK ok" : ("CHECK FAIL " + e).c_str());
            fflush(stdout);
            if (!e.empty() || C->err) { bad++; break; }
        }
        // a reported set must schedule into a valid program unless it hits the 48-register wall
        if (C->repSeq > 0 && C->repCost < (int)p.prog.size()) {
            std::vector<u64> set(C->rep, C->rep + C->repN); std::vector<std::array<int, 4>> out;
            bool ok = schedSet(p, set, out, 1) && referee(p, out);
            printf("%s reported cost %d -> program %s (%zu)\n", p.id.c_str(), C->repCost, ok ? "valid" : "not scheduled", out.size());
        }
        printf("%s %.1f s\n", p.id.c_str(), now() - t0);
    }
    printf("SIMT %d puzzles, %d bad\n", np, bad);
    return bad ? 1 : 0;
}
