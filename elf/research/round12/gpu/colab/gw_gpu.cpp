// gw_gpu.cpp - host driver of the GPU walk: loads a cubin/PTX through the CUDA driver API (dlopen, no toolkit needed),
// runs many chains (one per warp) on the puzzles read from stdin (P blocks), schedules every reported value set with
// triwalk's 48-register scheduler and checks it with the rules of src/validate.py.
// Output: R blocks (strictly shorter, validated) on stdout; EVENT / STAT lines on stderr.
// Usage: gw_gpu --mod FILE [--mod FILE2 ...] [--chains N] [--secs T] [--slice S] [--props P] [--seed S] [--wpb W]
//               [--check K] [--pu0 x] [--pu1 y] [--rbe N] [--g2 0|1]
#define main triwalk_main
#include "triwalk.cpp"
#undef main
#include "gwhost.h"
#include <dlfcn.h>
#include <sys/time.h>
using namespace gw; using namespace gwh;

typedef int CUresult; typedef int CUdevice; typedef void* CUcontext; typedef void* CUmodule; typedef void* CUfunction; typedef unsigned long long CUdeviceptr;
static CUresult (*cuInit)(unsigned); static CUresult (*cuDeviceGet)(CUdevice*, int); static CUresult (*cuDeviceGetAttribute)(int*, int, CUdevice);
static CUresult (*cuDeviceGetName)(char*, int, CUdevice); static CUresult (*cuCtxCreate)(CUcontext*, unsigned, CUdevice);
static CUresult (*cuModuleLoadData)(CUmodule*, const void*); static CUresult (*cuModuleGetFunction)(CUfunction*, CUmodule, const char*);
static CUresult (*cuMemAlloc)(CUdeviceptr*, size_t); static CUresult (*cuMemcpyHtoD)(CUdeviceptr, const void*, size_t);
static CUresult (*cuMemcpyDtoH)(void*, CUdeviceptr, size_t); static CUresult (*cuMemsetD8)(CUdeviceptr, unsigned char, size_t);
static CUresult (*cuLaunchKernel)(CUfunction, unsigned, unsigned, unsigned, unsigned, unsigned, unsigned, unsigned, void*, void**, void**);
static CUresult (*cuCtxSynchronize)(); static CUresult (*cuGetErrorString)(CUresult, const char**); static CUresult (*cuMemGetInfo)(size_t*, size_t*);
static CUresult (*cuFuncGetAttribute)(int*, int, CUfunction); static CUresult (*cuOccupancyMaxActiveBlocksPerMultiprocessor)(int*, CUfunction, int, size_t);
#define CK(x) do { CUresult r_ = (x); if (r_) { const char* m = "?"; if (cuGetErrorString) cuGetErrorString(r_, &m); fprintf(stderr, "CUDA error %d (%s) at %s:%d\n", r_, m, __FILE__, __LINE__); exit(2); } } while (0)
static void loadCuda() {
    void* h = dlopen("libcuda.so.1", RTLD_NOW); if (!h) h = dlopen("libcuda.so", RTLD_NOW);
    if (!h) { fprintf(stderr, "no libcuda\n"); exit(2); }
#define LD(f, n) *(void**)&f = dlsym(h, n); if (!f) { fprintf(stderr, "missing %s\n", n); exit(2); }
    LD(cuInit, "cuInit"); LD(cuDeviceGet, "cuDeviceGet"); LD(cuDeviceGetAttribute, "cuDeviceGetAttribute"); LD(cuDeviceGetName, "cuDeviceGetName");
    LD(cuCtxCreate, "cuCtxCreate_v2"); LD(cuModuleLoadData, "cuModuleLoadData"); LD(cuModuleGetFunction, "cuModuleGetFunction");
    LD(cuMemAlloc, "cuMemAlloc_v2"); LD(cuMemcpyHtoD, "cuMemcpyHtoD_v2"); LD(cuMemcpyDtoH, "cuMemcpyDtoH_v2"); LD(cuMemsetD8, "cuMemsetD8_v2");
    LD(cuLaunchKernel, "cuLaunchKernel"); LD(cuCtxSynchronize, "cuCtxSynchronize"); LD(cuGetErrorString, "cuGetErrorString"); LD(cuMemGetInfo, "cuMemGetInfo_v2");
    LD(cuFuncGetAttribute, "cuFuncGetAttribute"); LD(cuOccupancyMaxActiveBlocksPerMultiprocessor, "cuOccupancyMaxActiveBlocksPerMultiprocessor");
#undef LD
}
static double wall() { timeval t; gettimeofday(&t, 0); return t.tv_sec + 1e-6 * t.tv_usec; }
static std::string readFile(const std::string& f) { std::ifstream in(f, std::ios::binary); std::stringstream ss; ss << in.rdbuf(); return ss.str(); }

int main(int argc, char** argv) {
    std::vector<std::string> mods; int nch = 1024, wpb = 4, check = 0; double secs = 60, slice = 2; i64 props = 5000000; u64 seed = 1;
    float pu0 = 0.02f, pu1 = 0.0005f; int rbe = 16, g2 = 1; std::string tag = "g"; i64 emu = 0; double runsecs = 0, fill = 1; int restartBest = 1; float deep = 0.4f; int dscan = 16384;   // --chains 0: fill x the resident warp count;   // --runsecs S: after the first slice set every run length to S seconds of proposals; --emu K: no GPU, K iterations per chain per slice on the host (tests the driver)
    for (int i = 1; i < argc; i++) { std::string a = argv[i];
        if (a == "--mod") mods.push_back(argv[++i]); else if (a == "--chains") nch = atoi(argv[++i]); else if (a == "--secs") secs = atof(argv[++i]);
        else if (a == "--slice") slice = atof(argv[++i]); else if (a == "--props") props = atoll(argv[++i]); else if (a == "--seed") seed = atoll(argv[++i]);
        else if (a == "--wpb") wpb = atoi(argv[++i]); else if (a == "--check") check = atoi(argv[++i]); else if (a == "--pu0") pu0 = atof(argv[++i]);
        else if (a == "--pu1") pu1 = atof(argv[++i]); else if (a == "--rbe") rbe = atoi(argv[++i]); else if (a == "--g2") g2 = atoi(argv[++i]); else if (a == "--tag") tag = argv[++i]; else if (a == "--emu") emu = atoll(argv[++i]); else if (a == "--runsecs") runsecs = atof(argv[++i]); else if (a == "--fill") fill = atof(argv[++i]); else if (a == "--deep") deep = atof(argv[++i]); else if (a == "--dscan") dscan = atoi(argv[++i]); else if (a == "--restart-best") restartBest = atoi(argv[++i]); }
    std::vector<Puzzle> P; { Puzzle p; while (readPuzzle(std::cin, p)) P.push_back(p); }
    if (P.empty()) { fprintf(stderr, "no puzzles\n"); return 1; }
    size_t fr = (size_t)8 << 30; unsigned grid = 0; CUfunction fRun = 0; int occ = 0;
    if (!emu) {
    loadCuda(); CK(cuInit(0)); CUdevice dev; CK(cuDeviceGet(&dev, 0));
    char name[256]; CK(cuDeviceGetName(name, 256, dev)); int ccM, ccm, nsm; CK(cuDeviceGetAttribute(&ccM, 75, dev)); CK(cuDeviceGetAttribute(&ccm, 76, dev)); CK(cuDeviceGetAttribute(&nsm, 16, dev));
    CUcontext ctx; CK(cuCtxCreate(&ctx, 4, dev));   // blocking sync: the host thread sleeps while the GPU runs
    // module: the first file whose name mentions this compute capability (sm_75 / sm_60), else one ending in .ptx
    std::string want = "sm_" + std::to_string(ccM * 10 + ccm), mf;
    for (auto& m : mods) if (m.find(want) != std::string::npos) mf = m;
    if (mf.empty()) for (auto& m : mods) if (m.size() > 4 && m.substr(m.size() - 4) == ".ptx") mf = m;
    if (mf.empty()) { fprintf(stderr, "no module for %s\n", want.c_str()); return 1; }
    std::string img = readFile(mf); img.push_back('\0');
    CUmodule mod; CK(cuModuleLoadData(&mod, img.data())); CUfunction fInfo; CK(cuModuleGetFunction(&fRun, mod, "kRun")); CK(cuModuleGetFunction(&fInfo, mod, "kInfo"));
    int regs = 0, lmem = 0, smem = 0; cuFuncGetAttribute(&regs, 4, fRun); cuFuncGetAttribute(&lmem, 3, fRun); cuFuncGetAttribute(&smem, 1, fRun);
    // layout check
    CUdeviceptr dinfo; CK(cuMemAlloc(&dinfo, 64)); { void* a[] = {&dinfo}; CK(cuLaunchKernel(fInfo, 1, 1, 1, 1, 1, 1, 0, 0, a, 0)); CK(cuCtxSynchronize()); }
    long long info[8]; CK(cuMemcpyDtoH(info, dinfo, 56));
    if (info[0] != (long long)sizeof(Chain) || info[1] != (long long)offsetof(Chain, rep) || info[2] != (long long)offsetof(Chain, pk) || info[4] != (long long)offsetof(Chain, rbc)) {
        fprintf(stderr, "layout mismatch: device %lld %lld %lld host %zu %zu %zu\n", info[0], info[1], info[2], sizeof(Chain), offsetof(Chain, rep), offsetof(Chain, pk)); return 1; }
    if (info[6] != wpb) { fprintf(stderr, "module WPB %lld != --wpb %d\n", info[6], wpb); wpb = info[6]; }
    cuOccupancyMaxActiveBlocksPerMultiprocessor(&occ, fRun, wpb * 32, 0); grid = nsm * wpb;
    size_t tot; CK(cuMemGetInfo(&fr, &tot));
    fprintf(stderr, "GPU %s cc %d.%d SMs %d mem %.1f/%.1f GB module %s regs %d lmem %d smem %d warpmem %lld chain %zu B blocks/SM %d resident chains %d\n", name, ccM, ccm, nsm, fr / 1e9, tot / 1e9, mf.c_str(), regs, lmem, smem, info[5], sizeof(Chain), occ, occ * nsm * wpb);
    }
    if (nch <= 0) nch = emu ? 16 : std::max(1, (int)(fill * occ * grid));   // grid holds SMs x warps per block here
    // chains: round-robin over puzzles
    std::vector<Chain> H(nch); std::vector<int> pz(nch); std::vector<size_t> poff(nch); size_t pool = 0;
    ChainParams cp; cp.runLen = props; cp.pu0 = pu0; cp.pu1 = pu1; cp.rbEvery = rbe; cp.g2 = g2; cp.deep = deep; cp.dscan = dscan;
    int nok = 0;
    for (int c = 0; c < nch; c++) {
        int k = c % P.size(); pz[c] = k;
        if (!setupChain(H[c], P[k], cp, seed * 0x100000001B3ULL + c * 7919 + std::hash<std::string>{}(P[k].id))) { pz[c] = -1; continue; }
        nok++;
        size_t PT = (size_t)1 << H[c].pbits; poff[c] = pool; pool += PT * 12 + (size_t)H[c].clcap * 8 + (size_t)H[c].svcap * 16;
        pool = (pool + 255) & ~(size_t)255;
    }
    if (pool + nch * sizeof(Chain) > fr * 0.9) { fprintf(stderr, "not enough GPU memory: need %.2f GB\n", (pool + nch * sizeof(Chain)) / 1e9); return 1; }
    CUdeviceptr dch = 0, dpool;
    if (emu) dpool = (CUdeviceptr)calloc(pool ? pool : 256, 1);
    else { CK(cuMemAlloc(&dch, nch * sizeof(Chain))); CK(cuMemAlloc(&dpool, pool ? pool : 256)); CK(cuMemsetD8(dpool, 0, pool)); }
    for (int c = 0; c < nch; c++) {
        if (pz[c] < 0) { memset(&H[c], 0, sizeof(Chain)); H[c].runLen = 1; continue; }   // empty chain: n = 0 values never loads
        size_t PT = (size_t)1 << H[c].pbits;
        H[c].pk = (u64*)(dpool + poff[c]); H[c].pc = (u32*)(dpool + poff[c] + PT * 8); H[c].cl = (u64*)(dpool + poff[c] + PT * 12);
        H[c].sv = (u64*)(dpool + poff[c] + PT * 12 + (size_t)H[c].clcap * 8); H[c].sv2 = H[c].sv + H[c].svcap;
    }
    // chains that failed setup are skipped by giving the kernel only valid ones: compact
    std::vector<int> map; for (int c = 0; c < nch; c++) if (pz[c] >= 0) map.push_back(c);
    std::vector<Chain> HV(map.size()); for (size_t i = 0; i < map.size(); i++) HV[i] = H[map[i]];
    int n = HV.size();
    if (!emu) CK(cuMemcpyHtoD(dch, HV.data(), n * sizeof(Chain)));
    fprintf(stderr, "chains %d on %zu puzzles, pair-table pool %.2f GB, chain array %.1f MB\n", n, P.size(), pool / 1e9, n * sizeof(Chain) / 1e6);
    // run
    std::vector<int> bestLen(P.size()); for (size_t k = 0; k < P.size(); k++) bestLen[k] = P[k].prog.size();
    std::vector<std::vector<std::array<int, 4>>> bestProg(P.size());
    std::vector<int> lastSeq(n, 0);
    double t0 = wall(); int it = 0; i64 propPrev = 0; double tPrev = t0; int regFail = 0, events = 0, schedCalls = 0; double schedT = 0;
    std::vector<Chain> R(n);
    std::set<std::pair<int, u64>> failed;   // value sets that did not schedule in 48 registers (skip repeats)
    grid = (n + wpb - 1) / wpb;
    double tCopy = t0;
    // reports of the last copied slice are scheduled on the host while the next slice runs on the GPU
    auto process = [&]() {
        std::set<int> improved;   // puzzles with a new best: every chain of the puzzle starts its next run from it
        std::vector<int> reset;   // chains whose reported set did not schedule: let them report at this cost again
        i64 prop = 0, swaps = 0, ups = 0, rbAcc = 0, rbPh2 = 0, rbCalls = 0, runs = 0, err = 0, rbW1 = 0, rbG2 = 0, tryRem = 0, dC = 0, dH = 0, dA = 0;
        for (int i = 0; i < n; i++) { Chain& C = R[i]; dC += C.dCalls; dH += C.dHit; dA += C.dAcc; prop += C.prop; swaps += C.swaps; ups += C.ups; rbAcc += C.rbAcc; rbPh2 += C.rbPh2; rbCalls += C.rbCalls; runs += C.runs; err += C.err != 0; rbW1 += C.rbW1; rbG2 += C.rbG2; tryRem += C.tryRem;
            if (C.repSeq != lastSeq[i]) { lastSeq[i] = C.repSeq; int k = pz[map[i]];
                if (C.repCost < bestLen[k]) {
                    std::vector<u64> set(C.rep, C.rep + C.repN); std::sort(set.begin(), set.end());
                    u64 h = 1469598103934665603ULL; for (u64 v : set) h = (h ^ v) * 1099511628211ULL;
                    if (failed.count({k, h})) { regFail++; reset.push_back(i); continue; }
                    std::vector<std::array<int, 4>> out; double ts = wall(); schedCalls++;
                    bool ok = schedSet(P[k], set, out, seed + i * 31 + C.repSeq) && (int)out.size() < bestLen[k] && referee(P[k], out);
                    schedT += wall() - ts;
                    if (ok) { bestLen[k] = out.size(); bestProg[k] = out; events++; improved.insert(k);
                        fprintf(stderr, "EVENT %s %zu -> %d t %.1f chain %d prop %lld run %lld\n", P[k].id.c_str(), P[k].prog.size(), bestLen[k], tCopy - t0, i, (long long)C.prop, (long long)C.runs);
                        std::cout << "R " << P[k].id << " " << P[k].prog.size() << " " << out.size() << "\n"; for (auto& x : out) std::cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n"; std::cout.flush();
                    } else { regFail++; failed.insert({k, h}); reset.push_back(i); }
                } } }
        for (int k : improved) if (restartBest) {
            Puzzle q = P[k]; q.prog = bestProg[k]; std::vector<u64> S; if (!programValues(q, S) || S.size() > NV - 40) continue;
            int ni = S.size(), bl = bestLen[k];
            for (int i = 0; i < n; i++) if (pz[map[i]] == k) {
                if (emu) { memcpy(HV[i].initV, S.data(), ni * sizeof(u64)); HV[i].ninit = ni; HV[i].best = std::min(HV[i].best, bl); }
                else { size_t base = (size_t)i * sizeof(Chain);
                    CK(cuMemcpyHtoD(dch + base + offsetof(Chain, initV), S.data(), ni * sizeof(u64)));
                    CK(cuMemcpyHtoD(dch + base + offsetof(Chain, ninit), &ni, sizeof(int)));
                    int b = std::min(R[i].best, bl); CK(cuMemcpyHtoD(dch + base + offsetof(Chain, best), &b, sizeof(int))); } }
            fprintf(stderr, "RESTART %s from %d\n", P[k].id.c_str(), bl);
        }
        for (int i : reset) { int v = bestLen[pz[map[i]]];
            if (emu) HV[i].best = v; else CK(cuMemcpyHtoD(dch + (size_t)i * sizeof(Chain) + offsetof(Chain, best), &v, sizeof(int))); }
        fprintf(stderr, "STAT t %.1f slice %d prop %lld prop/s %.0f swaps %lld ups %lld rb %lld/%lld/%lld(%lld,%lld) tryRem/prop %.2f deep %lld/%lld/%lld runs %lld err %lld events %d regfail %d sched %d %.1fs\n", tCopy - t0, it, (long long)prop,
                (prop - propPrev) / std::max(1e-9, tCopy - tPrev), (long long)swaps, (long long)ups, (long long)rbCalls, (long long)rbPh2, (long long)rbAcc, (long long)rbW1, (long long)rbG2, (double)tryRem / std::max<i64>(1, prop), (long long)dC, (long long)dH, (long long)dA, (long long)runs, (long long)err, events, regFail, schedCalls, schedT);
        propPrev = prop; tPrev = tCopy;
    };
    bool have = false;
    while (true) {
        double left = secs - (wall() - t0); if (left <= 0) break;
        long long iters = 1LL << 40, dur = (long long)(std::min(slice, left) * 1e9);
        void* a[] = {&dch, &n, &iters, &dur};
        if (emu) {   // host emulation: same engine with WW = 1, sequentially
            if (have) process();
            static Scr S; for (int i = 0; i < n; i++) { Eng E; E.attach(&HV[i], &S, HV[i].bloom, HV[i].degw, HV[i].sup, HV[i].flag); E.runSlice(emu, 0); E.detach(); }
            R = HV;
        } else {
            CK(cuLaunchKernel(fRun, grid, 1, 1, wpb * 32, 1, 1, 0, 0, a, 0));
            if (have) process();
            CK(cuCtxSynchronize());
            CK(cuMemcpyDtoH(R.data(), dch, n * sizeof(Chain)));
        }
        tCopy = wall(); it++; have = true;
        if (it == 1 && runsecs > 0) {   // run length from the measured proposal rate (the annealing schedule must complete)
            i64 pr = 0; for (int i = 0; i < n; i++) pr += R[i].prop;
            i64 rl = std::max<i64>(20000, (i64)(pr / std::max(1e-3, tCopy - t0) / n * runsecs));
            for (int i = 0; i < n; i++) { R[i].runLen = rl; if (emu) HV[i].runLen = rl; else CK(cuMemcpyHtoD(dch + (size_t)i * sizeof(Chain) + offsetof(Chain, runLen), &rl, sizeof(i64))); }
            fprintf(stderr, "RUNLEN %lld (%.0f prop/s per chain, %.0f s per run)\n", (long long)rl, pr / std::max(1e-3, tCopy - t0) / n, runsecs);
        }
    }
    if (have) process();
    // optional: exhaustive invariant check of a sample of chains (copies their pair tables back)
    if (check > 0) {
        int bad = 0;
        for (int i = 0; i < n && i < check; i++) {
            Chain C = R[i]; size_t PT = (size_t)1 << C.pbits; std::vector<u64> pk(PT), cl(C.clcap); std::vector<u32> pc(PT);
            if (emu) { memcpy(pk.data(), C.pk, PT * 8); memcpy(pc.data(), C.pc, PT * 4); memcpy(cl.data(), C.cl, C.clcap * 8); }
            else { CK(cuMemcpyDtoH(pk.data(), (CUdeviceptr)C.pk, PT * 8)); CK(cuMemcpyDtoH(pc.data(), (CUdeviceptr)C.pc, PT * 4)); CK(cuMemcpyDtoH(cl.data(), (CUdeviceptr)C.cl, C.clcap * 8)); }
            C.pk = pk.data(); C.pc = pc.data(); C.cl = cl.data();
            std::string e = checkChain(C); if (!e.empty()) { bad++; fprintf(stderr, "CHECK chain %d: %s\n", i, e.c_str()); }
        }
        fprintf(stderr, "CHECK %d chains, %d bad\n", std::min(n, check), bad);
    }
    for (size_t k = 0; k < P.size(); k++) fprintf(stderr, "FINAL %s %zu -> %d\n", P[k].id.c_str(), P[k].prog.size(), bestLen[k]);
    return 0;
}
