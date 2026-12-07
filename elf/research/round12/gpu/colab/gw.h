// gw.h - "GPU walk": the triwalk value-set annealer (swap + prune + annealing acceptance, cost = set size) written for
// one chain per warp. The same source compiles as CUDA (warp width WW = 32) and as plain C++ (WW = 1, a single-lane
// "warp"): the C++ build is the CPU reference of exactly the GPU algorithm.
// Derived from triwalk (goodpjw2008, Apache 2.0) and its port in kaggle/engines/tri/triwalk.cpp; this file is a
// re-implementation with warp-parallel data structures (support partners instead of support triples, flat triple list,
// epoch-tagged lost levels, global-memory pair table with a lazily cleaned candidate list); rebuild with one or two new
// values, S1(K) membership counted exactly from the pair table minus the relations through D = V \\ K (no S1 build, no deep step).
#pragma once
#ifndef __CUDACC_RTC__
#include <stdint.h>
#include <string.h>
#include <math.h>
#endif

namespace gw {
typedef unsigned long long u64; typedef long long i64; typedef unsigned int u32; typedef unsigned short u16; typedef unsigned char u8;

#ifdef __CUDACC__
#define HD __host__ __device__
#define DI __device__ __forceinline__
#define WW 32
#else
#define HD
#define DI inline
#define WW 1
#endif

#ifndef RELMAX
#define RELMAX 96
#endif
#ifndef RTMAX
#define RTMAX 64
#endif
enum { NV = 256, NONE = 255, HVB = 9, HV = 1 << HVB, NT = 1024, ZMAX = 256, BLW = 128, NW = NV / 32, RBC = 512 };
enum { F_ALIVE = 1, F_START = 2, F_TARGET = 4, F_ONE = 8 };
static const u32 INL = 1u << 30, CNTM = 0xFFFFFF;

// ------------------------------------------------------------------ warp primitives
#ifdef __CUDACC__
DI int lane() { return threadIdx.x & 31; }
DI u32 ballot(bool p) { return __ballot_sync(0xffffffffu, p); }
DI bool wany(bool p) { return __any_sync(0xffffffffu, p); }
DI u32 ltmask() { return (1u << lane()) - 1u; }
DI void wsync() { __syncwarp(); }
DI int popc(u32 x) { return __popc(x); }
DI int wsum(int v) { for (int o = 16; o; o >>= 1) v += __shfl_xor_sync(0xffffffffu, v, o); return v; }
DI int wexscan(int v) { int x = v; for (int o = 1; o < 32; o <<= 1) { int y = __shfl_up_sync(0xffffffffu, x, o); if (lane() >= o) x += y; } return x - v; }
DI int wshfl(int v, int src) { return __shfl_sync(0xffffffffu, v, src); }
DI int wmin(int v) { for (int o = 16; o; o >>= 1) { int y = __shfl_xor_sync(0xffffffffu, v, o); v = y < v ? y : v; } return v; }
DI int clz64(u64 x) { return __clzll((long long)x); }
DI u64 mulhi(u64 a, u64 b) { return __umul64hi(a, b); }
DI int ctz64(u64 x) { return __ffsll((long long)x) - 1; }
DI int ctz32(u32 x) { return __ffs((int)x) - 1; }
DI int aAdd(int* p, int v) { return atomicAdd(p, v); }
DI u32 aAddU(u32* p, u32 v) { return atomicAdd(p, v); }
DI u32 aOr(u32* p, u32 v) { return atomicOr(p, v); }
DI u32 aAnd(u32* p, u32 v) { return atomicAnd(p, v); }
DI u64 aCAS(u64* p, u64 c, u64 v) { return atomicCAS((unsigned long long*)p, (unsigned long long)c, (unsigned long long)v); }
DI u64 ldcg(const u64* p) { return __ldcg((const unsigned long long*)p); }
DI u32 ldcg(const u32* p) { return __ldcg(p); }
DI int ldcg(const int* p) { return __ldcg(p); }
DI void stI(int* p, int v) { atomicExch(p, v); }
#else
inline int lane() { return 0; }
inline u32 ballot(bool p) { return p ? 1u : 0u; }
inline bool wany(bool p) { return p; }
inline u32 ltmask() { return 0; }
inline void wsync() {}
inline int popc(u32 x) { return __builtin_popcount(x); }
inline int wsum(int v) { return v; }
inline int wexscan(int) { return 0; }
inline int wshfl(int v, int) { return v; }
inline int wmin(int v) { return v; }
inline int clz64(u64 x) { return __builtin_clzll(x); }
inline u64 mulhi(u64 a, u64 b) { return (u64)(((unsigned __int128)a * b) >> 64); }
inline int ctz64(u64 x) { return __builtin_ctzll(x); }
inline int ctz32(u32 x) { return __builtin_ctz(x); }
inline int aAdd(int* p, int v) { int o = *p; *p += v; return o; }
inline u32 aAddU(u32* p, u32 v) { u32 o = *p; *p += v; return o; }
inline u32 aOr(u32* p, u32 v) { u32 o = *p; *p |= v; return o; }
inline u32 aAnd(u32* p, u32 v) { u32 o = *p; *p &= v; return o; }
inline u64 aCAS(u64* p, u64 c, u64 v) { u64 o = *p; if (o == c) *p = v; return o; }
inline u64 ldcg(const u64* p) { return *p; }
inline u32 ldcg(const u32* p) { return *p; }
inline int ldcg(const int* p) { return *p; }
inline void stI(int* p, int v) { *p = v; }
#endif

// ------------------------------------------------------------------ chain state (global memory)
struct Chain {
    // puzzle (set by the host)
    u64 L; int nStartV, nTgt, ninit, progLen; u64 startV[8]; u64 tgtV[NV]; u64 initV[NV];
    // run parameters (set by the host)
    i64 runLen; float pu0, pu1; int critFull; int pbits; int clcap; int pthr; int rbEvery, cap, offCap, g2; float deepP; int svcap, dscan;
    // slots
    u64 val[NV]; u8 apos[NV]; u8 al[NV]; u8 freeS[NV]; u64 av[NV], ainv[NV], alim[NV];
    u64 hk[HV]; u8 hs[HV]; u8 bcnt[BLW * 32];
    u32 tr[NT];
    // hot arrays (copied to shared memory on the device while a kernel runs)
    u32 bloom[BLW]; u32 degw[NV / 2]; u16 sup[NV]; u8 flag[NV];
    // pair table (separate global allocation)
    u64* pk; u32* pc; u64* cl; int ncl, used, povf;
    u64* sv; u64* sv2;   // deep step: sorted S1(V) + K (two buffers of svcap values)
    // scalars of the walk
    int nal, nT, nfree, one, nStart, best, accSince, ep; u64 rng; i64 runProp;
    // statistics
    i64 prop, swaps, ups, tryRem, rebuilds, runs, relOvf, iters, pruned;
    i64 rbCalls, rbPh2, rbHit, rbAcc, rbGain, rbG2, rbW1;
    i64 dCalls, dHit, dAcc;
    int err;
    // rebuild scratch
    u8 Dl[NV]; u32 undoL[NV]; u64 rbc[RBC];
    // report: the best set of this chain (non-start values), cost repCost, bumped repSeq
    int repSeq, repCost, repN; u64 rep[NV];
};

struct Scr {   // per-warp transient scratch (shared memory on the device)
    u16 lv[NV];      // epoch << 8 | level: 0 = not lost, 255 = lost, 1..254 = re-derived in that round
    u16 nsup[NV];    // new support partners found by the last tryRemove
    u32 rel[RELMAX]; // relations of the proposed value: y | z << 8 | kind << 16
    u32 rt[RTMAX];   // triples touched by the lost set
    u8 z[ZMAX];      // values to test for removal after a move ("zeroed")
    u8 lst[NV];      // U list / prune order
    u32 bLST[NW], bC[NW], bG[NW];
};

struct Eng;
#if !defined(__CUDACC__) && defined(GW_DEBUG_RB)
void dbgRB(Eng& E, int x, int nD);
#endif
struct Eng {
#ifndef __CUDACC__
    long long costSum = 0, fH[8] = {0};
#endif
    Chain* C; Scr* S; u32* bloom; u32* degw; u16* sup; u8* flag;
    u64 L; int nal, nT, nfree, one, nStart, ep, nrel, nz, best, accSince, nG; u64 rng, upThr; i64 runProp;
    i64 prop, swaps, ups, tryRem, rebuilds, runs, relOvf, iters, pruned;
    i64 rbCalls, rbPh2, rbHit, rbAcc, rbGain, rbG2, rbW1;
    i64 dCalls, dHit, dAcc;

    // ---------------------------------------------------------------- attach / detach (register copies of the scalars)
    DI void attach(Chain* c, Scr* s, u32* bl, u32* dg, u16* sp, u8* fl) {
        C = c; S = s; bloom = bl; degw = dg; sup = sp; flag = fl;
        if (bl != C->bloom) for (int i = lane(); i < BLW; i += WW) bl[i] = C->bloom[i];
        if (dg != C->degw) for (int i = lane(); i < NV / 2; i += WW) dg[i] = C->degw[i];
        if (sp != C->sup) for (int i = lane(); i < NV; i += WW) sp[i] = C->sup[i];
        if (fl != C->flag) for (int i = lane(); i < NV; i += WW) fl[i] = C->flag[i];
        for (int i = lane(); i < NV; i += WW) S->lv[i] = 0;
        L = C->L; nal = C->nal; nT = C->nT; nfree = C->nfree; one = C->one; nStart = C->nStart; best = C->best;
        accSince = C->accSince; ep = 1; rng = C->rng; runProp = C->runProp; nrel = 0; nz = 0;
        prop = C->prop; swaps = C->swaps; ups = C->ups; tryRem = C->tryRem; rebuilds = C->rebuilds; runs = C->runs;
        relOvf = C->relOvf; iters = C->iters; pruned = C->pruned; upThr = 0; nG = 0;
        rbCalls = C->rbCalls; rbPh2 = C->rbPh2; rbHit = C->rbHit; rbAcc = C->rbAcc; rbGain = C->rbGain; rbG2 = C->rbG2; rbW1 = C->rbW1;
        dCalls = C->dCalls; dHit = C->dHit; dAcc = C->dAcc;
        for (int i = lane(); i < NW; i += WW) S->bG[i] = 0;
        wsync();
    }
    DI void detach() {
        wsync();
        if (bloom != C->bloom) for (int i = lane(); i < BLW; i += WW) C->bloom[i] = bloom[i];
        if (degw != C->degw) for (int i = lane(); i < NV / 2; i += WW) C->degw[i] = degw[i];
        if (sup != C->sup) for (int i = lane(); i < NV; i += WW) C->sup[i] = sup[i];
        if (flag != C->flag) for (int i = lane(); i < NV; i += WW) C->flag[i] = flag[i];
        if (lane() == 0) {
            C->nal = nal; C->nT = nT; C->nfree = nfree; C->one = one; C->nStart = nStart; C->best = best;
            C->accSince = accSince; C->rng = rng; C->runProp = runProp;
            C->prop = prop; C->swaps = swaps; C->ups = ups; C->tryRem = tryRem; C->rebuilds = rebuilds; C->runs = runs;
            C->relOvf = relOvf; C->iters = iters; C->pruned = pruned;
            C->rbCalls = rbCalls; C->rbPh2 = rbPh2; C->rbHit = rbHit; C->rbAcc = rbAcc; C->rbGain = rbGain; C->rbG2 = rbG2; C->rbW1 = rbW1;
            C->dCalls = dCalls; C->dHit = dHit; C->dAcc = dAcc;
        }
        wsync();
    }
    // ---------------------------------------------------------------- small helpers
    DI u64 next() { rng ^= rng << 13; rng ^= rng >> 7; rng ^= rng << 17; return rng; }
#if defined(FAKECUDA) && defined(GW_UNICHECK)   // emulator only: assert that a value is the same in all lanes
    DI void uniCheck(int tag, long long v) {
        int lo = (int)v, hi = (int)(v >> 32); bool bad = lo != wshfl(lo, 0) || hi != wshfl(hi, 0);
        if (wany(bad)) { fprintf(stderr, "NONUNIFORM tag %d lane %d value %lld\n", tag, lane(), v); fflush(stderr); wsync(); std::_Exit(6); } }
#define UNI(tag, x) uniCheck(tag, (long long)(x))
#else
#define UNI(tag, x)
#endif
    DI u32 rnd(u32 n) { return (u32)mulhi(next(), (u64)n); }
    static DI u64 hsh(u64 v) { return v * 0x9E3779B97F4A7C15ULL; }
    static DI bool mulLE(u64 x, u64 a, u64 L) { return mulhi(x, a) == 0 && x * a <= L; }
    static DI void mkDv(u64 d, u64& inv, u64& lim) { int k = ctz64(d); u64 o = d >> k, x = o; for (int i = 0; i < 5; i++) x *= 2 - o * x; inv = x; lim = ~0ULL / o; }
    static DI bool dvd(u64 n, u64 d, u64 inv, u64 lim, u64& q) {   // d | n (d >= 1), q = n / d
        int k = ctz64(d); if (n & ((1ULL << k) - 1)) return false; u64 t = (n >> k) * inv; if (t > lim) return false; q = t; return true; }
    static DI u64 isqrt(u64 w) { u64 r = (u64)sqrt((double)w); while (r * r > w) r--; while ((r + 1) * (r + 1) <= w) r++; return r; }
    DI bool isFree(int x) const { return flag[x] & (F_START | F_ONE); }
    DI bool removable(int x) const { return (flag[x] & (F_ALIVE | F_START | F_TARGET)) == F_ALIVE; }
    DI int degOf(int x) const { return (degw[x >> 1] >> ((x & 1) << 4)) & 0xffff; }
    DI void degAdd(int x, int d) { aAddU(&degw[x >> 1], (u32)d << ((x & 1) << 4)); }
    DI void degTri(u32 tv, int d, int skip) {   // the members a triple derives
        int a = tv & 255, b = (tv >> 8) & 255, c = (tv >> 16) & 255;
        if (a != b) { if (a != skip) degAdd(a, d); if (b != skip) degAdd(b, d); }
        if (c != skip) degAdd(c, d);
    }
    DI int LV(int x) const { u32 v = S->lv[x]; return (int)(v >> 8) == ep ? (int)(v & 255) : 0; }
    DI void setLV(int x, int l) { S->lv[x] = (u16)(ep << 8 | l); }
    DI void newEpoch() { if (++ep == 256) { wsync(); for (int i = lane(); i < NV; i += WW) S->lv[i] = 0; wsync(); ep = 1; } }
    DI bool bitC(int x) const { return (S->bC[x >> 5] >> (x & 31)) & 1; }
    // ---------------------------------------------------------------- value hash (bloom bitmap first)
    DI int look(u64 v) const {
        u64 h = hsh(v); u32 b = (u32)(h >> 40) & 4095;
        if (!((bloom[b >> 5] >> (b & 31)) & 1)) return -1;
        u32 i = (u32)(h >> (64 - HVB));
        for (;;) { u64 k = C->hk[i]; if (k == v) return C->hs[i]; if (!k) return -1; i = (i + 1) & (HV - 1); }
    }
    DI void hput(u64 v, int s) {   // lane 0 only
        u64 h = hsh(v); u32 i = (u32)(h >> (64 - HVB)); while (C->hk[i]) i = (i + 1) & (HV - 1); C->hk[i] = v; C->hs[i] = (u8)s;
        u32 b = (u32)(h >> 40) & 4095; if (C->bcnt[b]++ == 0) bloom[b >> 5] |= 1u << (b & 31);
    }
    DI void hdel(u64 v) {          // lane 0 only
        u64 h = hsh(v); u32 i = (u32)(h >> (64 - HVB));
        for (u32 n = 0; C->hk[i] != v; n++) {   // bounded: a missing value is an internal error (err 16), never a hang
            if (n > HV) {
#if defined(FAKECUDA) || defined(GW_DEBUG)
                fprintf(stderr, "HDEL MISSING lane %d v %llu nal %d nfree %d\n", lane(), (unsigned long long)v, nal, nfree); fflush(stderr); std::_Exit(5);
#endif
                C->err |= 16; return; }
            i = (i + 1) & (HV - 1); }
        u32 j = i;
        for (;;) { j = (j + 1) & (HV - 1); u64 k = C->hk[j]; if (!k) break; u32 kk = (u32)(hsh(k) >> (64 - HVB));
            if (((j - kk) & (HV - 1)) >= ((j - i) & (HV - 1))) { C->hk[i] = k; C->hs[i] = C->hs[j]; i = j; } }
        C->hk[i] = 0;
        u32 b = (u32)(h >> 40) & 4095; if (--C->bcnt[b] == 0) bloom[b >> 5] &= ~(1u << (b & 31));
    }
    // ---------------------------------------------------------------- pair table: value -> number of relations with pairs of V
    DI void pk(u64 v, int d) {
        u32 bits = (u32)C->pbits, mask = (1u << bits) - 1, i = (u32)(hsh(v) >> (64 - bits));
        u64* K = C->pk; u32* P = C->pc;
        if (d > 0) {
            for (;;) { u64 k = ldcg(&K[i]); if (k == v) break;
                if (!k) { u64 o = aCAS(&K[i], 0, v); if (o == 0) { aAdd(&C->used, 1); break; } if (o == v) break; }
                i = (i + 1) & mask; }
            u32 o = aAddU(&P[i], 1u);
            if ((o & CNTM) == 1) { u32 f = aOr(&P[i], INL); if (!(f & INL)) { int pos = aAdd(&C->ncl, 1); if (pos < C->clcap) C->cl[pos] = v; else C->povf = 1; } }
        } else {
            for (;;) { u64 k = ldcg(&K[i]); if (k == v) break; if (!k) { C->err |= 1; return; } i = (i + 1) & mask; }
            aAddU(&P[i], 0xFFFFFFFFu);
        }
    }
    DI void pairKeys(u64 w, u64 winv, u64 wlim, u64 y, u64 yinv, u64 ylim, int d) {   // all relations of the pair {w, y}
        if (y <= L - w) pk(w + y, d);
        if (mulLE(y, w, L)) pk(w * y, d);
        u64 q;
        if (w > y) { pk(w - y, d); if (dvd(w, y, yinv, ylim, q)) pk(q, d); }
        else if (y > w) { pk(y - w, d); if (dvd(y, w, winv, wlim, q)) pk(q, d); }
    }
    DI void selfKeys(u64 w, int d) { if (!(w & 1)) pk(w >> 1, d); u64 r = isqrt(w); if (r * r == w && r > 1) pk(r, d); }
    DI void pairsUpd(int s, int d) {   // w = val[s] must be in V
        int iw = C->apos[s]; u64 w = C->av[iw], winv = C->ainv[iw], wlim = C->alim[iw];
        for (int i = lane(); i < nal; i += WW) pairKeys(w, winv, wlim, C->av[i], C->ainv[i], C->alim[i], d);
        if (lane() == 0) selfKeys(w, d);
        wsync();
    }
    DI void rebuildPairs() {
        wsync();   // WAR: a slower lane may still be reading the table (sample() returns without a collective)
        u32 PT = 1u << C->pbits;
        for (u32 i = lane(); i < PT; i += WW) { C->pk[i] = 0; C->pc[i] = 0; }
        wsync();
        if (lane() == 0) { stI(&C->ncl, 0); stI(&C->used, 0); C->povf = 0; }
        wsync();
        for (int i = lane(); i < nal; i += WW) {
            u64 w = C->av[i], winv = C->ainv[i], wlim = C->alim[i];
            for (int j = 0; j <= i; j++) pairKeys(w, winv, wlim, C->av[j], C->ainv[j], C->alim[j], 1);
            selfKeys(w, 1);
        }
        wsync(); rebuilds++;
    }
    DI u64 sample() {   // uniform over candidate-list entries whose count is >= 2; stale entries are dropped lazily
        u32 bits = (u32)C->pbits, mask = (1u << bits) - 1;
        for (int tries = 0; tries < 256; tries++) {
            int n = ldcg(&C->ncl); if (n > C->clcap) n = C->clcap;
            if (n <= 0) return 0;
            int j = (int)rnd((u32)n); u64 w = C->cl[j];
            u32 i = (u32)(hsh(w) >> (64 - bits)); u64 k;
            while ((k = ldcg(&C->pk[i])) != w && k) i = (i + 1) & mask;
            u32 cnt = k ? (ldcg(&C->pc[i]) & CNTM) : 0;
            if (cnt >= 2) return w;
            wsync();
            if (lane() == 0) { C->cl[j] = C->cl[n - 1]; stI(&C->ncl, n - 1); if (k) aAnd(&C->pc[i], ~INL); }
            wsync();
        }
        return 0;
    }
    // ---------------------------------------------------------------- relations of w (not in V) with pairs of V
    // kinds: 0 y+w=z, 1 y+z=w, 2 y*w=z, 3 y*z=w, 4 w+w=z, 5 w*w=z
    DI void appendRel(bool p, u32 r) { u32 m = ballot(p); if (p) { int pos = nrel + popc(m & ltmask()); if (pos < RELMAX) S->rel[pos] = r; } nrel += popc(m); }
    DI void appendRelU(bool p, u32 r) { if (p) { if (lane() == 0 && nrel < RELMAX) S->rel[nrel] = r; nrel++; } }
    DI void enumerate(u64 w) {
        nrel = 0;
        for (int i0 = 0; i0 < nal; i0 += WW) {
            int i = i0 + lane(); int z0 = -1, z1 = -1, z2 = -1, z3 = -1; u32 s = 0;
            if (i < nal) {
                u64 y = C->av[i]; s = C->al[i];
                if (y <= L - w) z0 = look(w + y);
                if (w > y) { u64 d = w - y; if (d >= y) z1 = look(d);
                    if (y > 1) { u64 q; if (dvd(w, y, C->ainv[i], C->alim[i], q) && q >= y) z3 = look(q); } }
                if (w > 1 && y > 1 && mulLE(y, w, L)) z2 = look(w * y);
            }
            appendRel(z0 >= 0, s | (u32)z0 << 8 | 0u << 16);
            appendRel(z1 >= 0, s | (u32)z1 << 8 | 1u << 16);
            appendRel(z3 >= 0, s | (u32)z3 << 8 | 3u << 16);
            appendRel(z2 >= 0, s | (u32)z2 << 8 | 2u << 16);
        }
        if (w <= L - w) { int z = look(w + w); appendRelU(z >= 0, (u32)NONE | (u32)z << 8 | 4u << 16); }
        if (w > 1 && mulLE(w, w, L)) { int z = look(w * w); appendRelU(z >= 0, (u32)NONE | (u32)z << 8 | 5u << 16); }
        wsync();
    }
    static DI u32 relTri(u32 r, int s) {   // triple a | b << 8 | c << 16 | type << 24 with val[a] op val[b] = val[c]
        u32 y = r & 255, z = (r >> 8) & 255, k = r >> 16, S_ = (u32)s;
        switch (k) { case 0: return y | S_ << 8 | z << 16; case 1: return y | z << 8 | S_ << 16; case 2: return y | S_ << 8 | z << 16 | 1u << 24;
                     case 3: return y | z << 8 | S_ << 16 | 1u << 24; case 4: return S_ | S_ << 8 | z << 16; default: return S_ | S_ << 8 | z << 16 | 1u << 24; }
    }
    // ---------------------------------------------------------------- add / remove a value
    DI int addLight(u64 w, bool chooseSup) {   // uses S->rel from enumerate(w); no pair-table update
        int s = C->freeS[nfree - 1]; nfree--;
        int ia = nal;
        if (lane() == 0) {
            C->val[s] = w; flag[s] = F_ALIVE | (w == 1 ? F_ONE : 0); C->apos[s] = (u8)ia; C->al[ia] = (u8)s; C->av[ia] = w;
            u64 inv, lim; mkDv(w, inv, lim); C->ainv[ia] = inv; C->alim[ia] = lim;
            degw[s >> 1] &= ~(0xffffu << ((s & 1) << 4)); sup[s] = 0xFFFF; hput(w, s);
        }
        if (w == 1) one = s;
        nal++;
        wsync();
        int nd = 0;
        for (int j = lane(); j < nrel; j += WW) { u32 r = S->rel[j]; u32 tv = relTri(r, s); C->tr[nT + j] = tv; degTri(tv, 1, -1); if ((r >> 16) < 4) nd++; }
        nT += nrel;
        nd = wsum(nd);
        wsync();
        if (chooseSup && nd > 0) {   // support of s: uniform among the deriving relations
            int pick = (int)rnd((u32)nd), base = 0;
            for (int j0 = 0; j0 < nrel; j0 += WW) { int j = j0 + lane(); bool p = j < nrel && (S->rel[j] >> 16) < 4; u32 m = ballot(p);
                int c = popc(m); if (pick < base + c) { if (p && popc(m & ltmask()) == pick - base) { u32 r = S->rel[j]; sup[s] = (u16)((r & 255) | ((r >> 8) & 255) << 8); } break; }
                base += c; }
            wsync();
        }
        return s;
    }
    DI void rollbackAdd(int s) {   // undo addLight(s): its triples are the last nrel ones, it is the last dense entry
        for (int j = lane(); j < nrel; j += WW) degTri(C->tr[nT - nrel + j], -1, -1);
        nT -= nrel;
        wsync();
        if (lane() == 0) { hdel(C->val[s]); flag[s] = 0; sup[s] = 0xFFFF; C->freeS[nfree] = (u8)s; }
        nfree++; nal--; if (one == s) one = NONE;
        wsync();
    }
    DI void delLight(int u) {
        int nn = 0;
        for (int t0 = 0; t0 < nT; t0 += WW) {
            int t = t0 + lane(); u32 tv = 0; bool keep = false;
            if (t < nT) { tv = C->tr[t]; int a = tv & 255, b = (tv >> 8) & 255, c = (tv >> 16) & 255; bool has = a == u || b == u || c == u; keep = !has; if (has) degTri(tv, -1, u); }
            u32 m = ballot(keep);
            if (keep) C->tr[nn + popc(m & ltmask())] = tv;
            nn += popc(m);
        }
        nT = nn;
        wsync();
        if (lane() == 0) {
            int p = C->apos[u], last = nal - 1;
            if (p != last) { int sl = C->al[last]; C->al[p] = (u8)sl; C->av[p] = C->av[last]; C->ainv[p] = C->ainv[last]; C->alim[p] = C->alim[last]; C->apos[sl] = (u8)p; }
            hdel(C->val[u]); flag[u] = 0; sup[u] = 0xFFFF; C->freeS[nfree] = (u8)u;
        }
        nfree++; nal--; if (one == u) one = NONE;
        wsync();
    }
    DI void delFull(int u) { pairsUpd(u, -1); delLight(u); }
    // ---------------------------------------------------------------- critical partners: p is critical if some x has a single derivation that uses p
    DI void computeC() {
        wsync();   // WAR: callers test bitC() after their last collective (found by the SIMT emulator, pruneZeroed -> pruneAll)
        for (int k = lane(); k < NW; k += WW) S->bC[k] = 0;
        wsync();
        for (int i = lane(); i < nal; i += WW) { int x = C->al[i];
            if (!isFree(x) && degOf(x) == 1) { u32 sp = sup[x]; int p = sp & 255, q = sp >> 8; aOr(&S->bC[p >> 5], 1u << (p & 31)); aOr(&S->bC[q >> 5], 1u << (q & 31)); } }
        wsync();
    }
    // ---------------------------------------------------------------- remove test on the support DAG
    // lost = u and everything whose support chain goes through u; then re-derive the lost values (round r uses only values
    // not lost or re-derived in an earlier round, so the new supports are acyclic); success iff all but u come back.
    // G: the gone values of a rebuild stay lost and are never re-derived; fx is treated as free (never lost)
    template <bool G> DI bool tryRemoveT(int u, int fx) {
        tryRem++;
        wsync();   // WAR: LV() may still be read by a slower lane of the previous phase
        newEpoch();
        if (lane() == 0) setLV(u, 255);
        int base = 1;
        if (G) { for (int k = lane(); k < NW; k += WW) { u32 b = S->bG[k]; while (b) { int t = ctz32(b); b &= b - 1; setLV(k * 32 + t, 255); } } base += nG; }
        wsync();
        for (;;) {
            bool ch = false;
            for (int i = lane(); i < nal; i += WW) { int x = C->al[i];
                if (!isFree(x) && x != fx && LV(x) != 255) { u32 sp = sup[x]; if (LV(sp & 255) == 255 || LV(sp >> 8) == 255) { setLV(x, 255); ch = true; } } }
            wsync();
            if (!wany(ch)) break;
        }
        int nl = 0;
        for (int i = lane(); i < nal; i += WW) if (LV(C->al[i]) == 255) nl++;
        nl = wsum(nl);
        if (nl <= base) return true;
        int nrt = 0;
        for (int t0 = 0; t0 < nT; t0 += WW) {
            int t = t0 + lane(); bool p = false; u32 tv = 0;
            if (t < nT) { tv = C->tr[t]; p = LV(tv & 255) == 255 || LV((tv >> 8) & 255) == 255 || LV((tv >> 16) & 255) == 255; }
            u32 m = ballot(p);
            if (p) { int pos = nrt + popc(m & ltmask()); if (pos < RTMAX) S->rt[pos] = tv; }
            nrt += popc(m);
        }
        wsync();
        const u32* src = nrt > RTMAX ? C->tr : S->rt; int ns = nrt > RTMAX ? nT : nrt;
        for (int r = 1; r < 255; r++) {
            bool ch = false;
            for (int j = lane(); j < ns; j += WW) {
                u32 tv = src[j]; int a = tv & 255, b = (tv >> 8) & 255, c = (tv >> 16) & 255;
                int la = LV(a), lb = LV(b), lc = LV(c);
                if (a != b) {
                    if (lc == 255 && c != u && !(G && isGone(c)) && la < r && lb < r) { setLV(c, r); S->nsup[c] = (u16)(a | b << 8); ch = true; }
                    if (la == 255 && a != u && !(G && isGone(a)) && lb < r && lc < r) { setLV(a, r); S->nsup[a] = (u16)(b | c << 8); ch = true; }
                    if (lb == 255 && b != u && !(G && isGone(b)) && la < r && lc < r) { setLV(b, r); S->nsup[b] = (u16)(a | c << 8); ch = true; }
                } else if (lc == 255 && c != u && !(G && isGone(c)) && la < r) { setLV(c, r); S->nsup[c] = (u16)(a | a << 8); ch = true; }
            }
            wsync();
            if (!wany(ch)) break;
        }
        bool fail = false;
        for (int i = lane(); i < nal; i += WW) { int x = C->al[i]; if (x != u && !(G && isGone(x)) && LV(x) == 255) fail = true; }
        return !wany(fail);
    }
    DI bool tryRemove(int u) { return tryRemoveT<false>(u, NONE); }
    DI bool isGone(int x) const { return (S->bG[x >> 5] >> (x & 31)) & 1; }
    DI void pushZ(bool p, int x) { u32 m = ballot(p); if (p) { int pos = nz + popc(m & ltmask()); if (pos < ZMAX) S->z[pos] = (u8)x; } nz += popc(m); if (nz > ZMAX) nz = ZMAX; }
    DI void commitRemove(int u) {   // after a successful tryRemove(u): new supports, touched values, delete u
        int n = nal;
        for (int i0 = 0; i0 < n; i0 += WW) {
            int i = i0 + lane(); bool p = false; int x = 0, op = 0, oq = 0;
            if (i < n) { x = C->al[i]; int l = LV(x); if (l >= 1 && l < 255) { p = true; u32 o = sup[x]; op = o & 255; oq = o >> 8; sup[x] = S->nsup[x]; } }
            pushZ(p, x); pushZ(p, op); pushZ(p, oq);
        }
        u32 o = sup[u];
        if (o != 0xFFFF) { pushZ(lane() == 0, o & 255); pushZ(lane() == 0, o >> 8); }
        wsync();
        delFull(u);
    }
    DI int pruneZeroed(int keep) {
        int removed = 0; bool cv = false;
        while (nz > 0) {
            int j = (int)rnd((u32)nz); int u = S->z[j];
            wsync(); if (lane() == 0) S->z[j] = S->z[nz - 1]; nz--; wsync();
            UNI(1, u); UNI(2, removable(u)); UNI(3, cv); UNI(5, nz); UNI(6, j);
            if (u == keep || !removable(u)) continue;
            if (!cv) { computeC(); cv = true; }
            UNI(4, bitC(u));
            if (bitC(u)) continue;
            if (tryRemove(u)) { commitRemove(u); removed++; cv = false; }
        }
        pruned += removed;
        return removed;
    }
    DI int pruneAll(int keep) {
        int removed = 0; bool ch = true;
        while (ch) {
            ch = false; computeC();
            int no = 0;
            for (int i0 = 0; i0 < nal; i0 += WW) { int i = i0 + lane(); int x = i < nal ? C->al[i] : 0; bool p = i < nal && removable(x) && !bitC(x) && x != keep;
                u32 m = ballot(p); if (p) S->lst[no + popc(m & ltmask())] = (u8)x; no += popc(m); }
            wsync();
            for (int i = no; i > 1; i--) { int j = (int)rnd((u32)i); if (lane() == 0) { u8 t = S->lst[i - 1]; S->lst[i - 1] = S->lst[j]; S->lst[j] = t; } }
            wsync();
            bool cv = true;
            for (int k = 0; k < no; k++) { int u = S->lst[k];
                if (!removable(u)) continue;
                if (!cv) { computeC(); cv = true; }
                if (bitC(u)) continue;
                if (tryRemove(u)) { nz = 0; commitRemove(u); removed++; ch = true; cv = false; } }
        }
        nz = 0; pruned += removed;
        return removed;
    }
    // ---------------------------------------------------------------- reporting
    DI void onState() {
        int c = nal - nStart;
        if (c >= best) return;
        best = c;
        int k = 0;
        for (int i0 = 0; i0 < nal; i0 += WW) { int i = i0 + lane(); bool p = i < nal && !(flag[C->al[i]] & F_START);
            u32 m = ballot(p); if (p) C->rep[k + popc(m & ltmask())] = C->av[i]; k += popc(m); }
        wsync();
        if (lane() == 0) { C->repN = k; C->repCost = c; C->repSeq++; }
        wsync();
    }
    // ---------------------------------------------------------------- loading a set
    DI bool buildSupport() {   // BFS layers from the free values; same rounds as the re-derivation of tryRemove
        newEpoch();
        for (int i = lane(); i < nal; i += WW) { int x = C->al[i]; if (!isFree(x)) setLV(x, 255); }
        wsync();
        for (int r = 1; r < 255; r++) {
            bool ch = false;
            for (int j = lane(); j < nT; j += WW) {
                u32 tv = C->tr[j]; int a = tv & 255, b = (tv >> 8) & 255, c = (tv >> 16) & 255;
                int la = LV(a), lb = LV(b), lc = LV(c);
                if (a != b) {
                    if (lc == 255 && la < r && lb < r) { setLV(c, r); S->nsup[c] = (u16)(a | b << 8); ch = true; }
                    if (la == 255 && lb < r && lc < r) { setLV(a, r); S->nsup[a] = (u16)(b | c << 8); ch = true; }
                    if (lb == 255 && la < r && lc < r) { setLV(b, r); S->nsup[b] = (u16)(a | c << 8); ch = true; }
                } else if (lc == 255 && la < r) { setLV(c, r); S->nsup[c] = (u16)(a | a << 8); ch = true; }
            }
            wsync();
            if (!wany(ch)) break;
        }
        bool fail = false;
        for (int i = lane(); i < nal; i += WW) { int x = C->al[i]; int l = LV(x); if (l == 255) fail = true; else if (l > 0) sup[x] = S->nsup[x]; else sup[x] = 0xFFFF; }
        wsync();
        return !wany(fail);
    }
    DI void loadInit() {
        wsync();   // WAR: a slower lane may still be in look() / sample()
        for (int i = lane(); i < HV; i += WW) C->hk[i] = 0;
        for (int i = lane(); i < BLW * 32; i += WW) C->bcnt[i] = 0;
        for (int i = lane(); i < BLW; i += WW) bloom[i] = 0;
        for (int i = lane(); i < NV / 2; i += WW) degw[i] = 0;
        for (int i = lane(); i < NV; i += WW) { flag[i] = 0; sup[i] = 0xFFFF; }
        for (int i = lane(); i < NV - 1; i += WW) C->freeS[i] = (u8)(NV - 2 - i);
        nal = 0; nT = 0; nfree = NV - 1; one = NONE; nz = 0; accSince = 0;
        wsync();
        for (int k = 0; k < C->nStartV; k++) { u64 v = C->startV[k]; if (look(v) >= 0) continue; enumerate(v); int s = addLight(v, false); if (lane() == 0) flag[s] |= F_START; wsync(); }
        nStart = nal;
        for (int k = 0; k < C->ninit; k++) { u64 v = C->initV[k]; if (look(v) >= 0) continue; enumerate(v); if (nrel > RELMAX || nT + nrel > NT - 8 || nal >= NV - 3) { C->err |= 2; break; } addLight(v, false); }
        for (int k = 0; k < C->nTgt; k++) { int s = look(C->tgtV[k]); if (s < 0) { C->err |= 4; continue; } if (lane() == 0) flag[s] |= F_TARGET; }
        wsync();
        if (!buildSupport()) C->err |= 8;
        rebuildPairs();
        pruneAll(NONE);
        runProp = 0; runs++;
        onState();
    }
    DI void updThr() {
        float f = (float)runProp / (float)C->runLen; if (f > 1.f) f = 1.f;
        float p = C->pu0 * exp2f(f * log2f(C->pu1 / C->pu0));
        upThr = (u64)(p * 4294967296.0f) << 32;
    }
    // ---------------------------------------------------------------- rebuild: re-derive a value x through one or two new values
    // (triwalk's rebuildMove without the deep step and without the rarely used "two values of S1(K)" offers)
    DI int pairCount(u64 w) const {
        u32 bits = (u32)C->pbits, mask = (1u << bits) - 1, i = (u32)(hsh(w) >> (64 - bits)); u64 k;
        while ((k = ldcg(&C->pk[i])) != w && k) i = (i + 1) & mask;
        return k ? (int)(ldcg(&C->pc[i]) & CNTM) : 0;
    }
    DI bool pairOK(u64 dv, int sy) const { return !(LV(sy) == 255 && C->val[sy] < dv); }   // a pair inside D is counted once
    // number of one-op derivations of w from pairs of K = V minus D, where D = the values with LV 255 (listed in C->Dl):
    // the pair table counts every relation over pairs of V (plus w = p/2 and w = sqrt(p)); subtract those that involve D
    DI int countK(u64 w, int minc, int nD) const {
        int c = pairCount(w);
        if (c < minc) return 0;
        if (w <= L - w && look(w + w) >= 0) c--;
        if (w > 1 && mulLE(w, w, L) && look(w * w) >= 0) c--;
        for (int k = 0; k < nD && c > 0; k++) {
            int d = C->Dl[k]; int ad = C->apos[d]; u64 dv = C->av[ad]; int sy; u64 q;
            if (w > dv && (sy = look(w - dv)) >= 0 && pairOK(dv, sy)) c--;
            if (dvd(w, dv, C->ainv[ad], C->alim[ad], q) && (sy = look(q)) >= 0 && pairOK(dv, sy)) c--;
            if (dv > w && (sy = look(dv - w)) >= 0 && pairOK(dv, sy)) c--;
            if (dv <= L - w && (sy = look(dv + w)) >= 0 && pairOK(dv, sy)) c--;
            if (w > 1) {
                if (dv >= w) { q = dv / w; if (q * w == dv && (sy = look(q)) >= 0 && pairOK(dv, sy)) c--; }
                if (mulLE(dv, w, L) && (sy = look(dv * w)) >= 0 && pairOK(dv, sy)) c--;
            }
        }
        return c;
    }
    // all w with x derivable from (w, a) in one triple (triwalk's invD, same conditions)
    static DI int invC(u64 x, u64 xinv, u64 xlim, u64 a, u64 ainv, u64 alim, u64 L, u64* o) {
        int n = 0; u64 q;
        if (x > a) o[n++] = x - a; else if (a > x) o[n++] = a - x;
        if (x <= L - a) o[n++] = x + a;
        if (a > 1) { if (dvd(x, a, ainv, alim, q)) o[n++] = q; if (a > x && dvd(a, x, xinv, xlim, q)) o[n++] = q; if (mulLE(x, a, L)) o[n++] = x * a; }
        return n;
    }
    DI void pushQ(bool p, int x) { pushZ(p, x); }
    // ---------------------------------------------------------------- deep step (triwalk's: three or four new values)
    // stock uses S1(K) exactly (sorted list + bloom); here: sorted list of S1(V) (pair-table keys with count >= 1)
    // plus K, "bit" = pair count >= 1, membership in S1(K) exact through countK. All candidates are checked exactly.
    static DI int lowerB(const u64* a, int n, u64 v) { int lo = 0, hi = n; while (lo < hi) { int mid = (lo + hi) >> 1; if (a[mid] < v) lo = mid + 1; else hi = mid; } return lo; }
    // triwalk's invX: all w with x derivable from (w, a) in one triple (plain division for a <= x)
    static DI int invP(u64 x, u64 xinv, u64 xlim, u64 a, u64 L, u64* o) {
        int n = 0; u64 q;
        if (x > a) o[n++] = x - a; else if (a > x) o[n++] = a - x;
        if (x <= L - a) o[n++] = x + a;
        if (a > 1) { if (a <= x) { q = x / a; if (q * a == x) o[n++] = q; } else if (dvd(a, x, xinv, xlim, q)) o[n++] = q; if (mulLE(x, a, L)) o[n++] = x * a; }
        return n;
    }
    DI const u64* buildSV(int& nb) {   // sorted unique (pair-table keys with count >= 1) + K, in C->sv or C->sv2
        u64* A = C->sv; u64* B = C->sv2; int cap = C->svcap, n = 0;
        u32 PT = 1u << C->pbits;
        for (u32 i0 = 0; i0 < PT; i0 += WW) { u32 i = i0 + lane(); bool p = false; u64 k = 0;
            if (i < PT) { k = ldcg(&C->pk[i]); p = k != 0 && (ldcg(&C->pc[i]) & CNTM) >= 1; }
            u32 m = ballot(p); if (p) { int pos = n + popc(m & ltmask()); if (pos < cap) A[pos] = k; } n += popc(m); }
        for (int i0 = 0; i0 < nal; i0 += WW) { int i = i0 + lane(); bool p = i < nal && LV(C->al[i]) != 255; u64 v = p ? C->av[i] : 0;
            u32 m = ballot(p); if (p) { int pos = n + popc(m & ltmask()); if (pos < cap) A[pos] = v; } n += popc(m); }
        if (n > cap) n = cap;
        wsync();
        int bits = 64 - clz64(L | 1);
        for (int sh = 0; sh < bits; sh += 4) {   // LSD radix sort, 4-bit digits, stable warp scatter
            int cnt[16];
#pragma unroll
            for (int v = 0; v < 16; v++) cnt[v] = 0;
            for (int i0 = 0; i0 < n; i0 += WW) { int i = i0 + lane(); int d = i < n ? (int)((A[i] >> sh) & 15) : 16;
#pragma unroll
                for (int v = 0; v < 16; v++) cnt[v] += popc(ballot(d == v)); }
            int off[16]; int acc = 0;
#pragma unroll
            for (int v = 0; v < 16; v++) { off[v] = acc; acc += cnt[v]; }
            for (int i0 = 0; i0 < n; i0 += WW) { int i = i0 + lane(); u64 k = i < n ? A[i] : 0; int d = i < n ? (int)((k >> sh) & 15) : 16;
#pragma unroll
                for (int v = 0; v < 16; v++) { u32 m = ballot(d == v); if (d == v) B[off[v] + popc(m & ltmask())] = k; off[v] += popc(m); } }
            wsync();
            u64* t = A; A = B; B = t;
        }
        int u = 0;   // unique: A sorted -> B
        for (int i0 = 0; i0 < n; i0 += WW) { int i = i0 + lane(); bool p = false; u64 k = 0;
            if (i < n) { k = A[i]; p = i == 0 || A[i - 1] != k; }
            u32 m = ballot(p); if (p) B[u + popc(m & ltmask())] = k; u += popc(m); }
        wsync();
        nb = u; return B;
    }
    // stock's take(): values needed; those in K are free, others must be in S1(K) unless listed last; returns the
    // number of new values (99: rejected), the new values in nv
    DI int takeEval(const u64* l, int m, u64 X, int nD, u64* nv) const {
        int n = 0;
        for (int i = 0; i < m; i++) { u64 v = l[i];
            if (v == X) return 99;
            int s = look(v);
            if (s >= 0) { if (LV(s) != 255) continue; if (!isGone(s)) return 99; }
            bool dup = false; for (int k = 0; k < n; k++) if (nv[k] == v) dup = true;
            if (dup) continue;
            if (i < m - 1 && countK(v, 1, nD) < 1) return 99;
            nv[n++] = v; }
        bool old = true; for (int k = 0; k < n; k++) if (look(nv[k]) < 0) old = false;
        return old ? 99 : n;
    }
    // warp-level reservoir over the candidates of all lanes: smallest n wins, ties uniformly at random
    DI void offerDeep(int n, const u64* nv, int lim, int& bestN, int& ties) {
        int mn = wmin(n);
        if (mn > lim || mn > bestN) return;
        if (mn < bestN) { bestN = mn; ties = 0; }
        bool p = n == mn; u32 m = ballot(p); int c = popc(m);
        ties += c;
        if ((int)rnd((u32)ties) < c) { int k = (int)rnd((u32)c);
            if (p && popc(m & ltmask()) == k) { for (int j = 0; j < 4; j++) C->rbc[RBC - 4 + j] = j < n ? nv[j] : 0; }
            wsync(); }
    }
    DI int deepStep(u64 X, u64 xinv, u64 xlim, int lim, int nD) {
        int nb; const u64* SV = buildSV(nb);
        int bestN = lim + 1, ties = 0, checks = 0;
        // A * B +- R with B in K (all) or sampled along the sorted list, A near X / B, R in K or S1
        for (int pass = 0; pass < 2 && checks < 20000; pass++) {
            int st = nb > 6000 ? nb / 6000 : 1, o = (int)rnd((u32)st);
            int cnt = pass == 0 ? nal : (nb - o + st - 1) / st;
            for (int i0 = 0; i0 < cnt && checks < 20000; i0 += WW) {
                int i = i0 + lane(); u64 B = 0; bool ok = false;
                if (i < cnt) { if (pass == 0) { if (LV(C->al[i]) != 255) { B = C->av[i]; ok = true; } } else { B = SV[o + (i64)i * st]; ok = true; } }
                ok = ok && B >= 2 && B <= X;
                if (pass == 1 && !wany(ok || (i < cnt && B < 2))) break;   // sorted: everything after exceeds X
                int c = ok ? lowerB(SV, nb, X / B) : 0;
                for (int d = -3; d <= 3; d++) {
                    int n = 99; u64 nv[4];
                    bool cand = false; u64 A = 0, Pp = 0, R = 0;
                    if (ok) { i64 ix = (i64)c + d;
                        if (ix >= 0 && ix < nb) { A = SV[ix];
                            if (A >= 2 && mulLE(A, B, L)) { Pp = A * B;
                                if (Pp != X) { R = Pp > X ? Pp - X : X - Pp;
                                    if (R != X) { int sr = look(R); cand = (sr >= 0 && LV(sr) != 255) || pairCount(R) >= 1; } } } } }
                    u32 m = ballot(cand); checks += popc(m);
                    if (cand) { u64 l[4] = {A, B, R, Pp}; n = takeEval(l, 4, X, nD, nv); }
                    offerDeep(n, nv, lim, bestN, ties);
                }
            }
        }
        // (w1 op w2) op a and ((w1 op c) op b) op a for sampled a in K
        if (lim >= 3 && X < (1ULL << 40)) for (int rep = 0; rep < 6; rep++) {
            int ia = -1; for (int t = 0; t < 64; t++) { int i = (int)rnd((u32)nal); if (LV(C->al[i]) != 255) { ia = i; break; } }
            if (ia < 0) break;
            u64 ys[5]; int ny = invC(X, xinv, xlim, C->av[ia], C->ainv[ia], C->alim[ia], L, ys);
            for (int iy = 0; iy < ny; iy++) { u64 y = ys[iy]; if (look(y) >= 0) continue;
                u64 yinv, ylim; mkDv(y, yinv, ylim);
                if (rep < 2) {   // w1 along the sorted list (at most dscan of them, random start), w2 with y = w1 op w2
                    int span = nb < C->dscan ? nb : C->dscan, o = (int)rnd((u32)(nb ? nb : 1));
                    for (int j0 = 0; j0 < span && checks < 20000; j0 += WW) {
                        int j = j0 + lane(); u64 w1 = 0, c2[5]; int n2 = 0;
                        if (j < span) { int q = o + j; if (q >= nb) q -= nb; w1 = SV[q]; n2 = invP(y, yinv, ylim, w1, L, c2); }
                        for (int k = 0; k < 5; k++) {
                            bool cand = k < n2 && c2[k] != w1 && pairCount(c2[k]) >= 1;
                            u32 m = ballot(cand); checks += popc(m);
                            int n = 99; u64 nv[4];
                            if (cand) { u64 l[3] = {w1, c2[k], y}; n = takeEval(l, 3, X, nD, nv); }
                            offerDeep(n, nv, lim, bestN, ties);
                        }
                    }
                } else {
                    for (int r2 = 0; r2 < 12; r2++) {
                        int ib = -1; for (int t = 0; t < 64; t++) { int i = (int)rnd((u32)nal); if (LV(C->al[i]) != 255) { ib = i; break; } }
                        if (ib < 0) break;
                        u64 zs[5]; int nz2 = invC(y, yinv, ylim, C->av[ib], C->ainv[ib], C->alim[ib], L, zs);
                        for (int iz = 0; iz < nz2; iz++) { u64 z = zs[iz]; if (look(z) >= 0) continue;
                            u64 zinv, zlim; mkDv(z, zinv, zlim);
                            for (int j0 = 0; j0 < nal && checks < 20000; j0 += WW) {
                                int j = j0 + lane(); u64 c1[5]; int n1 = 0;
                                if (j < nal && LV(C->al[j]) != 255) n1 = invC(z, zinv, zlim, C->av[j], C->ainv[j], C->alim[j], L, c1);
                                for (int k = 0; k < 5; k++) {
                                    bool cand = k < n1 && pairCount(c1[k]) >= 1;
                                    u32 m = ballot(cand); checks += popc(m);
                                    int n = 99; u64 nv[4];
                                    if (cand && countK(c1[k], 1, nD) >= 1) {   // stock: {w1, z, y}, three new values
                                        nv[0] = c1[k]; nv[1] = z; nv[2] = y; n = 3;
                                        for (int h = 0; h < 3; h++) { int sv_ = look(nv[h]); if (nv[h] == X || (sv_ >= 0 && !isGone(sv_))) n = 99; }
                                        bool old = true; for (int h = 0; h < 3; h++) if (look(nv[h]) < 0) old = false;
                                        if (old) n = 99; }
                                    offerDeep(n, nv, lim, bestN, ties);
                                }
                            }
                        }
                    }
                }
            }
        }
        return bestN <= lim && ties > 0 ? bestN : 0;
    }
    DI bool rebuildMove() {
        rbCalls++;
        int x; for (int t = 0;; t++) { x = C->al[rnd((u32)nal)]; if (!isFree(x)) break; if (t > 64) return false; }
        // phase 1: remove (tentatively) up to 6 values that only exist to derive x, treating x as free
        nz = 0; nG = 0; int nun = 0; u8 gl[6];
        { u32 sx = sup[x]; pushQ(lane() == 0, sx & 255); pushQ(lane() == 0, sx >> 8); }
        wsync();
        while (nz > 0 && nG < 6) {
            int j = (int)rnd((u32)nz); int r = S->z[j];
            wsync(); if (lane() == 0) S->z[j] = S->z[nz - 1]; nz--; wsync();
            if (isGone(r) || !removable(r)) continue;
            if (!tryRemoveT<true>(r, x)) continue;
            int nrec = 0; for (int i = lane(); i < nal; i += WW) { int l = LV(C->al[i]); if (l >= 1 && l < 255) nrec++; }
            nrec = wsum(nrec);
            if (nun + nrec > NV) break;
            for (int i0 = 0; i0 < nal; i0 += WW) {
                int i = i0 + lane(); bool p = false; int y = 0; u32 o = 0;
                if (i < nal) { y = C->al[i]; int l = LV(y); if (l >= 1 && l < 255) { p = true; o = sup[y]; } }
                u32 m = ballot(p);
                if (p) { C->undoL[nun + popc(m & ltmask())] = (u32)y | o << 8; sup[y] = S->nsup[y]; }
                nun += popc(m);
                pushQ(p && y != x, y); pushQ(p && (int)(o & 255) != x, o & 255); pushQ(p && (int)(o >> 8) != x, o >> 8);
            }
            { u32 o = sup[r]; if (o != 0xFFFF) { pushQ(lane() == 0 && (int)(o & 255) != x, o & 255); pushQ(lane() == 0 && (int)(o >> 8) != x, o >> 8); } }
            if (lane() == 0) S->bG[r >> 5] |= 1u << (r & 31);
            gl[nG++] = (u8)r;
            wsync();
        }
        nz = 0;
        int f = nG;
#ifndef __CUDACC__
        fH[f < 7 ? f : 7]++;
#endif
        bool up1 = (nal - nStart) + 1 <= best + C->cap;
        bool found = false; u64 W1 = 0, W2 = 0; u64 Wl[4] = {0, 0, 0, 0}; int nW = 0;
        if (f >= 2 || (f == 1 && up1 && rnd(4) == 0)) {
            rbPh2++;
            tryRemoveT<true>(x, NONE);   // D = what is not derivable without x and the gone values (LV 255)
            int nD = 0;
            for (int i0 = 0; i0 < nal; i0 += WW) { int i = i0 + lane(); bool p = i < nal && LV(C->al[i]) == 255; u32 m = ballot(p);
                if (p) C->Dl[nD + popc(m & ltmask())] = C->al[i]; nD += popc(m); }
            wsync();
            u64 X = C->val[x]; int ix = C->apos[x]; u64 xinv = C->ainv[ix], xlim = C->alim[ix];
#if !defined(__CUDACC__) && defined(GW_DEBUG_RB)
            dbgRB(*this, x, nD);
#endif
            // one new value w with x = w op a, w = b op c (a, b, c in K)
            int nc = 0;
            for (int i0 = 0; i0 < nal; i0 += WW) {
                int i = i0 + lane(); u64 cd[5]; int ncd = 0;
                if (i < nal && LV(C->al[i]) != 255) ncd = invC(X, xinv, xlim, C->av[i], C->ainv[i], C->alim[i], L, cd);
                for (int k = 0; k < 5; k++) {
                    bool ok = false; u64 w = 0;
                    if (k < ncd) { w = cd[k]; if (w != X) { int s = look(w); if (s < 0 || isGone(s)) ok = countK(w, 2, nD) >= 1; } }
                    u32 m = ballot(ok);
                    if (ok) { int pos = nc + popc(m & ltmask()); if (pos < RBC) C->rbc[pos] = w; }
                    nc += popc(m);
                }
            }
            wsync();
            if (nc > 0) { W1 = C->rbc[rnd((u32)(nc < RBC ? nc : RBC))]; found = true; rbW1++; }
            else if (C->g2 && (f >= 2 || up1)) {
                // two new values: x = w2 op a, w2 = w1 op b, w1 = c op d (a, b, c, d in K), w2 brand new
                int nh = 0, npc = 0; int off = (int)rnd((u32)nal);
                for (int ii = 0; ii < nal && nh < C->offCap; ii++) {
                    int i = ii + off; if (i >= nal) i -= nal;
                    if (LV(C->al[i]) == 255) continue;
                    u64 c2[5]; int n2 = invC(X, xinv, xlim, C->av[i], C->ainv[i], C->alim[i], L, c2);
                    for (int k2 = 0; k2 < n2; k2++) {
                        u64 w2 = c2[k2]; if (w2 == X || look(w2) >= 0) continue;
                        u64 w2inv, w2lim; mkDv(w2, w2inv, w2lim);
                        for (int j0 = 0; j0 < nal; j0 += WW) {
                            int j = j0 + lane(); u64 c1[5]; int n1 = 0;
                            if (j < nal && LV(C->al[j]) != 255) n1 = invC(w2, w2inv, w2lim, C->av[j], C->ainv[j], C->alim[j], L, c1);
                            for (int k = 0; k < 5; k++) {
                                bool ok = false; u64 w1 = 0;
                                if (k < n1) { w1 = c1[k]; if (w1 != X && w1 != w2) { int s = look(w1); if (s < 0 || isGone(s)) ok = countK(w1, 1, nD) >= 1; } }
                                u32 m = ballot(ok);
                                if (ok) { int pos = npc + popc(m & ltmask()); if (2 * pos + 1 < RBC) { C->rbc[2 * pos] = w1; C->rbc[2 * pos + 1] = w2; } }
                                npc += popc(m); nh += popc(m);
                            }
                        }
                    }
                }
                wsync();
                if (npc > 0) { int m = npc < RBC / 2 ? npc : RBC / 2; int k = (int)rnd((u32)m); W1 = C->rbc[2 * k]; W2 = C->rbc[2 * k + 1]; found = true; rbG2++; }
            }
            // deep step: three or four new values
            int lim = f + (up1 ? 1 : 0);
            if (!found && lim >= 3 && f >= 2 && C->deepP > 0.f && (float)(next() >> 40) < C->deepP * 16777216.f) {
                dCalls++;
                int g = deepStep(X, xinv, xlim, lim, nD);
                if (g > 0) { found = true; dHit++; nW = g; for (int j = 0; j < 4; j++) Wl[j] = C->rbc[RBC - 4 + j]; }
            }
        }
        // restore the tentative removals
        wsync();
        if (lane() == 0) for (int k = nun - 1; k >= 0; k--) { u32 e = C->undoL[k]; sup[e & 255] = (u16)(e >> 8); }
        for (int k = lane(); k < NW; k += WW) S->bG[k] = 0;
        nG = 0;
        wsync();
        if (!found) return false;
        rbHit++;
        // apply: add the new values (w1 first), then remove the values of phase 1 if they are no longer needed
        bool isDeep = nW > 0;
        if (!isDeep) { Wl[0] = W1; Wl[1] = W2; nW = W2 ? 2 : 1; }
        nz = 0; int added[4] = {NONE, NONE, NONE, NONE}, nadd = 0;
        for (int pass = 0; pass < 2 && nadd < nW; pass++)   // a value whose operands are not there yet is retried once
            for (int h = 0; h < nW; h++) {
                u64 w = Wl[h]; if (!w || look(w) >= 0) continue;
                enumerate(w);
                if (nrel > RELMAX || nrel == 0 || nal >= NV - 3 || nT + nrel > NT - 8) continue;
                int s = addLight(w, true);
                if (sup[s] == 0xFFFF) { rollbackAdd(s); continue; }
                pairsUpd(s, 1); added[nadd++] = s;
            }
        int removed = 0;
        for (int k = 0; k < f; k++) {
            int r = gl[k];
            if (!removable(r) || r == added[0] || r == added[1] || r == added[2] || r == added[3]) continue;
            computeC(); if (bitC(r)) continue;
            if (tryRemove(r)) { commitRemove(r); removed++; }
        }
        int net = nadd - removed;
        if (net > (up1 ? 1 : 0)) {
            for (int k = nadd - 1; k >= 0; k--) { int s = added[k]; if (removable(s) && tryRemove(s)) commitRemove(s); }
            nz = 0; return false;
        }
        rbAcc++; if (isDeep) dAcc++;
        int r2 = pruneZeroed(NONE); if (net - r2 < 0) rbGain++;
        onState();
        return true;
    }
    // ---------------------------------------------------------------- the swap move with annealing acceptance
    DI void proposal(u64 w) {
        enumerate(w);
        if (nrel > RELMAX) { relOvf++; return; }
        if (nrel < 2) return;
        bool der = false;
        for (int j = lane(); j < nrel; j += WW) if ((S->rel[j] >> 16) < 4) der = true;
        if (!wany(der)) return;
        if (nal >= NV - 3 || nT + nrel > NT - 8) return;
        // candidates: removable partners in the supports of the values w helps
        for (int k = lane(); k < NW; k += WW) S->bLST[k] = 0;
        wsync();
        for (int j = lane(); j < nrel; j += WW) {
            u32 r = S->rel[j]; int k = r >> 16, y = r & 255, z = (r >> 8) & 255;
            for (int h = 0; h < 2; h++) { int x = h ? y : z; if (h && k >= 4) break; if (isFree(x)) continue;
                u32 sp = sup[x]; int p = sp & 255, q = sp >> 8;
                if (removable(p)) aOr(&S->bLST[p >> 5], 1u << (p & 31));
                if (removable(q)) aOr(&S->bLST[q >> 5], 1u << (q & 31)); }
        }
        wsync();
        bool upOK = next() < upThr;
        int s = addLight(w, true);
        computeC();
        int nu = 0;
        for (int k0 = 0; k0 < NW; k0 += WW) { int k = k0 + lane(); u32 bits = k < NW ? (S->bLST[k] & ~S->bC[k]) : 0u; int c = popc(bits);
            int pos = nu + wexscan(c); while (bits) { int b = ctz32(bits); bits &= bits - 1; S->lst[pos++] = (u8)(k * 32 + b); } nu += wsum(c); }
        wsync();
        if (nu == 0 && !upOK) { rollbackAdd(s); return; }
        int u = -1;
        while (nu > 0) {
            int j = (int)rnd((u32)nu); int x = S->lst[j];
            wsync(); if (lane() == 0) S->lst[j] = S->lst[nu - 1]; nu--; wsync();
            if (tryRemove(x)) { u = x; break; }
        }
        if (u < 0 && !upOK) { rollbackAdd(s); return; }
        pairsUpd(s, 1);
        if (u >= 0) {
            swaps++; nz = 0;
            commitRemove(u);
            int r = pruneZeroed(s);
            accSince++; if (C->critFull > 0 && accSince % C->critFull == 0) r += pruneAll(s);
            if (r) onState();
        } else { ups++; nz = 0; }
    }
    static DI i64 nowNs() {
#if defined(__CUDACC__) && !defined(FAKECUDA)
        u64 t; asm volatile("mov.u64 %0, %%globaltimer;" : "=l"(t)); return (i64)t;
#else
        return 0;
#endif
    }
    DI void runSlice(i64 nit, i64 deadline = 0) {   // deadline: globaltimer ns (device only)
        for (i64 it = 0; it < nit; it++) {
            if (deadline && (it & 7) == 0) { bool stop = nowNs() > deadline; if (wany(stop)) break; }
            iters++;
            if (runProp >= C->runLen) loadInit();
            if ((it & 63) == 0) updThr();
            if (ldcg(&C->used) > C->pthr || C->povf) rebuildPairs();
            if (C->rbEvery > 0 && (it % C->rbEvery) == 0) { rebuildMove(); if (ldcg(&C->used) > C->pthr || C->povf) rebuildPairs(); }
            u64 w = sample();
            if (!w) { loadInit(); continue; }
            if (w == 1 || look(w) >= 0) continue;
            prop++; runProp++;
#ifndef __CUDACC__
            costSum += nal - nStart;
#endif
            proposal(w);
        }
    }
};
}  // namespace gw
