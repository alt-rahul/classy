// gpudeep_core.hpp - gpudeep (ours, round 19, 2026-12-25): the arithmetic of the deep rebuild oracle, shared by the CUDA
// kernels and the CPU stand-in (-DGPUD2_CPU_ORACLE) so both compute exactly the same values and hits.
//
// Problem: given a base pool K (values the program keeps when target X and its private chain are freed), find the
// fewest new instructions c (X's own instruction included) that build X from K. A rebuild is a tree; at every node the
// search descends into the costlier child (the "spine") and enumerates the cheaper child (the "sibling") from a set
// of values of known cost: K (cost 0), F1 = K op K (cost 1) or F2 = F1 op K and s op s (cost 2). With the spine
// rule a sibling never costs more than (r - 1) / 2 at a node of remaining cost r, so for c <= 6 these three sibling
// sets cover every tree (c = 7 misses only the (3,3) root split). When the remaining cost is <= 2 the spine value is
// looked up in a Bloom filter of K + F1 + F2 (blocked, 256-bit blocks, 8 bits per key); at remaining cost 3 the
// (1,1) shape s op s' is found by streaming all F1 x F1 values against a small filter of the cost-3 spine values (the
// meet in the middle). Every hit is re-derived exactly on the CPU before the walk uses it.
//
// Division and overflow without 64-bit division: d | n is tested with the odd part's inverse mod 2^64 and a 128-bit
// high product (n = q * d exactly iff mulhi(q, odd) == 0), products with mulhi(a, b) == 0 && a * b <= L.
#pragma once
#include <cstdint>

#if defined(__CUDACC__)
#define DHD __host__ __device__ __forceinline__
#else
#define DHD static inline
#endif

DHD uint64_t d_mix(uint64_t x) { x ^= x >> 30; x *= 0xbf58476d1ce4e5b9ULL; x ^= x >> 27; x *= 0x94d049bb133111ebULL; return x ^ (x >> 31); }
DHD uint64_t d_mix2(uint64_t x) { x ^= x >> 33; x *= 0xff51afd7ed558ccdULL; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ULL; return x ^ (x >> 33); }

DHD uint64_t d_mulhi(uint64_t a, uint64_t b) {
#if defined(__CUDA_ARCH__)
    return __umul64hi(a, b);
#else
    return (uint64_t)(((unsigned __int128)a * (unsigned __int128)b) >> 64);
#endif
}
DHD int d_ctz(uint64_t x) {   // x != 0
#if defined(__CUDA_ARCH__)
    return __ffsll((long long)x) - 1;
#else
    return __builtin_ctzll(x);
#endif
}

struct DivI { uint64_t odd, inv; uint32_t tz, pad; };   // d = odd << tz, inv = odd^-1 mod 2^64
DHD DivI d_divinfo(uint64_t d) {
    DivI r; r.tz = (uint32_t)d_ctz(d); r.odd = d >> r.tz; r.pad = 0;
    uint64_t x = r.odd;                       // correct to 3 bits; each Newton step doubles the bits
    for (int i = 0; i < 5; i++) x *= 2ULL - r.odd * x;
    r.inv = x; return r;
}
DHD bool d_div(uint64_t n, const DivI& d, uint64_t& q) {   // q = n / d when d divides n
    if (d.tz && (n & ((1ULL << d.tz) - 1ULL))) return false;
    uint64_t x = n >> d.tz, m = x * d.inv;
    if (d_mulhi(m, d.odd) != 0ULL) return false;
    q = m; return true;
}
DHD bool d_mulok(uint64_t a, uint64_t b, uint64_t L) { return d_mulhi(a, b) == 0ULL && a * b <= L; }

// Backward step: every Y' with Y = Y' op w (or w op Y'), Y' in [1, L]. Codes: 0 Y = Y'+w, 1 Y = w-Y', 2 Y = Y'-w,
// 3 Y = Y'*w, 4 Y = Y'/w, 5 Y = w/Y'. At most 4 at a time in practice (0/1 exclusive), array of 6 for safety.
DHD int d_back(uint64_t Y, const DivI& dy, uint64_t w, const DivI& dw, uint64_t L, uint64_t* o, uint8_t* oc) {
    int n = 0; uint64_t q;
    if (Y > w) { o[n] = Y - w; oc[n++] = 0; }
    else if (w > Y) { o[n] = w - Y; oc[n++] = 1; }
    if (Y <= L - w) { o[n] = Y + w; oc[n++] = 2; }
    if (w > 1ULL) {
        if (d_div(Y, dw, q)) { o[n] = q; oc[n++] = 3; }
        if (d_mulok(Y, w, L)) { o[n] = Y * w; oc[n++] = 4; }
    }
    if (Y > 1ULL && w > Y && d_div(w, dy, q)) { o[n] = q; oc[n++] = 5; }
    return n;
}
// Apply a backward code forwards: Y from (Y', w, code). Used by the CPU re-derivation.
DHD uint64_t d_fwdcode(uint64_t yp, uint64_t w, int code) {
    switch (code) { case 0: return yp + w; case 1: return w - yp; case 2: return yp - w; case 3: return yp * w; case 4: return yp / w; default: return w / yp; }
}

// Forward values of a pair: codes 0 a+b, 1 a-b, 2 b-a, 3 a*b, 4 a/b, 5 b/a.
DHD int d_fwd(uint64_t a, uint64_t b, const DivI& da, const DivI& db, uint64_t L, uint64_t* o, uint8_t* oc) {
    int n = 0; uint64_t q;
    if (a <= L - b) { o[n] = a + b; oc[n++] = 0; }
    if (a > b) { o[n] = a - b; oc[n++] = 1; } else if (b > a) { o[n] = b - a; oc[n++] = 2; }
    if (a > 1ULL && b > 1ULL && d_mulok(a, b, L)) { o[n] = a * b; oc[n++] = 3; }
    if (b > 1ULL && a > b && d_div(a, db, q)) { o[n] = q; oc[n++] = 4; }
    if (a > 1ULL && b > a && d_div(b, da, q)) { o[n] = q; oc[n++] = 5; }
    return n;
}
DHD uint64_t d_fwdval(uint64_t a, uint64_t b, int code) {
    switch (code) { case 0: return a + b; case 1: return a - b; case 2: return b - a; case 3: return a * b; case 4: return a / b; default: return b / a; }
}

// Blocked Bloom filter: 2^lb blocks of 256 bits (8 words); 8 bit positions per key inside one block.
DHD uint64_t d_bblk(uint64_t v, int lb) { return d_mix(v) >> (64 - lb); }
DHD uint64_t d_bbits(uint64_t v) { return d_mix2(v ^ 0x9E3779B97F4A7C15ULL); }
DHD bool d_bhas(const uint32_t* bm, int lb, uint64_t v) {
    uint64_t blk = d_bblk(v, lb), g = d_bbits(v);
    const uint32_t* B = bm + (blk << 3);
#if defined(__CUDA_ARCH__)
    uint4 lo = __ldg((const uint4*)B), hi = __ldg(((const uint4*)B) + 1);
    uint32_t w[8] = {lo.x, lo.y, lo.z, lo.w, hi.x, hi.y, hi.z, hi.w};
#else
    const uint32_t* w = B;
#endif
#pragma unroll
    for (int i = 0; i < 8; i++) { uint32_t p = (uint32_t)(g >> (8 * i)) & 255u; if (!((w[p >> 5] >> (p & 31)) & 1u)) return false; }
    return true;
}
DHD void d_bmasks(uint64_t v, uint32_t m[8]) {
    uint64_t g = d_bbits(v);
    for (int i = 0; i < 8; i++) m[i] = 0u;
    for (int i = 0; i < 8; i++) { uint32_t p = (uint32_t)(g >> (8 * i)) & 255u; m[p >> 5] |= 1u << (p & 31); }
}

// Exact open-addressing set of K + F1 with the cost of each value (0 for K, 1 for F1); key 0 = empty.
DHD int d_ecost(const uint64_t* keys, const uint8_t* cost, uint64_t mask, uint64_t v) {
    uint64_t i = d_mix(v) & mask;
    while (true) { uint64_t k = keys[i]; if (k == v) return cost[i]; if (k == 0ULL) return 9; i = (i + 1) & mask; }
}

// Provenance of a spine item (64 bits): parent index (24) | kind (2) | back code (3) | forward code of an F2
// sibling (3) | a (22: K or F1 index) | b (10: K index of an F2 sibling).
// kind 0: sibling K[a]; 1: sibling F1[a]; 2: sibling F2 = F1[a] fop K[b]; 3: self step (bcode 0: Y = Y'+Y', 1: Y'*Y').
DHD uint64_t d_prov(uint32_t parent, int kind, int bcode, int fcode, uint32_t a, uint32_t b) {
    return ((uint64_t)parent << 40) | ((uint64_t)kind << 38) | ((uint64_t)bcode << 35) | ((uint64_t)fcode << 32) |
           ((uint64_t)(a & 0x3FFFFFu) << 10) | (uint64_t)(b & 0x3FFu);
}
DHD uint32_t p_parent(uint64_t p) { return (uint32_t)(p >> 40); }
DHD int p_kind(uint64_t p) { return (int)((p >> 38) & 3u); }
DHD int p_bcode(uint64_t p) { return (int)((p >> 35) & 7u); }
DHD int p_fcode(uint64_t p) { return (int)((p >> 32) & 7u); }
DHD uint32_t p_a(uint64_t p) { return (uint32_t)((p >> 10) & 0x3FFFFFu); }
DHD uint32_t p_b(uint64_t p) { return (uint32_t)(p & 0x3FFu); }

// A hit: spine item (level, index) whose next step (sibling, back code) gives a value v of cost <= the remaining
// budget; or (job T3) v = F1[a] fcode F1[b] equal to the value of spine item idx of level 3.
struct DHit { uint64_t v; uint32_t idx; uint32_t a; uint16_t b; uint8_t job, lvl; uint8_t bcode, fcode, kind, vcost; };

// Job ids (also the hit's job field)
enum { J_DIRECT = 0, J_K = 1, J_F1 = 2, J_F2 = 3, J_T3 = 4 };
