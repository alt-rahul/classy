// gpudeep.cu - third-party file, modified by us. Copied on 2026-12-25 from our kaggle/engines/gpud2/gpud2.cu (itself a
// modified copy of nagendraadisesha's gpu_d2_triwalk.cu, Apache License 2.0, see below) for round 19 "gpudeep".
// gpudeep changes (all marked "gpudeep (ours)"): a second, deeper oracle (gpudeep_core.hpp, gpudeep_oracle.hpp): an
// exact meet-in-the-middle over all rebuild trees of up to c new instructions (c <= 6 complete, 7 all but a (3,3) root)
// with a GPU blocked Bloom filter of the depth-2 values, backward spine levels, a streamed F1 x F1 meet at depth 3 and
// CPU re-derivation of every hit. It runs after the gpud2 oracle on the same target when that one found no strict
// gain: --deep C (max depth, 0 = off), --deepminf F (only targets with f >= F), --deepbudget B (work per query,
// sampled above it), --deeplat 0/1 (strict only, c = f / also lateral, c = lim + 1), --deeplevelcap, --deeplb;
// --d2 0 skips the gpud2 oracle; --otest FILE (oracle-only test on given pools); --scan 1 (one-shot strict rebuild of
// every target at c = f); a "[GPUDEEP]" summary line per puzzle. The gpud2 kernels, the walk and the protocol are
// unchanged.
//
// gpud2.cu - third-party file, modified by us (2026-12-13).
// Source: `gpu_d2_triwalk.cu` embedded in the public Kaggle notebook nagendraadisesha/santa-2026-gpu-d2-lateral-rebuild-lb-125-190
// (Apache License 2.0, as stated in the notebook), built on goodpjw2008's triwalk (Apache License 2.0). Renamed from
// gpu_d2_triwalk.cu; its header gpjw_engine_ts.hpp is renamed gpud2_engine.hpp. The original comment follows the list.
// Our changes, all marked "gpud2 (ours)"; the four search kernels (k_ins, k_d2_bloom, k_probe_abr, k_probe_d2) are unchanged:
//  - fleet "elf" protocol: P block on stdin, R block on stdout (only when strictly shorter), --time / --seed, 4 chains by
//    default; --in / --out / --vset remain optional; one "[GPUD2] ..." summary line per puzzle on stderr.
//  - every program is replayed exactly (checkProgram: ops, registers < min(regs, 48), 1 <= value <= limit, all targets)
//    before it is printed; a chain's program that fails is dropped and counted.
//  - the best program of a chain is only replaced by a strictly shorter one (upstream could replace it by a longer one);
//    the start state is scheduled once after the first prune (as our triwalk does).
//  - regcheck: the stronger scheduler of our triwalk is the fallback of every schedule() (see gpud2_engine.hpp).
//  - optional Horner-chain shape (--horner 1): X = ((z op b) op a) with a, b in K and z in the Bloom filter (K, S1, D2),
//    up to 3 new values; own kernel and own hit buffer, so the upstream shapes and their hit cap are untouched.
//  - CUDA launch errors are checked (fatal, printed); empty grids are skipped; size guards before a rebuild is applied.
//  - --selftest: one query on a tiny set with known answers (used by gpud2_build.sh after compiling).
//  - -DGPUD2_CPU_ORACLE: a CPU stand-in for the oracle (same hashing, shapes and conditions) for tests without a GPU.
//
// gpu_d2_triwalk.cu — 12-Island Live gpjw Value-Set Walk + Kaggle T4 GPU Full-D2 5/6-Op Lateral Rebuild Oracle!
//
// Directly breaks the TWO hard bottlenecks we measured on 50b/60b outliers in gpjw_orig_ref:
//   1. gpjw's rebuildMove() only searches <=3 new nodes (A*B+-R in S1, ~46b max), so 50b/60b targets
//      (f = 4, 5, 6) have ~0% rebuild hit rate and stay frozen forever!
//   2. gpjw's chkEvery=4000 hard-reverts 80-86% of walks on 48-reg puzzles every ~2 seconds!
//
// Architecture (100% CPU + 100% GPU utilization on Kaggle T4):
//   - 12 parallel OpenMP CPU islands run live gpjw triangle-swap annealing (chkEvery=0, zero hard reverts!).
//   - Every ~250ms per island, a thread acquires the mutex-guarded Kaggle T4 GPU GPU (~20-35ms) to run an
//     EXHAUSTIVE 512MB 4-Hash Bloom Full-D2 5/6-op lateral rebuild on a chosen high-f target X (f >= 4):
//       * X = A*B +- R          (A,B in K U S1, R in K U S1 U D2)                [3..6 ops]
//       * X = d1 +- d2, d1*d2   (d1, d2 in D2(K))                                [5 ops, 3e14 -> 50b!]
//       * |X +- k| = d1 +- d2   (k in top-12 closest K, d1, d2 in D2(K))         [6 ops, 4e15 -> 60b!]
//       * X = d1 * k +- d2      (d1, d2 in D2(K), k in K via __shared__ bsearch) [6 ops, 60b!]
//   - Accepts BOTH strict wins (net < 0) AND genuinely new equal-cost lateral rewrites (net == 0, >=1 new value)
//     AND uphill (+1 when cost <= best + cap) directly into the live gpjw ValueSet, followed by pruneAll + gpjw quench!
//   - Logs BOTH register-scheduled wins (R blocks) AND unscheduled strictly-shorter ValueSets (VSET_WIN) for remat rescue!
//
// Build on Kaggle T4:
//   nvcc -O3 -arch=sm_75 -std=c++20 -Xcompiler -fopenmp -I. gpu_d2_triwalk.cu -o gpu_d2_triwalk

#ifndef GPUD2_CPU_ORACLE
#include <cuda_runtime.h>
#endif
#include "gpudeep_engine.hpp"   // gpudeep (ours): copy of gpud2_engine.hpp (renamed from gpjw_engine_ts.hpp)
#include <omp.h>
#include <mutex>

#ifdef GPUD2_CPU_ORACLE   // gpud2 (ours): plain C++ build, no CUDA
#define __host__
#define __device__
#else
#define CUDA_CHECK(call) do { \
    cudaError_t err = (call); \
    if (err != cudaSuccess) { \
        cerr << "CUDA error " << cudaGetErrorString(err) << " at line " << __LINE__ << "\n"; \
        exit(1); \
    } \
} while (0)
#endif

__host__ __device__ static inline uint64_t mix64(uint64_t x) {
    x ^= x >> 30; x *= 0xbf58476d1ce4e5b9ULL;
    x ^= x >> 27; x *= 0x94d049bb133111ebULL;
    return x ^ (x >> 31);
}
__host__ __device__ static inline uint64_t mix64_b(uint64_t x) {
    x ^= x >> 33; x *= 0xff51afd7ed558ccdULL;
    x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL;
    return x ^ (x >> 33);
}

static constexpr uint64_t BLOOM_BITS = 1ULL << 32; // 512 MB!
static constexpr uint64_t BLOOM_MASK = BLOOM_BITS - 1ULL;
static constexpr size_t BLOOM_WORDS = (size_t)(BLOOM_BITS >> 5);
static constexpr int MAX_HITS = 4096;
static constexpr int MAX_SHIFTS = 16;
static constexpr int MAX_HITS_H = 1024;   // gpud2 (ours): own hit buffer of the Horner shape

#ifndef GPUD2_CPU_ORACLE
__device__ static inline void bloom_set(uint32_t* __restrict__ bm, uint64_t v) {
    uint64_t h1 = mix64(v), h2 = mix64_b(v);
    uint64_t b0 = h1 & BLOOM_MASK, b1 = (h1 >> 32) & BLOOM_MASK;
    uint64_t b2 = h2 & BLOOM_MASK, b3 = (h2 >> 32) & BLOOM_MASK;
    atomicOr(&bm[b0 >> 5], 1U << (b0 & 31));
    atomicOr(&bm[b1 >> 5], 1U << (b1 & 31));
    atomicOr(&bm[b2 >> 5], 1U << (b2 & 31));
    atomicOr(&bm[b3 >> 5], 1U << (b3 & 31));
}

__device__ static inline bool bloom_has(const uint32_t* __restrict__ bm, uint64_t v) {
    uint64_t h1 = mix64(v);
    uint64_t b0 = h1 & BLOOM_MASK;
    if (!(bm[b0 >> 5] & (1U << (b0 & 31)))) return false;
    uint64_t b1 = (h1 >> 32) & BLOOM_MASK;
    if (!(bm[b1 >> 5] & (1U << (b1 & 31)))) return false;
    uint64_t h2 = mix64_b(v);
    uint64_t b2 = h2 & BLOOM_MASK;
    if (!(bm[b2 >> 5] & (1U << (b2 & 31)))) return false;
    uint64_t b3 = (h2 >> 32) & BLOOM_MASK;
    return (bm[b3 >> 5] & (1U << (b3 & 31))) != 0;
}
#endif

struct Hit {
    int32_t kind; // 0: A*B+-R, 1: d1+-d2=X, 2: d1*d2=X, 3: d1*k+-R=X, 4: d1+-d2=|X+-s| (shifted 6-op!), 5: Horner (gpud2, ours)
    int32_t sidx; // shift index into shifts[] for kind==4
    uint64_t a, b, r;
};

#ifndef GPUD2_CPU_ORACLE
__device__ static inline void push_hit(Hit* hits, int* cnt, int kind, int sidx, uint64_t a, uint64_t b, uint64_t r) {
    if (*cnt >= MAX_HITS) return;
    int p = atomicAdd(cnt, 1);
    if (p < MAX_HITS) hits[p] = {kind, sidx, a, b, r};
}

__device__ static inline int lb_dev(const uint64_t* __restrict__ a, int n, uint64_t x) {
    int lo = 0, hi = n;
    while (lo < hi) { int m = (lo + hi) >> 1; if (a[m] < x) lo = m + 1; else hi = m; }
    return lo;
}

__global__ void k_ins(uint32_t* __restrict__ bm, const uint64_t* __restrict__ arr, int n) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i < n) bloom_set(bm, arr[i]);
}

__global__ void k_d2_bloom(uint32_t* __restrict__ bm, const uint64_t* __restrict__ s1, int nS1, const uint64_t* __restrict__ K, int nK, uint64_t L) {
    uint64_t idx = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    uint64_t tot = (uint64_t)nS1 * (uint64_t)nK;
    if (idx >= tot) return;
    int i = (int)(idx / nK), j = (int)(idx - (uint64_t)i * nK);
    uint64_t u = s1[i], k = K[j];
    if (k <= L - u) bloom_set(bm, u + k);
    if (u > k) { bloom_set(bm, u - k); if (k > 1ULL && (u % k) == 0ULL) bloom_set(bm, u / k); }
    else if (k > u) { bloom_set(bm, k - u); if (u > 1ULL && (k % u) == 0ULL) bloom_set(bm, k / u); }
    if (u > 1ULL && k > 1ULL && k <= L / u) bloom_set(bm, u * k);
}

__global__ void k_probe_abr(
    const uint32_t* __restrict__ bm, const uint64_t* __restrict__ all, int nAll,
    uint64_t X, uint64_t L, Hit* __restrict__ hits, int* __restrict__ hcnt
) {
    int bi = blockIdx.x * blockDim.x + threadIdx.x;
    if (bi >= nAll || *hcnt >= MAX_HITS) return;
    uint64_t B = all[bi];
    if (B < 2ULL || B > X) return;
    int c = lb_dev(all, nAll, X / B);
    for (int d = -3; d <= 3; d++) {
        int ix = c + d; if (ix < 0 || ix >= nAll) continue;
        uint64_t A = all[ix]; if (A < 2ULL || A > L / B) continue;
        uint64_t P = A * B;
        if (P == X) { push_hit(hits, hcnt, 0, 0, A, B, 0ULL); continue; }
        uint64_t R = P > X ? P - X : X - P;
        if (R != X && bloom_has(bm, R)) push_hit(hits, hcnt, 0, 0, A, B, R);
    }
}

__global__ void k_probe_d2(
    const uint32_t* __restrict__ bm,
    const uint64_t* __restrict__ s1, int nS1,
    const uint64_t* __restrict__ K, int nK,
    uint64_t X, const uint64_t* __restrict__ shifts, int nSh,
    uint64_t L, bool do6op,
    Hit* __restrict__ hits, int* __restrict__ hcnt
) {
    __shared__ uint64_t sK[512];
    __shared__ uint64_t sG[MAX_SHIFTS];
    for (int i = threadIdx.x; i < nK; i += blockDim.x) sK[i] = K[i];
    if (threadIdx.x < nSh) sG[threadIdx.x] = shifts[threadIdx.x];
    __syncthreads();

    uint64_t idx = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    uint64_t tot = (uint64_t)nS1 * (uint64_t)nK;
    if (idx >= tot || *hcnt >= MAX_HITS) return;
    int i = (int)(idx / nK), j = (int)(idx - (uint64_t)i * nK);
    uint64_t u = s1[i], k = sK[j];

    uint64_t ds[4]; int nd = 0;
    if (k <= L - u) ds[nd++] = u + k;
    if (u > k) { ds[nd++] = u - k; if (k > 1ULL && (u % k) == 0ULL) ds[nd++] = u / k; }
    else if (k > u) { ds[nd++] = k - u; if (u > 1ULL && (k % u) == 0ULL) ds[nd++] = k / u; }
    if (u > 1ULL && k > 1ULL && k <= L / u) ds[nd++] = u * k;

    for (int m = 0; m < nd; m++) {
        uint64_t d1 = ds[m];
        if (d1 == X) continue;
        // 5-op: d1 +- d2 = X
        if (d1 < X) {
            uint64_t d2 = X - d1;
            if (d2 >= d1 && bloom_has(bm, d2)) push_hit(hits, hcnt, 1, 0, d1, d2, 0ULL);
        } else {
            uint64_t d2 = d1 - X;
            if (bloom_has(bm, d2)) push_hit(hits, hcnt, 1, 0, d1, d2, 1ULL);
        }
        // 5-op: d1 * d2 = X
        if (d1 > 1ULL && d1 < X && (X % d1) == 0ULL) {
            uint64_t d2 = X / d1;
            if (d2 >= d1 && bloom_has(bm, d2)) push_hit(hits, hcnt, 2, 0, d1, d2, 0ULL);
        }
        if (do6op) {
            // 6-op: d1 * kv +- R = X
            if (d1 > 1ULL && d1 <= X) {
                uint64_t q = X / d1;
                int lo = 0, hi = nK;
                while (lo < hi) { int mid = (lo + hi) >> 1; if (sK[mid] < q) lo = mid + 1; else hi = mid; }
                for (int d = -1; d <= 0; d++) {
                    int ix = lo + d; if (ix < 0 || ix >= nK) continue;
                    uint64_t kv = sK[ix]; if (kv < 2ULL || kv > L / d1) continue;
                    uint64_t P = d1 * kv;
                    if (P == X) { push_hit(hits, hcnt, 3, 0, d1, kv, 0ULL); continue; }
                    uint64_t R = P > X ? P - X : X - P;
                    if (R != X && bloom_has(bm, R)) push_hit(hits, hcnt, 3, 0, d1, kv, R);
                }
            }
            // 6-op: shifted G = |X +- k_near| = d1 +- d2 (nSh <= 16!)
            for (int si = 0; si < nSh; si++) {
                uint64_t G = sG[si];
                if (d1 == G) continue;
                if (d1 < G) {
                    uint64_t d2 = G - d1;
                    if (d2 >= d1 && bloom_has(bm, d2)) push_hit(hits, hcnt, 4, si, d1, d2, 0ULL);
                } else {
                    uint64_t d2 = d1 - G;
                    if (bloom_has(bm, d2)) push_hit(hits, hcnt, 4, si, d1, d2, 1ULL);
                }
            }
        }
    }
}
#endif

// ============================================================
// gpud2 (ours): Horner-chain shape X = ((z op b) op a), a and b in K, z in the Bloom filter (K, S1 or D2(K)).
// New values: y, z and (when z is in D2) z's S1 parent, so at most 3; every hit is rebuilt and checked exactly on the CPU.
// Thread t takes a = K[t / nK], b = K[t % nK]; y runs over inv(X, a), z over inv(y, b). Shared by the kernel and the
// CPU stand-in, so both compute the same hits.
// ============================================================
__host__ __device__ static inline bool bloom_has_m(const uint32_t* bm, uint64_t mask, uint64_t v) {   // bloom_has with a mask
    uint64_t h1 = mix64(v);
    uint64_t b0 = h1 & mask;
    if (!(bm[b0 >> 5] & (1U << (b0 & 31)))) return false;
    uint64_t b1 = (h1 >> 32) & mask;
    if (!(bm[b1 >> 5] & (1U << (b1 & 31)))) return false;
    uint64_t h2 = mix64_b(v);
    uint64_t b2 = h2 & mask;
    if (!(bm[b2 >> 5] & (1U << (b2 & 31)))) return false;
    uint64_t b3 = (h2 >> 32) & mask;
    return (bm[b3 >> 5] & (1U << (b3 & 31))) != 0;
}
__host__ __device__ static inline int inv6(uint64_t x, uint64_t a, uint64_t L, uint64_t* w) {   // every w with x = w op a or a op w (x, a >= 1)
    int n = 0;
    if (x > a) w[n++] = x - a; else if (a > x) w[n++] = a - x;
    if (x <= L - a) w[n++] = x + a;
    if (a > 1ULL) { if (x % a == 0ULL) w[n++] = x / a; if (a > x && a % x == 0ULL) w[n++] = a / x; if (x <= L / a) w[n++] = x * a; }
    return n;
}
__host__ __device__ static inline int horner_body(const uint32_t* bm, uint64_t mask, const uint64_t* K, int nK, uint64_t X, uint64_t L,
                                                  uint64_t t, uint64_t* zs, uint64_t* ys) {   // up to 36 (z, y) pairs
    uint64_t a = K[t / (uint64_t)nK], b = K[t % (uint64_t)nK], yv[6], zv[6]; int n = 0;
    int ny = inv6(X, a, L, yv);
    for (int p = 0; p < ny; p++) {
        uint64_t y = yv[p]; if (y == X || y < 1ULL || y > L) continue;
        int nz = inv6(y, b, L, zv);
        for (int q = 0; q < nz; q++) {
            uint64_t z = zv[q]; if (z == X || z == y || z < 1ULL || z > L) continue;
            if (bloom_has_m(bm, mask, z)) { zs[n] = z; ys[n] = y; n++; }
        }
    }
    return n;
}
#ifndef GPUD2_CPU_ORACLE
__global__ void k_probe_horner(const uint32_t* __restrict__ bm, const uint64_t* __restrict__ K, int nK, uint64_t X, uint64_t L,
                               Hit* __restrict__ hits, int* __restrict__ hcnt) {
    uint64_t t = (uint64_t)blockIdx.x * blockDim.x + threadIdx.x;
    if (t >= (uint64_t)nK * (uint64_t)nK || *hcnt >= MAX_HITS_H) return;
    uint64_t zs[36], ys[36];
    int n = horner_body(bm, BLOOM_MASK, K, nK, X, L, t, zs, ys);
    for (int q = 0; q < n; q++) {
        int p = atomicAdd(hcnt, 1);
        if (p >= MAX_HITS_H) return;
        hits[p] = {5, 0, zs[q], ys[q], 0ULL};
    }
}
#endif

// ============================================================
// CPU FlatSet64 + S1Index + Shared Mutex-Protected GpuOracle
// ============================================================
struct FlatSet64 {
    vector<u64> tab; u64 mask = 0;
    void init(size_t want) { size_t sz = 256; while (sz < want * 2 + 64) sz <<= 1; tab.assign(sz, 0ULL); mask = sz - 1; }
    inline bool insert(u64 k) { if (!k) return false; size_t p = mix64(k) & mask; while (true) { u64 c = tab[p]; if (!c) { tab[p] = k; return true; } if (c == k) return false; p = (p + 1) & mask; } }
    inline bool has(u64 k) const { if (!k) return false; size_t p = mix64(k) & mask; while (true) { u64 c = tab[p]; if (!c) return false; if (c == k) return true; p = (p + 1) & mask; } }
};

struct S1Index {
    u64 L = 0; vector<u64> K, s1, all; FlatSet64 kset, s1set;
    void build(const vector<u64>& Kin, u64 lim) {
        L = lim; K = Kin; sort(K.begin(), K.end()); K.erase(unique(K.begin(), K.end()), K.end());
        kset.init(K.size() + 16); for (u64 v : K) kset.insert(v);
        size_t est = K.size() * K.size() * 2 + 128; s1set.init(est); s1.clear(); s1.reserve(est);
        auto push = [&](u64 v) { if (v < 1ULL || v > L || kset.has(v)) return; if (s1set.insert(v)) s1.push_back(v); };
        if (!K.empty()) push(1ULL);
        for (size_t i = 0; i < K.size(); i++) {
            u64 a = K[i], la = (a > 1ULL) ? (L / a) : 0ULL;
            for (size_t j = i; j < K.size(); j++) {
                u64 b = K[j];
                if (b <= L - a) push(a + b);
                if (b > a) { push(b - a); if (a > 1ULL && (b % a) == 0ULL) push(b / a); }
                if (a > 1ULL && b > 1ULL && b <= la) push(a * b);
            }
        }
        sort(s1.begin(), s1.end());
        all.clear(); all.reserve(K.size() + s1.size());
        merge(K.begin(), K.end(), s1.begin(), s1.end(), back_inserter(all));
    }
    inline bool inK(u64 v) const { return kset.has(v); }
    inline bool inAll(u64 v) const { return kset.has(v) || s1set.has(v); }
    inline u64 findD2(u64 X) const {
        if (X < 1ULL || X > L) return 0ULL;
        for (u64 k : K) {
            if (X > k && s1set.has(X - k)) return X - k;
            if (k > X && s1set.has(k - X)) return k - X;
            if (X <= L - k && s1set.has(X + k)) return X + k;
            if (k > 1ULL) {
                if ((X % k) == 0ULL && s1set.has(X / k)) return X / k;
                if (k > X && (k % X) == 0ULL && s1set.has(k / X)) return k / X;
                if (X <= L / k && s1set.has(X * k)) return X * k;
            }
        }
        return 0ULL;
    }
};

#ifndef GPUD2_CPU_ORACLE
struct GpuOracle {
    mutex mtx;
    uint32_t* d_bloom = nullptr;
    uint64_t *d_K = nullptr, *d_S1 = nullptr, *d_all = nullptr, *d_sh = nullptr;
    Hit* d_hits = nullptr; int* d_hcnt = nullptr;
    size_t capS1 = 0;
    bool horner = false; string dev; double qTime = 0; long long qN = 0;   // gpud2 (ours)
    Hit* d_hits_h = nullptr; int* d_hcnt_h = nullptr;                      // gpud2 (ours): Horner hits

    void init() {
        cudaDeviceProp pr; CUDA_CHECK(cudaGetDeviceProperties(&pr, 0));   // gpud2 (ours): name for the log
        dev = string(pr.name) + " cc" + to_string(pr.major) + "." + to_string(pr.minor);
        for (char& c : dev) if (c == ' ') c = '_';
        CUDA_CHECK(cudaMalloc(&d_hits_h, MAX_HITS_H * sizeof(Hit)));
        CUDA_CHECK(cudaMalloc(&d_hcnt_h, sizeof(int)));
        CUDA_CHECK(cudaMalloc(&d_bloom, BLOOM_WORDS * sizeof(uint32_t)));
        CUDA_CHECK(cudaMalloc(&d_K, 512 * sizeof(uint64_t)));
        capS1 = 262144;
        CUDA_CHECK(cudaMalloc(&d_S1, capS1 * sizeof(uint64_t)));
        CUDA_CHECK(cudaMalloc(&d_all, (capS1 + 512) * sizeof(uint64_t)));
        CUDA_CHECK(cudaMalloc(&d_sh, MAX_SHIFTS * sizeof(uint64_t)));
        CUDA_CHECK(cudaMalloc(&d_hits, MAX_HITS * sizeof(Hit)));
        CUDA_CHECK(cudaMalloc(&d_hcnt, sizeof(int)));
    }
    vector<Hit> query(const S1Index& idx, u64 X, const vector<u64>& shifts, bool do6op) {
        lock_guard<mutex> lk(mtx);
        double tq = now();   // gpud2 (ours)
        int nK = (int)idx.K.size(), nS1 = (int)idx.s1.size(), nAll = (int)idx.all.size(), nSh = min((int)shifts.size(), MAX_SHIFTS);
        if ((size_t)nS1 + 16 > capS1) {
            capS1 = (size_t)nS1 * 2 + 64;
            CUDA_CHECK(cudaFree(d_S1)); CUDA_CHECK(cudaFree(d_all));
            CUDA_CHECK(cudaMalloc(&d_S1, capS1 * sizeof(uint64_t)));
            CUDA_CHECK(cudaMalloc(&d_all, (capS1 + 512) * sizeof(uint64_t)));
        }
        CUDA_CHECK(cudaMemset(d_bloom, 0, BLOOM_WORDS * sizeof(uint32_t)));
        CUDA_CHECK(cudaMemset(d_hcnt, 0, sizeof(int)));
        CUDA_CHECK(cudaMemcpy(d_K, idx.K.data(), nK * sizeof(uint64_t), cudaMemcpyHostToDevice));
        CUDA_CHECK(cudaMemcpy(d_S1, idx.s1.data(), nS1 * sizeof(uint64_t), cudaMemcpyHostToDevice));
        CUDA_CHECK(cudaMemcpy(d_all, idx.all.data(), nAll * sizeof(uint64_t), cudaMemcpyHostToDevice));
        if (nSh > 0) CUDA_CHECK(cudaMemcpy(d_sh, shifts.data(), nSh * sizeof(uint64_t), cudaMemcpyHostToDevice));

        int blk = 256;
        if (nAll > 0) k_ins<<<(nAll + blk - 1) / blk, blk>>>(d_bloom, d_all, nAll);   // gpud2 (ours): no empty grids
        uint64_t tot = (uint64_t)nS1 * (uint64_t)nK;
        if (tot > 0) k_d2_bloom<<<(unsigned int)((tot + blk - 1) / blk), blk>>>(d_bloom, d_S1, nS1, d_K, nK, idx.L);
        if (nAll > 0) k_probe_abr<<<(nAll + blk - 1) / blk, blk>>>(d_bloom, d_all, nAll, X, idx.L, d_hits, d_hcnt);
        if (tot > 0) k_probe_d2<<<(unsigned int)((tot + blk - 1) / blk), blk>>>(d_bloom, d_S1, nS1, d_K, nK, X, d_sh, nSh, idx.L, do6op, d_hits, d_hcnt);
        uint64_t th = (uint64_t)nK * (uint64_t)nK;   // gpud2 (ours): Horner shape, own hit buffer
        if (horner && th > 0) {
            CUDA_CHECK(cudaMemset(d_hcnt_h, 0, sizeof(int)));
            k_probe_horner<<<(unsigned int)((th + blk - 1) / blk), blk>>>(d_bloom, d_K, nK, X, idx.L, d_hits_h, d_hcnt_h);
        }
        CUDA_CHECK(cudaGetLastError());   // gpud2 (ours): a failed launch is fatal and printed, never a silent empty answer

        int hc = 0; CUDA_CHECK(cudaMemcpy(&hc, d_hcnt, sizeof(int), cudaMemcpyDeviceToHost));
        hc = min(hc, MAX_HITS);
        vector<Hit> out(hc);
        if (hc > 0) CUDA_CHECK(cudaMemcpy(out.data(), d_hits, hc * sizeof(Hit), cudaMemcpyDeviceToHost));
        if (horner && th > 0) {   // gpud2 (ours)
            int hh = 0; CUDA_CHECK(cudaMemcpy(&hh, d_hcnt_h, sizeof(int), cudaMemcpyDeviceToHost));
            hh = min(hh, MAX_HITS_H);
            if (hh > 0) { out.resize(hc + hh); CUDA_CHECK(cudaMemcpy(out.data() + hc, d_hits_h, hh * sizeof(Hit), cudaMemcpyDeviceToHost)); }
        }
        qTime += now() - tq; qN++;   // gpud2 (ours)
        return out;
    }
    void destroy() {
        cudaFree(d_bloom); cudaFree(d_K); cudaFree(d_S1); cudaFree(d_all);
        cudaFree(d_sh); cudaFree(d_hits); cudaFree(d_hcnt);
        cudaFree(d_hits_h); cudaFree(d_hcnt_h);   // gpud2 (ours)
    }
};
#else
// gpud2 (ours): CPU stand-in for GpuOracle, for tests on machines without a GPU (-DGPUD2_CPU_ORACLE). Same hash functions
// (4 bits per value), same probe shapes and conditions as the four kernels above and the same Horner body, run one after
// another. Two differences keep one query near a second on one core: the filter has 2^28 bits instead of 2^32, and when
// |S1| x |K| exceeds cpuPairs, the D2 inserts and the d1 probes use a random subset of the S1 rows (with all of K).
struct GpuOracle {
    mutex mtx;
    bool horner = false; string dev = "cpu-oracle"; double qTime = 0; long long qN = 0;
    size_t cpuPairs = 1 << 20; Rng rng{0x6a09e667f3bcc909ULL};
    static constexpr uint64_t CB = 1ULL << 28, CM = CB - 1ULL;
    vector<uint32_t> bm;
    void init() { bm.assign((size_t)(CB >> 5), 0U); }
    void destroy() {}
    inline void set(uint64_t v) {
        uint64_t h1 = mix64(v), h2 = mix64_b(v);
        uint64_t b[4] = {h1 & CM, (h1 >> 32) & CM, h2 & CM, (h2 >> 32) & CM};
        for (uint64_t x : b) bm[x >> 5] |= 1U << (x & 31);
    }
    inline bool has(uint64_t v) const { return bloom_has_m(bm.data(), CM, v); }
    vector<Hit> query(const S1Index& idx, u64 X, const vector<u64>& shifts, bool do6op) {
        lock_guard<mutex> lk(mtx);
        double tq = now();
        int nK = (int)idx.K.size(), nS1 = (int)idx.s1.size(), nAll = (int)idx.all.size(), nSh = min((int)shifts.size(), MAX_SHIFTS);
        const u64 L = idx.L; const u64* all = idx.all.data(); const u64* sK = idx.K.data(); const u64* sG = shifts.data();
        std::fill(bm.begin(), bm.end(), 0U);
        vector<Hit> hits;
        auto push_hit = [&](int kind, int sidx, uint64_t a, uint64_t b, uint64_t r) { if ((int)hits.size() < MAX_HITS) hits.push_back({kind, sidx, a, b, r}); };
        vector<int> rows(nS1); for (int i = 0; i < nS1; i++) rows[i] = i;
        if (nK > 0 && (size_t)nS1 * (size_t)nK > cpuPairs) {
            size_t m = max<size_t>(1, cpuPairs / (size_t)nK);
            for (size_t i = 0; i < m; i++) swap(rows[i], rows[i + rng(rows.size() - i)]);
            rows.resize(m); sort(rows.begin(), rows.end());
        }
        for (int i = 0; i < nAll; i++) set(all[i]);                                   // k_ins
        for (int i : rows) { uint64_t u = idx.s1[i];                                  // k_d2_bloom
            for (int j = 0; j < nK; j++) { uint64_t k = sK[j];
                if (k <= L - u) set(u + k);
                if (u > k) { set(u - k); if (k > 1ULL && (u % k) == 0ULL) set(u / k); }
                else if (k > u) { set(k - u); if (u > 1ULL && (k % u) == 0ULL) set(k / u); }
                if (u > 1ULL && k > 1ULL && k <= L / u) set(u * k); } }
        for (int bi = 0; bi < nAll && (int)hits.size() < MAX_HITS; bi++) {            // k_probe_abr
            uint64_t B = all[bi];
            if (B < 2ULL || B > X) continue;
            int c = (int)(lower_bound(all, all + nAll, X / B) - all);
            for (int d = -3; d <= 3; d++) {
                int ix = c + d; if (ix < 0 || ix >= nAll) continue;
                uint64_t A = all[ix]; if (A < 2ULL || A > L / B) continue;
                uint64_t P = A * B;
                if (P == X) { push_hit(0, 0, A, B, 0ULL); continue; }
                uint64_t R = P > X ? P - X : X - P;
                if (R != X && has(R)) push_hit(0, 0, A, B, R);
            } }
        for (int i : rows) { if ((int)hits.size() >= MAX_HITS) break; uint64_t u = idx.s1[i];   // k_probe_d2
            for (int j = 0; j < nK; j++) { uint64_t k = sK[j];
                uint64_t ds[4]; int nd = 0;
                if (k <= L - u) ds[nd++] = u + k;
                if (u > k) { ds[nd++] = u - k; if (k > 1ULL && (u % k) == 0ULL) ds[nd++] = u / k; }
                else if (k > u) { ds[nd++] = k - u; if (u > 1ULL && (k % u) == 0ULL) ds[nd++] = k / u; }
                if (u > 1ULL && k > 1ULL && k <= L / u) ds[nd++] = u * k;
                for (int m = 0; m < nd; m++) {
                    uint64_t d1 = ds[m];
                    if (d1 == X) continue;
                    if (d1 < X) { uint64_t d2 = X - d1; if (d2 >= d1 && has(d2)) push_hit(1, 0, d1, d2, 0ULL); }
                    else { uint64_t d2 = d1 - X; if (has(d2)) push_hit(1, 0, d1, d2, 1ULL); }
                    if (d1 > 1ULL && d1 < X && (X % d1) == 0ULL) { uint64_t d2 = X / d1; if (d2 >= d1 && has(d2)) push_hit(2, 0, d1, d2, 0ULL); }
                    if (do6op) {
                        if (d1 > 1ULL && d1 <= X) {
                            uint64_t q = X / d1;
                            int lo = 0, hi = nK;
                            while (lo < hi) { int mid = (lo + hi) >> 1; if (sK[mid] < q) lo = mid + 1; else hi = mid; }
                            for (int d = -1; d <= 0; d++) {
                                int ix = lo + d; if (ix < 0 || ix >= nK) continue;
                                uint64_t kv = sK[ix]; if (kv < 2ULL || kv > L / d1) continue;
                                uint64_t P = d1 * kv;
                                if (P == X) { push_hit(3, 0, d1, kv, 0ULL); continue; }
                                uint64_t R = P > X ? P - X : X - P;
                                if (R != X && has(R)) push_hit(3, 0, d1, kv, R);
                            }
                        }
                        for (int si = 0; si < nSh; si++) {
                            uint64_t G = sG[si];
                            if (d1 == G) continue;
                            if (d1 < G) { uint64_t d2 = G - d1; if (d2 >= d1 && has(d2)) push_hit(4, si, d1, d2, 0ULL); }
                            else { uint64_t d2 = d1 - G; if (has(d2)) push_hit(4, si, d1, d2, 1ULL); }
                        }
                    }
                } } }
        if (horner) {   // same body as k_probe_horner, own cap
            vector<Hit> hh; vector<uint64_t> Kc(idx.K.begin(), idx.K.end()); uint64_t zs[36], ys[36], th = (uint64_t)nK * (uint64_t)nK;
            for (uint64_t t = 0; t < th && (int)hh.size() < MAX_HITS_H; t++) {
                int n = horner_body(bm.data(), CM, Kc.data(), nK, X, L, t, zs, ys);
                for (int q = 0; q < n && (int)hh.size() < MAX_HITS_H; q++) hh.push_back({5, 0, zs[q], ys[q], 0ULL});
            }
            hits.insert(hits.end(), hh.begin(), hh.end());
        }
        qTime += now() - tq; qN++;
        return hits;
    }
};
#endif

#include "gpudeep_oracle.hpp"   // gpudeep (ours)
static DeepOracle* g_deep = nullptr; static int g_deepC = 0, g_deepMinF = 4, g_deepLat = 0; static bool g_d2 = true;   // gpudeep (ours)
static int g_forceX = -1, g_lastF = 0;   // gpudeep (ours): --scan rebuilds this slot instead of a sampled target

// Perform ONE GPU Full-D2 5/6-op lateral/improving rebuild move directly on a live Engine E!
// Returns: 0 = no move, 1 = accepted lateral/uphill, 2 = strict drop!
static int gpuRebuildMove(Engine& E, GpuOracle& gpu, int slack, int* kindOut = nullptr) {   // gpud2 (ours): kindOut = shape of the applied rebuild
    // Pick a high-f target or non-start node with exclusive removable ancestors f >= 3!
    vector<int> cands;
    for (int i = 0; i < E.nal; i++) {
        int s = E.al[i];
        if (!E.fre(s) && E.isT[s]) cands.push_back(s);
    }
    if (cands.empty()) return 0;
    // Sample up to 6 targets and pick the one with largest f!
    int bestX = -1, bestF = 0;
    vector<int> bestRm;
    for (int tr = 0; tr < 6; tr++) {
        int x = g_forceX >= 0 ? g_forceX : cands[E.rng(cands.size())];   // gpudeep (ours): forced target in --scan
        vector<int> Rm; vector<pair<int, int>> undo; vector<int> qu;
        E.freeX = x;
        auto pushT = [&](int t) { if (t < 0) return; int m[3] = {E.ta[t], E.tb[t], E.tc[t]}; for (int y : m) if (y != x) qu.push_back(y); };
        pushT(E.sup[x]);
        while (!qu.empty() && Rm.size() < 9) {
            int j = E.rng(qu.size()), r = qu[j]; qu[j] = qu.back(); qu.pop_back();
            if (E.gone[r] || !E.removable(r)) continue;
            if (E.tryRemove(r)) {
                for (auto& [y, t] : E.ns) { undo.push_back({y, E.sup[y]}); pushT(E.sup[y]); E.sup[y] = t; }
                pushT(E.sup[r]); E.gone[r] = E.lost[r] = true; Rm.push_back(r);
            }
        }
        for (size_t i = undo.size(); i-- > 0;) E.sup[undo[i].first] = undo[i].second;
        for (int r : Rm) E.gone[r] = E.lost[r] = false;
        E.freeX = -1;
        if ((int)Rm.size() > bestF) { bestF = (int)Rm.size(); bestX = x; bestRm = move(Rm); }
    }
    g_lastF = bestF;   // gpudeep (ours)
    if (bestX < 0 || bestF < 3) return 0;

    // Re-mark bestRm to compute exact K = values derivable without bestX and bestRm
    int x = bestX; u64 X = E.val[x];
    vector<u64> oldRmVals;
    unordered_set<u64> rmSet;
    for (int r : bestRm) { E.gone[r] = true; oldRmVals.push_back(E.val[r]); rmSet.insert(E.val[r]); }
    memcpy(E.rem_, E.tx, sizeof(int16_t) * E.tHigh);
    memset(E.tk, 0, E.tHigh); memset(E.vis, 0, sizeof E.vis);
    int qh = 0, qt = 0;
    for (int s : E.startSlots) { E.vis[s] = true; E.que[qt++] = s; }
    if (E.one >= 0 && !E.vis[E.one] && !E.gone[E.one] && E.one != x) { E.vis[E.one] = true; E.que[qt++] = E.one; }
    while (qh < qt) {
        int v = E.que[qh++];
        for (int t : E.inc[v]) {
            int th;
            if (E.ta[t] == E.tb[t]) { if (E.ta[t] != v) continue; th = E.tc[t]; }
            else { E.rem_[t] ^= v; if (++E.tk[t] != 2) continue; th = E.rem_[t]; }
            if (!E.vis[th] && th != x && !E.gone[th]) { E.vis[th] = true; E.que[qt++] = th; }
        }
    }
    vector<u64> K; K.reserve(qt);
    for (int i = 0; i < qt; i++) K.push_back(E.val[E.que[i]]);
    for (int r : bestRm) E.gone[r] = false;
    if (K.size() > 512) return 0;   // gpud2 (ours): d_K and the kernel's shared sK hold 512 values

    S1Index idx; idx.build(K, E.L);
    // Top-12 closest K values to X for 6-op shifted G = |X - k| = d1 +- d2
    vector<u64> shifts;
    auto it = lower_bound(idx.K.begin(), idx.K.end(), X);
    vector<pair<u64, u64>> nearK;
    for (int d = -8; d <= 7; d++) {
        ll ix = (ll)(it - idx.K.begin()) + d;
        if (ix >= 0 && ix < (ll)idx.K.size() && idx.K[ix] != X) {
            u64 g = idx.K[ix] > X ? idx.K[ix] - X : X - idx.K[ix];
            if (g >= 2ULL && g < X) nearK.push_back({g, idx.K[ix]});
        }
    }
    sort(nearK.begin(), nearK.end());
    for (size_t i = 0; i < nearK.size() && shifts.size() < 12; i++) shifts.push_back(nearK[i].first);

    int lim = bestF + slack; // max NEW intermediates allowed (excluding X)
    bool do6op = (lim >= 5);
    vector<Hit> ghits; if (g_d2) ghits = gpu.query(idx, X, shifts, do6op);   // gpudeep (ours): --d2 0 skips the gpud2 oracle

    // Reconstruct exact replacements (prefer STRICTLY SHORTER, else genuinely NEW equal-cost / +slack!)
    vector<u64> bestNew;
    int bestCost = lim + 1;
    int ties = 0;
    int curKind = -1, bestKind = -1;   // gpud2 (ours)

    auto offer = [&](vector<u64> raw) {
        vector<u64> clean;
        int newNotOld = 0;
        for (u64 v : raw) {
            if (v < 1ULL || v > E.L || v == X || idx.inK(v)) continue;
            int sl = E.look(v);
            if (sl >= 0 && !rmSet.count(v)) return; // must not depend on non-K surviving nodes (no cycles!)
            if (find(clean.begin(), clean.end(), v) == clean.end()) {
                clean.push_back(v);
                if (!rmSet.count(v)) newNotOld++;
            }
        }
        int c = (int)clean.size();
        if (c > lim || c > bestCost) return;
        if (c >= bestF && newNotOld == 0) return; // identical to old way!
        if (c < bestCost) { bestCost = c; ties = 1; bestNew = move(clean); bestKind = curKind; }
        else if (E.rng(++ties) == 0) { bestNew = move(clean); bestKind = curKind; }
    };

    for (const auto& h : ghits) {
        curKind = h.kind;   // gpud2 (ours)
        if (h.kind == 0) {
            u64 A = h.a, B = h.b, R = h.r, P = A * B;
            if (R == 0ULL) offer({A, B});
            else if (idx.inAll(R)) offer({A, B, R, P});
            else { u64 u = idx.findD2(R); if (u) offer({A, B, u, R, P}); }
        } else if (h.kind == 1 || h.kind == 2) {
            u64 d1 = h.a, d2 = h.b;
            u64 u1 = idx.inAll(d1) ? 0ULL : idx.findD2(d1); if (!idx.inAll(d1) && !u1) continue;
            u64 u2 = idx.inAll(d2) ? 0ULL : idx.findD2(d2); if (!idx.inAll(d2) && !u2) continue;
            vector<u64> nv; if (u1) nv.push_back(u1); nv.push_back(d1); if (u2) nv.push_back(u2); nv.push_back(d2);
            offer(move(nv));
        } else if (h.kind == 3) {
            u64 d1 = h.a, kv = h.b, R = h.r;
            u64 u1 = idx.inAll(d1) ? 0ULL : idx.findD2(d1); if (!idx.inAll(d1) && !u1) continue;
            u64 P = d1 * kv;
            if (R == 0ULL) { vector<u64> nv; if (u1) nv.push_back(u1); nv.push_back(d1); offer(move(nv)); }
            else {
                u64 u2 = idx.inAll(R) ? 0ULL : idx.findD2(R); if (!idx.inAll(R) && !u2) continue;
                vector<u64> nv; if (u1) nv.push_back(u1); nv.push_back(d1); if (u2) nv.push_back(u2); nv.push_back(R); nv.push_back(P);
                offer(move(nv));
            }
        } else if (h.kind == 4) {
            u64 G = shifts[h.sidx], d1 = h.a, d2 = h.b;
            u64 u1 = idx.inAll(d1) ? 0ULL : idx.findD2(d1); if (!idx.inAll(d1) && !u1) continue;
            u64 u2 = idx.inAll(d2) ? 0ULL : idx.findD2(d2); if (!idx.inAll(d2) && !u2) continue;
            vector<u64> nv; if (u1) nv.push_back(u1); nv.push_back(d1); if (u2) nv.push_back(u2); nv.push_back(d2); nv.push_back(G);
            offer(move(nv));
        } else if (h.kind == 5) {   // gpud2 (ours): Horner chain z -> y -> X; z in K, S1 or D2 (then with its S1 parent)
            u64 z = h.a, y = h.b;
            u64 u = idx.inAll(z) ? 0ULL : idx.findD2(z); if (!idx.inAll(z) && !u) continue;
            vector<u64> nv; if (u) nv.push_back(u); nv.push_back(z); nv.push_back(y);
            offer(move(nv));
        }
    }

    // gpudeep (ours): the deep oracle when the gpud2 shapes gave no strict gain; its chains go through the same offer()
    // --deeplat 0 (default): strict gains only, c = f instructions incl. X (the walk's lateral steps stay with gpud2 and
    // the CPU anneal); --deeplat 1: also lateral and +slack chains, c = lim + 1
    if (g_deep && g_deepC > 0 && bestF >= g_deepMinF && (g_deepLat ? (bestCost > lim || bestCost >= bestF) : bestCost >= bestF)) {
        int cd = min(g_deepC, g_deepLat ? lim + 1 : bestF);
        auto chains = g_deep->query(K, E.L, X, cd, E.rng);
        for (auto& ch : chains) { curKind = 6; offer(ch); }
    }
    if (bestCost > lim) return 0;

    // Apply cleanly via full loadSet of (curSet \ bestRm) U bestNew, verify closureOK + pruneAll!
    vector<u64> prevSet = E.curSet();
    int prevCost = E.cost();
    vector<u64> nextSet;
    for (u64 v : prevSet) if (!rmSet.count(v)) nextSet.push_back(v);
    for (u64 v : bestNew) if (find(nextSet.begin(), nextSet.end(), v) == nextSet.end()) nextSet.push_back(v);
    if ((int)nextSet.size() + E.nStart > MV - 8 || E.nTri + 2048 > MT) return 0;   // gpud2 (ours): slot / triple tables

    E.loadSet(nextSet);
    if (!E.closureOK(-1)) { E.loadSet(prevSet); return 0; }
    E.pruneAll(-1);
    int newCost = E.cost();
    if (newCost > prevCost + slack) { E.loadSet(prevSet); return 0; }
    E.onState();
    if (kindOut) *kindOut = bestKind;   // gpud2 (ours)
    return (newCost < prevCost) ? 2 : 1;
}

static double jaccard(vector<u64> a, vector<u64> b) {
    sort(a.begin(), a.end()); sort(b.begin(), b.end());
    size_t i = 0, j = 0, inter = 0;
    while (i < a.size() && j < b.size()) { if (a[i] == b[j]) { inter++; i++; j++; } else if (a[i] < b[j]) i++; else j++; }
    size_t uni = a.size() + b.size() - inter;
    return uni ? (double)inter / (double)uni : 1.0;
}

// gpud2 (ours): exact replay of a program under the competition rules (as src/validate.py and the runner's referee), with
// at most min(regs, 48) registers. Returns nullptr when the program is valid, else the reason.
static const char* checkProgram(const Puzzle& p, const vector<array<int, 4>>& prog) {
    typedef unsigned __int128 u128;
    int R = min(p.regs, 48);
    if (prog.size() > 4096) return "too long";
    if ((int)p.start.size() > R) return "starts";
    vector<u128> reg(R, 0); vector<char> def(R, 0);
    for (size_t i = 0; i < p.start.size(); i++) { reg[i] = p.start[i]; def[i] = 1; }
    set<u64> need(p.targets.begin(), p.targets.end());
    for (u64 s : p.start) need.erase(s);
    for (auto& x : prog) {
        int op = x[0], i = x[1], j = x[2], d = x[3];
        if (i < 0 || j < 0 || d < 0 || i >= R || j >= R || d >= R) return "register";
        if (!def[i] || !def[j]) return "undefined";
        u128 a = reg[i], b = reg[j], v;
        if (op == '+') v = a + b;
        else if (op == '-') { if (a <= b) return "subtraction"; v = a - b; }
        else if (op == '*') v = a * b;
        else if (op == '/') { if (b == 0 || a % b != 0) return "division"; v = a / b; }
        else return "op";
        if (v < 1 || v > (u128)p.L) return "limit";
        reg[d] = v; def[d] = 1; need.erase((u64)v);
    }
    return need.empty() ? nullptr : "targets";
}

// gpud2 (ours): one oracle query on a tiny set with known answers, K = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29}:
// X1 = (3 * 5) * 7 + (11 * 13) * 17 = 105 + 2431 = 2536 must give the d1 + d2 hit (105, 2431);
// X2 = ((3 * 5) * 7 + 19) * 23 = 2852 must give the Horner hit (z = 105, y = 124) when --horner 1.
static int selftest(GpuOracle& gpu) {
    vector<u64> K = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29};
    S1Index idx; idx.build(K, 1000000000000ULL);
    auto h1 = gpu.query(idx, 2536ULL, vector<u64>{}, true);
    bool ok1 = false, ok2 = !gpu.horner; size_t n2 = 0;
    for (auto& h : h1) if (h.kind == 1 && h.a == 105ULL && h.b == 2431ULL) ok1 = true;
    if (gpu.horner) {
        auto h2 = gpu.query(idx, 2852ULL, vector<u64>{}, true);
        for (auto& h : h2) if (h.kind == 5) { n2++; if (h.a == 105ULL && h.b == 124ULL) ok2 = true; }
    }
    cerr << "[GPUD2] selftest dev=" << gpu.dev << " hits=" << h1.size() << " (cap " << MAX_HITS << ") horner_hits=" << n2 << " (cap " << MAX_HITS_H << ")" << " d2=" << (ok1 ? "ok" : "FAIL")
         << " horner=" << (gpu.horner ? (ok2 ? "ok" : "FAIL") : "off") << " qms=" << fixed << setprecision(2)
         << (gpu.qN ? 1000.0 * gpu.qTime / gpu.qN : 0.0) << "\n";
    return ok1 && ok2 ? 0 : 1;
}

// gpudeep (ours): oracle-only test. Input lines "Q name c X L n k1 .. kn"; for each, the deep oracle searches X from
// K = {k} with at most c instructions (X's included); every returned chain is checked exactly (each new value and X
// derivable in some order from K + the chain with one op); prints the cheapest verified cost (-1 = none).
static bool chainOK(const vector<u64>& K, const vector<u64>& ch, u64 X, u64 L) {
    unordered_set<u64> have(K.begin(), K.end()); vector<u64> left(ch.begin(), ch.end()); left.push_back(X);
    auto der = [&](u64 v) { for (u64 a : have) { if (v > a && have.count(v - a)) return true; if (a > v && have.count(a - v)) return true;
                                               if (v <= L - a && have.count(v + a)) return true; if (a > 1 && v % a == 0 && have.count(v / a)) return true;
                                               if (a > 1 && v <= L / a && have.count(v * a)) return true; if (v > 1 && a % v == 0 && have.count(a / v)) return true; } return false; };
    bool prog = true;
    while (!left.empty() && prog) { prog = false; for (size_t i = 0; i < left.size(); i++) if (der(left[i])) { have.insert(left[i]); left[i] = left.back(); left.pop_back(); prog = true; break; } }
    return left.empty();
}
static int otest(const string& path, DeepOracle& D, u64 seed) {
    ifstream f(path); string tag; Rng rng{mix64(seed) | 1ULL}; int nq = 0, nok = 0;
    while (f >> tag) {
        if (tag != "Q") { string rest; getline(f, rest); continue; }
        string name; int c, n; u64 X, L; f >> name >> c >> X >> L >> n; vector<u64> K(n); for (auto& k : K) f >> k;
        D.st = DeepStats(); double t0 = now();
        auto chains = D.query(K, L, X, c, rng);
        int best = -1, nv = 0; vector<u64> bc;
        for (auto& ch : chains) { if (!chainOK(K, ch, X, L)) { nv++; continue; } int cost = (int)ch.size() + 1; if (best < 0 || cost < best) { best = cost; bc = ch; } }
        nq++; if (best >= 0 && best <= c) nok++;
        cout << "O " << name << " c=" << c << " best=" << best << " chains=" << chains.size() << " bad=" << nv << " hits=" << D.st.hits << " fp=" << D.st.fp
             << " nK=" << D.K.size() << " nF1=" << D.F1.size() << " ms=" << fixed << setprecision(1) << 1000.0 * (now() - t0)
             << " cov=" << setprecision(4) << D.st.cov << " lkeep=" << D.st.lkeep << " work=" << D.st.work;
        for (u64 v : bc) cout << " " << v;
        cout << "\n" << flush;
    }
    cerr << "[GPUDEEP] otest " << nok << "/" << nq << " found within c\n";
    return 0;
}
// gpudeep (ours): deep oracle self-test on a tiny pool with planted chains of cost 3, 5 and 6.
static int deepSelftest(DeepOracle& D) {
    vector<u64> K = {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37}; u64 L = 1000000000000000ULL; Rng rng{12345};
    struct T { u64 X; int c; } tests[] = {
        {(3ULL * 5) * 7 + (11ULL * 13), 3},                                  // (1,1)+: 105 + 143 = 248 -> cost 3 at most
        {((3ULL * 5) * 7 + 19) * 23 + ((11ULL * 13) * 17 - 29), 6},          // (2,2) under a K step... cost <= 6
        {(((2ULL * 3 + 5) * 7 + 11) * 13 + 17) * 19 + 23, 6},               // chain of 6
        {((37ULL * 31) * 29 + 23) * ((19ULL * 17) * 13 + 11) + 7, 7},        // (3,3) + 1 = 8 > 7: may not be found
    };
    int ok = 0, n = 0;
    for (auto& t : tests) {
        auto ch = D.query(K, L, t.X, t.c, rng); int best = -1;
        for (auto& c : ch) if (chainOK(K, c, t.X, L)) { int cost = (int)c.size() + 1; if (best < 0 || cost < best) best = cost; }
        bool pass = n == 3 ? true : (best >= 1 && best <= t.c);
        cerr << "[GPUDEEP] selftest X=" << t.X << " c=" << t.c << " best=" << best << (pass ? " ok" : " FAIL") << "\n";
        ok += pass; n++;
    }
    return ok == n ? 0 : 1;
}

int main(int argc, char** argv) {
    string inPath, outPath, vsetPath;   // gpud2 (ours): empty = stdin / stdout / no value-set file
    double tper = 35.0; int chains = 4; u64 baseSeed = 7777;   // gpud2 (ours): 4 chains by default (upstream 12)
    bool horner = false, selftestOnly = false; size_t cpuPairs = 1 << 20;   // gpud2 (ours)
    ll strongChk = 100000, strongOs = 1000000; double strongShare = 0.25;    // gpud2 (ours): regcheck budgets of our triwalk
    string otestPath; bool scan = false; u64 deepBudget = 0; uint32_t deepLevelCap = 0; int deepLb2 = 0;   // gpudeep (ours)
    for (int i = 1; i < argc; i++) {
        string a = argv[i];
        if (a == "--in") inPath = argv[++i];
        else if (a == "--out") outPath = argv[++i];
        else if (a == "--vset") vsetPath = argv[++i];
        else if (a == "--time") tper = atof(argv[++i]);
        else if (a == "--chains") chains = atoi(argv[++i]);
        else if (a == "--seed") baseSeed = atoll(argv[++i]);
        else if (a == "--horner") horner = atoi(argv[++i]) != 0;
        else if (a == "--selftest") selftestOnly = true;
        else if (a == "--cpu-pairs") cpuPairs = (size_t)atoll(argv[++i]);
        else if (a == "--strong") strongChk = atoll(argv[++i]);
        else if (a == "--strongos") strongOs = atoll(argv[++i]);
        else if (a == "--strongshare") strongShare = atof(argv[++i]);
        else if (a == "--deep") g_deepC = atoi(argv[++i]);                 // gpudeep (ours)
        else if (a == "--deepminf") g_deepMinF = atoi(argv[++i]);
        else if (a == "--deepbudget") deepBudget = (u64)atof(argv[++i]);
        else if (a == "--deeplat") g_deepLat = atoi(argv[++i]);
        else if (a == "--deeplevelcap") deepLevelCap = (uint32_t)atof(argv[++i]);
        else if (a == "--deeplb") deepLb2 = atoi(argv[++i]);
        else if (a == "--d2") g_d2 = atoi(argv[++i]) != 0;
        else if (a == "--otest") otestPath = argv[++i];
        else if (a == "--scan") scan = atoi(argv[++i]) != 0;
    }
    chains = max(1, chains);
    GpuOracle gpu; gpu.horner = horner;
#ifdef GPUD2_CPU_ORACLE
    gpu.cpuPairs = max<size_t>(1, cpuPairs); gpu.rng.s = mix64(baseSeed) | 1ULL;
#else
    (void)cpuPairs;
#endif
    gpu.init();
    DeepOracle deepO;   // gpudeep (ours)
    if (g_deepC > 0 || !otestPath.empty()) {
        if (deepBudget) deepO.budget = deepBudget;
        if (deepLevelCap) deepO.levelCap = deepLevelCap;
        if (deepLb2) deepO.lb2 = deepLb2;
        deepO.mtx = &gpu.mtx; deepO.init(); g_deep = &deepO;
    }
    if (!otestPath.empty()) { int r = otest(otestPath, deepO, baseSeed); deepO.destroy(); gpu.destroy(); return r; }
    if (selftestOnly) { int r = selftest(gpu); if (g_deep) r |= deepSelftest(deepO); if (g_deep) deepO.destroy(); gpu.destroy(); return r; }
    ifstream fin; ofstream fout, fv;
    if (!inPath.empty()) fin.open(inPath);
    if (!outPath.empty()) fout.open(outPath);
    if (!vsetPath.empty()) fv.open(vsetPath);
    istream& in = inPath.empty() ? static_cast<istream&>(cin) : fin;
    ostream& out = outPath.empty() ? static_cast<ostream&>(cout) : fout;
    Puzzle p; int wins = 0, totalSaved = 0, vsetWins = 0; double tAll = now();

    while (readPuzzle(in, p)) {
        double tp0 = now();
        int initLen = (int)p.prog.size(), nS = (int)p.start.size();
        vector<u64> regs(p.regs, 0), S0;
        set<u64> seen(p.start.begin(), p.start.end());
        bool bad = nS > p.regs;   // gpud2 (ours): input checks as in our triwalk
        for (int i = 0; i < nS && i < p.regs; i++) regs[i] = p.start[i];
        for (auto& x : p.prog) {
            if (bad || x[1] < 0 || x[2] < 0 || x[3] < 0 || x[1] >= p.regs || x[2] >= p.regs || x[3] >= p.regs) { bad = true; break; }
            u64 a = regs[x[1]], b = regs[x[2]];
            u64 r = x[0] == '+' ? a + b : x[0] == '-' ? a - b : x[0] == '*' ? a * b : (b ? a / b : 0);
            if (!r) bad = true;
            regs[x[3]] = r; if (seen.insert(r).second) S0.push_back(r);
        }
        for (u64 t : p.targets) if (!seen.count(t)) bad = true;
        if (bad || S0.size() + p.start.size() > MV - 8) { cerr << "[GPUD2] " << p.id << " skipped (input)\n"; continue; }

        int bestLen = initLen; vector<array<int, 4>> bestProg;
        int bestVSetLen = initLen; vector<u64> bestVSet;
        long long totGpuCalls = 0, totGpuAcc = 0, totGpuDrops = 0;
        long long nKind[7] = {0, 0, 0, 0, 0, 0, 0}, nInvalid = 0, nStrong = 0, nStrongOk = 0;   // gpud2 (ours); gpudeep: kind 6 = deep
        double minJ = 1.0; string why;

        if (scan) {   // gpudeep (ours): one-shot strict rebuild of every target, at most f instructions incl. X (slack -1)
            auto E = make_unique<Engine>(p);
            E->rng.s = mix64(baseSeed ^ hash<string>{}(p.id)) | 1ULL; for (int k = 0; k < 7; k++) E->rng.next();
            E->srng.s = E->rng.s ^ 0x9E3779B97F4A7C15ULL;
            E->strongChk = strongChk; E->strongOs = strongOs; E->strongShare = strongShare;
            E->best = initLen; E->bestProg = p.prog; E->bestSet = S0;
            E->loadSet(S0);
            if (!E->closureOK(-1)) { cerr << "[GPUDEEP-SCAN] " << p.id << " skipped (closure)\n"; continue; }
            E->pruneAll(-1);
            long long fh[10] = {0}, tried = 0, gains = 0; double ts = now();
            for (u64 tv : p.targets) {
                if (now() - ts > tper) { cerr << "[GPUDEEP-SCAN] " << p.id << " time limit after " << tried << " targets\n"; break; }
                int sl = E->look(tv); if (sl < 0 || E->fre(sl)) continue;
                g_forceX = sl; g_lastF = 0; int kind = -1;
                int res = gpuRebuildMove(*E, gpu, -1, &kind);
                fh[min(g_lastF, 9)]++; tried++;
                if (res == 2) { gains++; cerr << "[GPUDEEP-SCAN] " << p.id << " gain on target " << tv << " f=" << g_lastF << " kind=" << kind << " cost " << E->cost() << "\n"; }
            }
            g_forceX = -1;
            if (E->cost() < E->best) {   // schedule the improved set as the walk does (regcheck fallback)
                vector<array<int, 4>> o;
                if ((E->schedule(o, 10, 100000) || (E->strongChk > 0 && E->strongSchedule(o, E->strongChk))) && (int)o.size() < E->best) {
                    E->best = (int)o.size(); E->bestProg = o; E->bestSet = E->orderedSet();
                } else cerr << "[GPUDEEP-SCAN] " << p.id << " value set " << E->cost() << " did not schedule into the registers\n";
            }
            if (E->best < bestLen && !E->bestProg.empty()) {
                const char* w = checkProgram(p, E->bestProg);
                if (w) { nInvalid++; why = w; } else { bestLen = E->best; bestProg = E->bestProg; }
            }
            cerr << "[GPUDEEP-SCAN] " << p.id << " " << initLen << " -> " << bestLen << " targets=" << tried << " gains=" << gains << " f:";
            for (int k = 0; k < 10; k++) cerr << " " << fh[k];
            cerr << " invalid=" << nInvalid << " dt=" << fixed << setprecision(1) << now() - ts << "s\n";
            if (g_deep) { auto& d = g_deep->st; cerr << "[GPUDEEP-SCAN] " << p.id << " dev=" << g_deep->dev << " q=" << d.q << " chains=" << d.chains << " qms=" << (d.q ? 1000.0 * d.t / d.q : 0.0) << " cov=" << setprecision(3) << (d.q ? d.cov / d.q : 0.0) << " lkeep=" << (d.q ? d.lkeep / d.q : 0.0) << " by_c(n/ms)=";
                          for (int k = 1; k < 8; k++) if (d.qc[k]) cerr << " " << k << ":" << d.qc[k] << "/" << setprecision(1) << 1000.0 * d.tc[k] / d.qc[k];
                          cerr << "\n"; d = DeepStats(); }
            if (bestLen < initLen) { wins++; totalSaved += initLen - bestLen; out << "R " << p.id << " " << initLen << " " << bestLen << "\n"; for (auto& x : bestProg) out << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n"; out.flush(); }
            continue;
        }
        #pragma omp parallel for num_threads(chains) schedule(static)
        for (int ci = 0; ci < chains; ci++) {
            auto E = make_unique<Engine>(p);
            E->rng.s = mix64(baseSeed ^ ((u64)ci * 0x9E3779B97F4A7C15ULL) ^ hash<string>{}(p.id));
            for (int k = 0; k < 7; k++) E->rng.next();
            E->srng.s = E->rng.s ^ 0x9E3779B97F4A7C15ULL;   // gpud2 (ours): regcheck stream and budgets
            E->strongChk = strongChk; E->strongOs = strongOs; E->strongShare = strongShare;
            E->T = 0.23 + 0.025 * (ci % 4);
            E->cap = 3 + (ci % 3);
            E->rbFrac = 0.25; E->deepP = 0.35; E->big = 0.15 * (ci % 3);
            E->best = initLen; E->bestProg = p.prog; E->bestSet = S0;
            E->loadSet(S0);
            if (!E->closureOK(-1)) continue;
            E->pruneAll(-1);
            E->onState();   // gpud2 (ours): a start set that is already shorter is scheduled at once (as in our triwalk)

            long long lCalls = 0, lAcc = 0, lDrops = 0, lKind[7] = {0, 0, 0, 0, 0, 0, 0};
            int lMinVS = E->cost(); vector<u64> lMinVSet = E->curSet();
            double lMinJ = 1.0;

            double tc0 = now();
            while (now() - tc0 < tper) {
                // 1. Short CPU gpjw burst (0.28s, ZERO chkEvery hard reverts by setting cap>=4!)
                int savedCap = E->cap;
                E->cap = max(E->cap, 4); // bypasses chkEvery=4000 hard-revert at line 466!
                E->run(0.28, 9999.0);
                E->cap = savedCap;
                if (E->cost() < lMinVS) { lMinVS = E->cost(); lMinVSet = E->curSet(); }

                // 2. GPU Full-D2 5/6-op lateral/improving rebuild!
                int sl = (E->cost() <= E->best + 1 && E->rng(4) == 0) ? 1 : 0;
                lCalls++;
                int kind = -1;
                int res = gpuRebuildMove(*E, gpu, sl, &kind);
                if (res >= 1) { lAcc++; if (res == 2) lDrops++; if (kind >= 0 && kind < 7) lKind[kind]++; }
                if (E->cost() < lMinVS) {
                    lMinVS = E->cost(); lMinVSet = E->curSet();
                    vector<array<int, 4>> o;
                    // gpud2 (ours): regcheck fallback, and only a strictly shorter program replaces the chain's best
                    if ((E->schedule(o, 10, 100000) || (E->strongChk > 0 && E->strongSchedule(o, E->strongChk))) && (int)o.size() < E->best) {
                        E->best = (int)o.size(); E->bestProg = o; E->bestSet = E->orderedSet();
                    }
                }
                lMinJ = min(lMinJ, jaccard(S0, E->curSet()));
                // Periodic soft reset if drifted too far uphill
                if (E->cost() > E->best + 5) { E->loadSet(E->bestSet); }
            }
            #pragma omp critical
            {
                totGpuCalls += lCalls; totGpuAcc += lAcc; totGpuDrops += lDrops;
                for (int k = 0; k < 7; k++) nKind[k] += lKind[k];
                nStrong += E->stStrong; nStrongOk += E->stStrongOk;
                minJ = min(minJ, lMinJ);
                if ((int)E->bestProg.size() < bestLen && !E->bestProg.empty()) {   // gpud2 (ours): exact check before it counts
                    const char* w = checkProgram(p, E->bestProg);
                    if (w) { nInvalid++; why = w; }
                    else { bestLen = (int)E->bestProg.size(); bestProg = E->bestProg; }
                }
                if (lMinVS < bestVSetLen) { bestVSetLen = lMinVS; bestVSet = lMinVSet; }
            }
        }
        cerr << "[GPUD2] " << p.id << " " << initLen << " -> " << bestLen << " vset " << bestVSetLen << " dev=" << gpu.dev
             << " chains=" << chains << " calls=" << totGpuCalls << " acc=" << totGpuAcc << " drop=" << totGpuDrops
             << " kinds=" << nKind[0] << "/" << nKind[1] << "/" << nKind[2] << "/" << nKind[3] << "/" << nKind[4] << "/" << nKind[5] << "/" << nKind[6]
             << " qms=" << fixed << setprecision(1) << (gpu.qN ? 1000.0 * gpu.qTime / gpu.qN : 0.0)
             << " strong=" << nStrongOk << "/" << nStrong << " invalid=" << nInvalid << (nInvalid ? " (" + why + ")" : string())
             << " minJ=" << setprecision(3) << minJ << " dt=" << setprecision(1) << (now() - tp0) << "s\n";
        if (g_deep && g_deepC > 0) {   // gpudeep (ours)
            auto& d = g_deep->st;
            cerr << "[GPUDEEP] " << p.id << " c=" << g_deepC << " dev=" << g_deep->dev << " q=" << d.q << " chains=" << d.chains << " hits=" << d.hits
                 << " fp=" << d.fp << " deep_acc=" << nKind[6] << " qms=" << fixed << setprecision(1) << (d.q ? 1000.0 * d.t / d.q : 0.0)
                 << " build/lev/jobs/recon ms=" << (d.q ? 1000.0 * d.tBuild / d.q : 0.0) << "/" << (d.q ? 1000.0 * d.tLev / d.q : 0.0) << "/"
                 << (d.q ? 1000.0 * d.tJobs / d.q : 0.0) << "/" << (d.q ? 1000.0 * d.tRecon / d.q : 0.0) << " cov=" << setprecision(3) << (d.q ? d.cov / d.q : 0.0) << " lkeep=" << (d.q ? d.lkeep / d.q : 0.0) << " by_c(n/ms)=";
            for (int k = 1; k < 8; k++) if (d.qc[k]) cerr << " " << k << ":" << d.qc[k] << "/" << setprecision(1) << 1000.0 * d.tc[k] / d.qc[k];
            cerr << "\n";
            d = DeepStats();
        }
        if (bestLen < initLen && !bestProg.empty()) {
            wins++; totalSaved += (initLen - bestLen);
            out << "R " << p.id << " " << initLen << " " << bestLen << "\n";
            for (auto& x : bestProg) out << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n";
            out.flush();
        } else if (fv.is_open() && bestVSetLen < initLen && !bestVSet.empty()) {
            vsetWins++;
            fv << "V " << p.id << " " << initLen << " " << bestVSetLen;
            for (u64 v : bestVSet) fv << " " << v;
            fv << "\n"; fv.flush();
        }
    }
 if (g_deep) deepO.destroy();
    gpu.destroy();
    cerr << "gpud2 done: wins=" << wins << " saved=" << totalSaved
         << " vsetWins=" << vsetWins << " dt=" << fixed << setprecision(1) << (now() - tAll) << "s\n";
    return 0;
}
