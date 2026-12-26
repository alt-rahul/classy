// gpudeep_oracle.hpp - gpudeep (ours, round 19): the deep rebuild oracle (see gpudeep_core.hpp for the method).
// Host side: builds K, F1 (exact, sorted), the spine levels r = c-1 .. 3 (expand jobs), runs the probe jobs and
// re-derives every hit exactly. Device side (CUDA) or CPU stand-in (-DGPUD2_CPU_ORACLE): the same job bodies.
//
// Jobs for a query (X, c):  levels lv[c] = {X}; lv[r] = K-steps(lv[r+1]) + F1-steps(lv[r+2]) + F2-steps(lv[r+3]) for
// r >= 3 (self steps Y = Y'+Y', Y'*Y' added on the host). Probes: DIRECT (every level item in K + F1 + F2),
// K (lv[3] -> cost 2), F1 (lv[4] -> cost 2), F2 (lv[5] -> cost 2), T3 (all F1 x F1 values against a filter of lv[3]).
// Complete for every tree with c <= 6 (within the level caps and the probe budget; both sample uniformly when hit).
#pragma once
#include "gpudeep_core.hpp"
#include <vector>
#include <algorithm>
#include <cstring>
#include <string>
#include <mutex>
#include <unordered_map>
#ifndef GPUD2_CPU_ORACLE
#include <cuda_runtime.h>
#endif

struct DeepParams {   // one job's inputs (device pointers on the GPU path)
    const uint64_t* items; const DivI* itemsD; uint64_t nOuter; uint64_t stride, off;   // outer index o = (off + q * stride) % nOuter, q < count
    int lvl, rp;                                                    // level of the items, remaining cost after the step
    const uint64_t* K; const DivI* KD; uint32_t nK;
    const uint64_t* F1; const DivI* F1D; uint32_t nF1;
    const uint32_t* bm2; int lb2;
    const uint64_t* ek; const uint8_t* ec; uint64_t emask;
    uint64_t L, X;
    const uint32_t* bm3; int lb3; const uint64_t* l3; uint32_t nl3;
    uint64_t* outY; uint64_t* outP; uint32_t* outN; uint32_t outCap; uint64_t thr, salt;   // expand output
    DHit* hits; uint32_t* nHits; uint32_t hitCap;
};

DHD void dp_hit(const DeepParams& P, const DHit& h) {
#if defined(__CUDA_ARCH__)
    if (*P.nHits >= P.hitCap) return;
    uint32_t i = atomicAdd(P.nHits, 1u);
    if (i < P.hitCap) P.hits[i] = h;
#else
    if (*P.nHits < P.hitCap) P.hits[(*P.nHits)++] = h;
#endif
}
DHD void dp_out(const DeepParams& P, uint64_t y, uint64_t prov) {
    if (d_mix(y ^ P.salt) > P.thr) return;   // uniform sampling of the level (thr = ~0 keeps everything)
#if defined(__CUDA_ARCH__)
    if (*P.outN >= P.outCap) return;
    uint32_t i = atomicAdd(P.outN, 1u);
    if (i < P.outCap) { P.outY[i] = y; P.outP[i] = prov; }
#else
    if (*P.outN < P.outCap) { P.outY[*P.outN] = y; P.outP[*P.outN] = prov; (*P.outN)++; }
#endif
}
// cost class of v for a probe with remaining budget rp: 0/1 exact, 2 = Bloom (K + F1 + F2), 9 = no
DHD int dp_cost(const DeepParams& P, uint64_t v, int rp) {
    int c = d_ecost(P.ek, P.ec, P.emask, v);
    if (c <= rp) return c;
    if (rp >= 2 && c > 1 && d_bhas(P.bm2, P.lb2, v)) return 2;
    return 9;
}
DHD uint64_t dp_outer(const DeepParams& P, uint64_t q) { return (P.off + q * P.stride) % P.nOuter; }

// expand == true: write Y' into the next level; false: probe Y' against cost rp
template <bool EXPAND>
DHD void body_sib(const DeepParams& P, uint64_t o, uint64_t w, const DivI& dw, int kind, uint32_t a, uint32_t b, int fcode) {
    uint64_t Y = P.items[o]; DivI dy = P.itemsD ? P.itemsD[o] : d_divinfo(Y);
    uint64_t yy[6]; uint8_t cc[6];
    int n = d_back(Y, dy, w, dw, P.L, yy, cc);
    for (int t = 0; t < n; t++) {
        uint64_t v = yy[t];
        if (v == P.X || v == 0ULL || v > P.L) continue;
        if (EXPAND) dp_out(P, v, d_prov((uint32_t)o, kind, cc[t], fcode, a, b));
        else {
            int c = dp_cost(P, v, P.rp);
            if (c <= P.rp) { DHit h; h.v = v; h.idx = (uint32_t)o; h.a = a; h.b = (uint16_t)b; h.job = (uint8_t)(kind + 1); h.lvl = (uint8_t)P.lvl;
                             h.bcode = cc[t]; h.fcode = (uint8_t)fcode; h.kind = (uint8_t)kind; h.vcost = (uint8_t)c; dp_hit(P, h); }
        }
    }
}
template <bool EXPAND> DHD void body_k(const DeepParams& P, uint64_t q, uint32_t k) { body_sib<EXPAND>(P, dp_outer(P, q), P.K[k], P.KD[k], 0, k, 0, 0); }
template <bool EXPAND> DHD void body_f1(const DeepParams& P, uint64_t q, uint32_t s) { body_sib<EXPAND>(P, dp_outer(P, q), P.F1[s], P.F1D[s], 1, s, 0, 0); }
// F2 siblings: outer index enumerates (item, F1 row) pairs, inner = K index
template <bool EXPAND> DHD void body_f2(const DeepParams& P, uint64_t q, uint32_t k) {
    uint64_t pr = dp_outer(P, q), o = pr / P.nF1; uint32_t s = (uint32_t)(pr - o * P.nF1);
    uint64_t dd[6]; uint8_t fc[6];
    int n = d_fwd(P.F1[s], P.K[k], P.F1D[s], P.KD[k], P.L, dd, fc);
    for (int t = 0; t < n; t++) {
        uint64_t d = dd[t];
        if (d == P.X) continue;
        DivI dw = d_divinfo(d);
        body_sib<EXPAND>(P, o, d, dw, 2, s, k, fc[t]);
    }
}
DHD void body_direct(const DeepParams& P, uint64_t q) {
    uint64_t o = dp_outer(P, q), v = P.items[o];
    int c = dp_cost(P, v, 2);
    if (c <= 2) { DHit h; h.v = v; h.idx = (uint32_t)o; h.a = 0; h.b = 0; h.job = J_DIRECT; h.lvl = (uint8_t)P.lvl; h.bcode = 0; h.fcode = 0;
                  h.kind = 0; h.vcost = (uint8_t)c; dp_hit(P, h); return; }
    if (P.lvl < 3) return;
    // self step under the item: v = w + w or v = w * w with w of cost <= 2 (shared operand, a DAG and not a tree)
    uint64_t w = 0; uint8_t sc = 0;
    if (!(v & 1ULL)) { w = v >> 1; sc = 0; }
    else { uint64_t s = (uint64_t)sqrt((double)v); while (s * s > v) s--; while ((s + 1) * (s + 1) <= v) s++; if (s > 1 && s * s == v) { w = s; sc = 1; } }
    for (int pass = 0; pass < 2 && w; pass++) {
        int cw = dp_cost(P, w, 2);
        if (cw <= 2) { DHit h; h.v = w; h.idx = (uint32_t)o; h.a = 0; h.b = 0; h.job = J_DIRECT; h.lvl = (uint8_t)P.lvl; h.bcode = sc; h.fcode = 0;
                       h.kind = 3; h.vcost = (uint8_t)cw; dp_hit(P, h); }
        // an even square: try the root too
        if (pass == 0 && sc == 0) { uint64_t s = (uint64_t)sqrt((double)v); while (s * s > v) s--; while ((s + 1) * (s + 1) <= v) s++;
                                    if (s > 1 && s * s == v) { w = s; sc = 1; } else w = 0; }
        else w = 0;
    }
}
// T3: outer = F1 row i (sampled), inner = F1 column j > i; v = F1[i] op F1[j] probed in the filter of lv[3]
DHD void body_t3(const DeepParams& P, uint64_t q, uint32_t j) {
    uint32_t i = (uint32_t)dp_outer(P, q);
    if (j <= i) return;
    uint64_t vv[6]; uint8_t fc[6];
    int n = d_fwd(P.F1[i], P.F1[j], P.F1D[i], P.F1D[j], P.L, vv, fc);
    for (int t = 0; t < n; t++) {
        uint64_t v = vv[t];
        if (!d_bhas(P.bm3, P.lb3, v)) continue;
        uint32_t lo = 0, hi = P.nl3;
        while (lo < hi) { uint32_t m = (lo + hi) >> 1; if (P.l3[m] < v) lo = m + 1; else hi = m; }
        if (lo < P.nl3 && P.l3[lo] == v) {
            DHit h; h.v = v; h.idx = lo; h.a = i; h.b = 0; h.job = J_T3; h.lvl = 3; h.bcode = 0; h.fcode = fc[t]; h.kind = 0; h.vcost = 3;
            // the column index does not fit h.b (16 bits): store it in idx's place is not possible either, so the
            // CPU re-derivation finds the partner by searching F1 for v op^-1 F1[i] (cheap, one hit at a time)
            dp_hit(P, h);
        }
    }
}

#ifndef GPUD2_CPU_ORACLE
#define DEEP_CK(call) do { cudaError_t e_ = (call); if (e_ != cudaSuccess) { fprintf(stderr, "CUDA error %s at %s:%d\n", cudaGetErrorString(e_), __FILE__, __LINE__); exit(1); } } while (0)
template <bool EXPAND> __global__ void kd_k(DeepParams P, uint64_t cnt) {
    uint64_t tot = cnt * (uint64_t)P.nK;
    for (uint64_t t = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x; t < tot; t += (uint64_t)gridDim.x * blockDim.x) { uint64_t q = t / P.nK; body_k<EXPAND>(P, q, (uint32_t)(t - q * P.nK)); }
}
template <bool EXPAND> __global__ void kd_f1(DeepParams P, uint64_t cnt) {
    uint64_t tot = cnt * (uint64_t)P.nF1;
    for (uint64_t t = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x; t < tot; t += (uint64_t)gridDim.x * blockDim.x) { uint64_t q = t / P.nF1; body_f1<EXPAND>(P, q, (uint32_t)(t - q * P.nF1)); }
}
template <bool EXPAND> __global__ void kd_f2(DeepParams P, uint64_t cnt) {
    uint64_t tot = cnt * (uint64_t)P.nK;
    for (uint64_t t = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x; t < tot; t += (uint64_t)gridDim.x * blockDim.x) { uint64_t q = t / P.nK; body_f2<EXPAND>(P, q, (uint32_t)(t - q * P.nK)); }
}
__global__ void kd_direct(DeepParams P, uint64_t cnt) {
    for (uint64_t t = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x; t < cnt; t += (uint64_t)gridDim.x * blockDim.x) body_direct(P, t);
}
__global__ void kd_t3(DeepParams P, uint64_t cnt) {
    uint64_t tot = cnt * (uint64_t)P.nF1;
    for (uint64_t t = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x; t < tot; t += (uint64_t)gridDim.x * blockDim.x) { uint64_t q = t / P.nF1; body_t3(P, q, (uint32_t)(t - q * P.nF1)); }
}
// Bloom builds: values of K + F1 (array), and F2 = F1 op K (all forward codes) + self ops of F1 (2s, s*s)
__device__ __forceinline__ void kd_bset(uint32_t* bm, int lb, uint64_t v) {
    // same bit layout as the 8 x u32 probe (little-endian): pairs of words as one 64-bit atomic, at most 4 atomics per key
    uint64_t blk = d_bblk(v, lb); uint32_t m[8]; d_bmasks(v, m); unsigned long long* B = (unsigned long long*)(bm + (blk << 3));
    for (int i = 0; i < 4; i++) { unsigned long long mm = (unsigned long long)m[2 * i] | ((unsigned long long)m[2 * i + 1] << 32); if (mm) atomicOr(&B[i], mm); }
}
__global__ void kd_bins(uint32_t* bm, int lb, const uint64_t* a, uint64_t n) {
    for (uint64_t t = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x; t < n; t += (uint64_t)gridDim.x * blockDim.x) kd_bset(bm, lb, a[t]);
}
__global__ void kd_bf2(uint32_t* bm, int lb, const uint64_t* F1, const DivI* F1D, uint32_t nF1, const uint64_t* K, const DivI* KD, uint32_t nK, uint64_t L) {
    uint64_t tot = (uint64_t)nF1 * (nK + 1);
    for (uint64_t t = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x; t < tot; t += (uint64_t)gridDim.x * blockDim.x) {
        uint32_t s = (uint32_t)(t / (nK + 1)), k = (uint32_t)(t - (uint64_t)s * (nK + 1)); uint64_t u = F1[s];
        if (k == nK) { if (u <= L - u) kd_bset(bm, lb, u + u); if (u > 1ULL && d_mulok(u, u, L)) kd_bset(bm, lb, u * u); continue; }
        uint64_t vv[6]; uint8_t fc[6]; int n = d_fwd(u, K[k], F1D[s], KD[k], L, vv, fc);
        for (int i = 0; i < n; i++) kd_bset(bm, lb, vv[i]);
    }
}
#endif

struct DeepStats { long long q = 0, hits = 0, chains = 0, fp = 0; double t = 0, tBuild = 0, tLev = 0, tJobs = 0, tRecon = 0; double cov = 0, lkeep = 0; long long work = 0; long long qc[8] = {0}; double tc[8] = {0}; };

struct DeepOracle {
    // configuration
    int lb2 = 24;              // 2^24 blocks x 256 bits = 2^32 bits = 512 MB (GPU, as gpud2's filter); the CPU build uses 23 (256 MB)
    uint64_t budget = 2000000000ULL;   // probe budget per query (sibling-steps); jobs are sampled uniformly to fit
    uint32_t levelCap = 1u << 24;      // max items per spine level (sampled when exceeded); 2^24 x 16 B = 256 MB per level
    uint32_t hitCap = 1u << 16;
    uint64_t seed = 0x243F6A8885A308D3ULL;
    std::string dev = "?";
    DeepStats st;
    std::mutex* mtx = nullptr;         // shared with the gpud2 oracle (one GPU)
    bool verbose = getenv("DEEP_VERBOSE") != nullptr;

    // host data of the current query
    uint64_t L = 0, X = 0;
    std::vector<uint64_t> K, F1; std::vector<DivI> KD, F1D;
    std::vector<uint64_t> ekeys; std::vector<uint8_t> ecost; uint64_t emask = 0;
    struct Lev { std::vector<uint64_t> y, p; };   // host copy (y sorted ascending after dedupe)
    std::vector<Lev> lv;

#ifndef GPUD2_CPU_ORACLE
    uint32_t* d_bm2 = nullptr; uint32_t* d_bm3 = nullptr; size_t bm3Words = 0;
    uint64_t *d_K = nullptr, *d_F1 = nullptr, *d_ek = nullptr; uint8_t* d_ec = nullptr; DivI *d_KD = nullptr, *d_F1D = nullptr;
    size_t capF1 = 0, capF1D = 0, capE = 0, capEC = 0;
    uint64_t *d_ly[8] = {}; size_t capL[8] = {};
    uint64_t *d_oy = nullptr, *d_op = nullptr; uint32_t* d_cnt = nullptr; DHit* d_hits = nullptr;
    void init() {
        cudaDeviceProp pr; DEEP_CK(cudaGetDeviceProperties(&pr, 0));
        dev = std::string(pr.name) + "_cc" + std::to_string(pr.major) + "." + std::to_string(pr.minor);
        for (char& c : dev) if (c == ' ') c = '_';
        DEEP_CK(cudaMalloc(&d_bm2, ((size_t)8 << lb2) * sizeof(uint32_t)));
        DEEP_CK(cudaMalloc(&d_K, 1024 * sizeof(uint64_t))); DEEP_CK(cudaMalloc(&d_KD, 1024 * sizeof(DivI)));
        DEEP_CK(cudaMalloc(&d_oy, (size_t)levelCap * sizeof(uint64_t))); DEEP_CK(cudaMalloc(&d_op, (size_t)levelCap * sizeof(uint64_t)));
        DEEP_CK(cudaMalloc(&d_cnt, 2 * sizeof(uint32_t))); DEEP_CK(cudaMalloc(&d_hits, (size_t)hitCap * sizeof(DHit)));
    }
    void destroy() {
        cudaFree(d_bm2); cudaFree(d_bm3); cudaFree(d_K); cudaFree(d_KD); cudaFree(d_F1); cudaFree(d_F1D); cudaFree(d_ek); cudaFree(d_ec);
        for (int i = 0; i < 8; i++) cudaFree(d_ly[i]);
        cudaFree(d_oy); cudaFree(d_op); cudaFree(d_cnt); cudaFree(d_hits);
    }
    template <class T> void ensure(T*& p, size_t& cap, size_t n) { if (n <= cap && p) return; if (p) cudaFree(p); cap = std::max<size_t>(n, 1024) * 3 / 2; DEEP_CK(cudaMalloc(&p, cap * sizeof(T))); }
    static unsigned grid(uint64_t work) { uint64_t b = (work + 255) / 256; return (unsigned)std::max<uint64_t>(1, std::min<uint64_t>(b, 65535ULL * 32)); }
#else
    std::vector<uint32_t> bm2, bm3;
    void init() { lb2 = std::min(lb2, 23); bm2.assign((size_t)8 << lb2, 0u); dev = "cpu-deep"; }
    void destroy() {}
    static void bset(std::vector<uint32_t>& bm, int lb, uint64_t v) { uint64_t blk = d_bblk(v, lb); uint32_t m[8]; d_bmasks(v, m); for (int i = 0; i < 8; i++) bm[(blk << 3) + i] |= m[i]; }
#endif

    // ---------------------------------------------------------------- host helpers (exact)
    int ecostH(uint64_t v) const { return d_ecost(ekeys.data(), ecost.data(), emask, v); }
    bool inF1(uint64_t v) const { return ecostH(v) == 1; }
    // F1 value -> (a, code, b) with a, b in K; returns false if v is not in F1
    bool deriveF1(uint64_t v, uint64_t& a, uint64_t& b, int& code) const {
        for (size_t i = 0; i < K.size(); i++) {
            uint64_t yy[6]; uint8_t cc[6]; DivI dv = d_divinfo(v);
            int n = d_back(v, dv, K[i], KD[i], L, yy, cc);
            for (int t = 0; t < n; t++) if (ecostH(yy[t]) == 0) { a = yy[t]; b = K[i]; code = cc[t]; return true; }
        }
        if (!(v & 1ULL) && ecostH(v >> 1) == 0) { a = b = v >> 1; code = 0; return true; }
        return false;
    }
    // F2 value -> its F1 parent u (v = u op k, or 2u, u*u); 0 if none (Bloom false positive)
    uint64_t parentF2(uint64_t v) const {
        DivI dv = d_divinfo(v);
        for (size_t i = 0; i < K.size(); i++) {
            uint64_t yy[6]; uint8_t cc[6]; int n = d_back(v, dv, K[i], KD[i], L, yy, cc);
            for (int t = 0; t < n; t++) if (ecostH(yy[t]) == 1) return yy[t];
        }
        if (!(v & 1ULL) && ecostH(v >> 1) == 1) return v >> 1;
        uint64_t r = (uint64_t)sqrtl((long double)v); while (r * r > v) r--; while ((r + 1) * (r + 1) <= v) r++;
        if (r * r == v && ecostH(r) == 1) return r;
        return 0ULL;
    }
    // values (not in K) needed to have v at exact cost c (<= 2); false if v does not have that cost
    bool chainOf(uint64_t v, int c, std::vector<uint64_t>& out) const {
        int e = ecostH(v);
        if (e == 0) return true;
        if (e == 1) { out.push_back(v); return true; }
        if (c < 2) return false;
        uint64_t u = parentF2(v); if (!u) return false;
        out.push_back(u); out.push_back(v); return true;
    }

    // ---------------------------------------------------------------- per-query setup: K, F1, exact set, Bloom of K + F1 + F2
    void setup(const std::vector<uint64_t>& Kin, uint64_t lim) {
        L = lim; K = Kin; std::sort(K.begin(), K.end()); K.erase(std::unique(K.begin(), K.end()), K.end());
        if (K.size() > 1023) K.resize(1023);
        KD.resize(K.size()); for (size_t i = 0; i < K.size(); i++) KD[i] = d_divinfo(K[i]);
        size_t esz = 1024; while (esz < (K.size() * K.size() * 3 + 64) * 2) esz <<= 1;
        ekeys.assign(esz, 0ULL); ecost.assign(esz, 9); emask = esz - 1;
        auto eput = [&](uint64_t v, uint8_t c) { uint64_t i = d_mix(v) & emask; while (ekeys[i] && ekeys[i] != v) i = (i + 1) & emask; if (!ekeys[i]) { ekeys[i] = v; ecost[i] = c; return true; } return false; };
        for (uint64_t v : K) eput(v, 0);
        F1.clear();
        for (size_t i = 0; i < K.size(); i++) for (size_t j = i; j < K.size(); j++) {
            uint64_t vv[6]; uint8_t fc[6]; int n = d_fwd(K[i], K[j], KD[i], KD[j], L, vv, fc);
            for (int t = 0; t < n; t++) if (vv[t] >= 1ULL && vv[t] <= L && eput(vv[t], 1)) F1.push_back(vv[t]);
        }
        if (F1.size() > (1u << 22) - 1) F1.resize((1u << 22) - 1);
        std::sort(F1.begin(), F1.end());
        F1D.resize(F1.size()); for (size_t i = 0; i < F1.size(); i++) F1D[i] = d_divinfo(F1[i]);
        double t0 = nowd();
#ifndef GPUD2_CPU_ORACLE
        uint32_t nF1 = (uint32_t)F1.size();
        ensure(d_F1, capF1, F1.size() + 1); ensure(d_F1D, capF1D, F1.size() + 1);
        ensure(d_ek, capE, esz); ensure(d_ec, capEC, esz);
        DEEP_CK(cudaMemcpy(d_K, K.data(), K.size() * 8, cudaMemcpyHostToDevice));
        DEEP_CK(cudaMemcpy(d_KD, KD.data(), K.size() * sizeof(DivI), cudaMemcpyHostToDevice));
        if (nF1) { DEEP_CK(cudaMemcpy(d_F1, F1.data(), F1.size() * 8, cudaMemcpyHostToDevice)); DEEP_CK(cudaMemcpy(d_F1D, F1D.data(), F1.size() * sizeof(DivI), cudaMemcpyHostToDevice)); }
        DEEP_CK(cudaMemcpy(d_ek, ekeys.data(), esz * 8, cudaMemcpyHostToDevice));
        DEEP_CK(cudaMemcpy(d_ec, ecost.data(), esz, cudaMemcpyHostToDevice));
        DEEP_CK(cudaMemset(d_bm2, 0, ((size_t)8 << lb2) * sizeof(uint32_t)));
        kd_bins<<<grid(K.size()), 256>>>(d_bm2, lb2, d_K, K.size());
        if (nF1) kd_bins<<<grid(nF1), 256>>>(d_bm2, lb2, d_F1, nF1);
        if (nF1) kd_bf2<<<grid((uint64_t)nF1 * (K.size() + 1)), 256>>>(d_bm2, lb2, d_F1, d_F1D, nF1, d_K, d_KD, (uint32_t)K.size(), L);
        DEEP_CK(cudaGetLastError());
#else
        std::fill(bm2.begin(), bm2.end(), 0u);
        for (uint64_t v : K) bset(bm2, lb2, v);
        for (uint64_t v : F1) bset(bm2, lb2, v);
        for (size_t s = 0; s < F1.size(); s++) {
            uint64_t u = F1[s];
            if (u <= L - u) bset(bm2, lb2, u + u);
            if (u > 1ULL && d_mulok(u, u, L)) bset(bm2, lb2, u * u);
            for (size_t k = 0; k < K.size(); k++) { uint64_t vv[6]; uint8_t fc[6]; int n = d_fwd(u, K[k], F1D[s], KD[k], L, vv, fc); for (int i = 0; i < n; i++) bset(bm2, lb2, vv[i]); }
        }
#endif
        st.tBuild += nowd() - t0;
        if (verbose) fprintf(stderr, "  setup nK %zu nF1 %zu ms %.1f\n", K.size(), F1.size(), 1000 * (nowd() - t0));
    }
    static double nowd() { timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }

    DeepParams base() {
        DeepParams P; memset(&P, 0, sizeof P);
#ifndef GPUD2_CPU_ORACLE
        P.K = d_K; P.KD = d_KD; P.F1 = d_F1; P.F1D = d_F1D; P.bm2 = d_bm2; P.ek = d_ek; P.ec = d_ec;
#else
        P.K = K.data(); P.KD = KD.data(); P.F1 = F1.data(); P.F1D = F1D.data(); P.bm2 = bm2.data(); P.ek = ekeys.data(); P.ec = ecost.data();
#endif
        P.nK = (uint32_t)K.size(); P.nF1 = (uint32_t)F1.size(); P.lb2 = lb2; P.emask = emask; P.L = L; P.X = X; P.thr = ~0ULL; P.salt = 0;
        return P;
    }
    // systematic sample of `want` of n outer indices
    void sample(DeepParams& P, uint64_t n, uint64_t want, uint64_t& cnt, Rng& rng) {
        P.nOuter = n; if (want >= n || want == 0) { P.stride = 1; P.off = 0; cnt = n; return; }
        // stride coprime-ish with n: an odd stride >= n / want
        uint64_t s = std::max<uint64_t>(1, n / want); if (!(s & 1ULL)) s++;
        P.stride = s; P.off = rng(n); cnt = want;
    }

    // run one job (probe or expand) on items of level lvl (host copy lv[lvl]); jt = J_K / J_F1 / J_F2 / J_DIRECT / J_T3
    void runJob(int jt, bool expand, int lvl, int rp, uint64_t work, DeepParams P, uint64_t outerN, uint64_t cnt, std::vector<DHit>& hits, Lev* out, uint32_t cap) {
        (void)work;
#ifndef GPUD2_CPU_ORACLE
        P.items = d_ly[lvl]; P.lvl = lvl; P.rp = rp;
        DEEP_CK(cudaMemset(d_cnt, 0, 2 * sizeof(uint32_t)));
        P.nHits = d_cnt; P.hits = d_hits; P.hitCap = hitCap; P.outN = d_cnt + 1; P.outY = d_oy; P.outP = d_op; P.outCap = cap;
        uint64_t inner = jt == J_K || jt == J_F2 ? P.nK : (jt == J_DIRECT ? 1 : P.nF1);
        unsigned g = grid(cnt * inner);
        if (jt == J_K) { if (expand) kd_k<true><<<g, 256>>>(P, cnt); else kd_k<false><<<g, 256>>>(P, cnt); }
        else if (jt == J_F1) { if (expand) kd_f1<true><<<g, 256>>>(P, cnt); else kd_f1<false><<<g, 256>>>(P, cnt); }
        else if (jt == J_F2) { if (expand) kd_f2<true><<<g, 256>>>(P, cnt); else kd_f2<false><<<g, 256>>>(P, cnt); }
        else if (jt == J_DIRECT) kd_direct<<<g, 256>>>(P, cnt);
        else kd_t3<<<g, 256>>>(P, cnt);
        DEEP_CK(cudaGetLastError());
        uint32_t cn[2]; DEEP_CK(cudaMemcpy(cn, d_cnt, 2 * sizeof(uint32_t), cudaMemcpyDeviceToHost));
        uint32_t nh = std::min(cn[0], hitCap);
        if (nh) { size_t o = hits.size(); hits.resize(o + nh); DEEP_CK(cudaMemcpy(hits.data() + o, d_hits, nh * sizeof(DHit), cudaMemcpyDeviceToHost)); }
        if (expand && out) {
            uint32_t no = std::min(cn[1], cap); size_t o = out->y.size(); out->y.resize(o + no); out->p.resize(o + no);
            if (no) { DEEP_CK(cudaMemcpy(out->y.data() + o, d_oy, no * 8, cudaMemcpyDeviceToHost)); DEEP_CK(cudaMemcpy(out->p.data() + o, d_op, no * 8, cudaMemcpyDeviceToHost)); }
        }
#else
        const Lev& Lsrc = lv[lvl]; P.items = Lsrc.y.data(); P.lvl = lvl; P.rp = rp;
        std::vector<DivI> idv(Lsrc.y.size()); for (size_t i = 0; i < idv.size(); i++) idv[i] = d_divinfo(Lsrc.y[i]); P.itemsD = idv.data();
        uint32_t nh = 0, no = 0; std::vector<DHit> hb(hitCap); std::vector<uint64_t> oy, op;
        if (expand) { oy.resize(cap); op.resize(cap); }
        P.nHits = &nh; P.hits = hb.data(); P.hitCap = hitCap; P.outN = &no; P.outY = oy.data(); P.outP = op.data(); P.outCap = cap;
        for (uint64_t q = 0; q < cnt; q++) {
            if (jt == J_K) { for (uint32_t k = 0; k < P.nK; k++) { if (expand) body_k<true>(P, q, k); else body_k<false>(P, q, k); } }
            else if (jt == J_F1) { for (uint32_t s = 0; s < P.nF1; s++) { if (expand) body_f1<true>(P, q, s); else body_f1<false>(P, q, s); } }
            else if (jt == J_F2) { for (uint32_t k = 0; k < P.nK; k++) { if (expand) body_f2<true>(P, q, k); else body_f2<false>(P, q, k); } }
            else if (jt == J_DIRECT) body_direct(P, q);
            else for (uint32_t j = 0; j < P.nF1; j++) body_t3(P, q, j);
        }
        hits.insert(hits.end(), hb.begin(), hb.begin() + std::min(nh, hitCap));
        if (expand && out) { no = std::min(no, cap); out->y.insert(out->y.end(), oy.begin(), oy.begin() + no); out->p.insert(out->p.end(), op.begin(), op.begin() + no); }
#endif
        (void)outerN;
    }
    void uploadLevel(int r) {
#ifndef GPUD2_CPU_ORACLE
        ensure(d_ly[r], capL[r], lv[r].y.size() + 1);
        if (!lv[r].y.empty()) DEEP_CK(cudaMemcpy(d_ly[r], lv[r].y.data(), lv[r].y.size() * 8, cudaMemcpyHostToDevice));
#else
        (void)r;
#endif
    }
    // dedupe a level by value (keeps one provenance per value), sorted ascending
    // sort by value, keep one provenance per value; (value, provenance) pairs sorted in place: peak about 32 bytes per item
    static void dedupe(Lev& l) {
        std::vector<std::pair<uint64_t, uint64_t>> v(l.y.size());
        for (size_t i = 0; i < v.size(); i++) v[i] = {l.y[i], l.p[i]};
        std::vector<uint64_t>().swap(l.y); std::vector<uint64_t>().swap(l.p);
        std::sort(v.begin(), v.end());
        size_t n = 0;
        for (size_t i = 0; i < v.size(); i++) if (n == 0 || v[n - 1].first != v[i].first) v[n++] = v[i];
        l.y.resize(n); l.p.resize(n);
        for (size_t i = 0; i < n; i++) { l.y[i] = v[i].first; l.p[i] = v[i].second; }
    }

    // ---------------------------------------------------------------- the query
    // Returns chains: each a list of new values (not in K, not X); the caller checks them exactly (closure) and counts.
    // c = max instructions including X's (<= 7). forbid: values that must not appear (they depend on X).
    typedef unsigned long long ull;
    std::vector<std::vector<ull>> query(const std::vector<ull>& Kin0, ull lim, ull Xv, int c, Rng& rng) {
        std::vector<uint64_t> Kin(Kin0.begin(), Kin0.end());
        std::unique_lock<std::mutex> lk; if (mtx) lk = std::unique_lock<std::mutex>(*mtx);
        double t0 = nowd(); st.q++;
        X = Xv; setup(Kin, lim);
        std::vector<std::vector<ull>> res;
        c = std::max(1, std::min(c, 7));
        lv.assign(c + 1, Lev());
        lv[c].y.push_back(X); lv[c].p.push_back(0);
        std::vector<DHit> hits;
        uint64_t nK = K.size(), nF1 = F1.size();
        double tl = nowd(), keep = 1.0;
        uploadLevel(c);
        // levels r = c-1 .. 3
        for (int r = c - 1; r >= 3; r--) {
            Lev& o = lv[r];
            // planned candidate counts (about 2.5 values per sibling and back step)
            double cand = 0;
            if (r + 1 <= c) cand += 2.5 * lv[r + 1].y.size() * nK;
            if (r + 2 <= c) cand += 2.5 * lv[r + 2].y.size() * nF1;
            if (r + 3 <= c) cand += 2.5 * 3.0 * lv[r + 3].y.size() * nF1 * nK;
            uint64_t thr = cand > levelCap ? (uint64_t)((double)levelCap / cand * 18446744073709551615.0) : ~0ULL;
            double klev = cand > levelCap ? (double)levelCap / cand : 1.0;   // kept share of this level (hash sampling)
            uint64_t salt = rng.next();
            auto expandFrom = [&](int jt, int src, uint64_t outerN) {
                DeepParams P = base(); P.thr = thr; P.salt = salt; uint64_t cnt;
                // the expand budget is enforced by the sampling threshold on the outputs; outer sampling only if huge
                uint64_t inner = jt == J_F1 ? nF1 : nK;
                uint64_t want = (uint64_t)std::max<double>(1.0, (double)budget / std::max<uint64_t>(1, inner));
                sample(P, outerN, want, cnt, rng);
                runJob(jt, true, src, r, 0, P, outerN, cnt, hits, &o, levelCap);
            };
            expandFrom(J_K, r + 1, lv[r + 1].y.size());
            if (r + 2 <= c && nF1) expandFrom(J_F1, r + 2, lv[r + 2].y.size());
            if (r + 3 <= c && nF1) expandFrom(J_F2, r + 3, lv[r + 3].y.size() * nF1);
            // self steps on the host: Y = Y' + Y', Y = Y' * Y'
            for (size_t i = 0; i < lv[r + 1].y.size(); i++) {
                uint64_t Y = lv[r + 1].y[i];
                if (thr != ~0ULL && d_mix(Y ^ salt) > thr) continue;
                if (!(Y & 1ULL) && (Y >> 1) != X) { o.y.push_back(Y >> 1); o.p.push_back(d_prov((uint32_t)i, 3, 0, 0, 0, 0)); }
                uint64_t s = (uint64_t)sqrtl((long double)Y); while (s * s > Y) s--; while ((s + 1) * (s + 1) <= Y) s++;
                if (s > 1ULL && s * s == Y && s != X) { o.y.push_back(s); o.p.push_back(d_prov((uint32_t)i, 3, 1, 0, 0, 0)); }
            }
            dedupe(o);
            if (verbose) fprintf(stderr, "  level %d items %zu (cand %.3g) ms %.1f\n", r, o.y.size(), cand, 1000 * (nowd() - tl));
            if (o.y.size() > levelCap) {   // uniform random subset (dedupe sorted the level by value), then back in value order
                std::vector<std::pair<uint64_t, uint64_t>> tmp(o.y.size());
                for (size_t i = 0; i < tmp.size(); i++) tmp[i] = {o.y[i], o.p[i]};
                for (size_t i = 0; i < levelCap; i++) { size_t j = i + (size_t)(rng.next() % (tmp.size() - i)); std::swap(tmp[i], tmp[j]); }
                double n0 = (double)tmp.size(); tmp.resize(levelCap); std::sort(tmp.begin(), tmp.end());
                o.y.resize(levelCap); o.p.resize(levelCap);
                for (size_t i = 0; i < levelCap; i++) { o.y[i] = tmp[i].first; o.p[i] = tmp[i].second; }
                klev *= (double)levelCap / n0;   // on top of the hash sampling above
            }
            keep = std::min(keep, klev);   // lkeep = kept share of the most sampled level
            uploadLevel(r);
        }
        st.tLev += nowd() - tl;
        double tj = nowd();
        // probe jobs, with a common sampling fraction so that the total work fits the budget
        struct JobD { int jt, lvl, rp; uint64_t outer, inner; double w; };
        std::vector<JobD> jobs;
        for (int r = c; r >= 3; r--) jobs.push_back({J_DIRECT, r, 2, (uint64_t)lv[r].y.size(), 1, (double)lv[r].y.size()});
        if (c < 3) jobs.push_back({J_DIRECT, c, 2, 1, 1, 1.0});
        if (c >= 3) {
            int r3 = 3;
            jobs.push_back({J_K, r3, 2, (uint64_t)lv[r3].y.size(), nK, 2.5 * lv[r3].y.size() * nK});
            // (1,1) at cost 3: stream F1 x F1 against lv[3] (T3) or probe F1 siblings exactly, whichever is cheaper
            double wT3 = 0.25 * 1.25 * (double)nF1 * nF1, wF1e = 2.5 * lv[r3].y.size() * (double)nF1;
            if (wF1e <= wT3) jobs.push_back({J_F1, r3, 1, (uint64_t)lv[r3].y.size(), nF1, wF1e});
            else jobs.push_back({J_T3, r3, 3, nF1, nF1, wT3});
        }
        if (c >= 4) jobs.push_back({J_F1, 4, 2, (uint64_t)lv[4].y.size(), nF1, 2.5 * lv[4].y.size() * (double)nF1});
        if (c >= 5) jobs.push_back({J_F2, 5, 2, (uint64_t)lv[5].y.size() * nF1, nK, 7.5 * lv[5].y.size() * (double)nF1 * nK});
        double W = 0; for (auto& j : jobs) W += j.w;
        double frac = W > (double)budget ? (double)budget / W : 1.0;
        st.work += (long long)std::min(W, (double)budget); st.cov += frac; st.lkeep += keep;
#ifndef GPUD2_CPU_ORACLE
        bool needT3 = false; for (auto& j : jobs) if (j.jt == J_T3) needT3 = true;
        if (needT3) {   // filter of lv[3]: about 32 bits per item, at least 2^14 blocks
            int lb3 = 10; while (((uint64_t)256 << lb3) < lv[3].y.size() * 32ULL && lb3 < 26) lb3++;
            size_t words = (size_t)8 << lb3;
            if (words > bm3Words) { if (d_bm3) cudaFree(d_bm3); DEEP_CK(cudaMalloc(&d_bm3, words * 4)); bm3Words = words; }
            DEEP_CK(cudaMemset(d_bm3, 0, words * 4));
            if (!lv[3].y.empty()) kd_bins<<<grid(lv[3].y.size()), 256>>>(d_bm3, lb3, d_ly[3], lv[3].y.size());
            DEEP_CK(cudaGetLastError());
            curLb3 = lb3;
        }
#else
        bool needT3 = false; for (auto& j : jobs) if (j.jt == J_T3) needT3 = true;
        if (needT3) {
            int lb3 = 10; while (((uint64_t)256 << lb3) < lv[3].y.size() * 32ULL && lb3 < 26) lb3++;
            bm3.assign((size_t)8 << lb3, 0u); for (uint64_t v : lv[3].y) bset(bm3, lb3, v); curLb3 = lb3;
        }
#endif
        for (auto& j : jobs) {
            DeepParams P = base(); uint64_t cnt;
            if (j.jt == J_T3) {
#ifndef GPUD2_CPU_ORACLE
                P.bm3 = d_bm3; P.l3 = d_ly[3];
#else
                P.bm3 = bm3.data(); P.l3 = lv[3].y.data();
#endif
                P.lb3 = curLb3; P.nl3 = (uint32_t)lv[3].y.size();
            }
            uint64_t want = (uint64_t)std::ceil(frac * j.outer);
            sample(P, j.outer, std::max<uint64_t>(1, want), cnt, rng);
            if (j.jt == J_DIRECT) { P.nOuter = j.outer; P.stride = 1; P.off = 0; cnt = j.outer; }
            if (j.outer == 0) continue;
            double tj0 = nowd(); size_t h0 = hits.size();
            runJob(j.jt, false, j.lvl, j.rp, 0, P, j.outer, cnt, hits, nullptr, 0);
            if (verbose) fprintf(stderr, "  job %d lvl %d rp %d outer %llu cnt %llu w %.3g hits %zu ms %.1f\n", j.jt, j.lvl, j.rp, (unsigned long long)j.outer, (unsigned long long)cnt, j.w, hits.size() - h0, 1000 * (nowd() - tj0));
        }
        st.tJobs += nowd() - tj;
        double tr = nowd();
        st.hits += hits.size();
        // re-derive every hit; keep distinct chains, shortest first
        std::vector<std::pair<int, std::vector<uint64_t>>> found;
        for (const DHit& h : hits) {
            std::vector<uint64_t> vals;
            if (!recon(h, vals, c)) { st.fp++; continue; }
            std::sort(vals.begin(), vals.end()); vals.erase(std::unique(vals.begin(), vals.end()), vals.end());
            vals.erase(std::remove_if(vals.begin(), vals.end(), [&](uint64_t v) { return v == X || ecostH(v) == 0; }), vals.end());
            found.push_back({(int)vals.size(), std::move(vals)});
        }
        std::sort(found.begin(), found.end());
        found.erase(std::unique(found.begin(), found.end()), found.end());
        for (auto& f : found) { if (res.size() >= 256) break; res.push_back(std::vector<ull>(f.second.begin(), f.second.end())); }
        st.chains += res.size();
        st.tRecon += nowd() - tr;
        st.t += nowd() - t0; st.qc[c] += 1; st.tc[c] += nowd() - t0;
        return res;
    }
    int curLb3 = 14;

    // spine values from item idx of level r up to X (exclusive), with the siblings' new values
    bool spine(int r, uint32_t idx, std::vector<uint64_t>& vals) const {
        int c = (int)lv.size() - 1;
        while (r < c) {
            if (idx >= lv[r].y.size()) return false;
            uint64_t y = lv[r].y[idx], p = lv[r].p[idx];
            vals.push_back(y);
            int kind = p_kind(p), up;
            uint32_t a = p_a(p), b = p_b(p);
            if (kind == 0) up = 1;
            else if (kind == 1) { up = 2; if (a >= F1.size()) return false; vals.push_back(F1[a]); }
            else if (kind == 2) { up = 3; if (a >= F1.size() || b >= K.size()) return false; uint64_t d = d_fwdval(F1[a], K[b], p_fcode(p)); vals.push_back(F1[a]); vals.push_back(d); }
            else up = 1;
            r += up; idx = p_parent(p);
        }
        return r == c;
    }
    // sibling of a probe hit -> its new values; false if inconsistent
    bool sib(const DHit& h, std::vector<uint64_t>& vals) const {
        if (h.kind == 1) { if (h.a >= F1.size()) return false; vals.push_back(F1[h.a]); }
        else if (h.kind == 2) { if (h.a >= F1.size() || h.b >= K.size()) return false; vals.push_back(F1[h.a]); vals.push_back(d_fwdval(F1[h.a], K[h.b], h.fcode)); }
        return true;
    }
    bool recon(const DHit& h, std::vector<uint64_t>& vals, int c) const {
        (void)c;
        if (h.job == J_T3) {
            uint64_t v = h.v, s = F1[h.a];
            // find the partner t in F1 with v = s op t or t op s (forward code fcode)
            uint64_t t = 0; int fc = h.fcode;
            if (fc == 0) t = v - s; else if (fc == 1) t = s - v; else if (fc == 2) t = s + v;
            else if (fc == 3) t = v / s; else if (fc == 4) t = s / v; else t = v * s;
            if (ecostH(t) != 1 || d_fwdval(s, t, fc) != v) return false;
            vals.push_back(s); vals.push_back(t);
            return spine(3, h.idx, vals);
        }
        if (h.job == J_DIRECT && h.kind == 3) {   // item = w + w or w * w, w of cost <= 2
            uint64_t y = h.bcode == 0 ? h.v + h.v : h.v * h.v;
            if (h.lvl >= lv.size() || h.idx >= lv[h.lvl].y.size() || lv[h.lvl].y[h.idx] != y) return false;
            if (!chainOf(h.v, 2, vals)) return false;
            vals.push_back(h.v); vals.push_back(y);
            if ((int)h.lvl == (int)lv.size() - 1) return true;
            std::vector<uint64_t> sp; if (!spine(h.lvl, h.idx, sp)) return false;
            vals.insert(vals.end(), sp.begin(), sp.end()); return true;
        }
        if (h.job == J_DIRECT) {
            if (!chainOf(h.v, 2, vals)) return false;
            if ((int)h.lvl == (int)lv.size() - 1) return true;   // X itself has cost <= 2
            // the item itself is reached from X by its spine; v == item value
            std::vector<uint64_t> sp; if (!spine(h.lvl, h.idx, sp)) return false;
            vals.insert(vals.end(), sp.begin(), sp.end()); return true;
        }
        // J_K / J_F1 / J_F2: v = the value after the step, with cost vcost; item idx of level lvl
        if (!chainOf(h.v, h.vcost, vals)) return false;
        vals.push_back(h.v);
        if (!sib(h, vals)) return false;
        // check the step: item = v op sibling (code bcode)
        uint64_t w = h.kind == 0 ? K[h.a] : h.kind == 1 ? F1[h.a] : d_fwdval(F1[h.a], K[h.b], h.fcode);
        uint64_t y = d_fwdcode(h.v, w, h.bcode);
        if (h.lvl >= lv.size() || h.idx >= lv[h.lvl].y.size() || lv[h.lvl].y[h.idx] != y) return false;
        if ((int)h.lvl == (int)lv.size() - 1) return true;
        return spine(h.lvl, h.idx, vals);
    }
};
