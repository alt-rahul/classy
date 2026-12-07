// tw_rex: replica-exchange triwalk (this file: tw_rex_fast.cpp, the tw_rex design on top of the sped-up triwalk).
// Based on goodpjw2008's triwalk (Kaggle santa-2026-dag-lns-programs, Apache License 2.0), as shipped in our
// kaggle/engines/tri/triwalk.cpp (with our radix sort and hot-path speed-ups; same outputs). Replica exchange added by us, 7 Dec 2026:
//  - every Engine has its own rng stream (member `rng`, was a global);
//  - Engine::run is split into startRun() + step(nIter, pUp, deadline): exactly triwalk's main-loop body in --pu0 mode with the
//    up-move probability fixed at pUp for the step and no cycle reload; the rebuild move (--rb, --deep) runs inside the step on the
//    engine's own clock; the periodic 48-register feasibility check (and rollback) runs only while chkOn (the --chkcold coldest);
//  - main() runs R replicas (--reps) of one puzzle in one process at fixed up-move probabilities p_0 < ... < p_{R-1}, geometric
//    between --pmin and --pmax; every --xevery loop iterations per replica, neighbours (k, k+1) (even / odd pairs alternately)
//    exchange with probability min(1, (p_k / p_{k+1})^(E_{k+1} - E_k)), E = cost = |V \ starts| (beta = -ln pUp, i.e.
//    pUp = exp(-1/T)). An exchange swaps the pUp assignment of the two replicas, not their states.
//  - adaptive ladder (--adapt 1, default): the ends stay at pmin / pmax, the gaps in beta move towards equal exchange acceptance;
//  - exploration probe (instrumentation, no rng): most values outside the input set in a visited state of cost <= best (+1).
//  - a record (cost below the global best) is checked with triwalk's 48-register schedule(out, 3, 60000) in the replica that
//    found it; the best schedulable program over all replicas is kept.
// Input and output as triwalk: P blocks on stdin; per puzzle at most one block on stdout at the end, "R id n_old n_new" (strictly
// shorter) or "V id n_old n" (equal-length end state); summary line on stderr. --time is the budget of all replicas together.
// ---------------------------------------------------------------------------------------------------------------------------------
// Original header (triwalk):
// Modified by us (2026-12-07): the deep step's std::sort is replaced by an equivalent LSD radix sort (radixSort); outputs are identical.
// Modified by us (2026-12-07): hot-path speed-ups, outputs identical: sparse reset of the bits_ bloom filter, one hash per S1 put, reused scratch buffers, flat users lists in annealOrder (ideas from johntaylorai's triwalk2.cpp, CC0); ours: tryRemove decides the outcome order-free from kids lists and partner pairs (original order rerun on success), division-free divisibility tests, resizable prefetched S1 table, packed and prefetched pair table, monotone lower_bound in the deep step.
// Modified by us (2026-12-07): replica exchange (tw_rex): per-replica rng, run() split into startRun() + step(), R replicas on an adaptive ladder of fixed up-move probabilities with Metropolis exchange, register check only on the --chkcold coldest replicas, one block at the end, also on SIGTERM (see above and research/round9/rex/NOTES.md).
// Modified by us (2026-12-07, round 12): about 1.5x faster again, outputs identical (same rng stream, same accepted states): cached failure certificates (traps) answer most failing tryRemove calls, kept valid by per-slot change clocks (trapFails, checked against the full test under -DCHECKFAST); S1(K) build with branch-free rows, an 8-slot-per-cache-line membership table and whole-array clears on big builds; the deep step sorts only the values <= X (plus the 4 smallest above X) with an 8-bit LSD radix sort (radixSortN, replaces radixSort); the K-inverse candidates (invDK) come from a vectorised kernel (AVX-512 or AVX2 by compile target, scalar otherwise) in the original order.
// Modified by us (2026-12-07, round 12 regcheck): the 48-register checks no longer trust one short schedule() run. When the
// periodic check (programs with >= 150 values) or onState's schedule fails, a stronger scheduler (strongSchedule: order + derivation
// annealing with a smooth energy and moves focused on the fullest steps, own rng stream srng) gets --strong (default 100000) /
// --strongos (default 1000000) iterations before the walk rolls back or drops the state (its CPU is capped at --strongshare,
// default 0.25, of the run plus 1 s; tw_rex: of each replica's share). A shorter set that still does not fit is kept (--walls, default 8) and printed at the end as "W id cost n v1 .. vn" for an offline landing step. The equal-length end
// state (V block) gets the same retry (--strong iterations). While the cheap checks pass nothing changes (the walk's rng stream is
// untouched); --strong 0 --strongos 0 --walls 0 gives the previous behaviour.
// triwalk: annealing over VALUE SETS instead of programs.
// A state is only the set V of values a program computes. a+b=c and a*b=c inside V are "triples": any two members give the third
// (c=a+b, a=c-b, b=c-a; c=a*b, a=c/b, b=c/a), so V is a valid program iff the triple closure of the starting values is V.
// Cost = |V \ starts|. Derivation choice and instruction order are implicit, so all programs with the same values are one state.
// Moves: add a value w that takes part in >= 2 triples of V (one to derive it, one to help somebody else), then drop a value that
// is no longer needed. Candidates w are kept incrementally in a pair table (counts of every y+z, |y-z|, y*z, y/z over V).
// Input: our P-block text format (src/pfmt.py); output: R blocks for strictly shorter, register-feasible programs.
#include <bits/stdc++.h>
#include <immintrin.h>
using namespace std;
typedef unsigned long long u64; typedef long long ll;
static bool CPU_CLOCK = false;
static inline double now() { timespec t; clock_gettime(CPU_CLOCK ? CLOCK_PROCESS_CPUTIME_ID : CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }
struct Rng { u64 s; u64 next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s; } u64 operator()(u64 n) { return (u64)(((unsigned __int128)next() * n) >> 64); } double u() { return (next() >> 11) * 0x1.0p-53; } };
static u64 splitmix(u64 x) { x += 0x9E3779B97F4A7C15ULL; x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ULL; x = (x ^ (x >> 27)) * 0x94D049BB133111EBULL; return x ^ (x >> 31); }
static volatile sig_atomic_t STOP = 0;
static void onSignal(int) { STOP = 1; }
struct Puzzle { string id; vector<u64> start, targets; u64 L; int regs; vector<array<int, 4>> prog; };
static bool readPuzzle(istream& in, Puzzle& p) {
    string tag; if (!(in >> tag) || tag != "P") return false;
    int k, m; in >> p.id >> k; p.start.resize(k); for (auto& x : p.start) in >> x;
    in >> m; p.targets.resize(m); for (auto& x : p.targets) in >> x;
    int n; in >> p.L >> p.regs >> n; p.prog.resize(n);
    for (auto& x : p.prog) { string op; in >> op >> x[1] >> x[2] >> x[3]; x[0] = op[0]; }
    return true;
}
static const int MV = 512, MT = 1 << 14, HC = 4096;
static void radixSortN(u64* v, size_t n) {   // LSD radix sort of a raw array, 8-bit digits, all counts in one pass; same result as std::sort
    if (n < 64) { sort(v, v + n); return; }
    static vector<u64> tmp; if (tmp.size() < n) tmp.resize(n); u64 orv = 0; for (size_t i = 0; i < n; i++) orv |= v[i];
    int np = (64 - __builtin_clzll(orv | 1) + 7) / 8; static uint32_t cnt[8][256]; memset(cnt, 0, sizeof(uint32_t) * 256 * np);
    for (size_t i = 0; i < n; i++) { u64 x = v[i]; for (int p = 0; p < np; p++) cnt[p][(x >> (8 * p)) & 255]++; }
    u64* src = v; u64* dst = tmp.data(); int passes = 0;
    for (int p = 0; p < np; p++) { uint32_t* c = cnt[p]; bool one = false; for (int d = 0; d < 256; d++) if (c[d] == n) { one = true; break; } if (one) continue;   // constant digit
        uint32_t sum = 0; for (int d = 0; d < 256; d++) { uint32_t t = c[d]; c[d] = sum; sum += t; }
        int sh = 8 * p; for (size_t i = 0; i < n; i++) { u64 x = src[i]; dst[c[(x >> sh) & 255]++] = x; }
        swap(src, dst); passes++; }
    if (passes & 1) memcpy(v, tmp.data(), n * sizeof(u64));
}
static inline u64 hsh(u64 v) { return v * 0x9E3779B97F4A7C15ULL; }
// exact divisibility without a hardware divide (Granlund-Montgomery): d = 2^k * o, o odd, inv = o^-1 mod 2^64, lim = (2^64-1)/o;
// d | n  <=>  the low k bits of n are 0 and (n >> k) * inv (mod 2^64) <= lim, and then that product is n / d
struct Dv { u64 inv, lim; u64 kmask; int k; };
static inline Dv mkDv(u64 d) { Dv r; r.k = __builtin_ctzll(d); u64 o = d >> r.k, x = o; for (int i = 0; i < 5; i++) x *= 2 - o * x; r.inv = x; r.lim = ~0ULL / o; r.kmask = (1ULL << r.k) - 1; return r; }
static inline bool dvd(u64 n, const Dv& v, u64& q) { if (n & v.kmask) return false; u64 t = (n >> v.k) * v.inv; if (t > v.lim) return false; q = t; return true; }
static inline bool mulLE(u64 x, u64 a, u64 L) { return (unsigned __int128)x * a <= L; }   // x <= L / a for a >= 1

struct U64Buf {   // fixed-capacity u64 list (s1): no capacity checks on push
    u64* p = nullptr; size_t n = 0;
    explicit U64Buf(size_t cap) { p = (u64*)malloc(cap * sizeof(u64)); }
    ~U64Buf() { free(p); }
    U64Buf(const U64Buf&) = delete; U64Buf& operator=(const U64Buf&) = delete;
    size_t size() const { return n; } bool empty() const { return !n; } void clear() { n = 0; }
    u64* begin() const { return p; } u64* end() const { return p + n; } u64& operator[](size_t i) const { return p[i]; }
};
// mask of the 8 slots of a 64-byte bucket equal to v
static inline unsigned eq8(const u64* q, u64 v) {
#if defined(__AVX512F__)
    return _mm512_cmpeq_epu64_mask(_mm512_load_si512((const void*)q), _mm512_set1_epi64((long long)v));
#elif defined(__AVX2__)
    __m256i vv = _mm256_set1_epi64x((long long)v);
    unsigned a = _mm256_movemask_pd(_mm256_castsi256_pd(_mm256_cmpeq_epi64(_mm256_load_si256((const __m256i*)q), vv)));
    unsigned b = _mm256_movemask_pd(_mm256_castsi256_pd(_mm256_cmpeq_epi64(_mm256_load_si256((const __m256i*)(q + 4)), vv)));
    return a | b << 4;
#elif defined(__SSE4_1__)
    __m128i vv = _mm_set1_epi64x((long long)v); unsigned m = 0;
    for (int i = 0; i < 4; i++) m |= (unsigned)_mm_movemask_pd(_mm_castsi128_pd(_mm_cmpeq_epi64(_mm_load_si128((const __m128i*)(q + 2 * i)), vv))) << (2 * i);
    return m;
#else
    unsigned m = 0; for (int i = 0; i < 8; i++) m |= (unsigned)(q[i] == v) << i; return m;
#endif
}

struct PairTable {   // value -> number of relations with pairs of V; candidates = values with count >= 2
    struct Ent { u64 key; int cnt, pos; };   // one 16-byte slot instead of three parallel arrays (same probing)
    int bits = 0; u64 mask = 0; vector<Ent> tab; size_t used = 0; vector<u64> cand;
    void init(int b) { bits = b; mask = (1ULL << b) - 1; tab.assign(mask + 1, Ent{0, 0, -1}); used = 0; cand.clear(); }
    inline size_t find(u64 v) const { size_t i = hsh(v) >> (64 - bits); while (tab[i].key && tab[i].key != v) i = (i + 1) & mask; return i; }
    inline void prefetch(u64 v) const { __builtin_prefetch(&tab[hsh(v) >> (64 - bits)], 1); }
    inline void inc(u64 v) {
        size_t i = find(v); Ent& e = tab[i]; if (!e.key) { e.key = v; used++; }
        if (++e.cnt == 2) { e.pos = cand.size(); cand.push_back(v); }
    }
    inline void dec(u64 v) {
        size_t i = find(v); Ent& e = tab[i];
        if (--e.cnt == 1) { int p = e.pos; u64 last = cand.back(); cand.pop_back(); if (last != v) { cand[p] = last; tab[find(last)].pos = p; } e.pos = -1; }
    }
};

struct Engine {
    Rng rng{88172645463325252ULL};   // rex: one stream per replica (was a global)
    const Puzzle& P; u64 L;
    u64 val[MV]; bool alive[MV], isS[MV], isT[MV]; int apos[MV], al[MV]; u64 av[MV]; Dv avd[MV]; int nal = 0; vector<int> freeS; int nStart = 0, one = -1;
    u64 hk[HC]; int16_t hv[HC];
    int16_t ta[MT], tb[MT], tc[MT], tx[MT]; uint8_t tt[MT]; int16_t tpa[MT], tpb[MT], tpc[MT]; vector<int> freeT; int tHigh = 0, nTri = 0;
    uint8_t smask[MT];    // bit 0/1/2: sup[ta/tb/tc[t]] == t (kept in step with every write of sup[] by setSup and addTri)
    // incP: parallel to inc[x], the two partners p | q << 16 that derive x in that triple (SENT, SENT: none); positions 0..3 inline
    // (unused ones hold SENTP), the rest in incPV[x]. kids[v]: the values y != v whose support triple sup[y] contains v (what
    // tryRemove(v) marks lost first); kc[v] of them, the first 4 inline (unused ones hold SENT), the rest in kidsV[v].
    static constexpr uint32_t SENTP = (uint32_t)MV | (uint32_t)MV << 16;
    uint32_t incPA[MV][4]; vector<uint32_t> incPV[MV]; int16_t kidsA[MV][4]; int kc[MV]; vector<int16_t> kidsV[MV];
    inline uint32_t getP(int x, int p) const { return p < 4 ? incPA[x][p] : incPV[x][p - 4]; }
    inline void setP(int x, int p, uint32_t v) { if (p < 4) incPA[x][p] = v; else incPV[x][p - 4] = v; }
    inline void pushP(int x, int p, uint32_t v) { if (p < 4) incPA[x][p] = v; else incPV[x].push_back(v); }   // p = new last position
    inline void popP(int x, int p) { if (p < 4) incPA[x][p] = SENTP; else incPV[x].pop_back(); }               // p = old last position
    inline int getK(int v, int j) const { return j < 4 ? kidsA[v][j] : kidsV[v][j - 4]; }
    inline void kidAdd(int v, int y) { int k = kc[v]++; if (k < 4) kidsA[v][k] = y; else kidsV[v].push_back(y); }
    inline void kidDel(int v, int y) { int n = kc[v], j = 0; while (j < n && getK(v, j) != y) j++; if (j == n) return;
        int last = getK(v, n - 1); if (j < 4) kidsA[v][j] = last; else kidsV[v][j - 4] = last;
        if (n - 1 < 4) kidsA[v][n - 1] = SENT; else kidsV[v].pop_back(); kc[v] = n - 1; }
    static constexpr int SENT = MV;   // a slot that is always lost
    vector<int> inc[MV]; int deg[MV], crit[MV]; PairTable pt;
    vector<int> zeroed;   // values worth testing for removal after a move
    int sup[MV];          // acyclic choice of one deriving triple per value (-1 for starts and 1)
    // failure certificates of tryRemove (see trapFails): chg[x] = clock of the last event that can make x derivable in a new way
    // (a triple added to x, x born / died, x's support set to none); trapB[u] = cached trap of u, valid as of clock trapT[u]
    u64 clk = 1, chg[MV], trapT[MV], trapB[MV][8]; int nGone = 0, propS = -1;
    inline void bump(int x) { chg[x] = ++clk; }
    ll stProp = 0, stU = 0, stSwap = 0, stUp = 0, stClos = 0, stClos2 = 0, stDown = 0, stReb = 0, stSched = 0, stSchedFail = 0;

    ~Engine() { free(s1k); }   // s1k is aligned_alloc'ed in the constructor
    Engine(const Engine&) = delete; Engine& operator=(const Engine&) = delete;
    Engine(const Puzzle& p) : P(p), L(p.L) {
        memset(hk, 0, sizeof hk); memset(alive, 0, sizeof alive); memset(isS, 0, sizeof isS); memset(isT, 0, sizeof isT);
        for (int i = MV - 1; i >= 0; i--) freeS.push_back(i);
        for (int i = 0; i < MV; i++) { kc[i] = 0; for (int j = 0; j < 4; j++) { incPA[i][j] = SENTP; kidsA[i][j] = SENT; } }   // sentinels: branch-free blocks of 4 below
        for (int i = MT - 1; i >= 0; i--) freeT.push_back(i);
        memset(deg, 0, sizeof deg); memset(crit, 0, sizeof crit);
        memset(chg, 0, sizeof chg); memset(trapT, 0, sizeof trapT); memset(sup, 255, sizeof sup); memset(smask, 0, sizeof smask); memset(lost, 0, sizeof lost); lost[SENT] = true;
        bits_.assign((1ULL << BB) >> 6, 0); bitsBlk.assign((1ULL << BB) >> 12, 0); s1k = (u64*)aligned_alloc(64, sizeof(u64) << SBX); memset(s1k, 0, sizeof(u64) << SBX);
    }
    inline int tbits(int t, int y) const { return (ta[t] == y) | (tb[t] == y) << 1 | (tc[t] == y) << 2; }
    inline void kidsOp(int t, int y, bool add) {   // y is (add) / is no longer (remove) a kid of every other distinct member of t
        int a = ta[t], b = tb[t], c = tc[t], m[3], nm = 0; m[nm++] = a; if (b != a) m[nm++] = b; if (c != a && c != b) m[nm++] = c;
        for (int i = 0; i < nm; i++) if (m[i] != y) { if (add) kidAdd(m[i], y); else kidDel(m[i], y); }
    }
    inline void supKids(int t, int m, bool add) {   // kids of the members whose smask bit (in m) is set
        int a = ta[t], b = tb[t], c = tc[t];
        if (m & (a == b ? 3 : 1)) kidsOp(t, a, add);
        if (b != a && (m & 2)) kidsOp(t, b, add);
        if (c != a && c != b && (m & 4)) kidsOp(t, c, add);
    }
    inline void setSup(int y, int t) {
        int o = sup[y]; if (o >= 0) { int bt = smask[o] & tbits(o, y); if (bt) { smask[o] &= ~bt; kidsOp(o, y, false); } }
        sup[y] = t; if (t < 0) bump(y); if (t >= 0) { int bt = tbits(t, y); if (bt && !(smask[t] & bt)) { smask[t] |= bt; kidsOp(t, y, true); } }
    }
    inline uint32_t pqOf(int t, int x) const {
        int a = ta[t], b = tb[t], c = tc[t];
        if (a == b) return c == x ? (uint32_t)a | (uint32_t)a << 16 : (uint32_t)SENT | (uint32_t)SENT << 16;
        return x == a ? (uint32_t)b | (uint32_t)c << 16 : x == b ? (uint32_t)a | (uint32_t)c << 16 : (uint32_t)a | (uint32_t)b << 16;
    }
    inline int look(u64 v) const { size_t i = hsh(v) >> 52; while (hk[i]) { if (hk[i] == v) return hv[i]; i = (i + 1) & (HC - 1); } return -1; }
    void hput(u64 v, int s) { size_t i = hsh(v) >> 52; while (hk[i]) i = (i + 1) & (HC - 1); hk[i] = v; hv[i] = s; }
    void hdel(u64 v) {
        size_t i = hsh(v) >> 52; while (hk[i] != v) i = (i + 1) & (HC - 1);
        size_t j = i;
        for (;;) { j = (j + 1) & (HC - 1); if (!hk[j]) break; size_t k = hsh(hk[j]) >> 52; if (((j - k) & (HC - 1)) >= ((j - i) & (HC - 1))) { hk[i] = hk[j]; hv[i] = hv[j]; i = j; } }
        hk[i] = 0;
    }
    inline bool fre(int x) const { return isS[x] || x == one; }
    inline bool derives(int t, int x) const { return ta[t] != tb[t] || tc[t] == x; }
    int sole(int x) const { for (int t : inc[x]) if (derives(t, x)) return t; return -1; }
    inline void critAdd(int t, int x, int d) {
        int a = ta[t], b = tb[t], c = tc[t];
        if (a != x) crit[a] += d;
        if (b != x && b != a) crit[b] += d;
        if (c != x) crit[c] += d;
    }
    void addTri(int a, int b, int c, int type) {
        int t = freeT.back(); freeT.pop_back(); tHigh = max(tHigh, t + 1); nTri++;
        int D[3], nd = 0; if (a == b) D[nd++] = c; else { D[0] = a; D[1] = b; D[2] = c; nd = 3; }
        for (int i = 0; i < nd; i++) if (!fre(D[i]) && deg[D[i]] == 1) critAdd(sole(D[i]), D[i], -1);
        ta[t] = a; tb[t] = b; tc[t] = c; tt[t] = type; tx[t] = a ^ b ^ c; bump(a); bump(b); bump(c);
        smask[t] = (sup[a] == t) | (sup[b] == t) << 1 | (sup[c] == t) << 2; if (smask[t]) supKids(t, smask[t], true);
        tpa[t] = inc[a].size(); pushP(a, tpa[t], pqOf(t, a)); inc[a].push_back(t);
        if (b != a) { tpb[t] = inc[b].size(); pushP(b, tpb[t], pqOf(t, b)); inc[b].push_back(t); }
        tpc[t] = inc[c].size(); pushP(c, tpc[t], pqOf(t, c)); inc[c].push_back(t);
        for (int i = 0; i < nd; i++) { deg[D[i]]++; if (!fre(D[i]) && deg[D[i]] == 1) critAdd(t, D[i], +1); }
    }
    inline void unlinkAt(int x, int p) {
        int l = inc[x].back(); inc[x].pop_back(); int n = inc[x].size(); uint32_t lp = getP(x, n); popP(x, n); if (p == n) return;
        inc[x][p] = l; setP(x, p, lp); if (ta[l] == x) tpa[l] = p; else if (tb[l] == x) tpb[l] = p; else tpc[l] = p;
    }
    void delTri(int t) {
        int a = ta[t], b = tb[t], c = tc[t];
        int D[3], nd = 0; if (a == b) D[nd++] = c; else { D[0] = a; D[1] = b; D[2] = c; nd = 3; }
        for (int i = 0; i < nd; i++) if (!fre(D[i]) && deg[D[i]] == 1) critAdd(t, D[i], -1);
        if (smask[t]) { supKids(t, smask[t], false); smask[t] = 0; }
        unlinkAt(a, tpa[t]); if (b != a) unlinkAt(b, tpb[t]); unlinkAt(c, tpc[t]);
        for (int i = 0; i < nd; i++) { deg[D[i]]--; if (!fre(D[i]) && deg[D[i]] == 1) critAdd(sole(D[i]), D[i], +1); }
        freeT.push_back(t); nTri--;
    }
    // triples of value w (not in V) with pairs of V: (y slot, z slot, kind): 0 y+w=z, 1 y+z=w, 2 y*w=z, 3 y*z=w, 4 w+w=z, 5 w*w=z
    struct Rel { int y, z, k; };
    Rel rel[4 * MV]; int nrel = 0;
    void enumerate(u64 w) {
        nrel = 0; u64 Lw = L / w; int z;
        for (int i = 0; i < nal; i++) {
            u64 y = av[i]; int s = al[i];
            if (y <= L - w && (z = look(w + y)) >= 0) rel[nrel++] = {s, z, 0};
            if (w > y) {
                u64 d = w - y;
                if (d >= y && (z = look(d)) >= 0) rel[nrel++] = {s, z, 1};
                if (y > 1) { u64 q; if (dvd(w, avd[i], q) && q >= y && (z = look(q)) >= 0) rel[nrel++] = {s, z, 3}; }
            }
            if (w > 1 && y > 1 && y <= Lw && (z = look(w * y)) >= 0) rel[nrel++] = {s, z, 2};
        }
        if (w <= L - w && (z = look(w + w)) >= 0) rel[nrel++] = {-1, z, 4};
        if (w <= Lw && w > 1 && (z = look(w * w)) >= 0) rel[nrel++] = {-1, z, 5};
    }
    // put value into V (slot, hash, triples); pair table not touched
    int addLight(u64 w) {   // uses rel[] from enumerate(w)
        int s = freeS.back(); freeS.pop_back(); val[s] = w; alive[s] = true; apos[s] = nal; al[nal] = s; av[nal] = w; avd[nal] = mkDv(w); nal++; hput(w, s); deg[s] = 0; crit[s] = 0; inc[s].clear(); bump(s);
        if (w == 1) one = s;
        for (int i = 0; i < nrel; i++) { auto& r = rel[i];
            switch (r.k) { case 0: addTri(r.y, s, r.z, 0); break; case 1: addTri(r.y, r.z, s, 0); break; case 2: addTri(r.y, s, r.z, 1); break;
                           case 3: addTri(r.y, r.z, s, 1); break; case 4: addTri(s, s, r.z, 0); break; case 5: addTri(s, s, r.z, 1); break; } }
        return s;
    }
    void delLight(int s) {
        while (!inc[s].empty()) delTri(inc[s].back());
        hdel(val[s]); int p = apos[s]; nal--; if (p != nal) { al[p] = al[nal]; av[p] = av[nal]; avd[p] = avd[nal]; apos[al[p]] = p; }
        alive[s] = false; bump(s); freeS.push_back(s); if (s == one) one = -1;
    }
    u64 pairV[4 * MV + 4];
    template <bool ADD> inline void pairs(u64 w) {   // all relations of w with the current V (w itself must be in V)
        u64 Lw = L / w; const Dv& dw = avd[apos[look(w)]]; int np = 0;
        auto f = [&](u64 r) { pairV[np++] = r; };   // collected first, then applied in the same order with the table slots prefetched
        for (int i = 0; i < nal; i++) {
            u64 y = av[i];
            if (y <= L - w) f(w + y);
            if (y <= Lw) f(w * y);
            if (w > y) { f(w - y); u64 q; if (dvd(w, avd[i], q)) f(q); }
            else if (y > w) { f(y - w); u64 q; if (dvd(y, dw, q)) f(q); }
        }
        if (!(w & 1)) f(w >> 1);
        u64 r = (u64)sqrtl((long double)w); if (r * r == w && r > 1) f(r);
        const int D = 8; for (int k = 0; k < np; k++) { if (k + D < np) pt.prefetch(pairV[k + D]); if (ADD) pt.inc(pairV[k]); else pt.dec(pairV[k]); }
    }
    void rebuildPairs() {
        int b = 14; while ((1ULL << b) < (size_t)nal * nal * 5) b++;
        pt.init(min(b, 20)); stReb++;
        int n = nal;
        for (nal = 0; nal < n;) { u64 w = av[nal]; nal++; pairs<true>(w); }
    }
    void addFull(u64 w) { enumerate(w); addLight(w); pairs<true>(w); }
    void delFull(int s) { pairs<false>(val[s]); delLight(s); }
    int cost() const { return nal - nStart; }
    // closure of the starting values without slot u covers everything else?
    int16_t rem_[MT]; uint8_t tk[MT]; bool vis[MV]; int que[MV];
    bool closureOK(int u) {
        stClos++;
        memcpy(rem_, tx, sizeof(int16_t) * tHigh); memset(tk, 0, tHigh); memset(vis, 0, sizeof vis);
        if (u >= 0) vis[u] = true;
        int qh = 0, qt = 0;
        for (int i = 0; i < nStart; i++) { int s = startSlots[i]; vis[s] = true; que[qt++] = s; }
        if (one >= 0 && one != u && !vis[one]) { vis[one] = true; que[qt++] = one; }
        while (qh < qt) {
            int v = que[qh++];
            for (int t : inc[v]) {
                int th;
                if (ta[t] == tb[t]) { if (ta[t] != v) continue; th = tc[t]; }
                else { rem_[t] ^= v; if (++tk[t] != 2) continue; th = rem_[t]; }
                if (!vis[th]) { vis[th] = true; que[qt++] = th; }
            }
        }
        return qt == nal - (u >= 0 ? 1 : 0);
    }
    void buildSupport() {
        for (int i = 0; i < nal; i++) setSup(al[i], -1);
        int qt = 0; memset(vis, 0, sizeof vis); memcpy(rem_, tx, sizeof(int16_t) * tHigh); memset(tk, 0, tHigh);
        for (int s : startSlots) { vis[s] = true; que[qt++] = s; }
        if (one >= 0 && !vis[one]) { vis[one] = true; que[qt++] = one; }
        for (int h = 0; h < qt; h++) { int v = que[h];
            for (int t : inc[v]) { int th;
                if (ta[t] == tb[t]) { if (ta[t] != v) continue; th = tc[t]; } else { rem_[t] ^= v; if (++tk[t] != 2) continue; th = rem_[t]; }
                if (!vis[th]) { vis[th] = true; setSup(th, t); que[qt++] = th; } } }
    }
    // remove-test of u on the support DAG: mark everything supported through u as lost, then try to re-derive it without u
    bool lost[MV + 1], gone[MV] = {}; int L1[MV + 8], Q1[MV], nL1 = 0; int nsX[MV], nsT[MV], nns = 0;   // ns = (value, new support) pairs
    inline bool partnersOK(int t, int x) const {   // can t derive x from non-lost values?
        int a = ta[t], b = tb[t], c = tc[t];
        if (a == b) return c == x && !lost[a];
        return (a == x || !lost[a]) && (b == x || !lost[b]) && (c == x || !lost[c]);
    }
    int freeX = -1;
    // A trap of u is a non-empty set S of values (none of them a start, 1 without support, freeX or gone) such that every deriving
    // pair of every member of S meets S, u, a gone value or SENT. Then no member of S can be re-derived without u, so u cannot be
    // removed: along the (acyclic) supports a member outside the lost set would lead back to a member without support. The
    // property depends only on the triples, so a cached trap stays valid until a triple is added to a member, a member dies or
    // loses its support, or freeX / a gone value is a member; such members are re-checked (all members if some became
    // available), the trap is closed again from there, and whatever stays lost is the new trap. An empty result means no
    // certificate: the full test below runs. The answer is always the same as the full test's (checked under -DCHECKFAST).
    int TL[MV + 8], CL[MV + 8];
    inline bool pairFree(int x) const {   // has x a deriving pair with both partners not lost?
        int bad = 1; for (int j = 0; j < 4; j++) { uint32_t pq = incPA[x][j]; bad &= lost[pq & 0xffff] | lost[pq >> 16]; }
        if (bad) for (int j = 0, n = (int)inc[x].size() - 4; j < n; j++) { uint32_t pq = incPV[x][j]; bad &= lost[pq & 0xffff] | lost[pq >> 16]; }
        return !bad;
    }
    bool trapFails(int u) {
        u64 T = trapT[u]; if (!T) return false;
        int n = 0, nc = 0; bool full = false; lost[u] = true;
        for (int w = 0; w < 8; w++) for (u64 m = trapB[u][w]; m; m &= m - 1) { int x = w * 64 + __builtin_ctzll(m);
            if (lost[x]) continue;                           // gone
            if (x == freeX) { full = true; continue; }
            if (chg[x] > T) { if (!alive[x]) continue; if (sup[x] < 0) { full = true; continue; } CL[nc++] = x; }
            lost[x] = true; TL[n++] = x; }
        if (propS >= 0 && !lost[propS]) { lost[propS] = true; TL[n++] = propS; CL[nc++] = propS; }
        if (full) { nc = n; memcpy(CL, TL, n * sizeof(int)); }
        int got = 0, nq = 0;
        for (int i = 0; i < nc; i++) { int x = CL[i]; if (!lost[x] || !pairFree(x)) continue;
            lost[x] = false; got++; Q1[nq++] = x;
            while (nq) { int v = Q1[--nq];
                for (int t : inc[v]) { int a = ta[t], b = tb[t], c = tc[t];
                    for (int y : {a, b, c}) if (y != v && y != u && lost[y] && !gone[y] && partnersOK(t, y)) { lost[y] = false; got++; Q1[nq++] = y; } } } }
        bool cert = got < n;
        if (cert && !nGone) { u64* B = trapB[u]; memset(B, 0, 8 * sizeof(u64)); for (int i = 0; i < n; i++) { int x = TL[i]; if (lost[x]) B[x >> 6] |= 1ULL << (x & 63); } trapT[u] = clk; }
        for (int i = 0; i < n; i++) lost[TL[i]] = false;
        lost[u] = false;
        return cert;
    }
    void storeTrap(int u) {   // after a failed full test: the values still lost form a trap of u
        u64* B = trapB[u]; memset(B, 0, 8 * sizeof(u64));
        for (int i = 1; i < nL1; i++) { int x = L1[i]; if (lost[x]) B[x >> 6] |= 1ULL << (x & 63); }
        trapT[u] = clk;
    }
    bool tryRemove(int u) {
        stClos++;
        stClos2++;
#ifdef CHECKFAST
        bool tf = trapFails(u);
        if (tf && fullRemove(u)) { fprintf(stderr, "CHECKFAST trap mismatch\n"); abort(); }
        if (tf) return false;
        return fullRemove(u);
    }
    bool fullRemove(int u) {
#else
        if (trapFails(u)) return false;
#endif
        // the outcome does not depend on the order of the work (the re-derived set is a closure), so it is first decided with the
        // kids lists and the partner pairs; only a success (~2% of calls) reruns the original order to get ns exactly as before
        nL1 = 0; L1[nL1++] = u; lost[u] = true;
        // (the first 4 entries of each list are inline and padded with the always-lost SENT, so short lists need no branches)
        for (int h = 0; h < nL1; h++) { int v = L1[h];
            for (int j = 0; j < 4; j++) { int y = kidsA[v][j]; int nw = !lost[y] & (y != freeX); lost[y] |= nw; L1[nL1] = y; nL1 += nw; }
            for (int j = 4; j < kc[v]; j++) { int y = kidsV[v][j - 4]; int nw = !lost[y] & (y != freeX); lost[y] |= nw; L1[nL1] = y; nL1 += nw; } }
        { int need = nL1 - 1, got = 0, nq = 0;
          for (int i = 1; i < nL1; i++) { int x = L1[i]; if (!lost[x]) continue;
              int bad = 1; for (int j = 0; j < 4; j++) { uint32_t pq = incPA[x][j]; bad &= lost[pq & 0xffff] | lost[pq >> 16]; }
              if (bad) for (int j = 0, n = (int)inc[x].size() - 4; j < n; j++) { uint32_t pq = incPV[x][j]; bad &= lost[pq & 0xffff] | lost[pq >> 16]; }
              bool any = !bad;
              if (any) { lost[x] = false; got++; Q1[nq++] = x; }
              while (nq) { int v = Q1[--nq];
                  for (int t : inc[v]) { int a = ta[t], b = tb[t], c = tc[t];
                      for (int y : {a, b, c}) if (y != v && y != u && lost[y] && !gone[y] && partnersOK(t, y)) { lost[y] = false; got++; Q1[nq++] = y; } } } }
          if (got != need && !nGone) storeTrap(u);
          for (int i = 0; i < nL1; i++) lost[L1[i]] = false;
#ifdef CHECKFAST
          if ((got == need) != exactRemove(u)) { fprintf(stderr, "CHECKFAST mismatch\n"); abort(); }
#endif
          if (got != need) return false; }
        return exactRemove(u);
    }
    bool exactRemove(int u) {   // the original remove-test, in the original order
        nL1 = 0; nns = 0; L1[nL1++] = u; lost[u] = true;
        for (int h = 0; h < nL1; h++) { int v = L1[h];   // smask bit set <=> sup[member] == t, so only support triples are opened
            for (int t : inc[v]) { int m = smask[t]; if (!m) continue;
                if (m & 1) { int a = ta[t]; if (a != v && !lost[a] && a != freeX) { lost[a] = true; L1[nL1++] = a; } }
                if (m & 2) { int b = tb[t]; if (b != v && !lost[b] && b != freeX) { lost[b] = true; L1[nL1++] = b; } }
                if (m & 4) { int c = tc[t]; if (c != v && !lost[c] && c != freeX) { lost[c] = true; L1[nL1++] = c; } } } }
        int need = nL1 - 1, nq = 0;
        for (int i = 1; i < nL1; i++) { int x = L1[i]; if (!lost[x]) continue;
            for (int t : inc[x]) if (partnersOK(t, x)) { lost[x] = false; nsX[nns] = x; nsT[nns++] = t; Q1[nq++] = x; break; }
            while (nq) { int v = Q1[--nq];
                for (int t : inc[v]) { int a = ta[t], b = tb[t], c = tc[t];
                    for (int y : {a, b, c}) if (y != v && y != u && lost[y] && !gone[y] && partnersOK(t, y)) { lost[y] = false; nsX[nns] = y; nsT[nns++] = t; Q1[nq++] = y; } } } }
        bool ok = nns == need;
        for (int i = 0; i < nL1; i++) lost[L1[i]] = false;
        return ok;
    }
    void commitRemove(int u) {   // after a successful tryRemove(u)
        auto touch = [&](int t) { if (t < 0) return; for (int y : {ta[t], tb[t], tc[t]}) zeroed.push_back(y); };
        for (int i = 0; i < nns; i++) { int x = nsX[i]; touch(sup[x]); setSup(x, nsT[i]); }
        touch(sup[u]); delFull(u);
    }
    vector<int> startSlots;
    inline bool removable(int u) const { return !isS[u] && !isT[u]; }
    // ---------------------------------------------------------------- scheduling
    // State of the scheduler: an order of all non-start values plus one derivation per value (both operands earlier in the order).
    // Annealing moves: relocate a value inside its precedence window, or switch its derivation. Cost = register overflow.
    double posv[MV];
    struct Sch { vector<int> seq; int da[MV], db[MV]; uint8_t op[MV]; } sc;
    vector<array<int, 3>> ders[MV];   // (a, b, op) of a value
    int idxOf[MV], lastU[MV]; vector<int> die_; vector<int> users[MV];   // users lists of annealOrder, reused across calls
    static inline int opOf(int t2, int kind) { return t2 == 0 ? (kind == 0 ? '+' : '-') : (kind == 0 ? '*' : '/'); }
    bool initSchedule() {   // guided closure: smallest position first among the derivable values
        sc.seq.clear(); typedef pair<double, int> PD; priority_queue<PD, vector<PD>, greater<PD>> pq; char inq[MV] = {}, done[MV] = {};
        int anyS = startSlots[0];
        auto pushReady = [&](int v) { for (int t : inc[v]) { int a = ta[t], b = tb[t], c = tc[t];
            if (a == b) { if (a == v && !inq[c]) { inq[c] = 1; pq.push({posv[c], c}); } continue; }
            int cnt = done[a] + done[b] + done[c]; if (cnt != 2) continue; int th = !done[a] ? a : !done[b] ? b : c; if (!inq[th]) { inq[th] = 1; pq.push({posv[th], th}); } } };
        for (int s : startSlots) { done[s] = 1; inq[s] = 1; }
        for (int s : startSlots) pushReady(s);
        if (one >= 0 && !isS[one]) { if (!inq[one]) { inq[one] = 1; pq.push({posv[one], one}); } }
        while (!pq.empty()) {
            int x = pq.top().second; pq.pop(); bool ok = false;
            if (x == one) { sc.da[x] = sc.db[x] = anyS; sc.op[x] = '/'; ok = true; }
            int nd = 0;
            for (int t : inc[x]) { int a = ta[t], b = tb[t], c = tc[t], p = -1, q = -1, op = 0;
                if (a == b) { if (c != x || !done[a]) continue; p = q = a; op = opOf(tt[t], 0); }
                else if (c == x) { if (!done[a] || !done[b]) continue; p = a; q = b; op = opOf(tt[t], 0); }
                else { int o = a == x ? b : a; if (!done[c] || !done[o]) continue; p = c; q = o; op = opOf(tt[t], 1); }
                if (rng(++nd) == 0) { sc.da[x] = p; sc.db[x] = q; sc.op[x] = op; ok = true; } }
            if (!ok) return false;
            done[x] = 1; sc.seq.push_back(x); pushReady(x);
        }
        return (int)sc.seq.size() == nal - nStart;
    }
    int overflow(int limit) {   // sum over steps of max(0, registers needed - limit), weighted
        int n = sc.seq.size(); if ((int)die_.size() < n + 1) die_.assign(n + 1, 0);
        memset(lastU, 255, sizeof lastU);
        for (int i = 0; i < n; i++) { int x = sc.seq[i]; lastU[sc.da[x]] = i; lastU[sc.db[x]] = i; }
        std::fill(die_.begin(), die_.begin() + n + 1, 0); int cur = 0, ov = 0;
        for (int s : startSlots) if (lastU[s] >= 0) { cur++; die_[lastU[s]]++; }
        for (int i = 0; i < n; i++) { int x = sc.seq[i]; int need = cur - die_[i] + 1; if (need > limit) ov += (need - limit); cur -= die_[i]; if (lastU[x] > i) { cur++; die_[lastU[x]]++; } }
        return ov;
    }
    bool annealOrder(int iters) {
        int n = sc.seq.size(); int cur = overflow(P.regs); if (!cur) return true;
        for (int i = 0; i < n; i++) idxOf[sc.seq[i]] = i; for (int s : startSlots) idxOf[s] = -1;
        for (auto& v : users) v.clear(); for (int x : sc.seq) { users[sc.da[x]].push_back(x); if (sc.db[x] != sc.da[x]) users[sc.db[x]].push_back(x); }
        auto rmUser = [&](int p, int x) { auto& v = users[p]; for (size_t i = 0; i < v.size(); i++) if (v[i] == x) { v[i] = v.back(); v.pop_back(); return; } };
        double Ts = 1.5;
        for (int it = 0; it < iters; it++) {
            double T = Ts * (1.0 - (double)it / iters) + 0.05;
            int i = rng(n), x = sc.seq[i];
            if (rng(8) == 0 && x != one) {   // other derivation
                auto& I = inc[x]; if (I.size() < 2) continue; int t = I[rng(I.size())]; int a = ta[t], b = tb[t], c = tc[t], p, q, op;
                if (a == b) { if (c != x) continue; p = q = a; op = opOf(tt[t], 0); } else if (c == x) { p = a; q = b; op = opOf(tt[t], 0); } else { p = c; q = a == x ? b : a; op = opOf(tt[t], 1); }
                if (idxOf[p] >= i || idxOf[q] >= i || (p == sc.da[x] && q == sc.db[x])) continue;
                int oa = sc.da[x], ob = sc.db[x], oo = sc.op[x]; sc.da[x] = p; sc.db[x] = q; sc.op[x] = op; int c2 = overflow(P.regs);
                if (c2 <= cur || rng.u() < exp((cur - c2) / T)) { cur = c2; rmUser(oa, x); if (ob != oa) rmUser(ob, x); users[p].push_back(x); if (q != p) users[q].push_back(x); if (!cur) return true; }
                else { sc.da[x] = oa; sc.db[x] = ob; sc.op[x] = oo; }
                continue;
            }
            int lo = max(idxOf[sc.da[x]], idxOf[sc.db[x]]) + 1, hi = n - 1; for (int u : users[x]) hi = min(hi, idxOf[u] - 1);
            if (hi <= lo) continue;
            int j = lo + rng(hi - lo + 1); if (j == i) continue;
            auto mv = [&](int f, int t) { if (f < t) rotate(sc.seq.begin() + f, sc.seq.begin() + f + 1, sc.seq.begin() + t + 1); else rotate(sc.seq.begin() + t, sc.seq.begin() + f, sc.seq.begin() + f + 1); };
            mv(i, j); int c2 = overflow(P.regs);
            if (c2 <= cur || rng.u() < exp((cur - c2) / T)) { cur = c2; for (int k = min(i, j); k <= max(i, j); k++) idxOf[sc.seq[k]] = k; if (!cur) return true; }
            else mv(j, i);
        }
        return false;
    }
    bool emitSchedule(vector<array<int, 4>>& out) {
        int n = sc.seq.size(); memset(lastU, 255, sizeof lastU);
        for (int i = 0; i < n; i++) { int x = sc.seq[i]; lastU[sc.da[x]] = i; lastU[sc.db[x]] = i; }
        vector<int> reg(MV, -1), occ(P.regs, -1);
        for (int k = 0; k < (int)P.start.size(); k++) { int s = look(P.start[k]); if (reg[s] < 0 && lastU[s] >= 0) { reg[s] = k; occ[k] = s; } }
        out.clear();
        for (int i = 0; i < n; i++) {
            int x = sc.seq[i], a = sc.da[x], b = sc.db[x], r1 = reg[a], r2 = reg[b];
            if (lastU[a] == i) occ[r1] = -1;
            if (lastU[b] == i) occ[r2] = -1;
            int d = -1; for (int r = 0; r < P.regs; r++) if (occ[r] < 0) { d = r; break; }
            if (d < 0) return false;
            out.push_back({sc.op[x], r1, r2, d}); reg[x] = d; if (lastU[x] > i) occ[d] = x;
        }
        return true;
    }
    double schedTime = 0;
    bool schedule(vector<array<int, 4>>& out, int tries, int iters) {
        stSched++; double t0 = now(); bool ok = false;
        for (int i = 0; i < tries && !ok; i++) if (initSchedule() && (overflow(P.regs) == 0 || annealOrder(iters)) && emitSchedule(out)) ok = true;
        schedTime += now() - t0; if (!ok) stSchedFail++; return ok;
    }
    // ---------------------------------------------------------------- regcheck: stronger scheduler, run only after schedule() failed
    // Annealing over the same state (sc: order + one derivation per value) with the round 12 regwall moves (fit48 / land48 core,
    // own code): a smooth energy (steep above the limit, 6^(L - C) within 6 below it), moves focused on the values alive across
    // the fullest steps (drag a value with its operand / reader chain, shift a value or a reader inside its window, switch the
    // derivation of a reader). It draws from its own stream srng, so the walk's rng is never touched. Its CPU is capped at
    // strongShare of the engine's lifetime (plus 1 s), so a run that keeps meeting real walls cannot spend more than that on it.
    Rng srng{0x2545F4914F6CDD1DULL}; int sL[MV + 1], sDD[MV + 2], sOpos[MV]; double sW[MV + 2]; vector<int> sCand, sHs, sSegA, sSegB, sSaved; char sFlag[MV + 1] = {};
    ll stStrong = 0, stStrongOk = 0, stStrongCap = 0; double strongTime = 0, strongShare = 0.25, tBorn = now();
    double sEval(int& peakL, int& over) {
        int n = sc.seq.size(); memset(lastU, 255, sizeof lastU);
        for (int i = 0; i < n; i++) { int x = sc.seq[i]; idxOf[x] = i; lastU[sc.da[x]] = i; lastU[sc.db[x]] = i; }
        for (int i = 0; i <= n; i++) sDD[i] = 0;
        for (int s : startSlots) { idxOf[s] = -1; if (lastU[s] > 0) { sDD[0]++; sDD[lastU[s]]--; } }
        for (int i = 0; i < n; i++) { int x = sc.seq[i]; if (lastU[x] > i + 1) { sDD[i + 1]++; sDD[lastU[x]]--; } }
        double E = 0; int cur = 0, C = P.regs - 1; peakL = 0; over = 0;
        for (int i = 0; i < n; i++) { cur += sDD[i]; sL[i] = cur; E += sW[min(cur, MV + 1)]; if (cur > peakL) peakL = cur; if (cur > C) over += cur - C; }
        return E;
    }
    inline int sRnd(int n) { return (int)srng((u64)n); }
    int sLo(int x) { return max(idxOf[sc.da[x]], idxOf[sc.db[x]]) + 1; }
    int sHi(int x) { int n = sc.seq.size(), h = n - 1; for (int u : users[x]) h = min(h, idxOf[u] - 1); return h; }
    void sMove(int f, int t) { auto& q = sc.seq; if (f < t) rotate(q.begin() + f, q.begin() + f + 1, q.begin() + t + 1); else rotate(q.begin() + t, q.begin() + f, q.begin() + f + 1); }
    void sDrag(int t, int t2) {   // move seq[t] to t2 with the operand chain (earlier) or the reader chain (later) found in between
        auto& q = sc.seq; int u = q[t], lo = min(t, t2), hi = max(t, t2); sSaved.assign(q.begin() + lo, q.begin() + hi + 1); sSegA.clear(); sSegB.clear();
        if (t2 < t) { sFlag[sc.da[u]] = 1; sFlag[sc.db[u]] = 1;
            for (int i = t - 1; i >= t2; i--) { int x = q[i]; if (sFlag[x]) { sSegA.push_back(x); sFlag[sc.da[x]] = 1; sFlag[sc.db[x]] = 1; } else sSegB.push_back(x); }
            sFlag[sc.da[u]] = 0; sFlag[sc.db[u]] = 0; for (int i = t2; i <= t; i++) { int x = q[i]; sFlag[sc.da[x]] = 0; sFlag[sc.db[x]] = 0; sFlag[x] = 0; }
            int w = t2; for (int i = (int)sSegA.size() - 1; i >= 0; i--) q[w++] = sSegA[i]; q[w++] = u; for (int i = (int)sSegB.size() - 1; i >= 0; i--) q[w++] = sSegB[i];
        } else { sFlag[u] = 1;
            for (int i = t + 1; i <= t2; i++) { int x = q[i]; if (sFlag[sc.da[x]] || sFlag[sc.db[x]]) { sSegA.push_back(x); sFlag[x] = 1; } else sSegB.push_back(x); }
            sFlag[u] = 0; for (int x : sSegA) sFlag[x] = 0;
            int w = t; for (int x : sSegB) q[w++] = x; q[w++] = u; for (int x : sSegA) q[w++] = x; }
    }
    void sUndrag(int lo) { for (size_t i = 0; i < sSaved.size(); i++) sc.seq[lo + i] = sSaved[i]; }
    bool sRecipe(int x, int pos, int& p, int& q, int& op) {   // a random other derivation of x with both operands before pos
        auto& I = inc[x]; if (I.size() < 2 || x == one) return false;
        for (int k = 0; k < 4; k++) { int t = I[sRnd(I.size())]; int a = ta[t], b = tb[t], c = tc[t];
            if (a == b) { if (c != x) continue; p = q = a; op = opOf(tt[t], 0); } else if (c == x) { p = a; q = b; op = opOf(tt[t], 0); } else { p = c; q = a == x ? b : a; op = opOf(tt[t], 1); }
            if (idxOf[p] >= pos || idxOf[q] >= pos || (p == sc.da[x] && q == sc.db[x]) || (p == sc.db[x] && q == sc.da[x])) continue;
            return true; }
        return false;
    }
    bool strongOrder(ll iters) {
        int C = P.regs - 1; for (int L = 0; L <= MV + 1; L++) sW[L] = L > C ? 40.0 * (L - C) + 20.0 * (L - C) * (L - C) : (L >= C - 6 ? pow(6.0, L - C) : 0.0);
        int n = sc.seq.size(), pk, ov; double E = sEval(pk, ov); if (!ov) return true;
        for (auto& v : users) v.clear(); for (int x : sc.seq) { users[sc.da[x]].push_back(x); if (sc.db[x] != sc.da[x]) users[sc.db[x]].push_back(x); }
        auto rmUser = [&](int p, int x) { auto& v = users[p]; for (size_t i = 0; i < v.size(); i++) if (v[i] == x) { v[i] = v.back(); v.pop_back(); return; } };
        const double T0 = 3, T1 = 0.05; const int cyc = 2;
        for (ll it = 0; it < iters; it++) {
            double fr = fmod((double)it / iters * cyc, 1.0), T = T0 * pow(T1 / T0, fr);
            int focus = -1;
            if (sRnd(4)) { int thr = pk - (sRnd(3) == 0 ? 1 : 0); sHs.clear(); for (int i = 0; i < n; i++) if (sL[i] >= thr) sHs.push_back(i); if (!sHs.empty()) focus = sHs[sRnd(sHs.size())]; }
            int mv = sRnd(100), pk2, ov2; double E2;
            if (mv < 25) {   // drag
                int t, t2;
                if (focus >= 0 && sRnd(2)) { sCand.clear();
                    for (int x : sc.seq) { int s = idxOf[x]; if (s < focus && lastU[x] > focus) sCand.push_back(x); else if (s > focus && (idxOf[sc.da[x]] < focus || idxOf[sc.db[x]] < focus)) sCand.push_back(x); }
                    if (sCand.empty()) continue; int u = sCand[sRnd(sCand.size())]; t = idxOf[u];
                    t2 = t < focus ? min(n - 1, focus + 1 + sRnd(max(1, n - focus - 1))) : max(0, focus - sRnd(focus + 1));
                } else { t = sRnd(n); t2 = sRnd(2) ? sRnd(n) : min(n - 1, max(0, t + sRnd(41) - 20)); }
                if (t2 == t) continue;
                sDrag(t, t2); E2 = sEval(pk2, ov2);
                if (E2 <= E || srng.u() < exp((E - E2) / T)) { E = E2; pk = pk2; ov = ov2; if (!ov) return true; }
                else { sUndrag(min(t, t2)); sEval(pk, ov); }
            } else if (mv < 60) {   // shift inside the window
                int t, t2;
                if (focus >= 0) { sCand.clear();
                    for (int s : startSlots) if (lastU[s] > focus) sCand.push_back(s);
                    for (int x : sc.seq) if (idxOf[x] < focus && lastU[x] > focus) sCand.push_back(x);
                    if (sCand.empty()) continue; int x = sCand[sRnd(sCand.size())];
                    if (sRnd(3) == 0 && !isS[x]) { t = idxOf[x]; int hi = sHi(x); if (hi <= t) continue; t2 = t + 1 + sRnd(hi - t); }
                    else { int k = 0; int u = -1; for (int w : users[x]) if (idxOf[w] > focus && sRnd(++k) == 0) u = w; if (u < 0) continue; t = idxOf[u]; int lo = sLo(u); if (lo >= t) continue; t2 = lo + sRnd(t - lo); }
                } else { t = sRnd(n); int x = sc.seq[t], lo = sLo(x), hi = sHi(x); if (hi <= lo) continue; int c = sRnd(4);
                    t2 = c == 0 ? lo : c == 1 ? hi : c == 2 ? t + (sRnd(2) ? 1 : -1) : lo + sRnd(hi - lo + 1); if (t2 < lo || t2 > hi || t2 == t) continue; }
                sMove(t, t2); E2 = sEval(pk2, ov2);
                if (E2 <= E || srng.u() < exp((E - E2) / T)) { E = E2; pk = pk2; ov = ov2; if (!ov) return true; }
                else { sMove(t2, t); sEval(pk, ov); }
            } else {   // derivation switch of a reader after the focus of a value alive across it (or of a random value)
                int u = -1;
                if (focus >= 0 && sRnd(10) < 7) { sCand.clear();
                    for (int s : startSlots) if (lastU[s] > focus) for (int w : users[s]) if (idxOf[w] > focus && inc[w].size() > 1) sCand.push_back(w);
                    for (int x : sc.seq) if (idxOf[x] < focus && lastU[x] > focus) for (int w : users[x]) if (idxOf[w] > focus && inc[w].size() > 1) sCand.push_back(w);
                    if (sCand.empty()) continue; u = sCand[sRnd(sCand.size())]; }
                else u = sc.seq[sRnd(n)];
                int p, q, op; if (!sRecipe(u, idxOf[u], p, q, op)) continue;
                int oa = sc.da[u], ob = sc.db[u], oo = sc.op[u]; sc.da[u] = p; sc.db[u] = q; sc.op[u] = op; E2 = sEval(pk2, ov2);
                if (E2 <= E || srng.u() < exp((E - E2) / T)) { E = E2; pk = pk2; ov = ov2; rmUser(oa, u); if (ob != oa) rmUser(ob, u); users[p].push_back(u); if (q != p) users[q].push_back(u); if (!ov) return true; }
                else { sc.da[u] = oa; sc.db[u] = ob; sc.op[u] = oo; sEval(pk, ov); }
            }
        }
        return false;
    }
    bool strongSchedule(vector<array<int, 4>>& out, ll iters) {   // warm start from the order schedule() left (sc), else a fresh closure order
        double t0 = now(); if (strongTime > strongShare * (t0 - tBorn) + 1.0) { stStrongCap++; return false; }
        stStrong++; Rng keep = rng; rng = srng; bool ok = (int)sc.seq.size() == nal - nStart || initSchedule(); srng = rng; rng = keep;
        ok = ok && strongOrder(iters) && emitSchedule(out); strongTime += now() - t0; if (ok) stStrongOk++; return ok;
    }
    vector<u64> orderedSet() const { vector<u64> r; for (int x : sc.seq) r.push_back(val[x]); return r; }
    // ---------------------------------------------------------------- walk
    vector<u64> bestSet, feasSet, endSet; vector<array<int, 4>> endProg; int best = 0; vector<array<int, 4>> bestProg;
    void loadSet(const vector<u64>& S) {
        while (nal) { int s = al[nal - 1]; delLight(s); }
        memset(isS, 0, sizeof isS); memset(isT, 0, sizeof isT); nStart = 0; startSlots.clear(); one = -1;
        auto put = [&](u64 v) { int s = look(v); if (s >= 0) return s; enumerate(v); return addLight(v); };
        // starts first; flags are set before triples exist so crit bookkeeping stays consistent
        for (u64 v : P.start) if (look(v) < 0) { nrel = 0; int s = addLight(v); isS[s] = true; startSlots.push_back(s); nStart++; }
        // triples among the starts themselves
        { vector<u64> st; for (int s : startSlots) st.push_back(val[s]);
          while (nal) delLight(al[nal - 1]);
          startSlots.clear(); nStart = 0;
          for (u64 v : st) { int s = freeS.back(); isS[s] = true; enumerate(v); int s2 = addLight(v); assert(s == s2); startSlots.push_back(s2); nStart++; } }
        for (int i = 0; i < nal; i++) posv[al[i]] = -1;
        { int ix = 0; for (u64 v : S) if (look(v) < 0) { int sl = put(v); posv[sl] = ix++; } }
        for (u64 t : P.targets) { int s = look(t); assert(s >= 0); isT[s] = true; }
        rebuildPairs(); zeroed.clear(); memset(lost, 0, sizeof lost); lost[SENT] = true; buildSupport();
    }
    vector<u64> curSet() const { vector<u64> r; for (int i = 0; i < nal; i++) if (!isS[al[i]]) r.push_back(av[i]); return r; }
    int mark[MV], mark2[MV], mark3[MV], ep = 0; vector<int> lst, U;
    double T = 0.25, big = 0, rbFrac = 0; int cap = 2; int critFull = 64;
    vector<vector<u64>> plateau; int plateauMax = 0;
    ll accSince = 0;
    int pruneZeroed(int keep) {   // drop values that became unneeded; returns number removed
        int removed = 0;
        while (!zeroed.empty()) {
            int j = rng(zeroed.size()); int u = zeroed[j]; zeroed[j] = zeroed.back(); zeroed.pop_back();
            if (u == keep || !alive[u] || !removable(u) || crit[u] != 0) continue;
            if (tryRemove(u)) { commitRemove(u); removed++; }
        }
        return removed;
    }
    vector<int> pruneBuf;
    int pruneAll(int keep) {
        int removed = 0; bool ch = true;
        while (ch) { ch = false; vector<int>& o = pruneBuf; o.clear(); for (int i = 0; i < nal; i++) if (removable(al[i]) && crit[al[i]] == 0 && al[i] != keep) o.push_back(al[i]);
            for (size_t i = o.size(); i > 1; i--) swap(o[i - 1], o[rng(i)]);
            for (int u : o) if (alive[u] && crit[u] == 0 && tryRemove(u)) { commitRemove(u); removed++; ch = true; } }
        zeroed.clear(); return removed;
    }
    // ---------------------------------------------------------------- rebuild of one value with up to two new values
    vector<u64> bits_; vector<uint8_t> bitsBlk; U64Buf s1{(size_t)2 * MV * (MV + 1) + 64}; vector<u64> sorted_, hiBuf; double deepP = 0.2, deepTime = 0; ll stDeep = 0, stDeepHit = 0, stDeepAcc = 0, lastF[8] = {}; ll stRb = 0, stRbHit = 0, stRbAcc = 0, stRbGain = 0; double rbTime = 0;
    static const int BB = 21;
    inline bool bit(u64 v) const { u64 h = hsh(v) >> (64 - BB); return bits_[h >> 6] >> (h & 63) & 1; }
    // S1(K) as a set: open addressing over 64-byte buckets of 8 slots (2^sb slots), sb sized from nk and doubled when it gets 5/8
    // full (membership and the order of s1 do not depend on the table; the original 2^18-slot table stopped accepting after
    // (2^18)*3/4 values, kept as S1CAP)
    u64 kv[MV]; int nk = 0; static const int SB = 18, SBX = 19; static const size_t S1CAP = (1u << SB) * 3 / 4; int sb = 12; u64* s1k = nullptr; bool bloomAll = false;
    inline bool s1hasH(u64 v, u64 h) const { size_t mb = ((size_t)1 << (sb - 3)) - 1, b = h >> (64 - sb + 3);
        for (;;) { const u64* q = s1k + (b << 3); if (eq8(q, v)) return true; if (eq8(q, 0)) return false; b = (b + 1) & mb; } }
    inline void s1ins(u64 v, u64 h) { size_t mb = ((size_t)1 << (sb - 3)) - 1, b = h >> (64 - sb + 3);
        for (;;) { u64* q = s1k + (b << 3); unsigned e = eq8(q, 0); if (e) { q[__builtin_ctz(e)] = v; return; } b = (b + 1) & mb; } }
    inline bool s1putNew(u64 v, u64 h) {   // insert v unless present; true if it was new
        size_t mb = ((size_t)1 << (sb - 3)) - 1, b = h >> (64 - sb + 3);
        for (;;) { u64* q = s1k + (b << 3); if (eq8(q, v)) return false; unsigned e = eq8(q, 0);
            if (e) { q[__builtin_ctz(e)] = v; return true; } b = (b + 1) & mb; } }
    void s1clear() { memset(s1k, 0, sizeof(u64) << sb); }   // the table is sized from nk, so it is never sparse
    template <class F> static inline void inv(u64 x, u64 a, u64 L, F f) {   // all w with x derivable from (w, a) in one triple
        if (x > a) f(x - a); else if (a > x) f(a - x);
        if (x <= L - a) f(x + a);
        if (a > 1) { u64 q = x / a; if (q * a == x) f(q); if (a > x && a % x == 0) f(a / x); if (x <= L / a) f(x * a); }
    }
    // the same, same call order, with the divisors' Dv precomputed (dx for x, da for a) instead of hardware divides
    template <class F> static inline void invD(u64 x, const Dv& dx, u64 a, const Dv& da, u64 L, F f) {
        if (x > a) f(x - a); else if (a > x) f(a - x);
        if (x <= L - a) f(x + a);
        if (a > 1) { u64 q; if (dvd(x, da, q)) f(q); if (a > x && dvd(a, dx, q)) f(q); if (mulLE(x, a, L)) f(x * a); }
    }
    // the same with only dx precomputed: x / a is computed only when a <= x (for a > x it is 0 and 0 * a != x as x >= 1)
    template <class F> static inline void invX(u64 x, const Dv& dx, u64 a, u64 L, F f) {
        if (x > a) f(x - a); else if (a > x) f(a - x);
        if (x <= L - a) f(x + a);
        if (a > 1) { u64 q; if (a <= x) { q = x / a; if (q * a == x) f(q); } else if (dvd(a, dx, q)) f(q); if (mulLE(x, a, L)) f(x * a); }
    }
    // K as arrays for the vector kernel (filled with kv / kd when S1(K) is built): a, its Dv, L / a and L - a; padded by 8
    alignas(64) u64 kA[MV + 8], kInv[MV + 8], kLim[MV + 8], kMsk[MV + 8], kSh[MV + 8], kLa[MV + 8], kLmA[MV + 8];
    void fillK() { for (int j = 0; j < nk; j++) { kA[j] = kv[j]; kInv[j] = kd[j].inv; kLim[j] = kd[j].lim; kMsk[j] = kd[j].kmask; kSh[j] = kd[j].k; kLa[j] = kl[j]; kLmA[j] = L - kv[j]; }
        for (int j = nk; j < nk + 8; j++) { kA[j] = 1; kInv[j] = kLim[j] = kMsk[j] = kSh[j] = kLa[j] = kLmA[j] = 0; } }
    // for (j < nk) invD(x, dx, kv[j], kd[j], L, g) with g(w) = if (bit(w)) f(w): the same calls of f in the same order; the
    // candidates of 8 (AVX-512) or 4 (AVX2) values of K and their bloom bits are computed at once
    template <class F> inline void invDK(u64 x, const Dv& dx, F f) {
#if defined(__AVX512F__) && defined(__AVX512DQ__)
        const __m512i X = _mm512_set1_epi64((long long)x), ONE = _mm512_set1_epi64(1), HC_ = _mm512_set1_epi64((long long)0x9E3779B97F4A7C15ULL);
        const __m512i DXI = _mm512_set1_epi64((long long)dx.inv), DXL = _mm512_set1_epi64((long long)dx.lim), DXM = _mm512_set1_epi64((long long)dx.kmask);
        const u64* B = bits_.data(); alignas(64) u64 cv[5][8];
        auto bloom = [&](__m512i c, __mmask8 m) -> __mmask8 {
            __m512i hb = _mm512_srli_epi64(_mm512_mullo_epi64(c, HC_), 64 - BB);
            __m512i w = _mm512_mask_i64gather_epi64(_mm512_setzero_si512(), m, _mm512_srli_epi64(hb, 6), (const void*)B, 8);
            return _mm512_mask_test_epi64_mask(m, _mm512_srlv_epi64(w, _mm512_and_si512(hb, _mm512_set1_epi64(63))), ONE); };
        for (int j = 0; j < nk; j += 8) {
            __mmask8 lane = nk - j >= 8 ? (__mmask8)0xFF : (__mmask8)((1u << (nk - j)) - 1);
            __m512i A = _mm512_load_si512((const void*)(kA + j));
            __mmask8 mgt = _mm512_mask_cmpgt_epu64_mask(lane, X, A), mlt = _mm512_mask_cmplt_epu64_mask(lane, X, A);
            __m512i diff = _mm512_mask_blend_epi64(mgt, _mm512_sub_epi64(A, X), _mm512_sub_epi64(X, A));
            __m512i sum = _mm512_add_epi64(X, A);
            __mmask8 vs = _mm512_mask_cmple_epu64_mask(lane, X, _mm512_load_si512((const void*)(kLmA + j)));
            __mmask8 a1 = _mm512_mask_cmpgt_epu64_mask(lane, A, ONE);
            __m512i q1 = _mm512_mullo_epi64(_mm512_srlv_epi64(X, _mm512_load_si512((const void*)(kSh + j))), _mm512_load_si512((const void*)(kInv + j)));
            __mmask8 vq1 = _mm512_mask_testn_epi64_mask(a1, X, _mm512_load_si512((const void*)(kMsk + j)));
            vq1 = _mm512_mask_cmple_epu64_mask(vq1, q1, _mm512_load_si512((const void*)(kLim + j)));
            __m512i q2 = _mm512_mullo_epi64(_mm512_srli_epi64(A, dx.k), DXI);
            __mmask8 vq2 = _mm512_mask_testn_epi64_mask(a1 & mlt, A, DXM); vq2 = _mm512_mask_cmple_epu64_mask(vq2, q2, DXL);
            __m512i pr = _mm512_mullo_epi64(X, A);
            __mmask8 vp = _mm512_mask_cmple_epu64_mask(a1, X, _mm512_load_si512((const void*)(kLa + j)));
            __mmask8 h0 = bloom(diff, mgt | mlt), h1 = bloom(sum, vs), h2 = bloom(q1, vq1), h3 = bloom(q2, vq2), h4 = bloom(pr, vp);
            unsigned any = h0 | h1 | h2 | h3 | h4; if (!any) continue;
            _mm512_store_si512((void*)cv[0], diff); _mm512_store_si512((void*)cv[1], sum); _mm512_store_si512((void*)cv[2], q1); _mm512_store_si512((void*)cv[3], q2); _mm512_store_si512((void*)cv[4], pr);
            for (; any; any &= any - 1) { int l = __builtin_ctz(any);
                if (h0 >> l & 1) f(cv[0][l]); if (h1 >> l & 1) f(cv[1][l]); if (h2 >> l & 1) f(cv[2][l]); if (h3 >> l & 1) f(cv[3][l]); if (h4 >> l & 1) f(cv[4][l]); }
        }
#elif defined(__AVX2__)
        const __m256i SG = _mm256_set1_epi64x((long long)0x8000000000000000ULL), ONE = _mm256_set1_epi64x(1), M63 = _mm256_set1_epi64x(63);
        const __m256i X = _mm256_set1_epi64x((long long)x), XS = _mm256_xor_si256(X, SG);
        const __m256i DXI = _mm256_set1_epi64x((long long)dx.inv), DXLS = _mm256_xor_si256(_mm256_set1_epi64x((long long)dx.lim), SG), DXM = _mm256_set1_epi64x((long long)dx.kmask);
        const __m128i DXK = _mm_cvtsi32_si128(dx.k);
        auto gtu = [&](__m256i a, __m256i b) { return _mm256_cmpgt_epi64(_mm256_xor_si256(a, SG), _mm256_xor_si256(b, SG)); };   // a > b unsigned
        auto mul = [](__m256i a, __m256i b) {   // low 64 bits of a * b
            __m256i lo = _mm256_mul_epu32(a, b), t = _mm256_add_epi64(_mm256_mul_epu32(_mm256_srli_epi64(a, 32), b), _mm256_mul_epu32(a, _mm256_srli_epi64(b, 32)));
            return _mm256_add_epi64(lo, _mm256_slli_epi64(t, 32)); };
        const __m256i HC_ = _mm256_set1_epi64x((long long)0x9E3779B97F4A7C15ULL); const long long* B = (const long long*)bits_.data(); alignas(32) u64 cv[5][4];
        auto bloom = [&](__m256i c, __m256i m) -> unsigned {
            __m256i hb = _mm256_srli_epi64(mul(c, HC_), 64 - BB);
            __m256i w = _mm256_mask_i64gather_epi64(_mm256_setzero_si256(), B, _mm256_srli_epi64(hb, 6), m, 8);
            __m256i t = _mm256_and_si256(_mm256_and_si256(_mm256_srlv_epi64(w, _mm256_and_si256(hb, M63)), ONE), m);
            return (unsigned)_mm256_movemask_pd(_mm256_castsi256_pd(_mm256_cmpeq_epi64(t, ONE))); };
        for (int j = 0; j < nk; j += 4) {
            __m256i lane = _mm256_cmpgt_epi64(_mm256_set1_epi64x(nk - j), _mm256_setr_epi64x(0, 1, 2, 3));
            __m256i A = _mm256_load_si256((const __m256i*)(kA + j));
            __m256i mgt = _mm256_and_si256(lane, gtu(X, A)), mlt = _mm256_and_si256(lane, gtu(A, X));
            __m256i diff = _mm256_blendv_epi8(_mm256_sub_epi64(A, X), _mm256_sub_epi64(X, A), mgt);
            __m256i sum = _mm256_add_epi64(X, A);
            __m256i vs = _mm256_andnot_si256(gtu(X, _mm256_load_si256((const __m256i*)(kLmA + j))), lane);
            __m256i a1 = _mm256_and_si256(lane, gtu(A, ONE));
            __m256i q1 = mul(_mm256_srlv_epi64(X, _mm256_load_si256((const __m256i*)(kSh + j))), _mm256_load_si256((const __m256i*)(kInv + j)));
            __m256i vq1 = _mm256_and_si256(a1, _mm256_cmpeq_epi64(_mm256_and_si256(X, _mm256_load_si256((const __m256i*)(kMsk + j))), _mm256_setzero_si256()));
            vq1 = _mm256_andnot_si256(gtu(q1, _mm256_load_si256((const __m256i*)(kLim + j))), vq1);
            __m256i q2 = mul(_mm256_srl_epi64(A, DXK), DXI);
            __m256i vq2 = _mm256_and_si256(_mm256_and_si256(a1, mlt), _mm256_cmpeq_epi64(_mm256_and_si256(A, DXM), _mm256_setzero_si256()));
            vq2 = _mm256_andnot_si256(_mm256_cmpgt_epi64(_mm256_xor_si256(q2, SG), DXLS), vq2);
            __m256i pr = mul(X, A);
            __m256i vp = _mm256_andnot_si256(gtu(X, _mm256_load_si256((const __m256i*)(kLa + j))), a1);
            unsigned h0 = bloom(diff, _mm256_or_si256(mgt, mlt)), h1 = bloom(sum, vs), h2 = bloom(q1, vq1), h3 = bloom(q2, vq2), h4 = bloom(pr, vp);
            unsigned any = h0 | h1 | h2 | h3 | h4; if (!any) continue;
            _mm256_store_si256((__m256i*)cv[0], diff); _mm256_store_si256((__m256i*)cv[1], sum); _mm256_store_si256((__m256i*)cv[2], q1); _mm256_store_si256((__m256i*)cv[3], q2); _mm256_store_si256((__m256i*)cv[4], pr);
            for (; any; any &= any - 1) { int l = __builtin_ctz(any);
                if (h0 >> l & 1) f(cv[0][l]); if (h1 >> l & 1) f(cv[1][l]); if (h2 >> l & 1) f(cv[2][l]); if (h3 >> l & 1) f(cv[3][l]); if (h4 >> l & 1) f(cv[4][l]); }
            (void)XS;
        }
#else
        for (int j = 0; j < nk; j++) invD(x, dx, kv[j], kd[j], L, [&](u64 w) { if (bit(w)) f(w); });
#endif
    }
    inline bool inS1K(u64 w) const { u64 h = hsh(w), hb = h >> (64 - BB); return (bits_[hb >> 6] >> (hb & 63) & 1) && s1hasH(w, h); }
    static const int PFD = 16; u64 rowV[4 * MV + 8], rowH[4 * MV + 8], kl[MV];
    Dv kd[MV]; vector<int> Rm, qu, added; vector<pair<int, int>> undo; vector<u64> Wn;   // scratch of rebuildMove, reused
    bool rebuildMove() {
        stRb++;
        int x; do x = al[rng(nal)]; while (fre(x));
        // what becomes removable if x were free?
        Rm.clear(); undo.clear(); qu.clear(); freeX = x;
        auto pushT = [&](int t) { if (t < 0) return; int m[3] = {ta[t], tb[t], tc[t]}; for (int y : m) if (y != x) qu.push_back(y); };
        pushT(sup[x]);
        while (!qu.empty() && Rm.size() < 6) {
            int j = rng(qu.size()), r = qu[j]; qu[j] = qu.back(); qu.pop_back();
            if (gone[r] || !removable(r)) continue;
            if (tryRemove(r)) { for (int i = 0; i < nns; i++) { int y = nsX[i]; undo.push_back({y, sup[y]}); pushT(sup[y]); setSup(y, nsT[i]); } pushT(sup[r]); gone[r] = lost[r] = true; nGone++; Rm.push_back(r); }
        }
        int f = Rm.size(); bool found = false; u64 W1 = 0, W2 = 0; int g = 0; Wn.clear();
        bool up1 = cost() + 1 <= best + cap;
        if (f >= 2 || (f == 1 && up1 && rng(4) == 0)) {
            // K = values derivable without x
            memcpy(rem_, tx, sizeof(int16_t) * tHigh); memset(tk, 0, tHigh); memset(vis, 0, sizeof vis); int qh = 0, qt = 0;
            for (int s : startSlots) { vis[s] = true; que[qt++] = s; }
            if (one >= 0 && !vis[one] && !gone[one] && one != x) { vis[one] = true; que[qt++] = one; }
            while (qh < qt) { int v = que[qh++];
                for (int t : inc[v]) { int th; if (ta[t] == tb[t]) { if (ta[t] != v) continue; th = tc[t]; } else { rem_[t] ^= v; if (++tk[t] != 2) continue; th = rem_[t]; }
                    if (!vis[th] && th != x && !gone[th]) { vis[th] = true; que[qt++] = th; } } }
            nk = qt; for (int i = 0; i < qt; i++) { kv[i] = val[que[i]]; kd[i] = avd[apos[que[i]]]; }
            // sparse reset: only the 512-byte blocks written by the previous build are cleared
            if (bloomAll) memset(bits_.data(), 0, bits_.size() * sizeof(u64));   // a big build marks every block: clear all at once
            else for (size_t b = 0; b < bitsBlk.size(); b++) if (bitsBlk[b]) { bitsBlk[b] = 0; memset(&bits_[b << 6], 0, 64 * sizeof(u64)); }
            bloomAll = (size_t)nk * (nk + 1) * 2 > 8192;
            s1clear(); s1.clear(); { int b = 12; while (b < SBX && ((size_t)1 << b) < (size_t)nk * (nk + 1) * 2) b++; sb = b; }
            for (int j = 0; j < nk; j++) kl[j] = L / kv[j];
            size_t growAt = ((size_t)5 << sb) / 8;
            for (int i = 0; i < nk; i++) { u64 y = kv[i]; int nr = 0; const u64 Ly = L - y; const bool y1 = y > 1;   // one row of values, then put in the same order
                for (int j = 0; j <= i; j++) { u64 z = kv[j];   // branch-free: each candidate is written, then kept by advancing nr
                    rowV[nr] = y + z; nr += z <= Ly;
                    rowV[nr] = y * z; nr += (z > 1) & y1 & (y <= kl[j]);
                    bool gt = y > z; u64 big = gt ? y : z, sm = gt ? z : y; const Dv& d = gt ? kd[j] : kd[i];
                    rowV[nr] = big - sm; nr += y != z;
                    u64 t = (big >> d.k) * d.inv; rowV[nr] = t; nr += (y != z) & (sm > 1) & ((big & d.kmask) == 0) & (t <= d.lim); }
                for (int k = 0; k < nr; k++) rowH[k] = hsh(rowV[k]);
                for (int k = 0; k < nr; k++) { if (k + PFD < nr) { u64 h = rowH[k + PFD]; __builtin_prefetch(&bits_[h >> (64 - BB + 6)], 1); __builtin_prefetch(s1k + ((h >> (64 - sb + 3)) << 3), 1); }
                    u64 v = rowV[k], h = rowH[k], hb = h >> (64 - BB); bits_[hb >> 6] |= 1ULL << (hb & 63); if (!bloomAll) bitsBlk[hb >> 12] = 1;
                    if (s1.n > S1CAP || !s1putNew(v, h)) continue;
                    s1.p[s1.n++] = v;
                    if (s1.n > growAt && sb < SBX) { s1clear(); sb++; growAt = ((size_t)5 << sb) / 8; for (size_t q = 0; q < s1.n; q++) s1ins(s1.p[q], hsh(s1.p[q])); } } }
            u64 X = val[x]; const Dv dX = avd[apos[x]]; int nh = 0; int nOK = 0;
            auto offer = [&](u64 w1, u64 w2, int gg) {   // w2 == 0: single new value
                if (nh > 400) return; nh++;
                if (w1 == X || w2 == X) return; int s1_ = look(w1); if (s1_ >= 0 && !gone[s1_]) return; if (w2) { int s2_ = look(w2); if (s2_ >= 0 && !gone[s2_]) return; }
                if (s1_ >= 0 && gone[s1_] && w2 && look(w2) >= 0 && gone[look(w2)]) return;   // the old way
                if (!inS1K(w1)) return;
                if (gg == 3 && !inS1K(w2)) return;
                int real = (gg == 3 ? 2 : gg);
                if (real > f + (up1 ? 1 : 0)) return;
                if (!found || real < g || (real == g && rng(++nOK) == 0)) { if (!found || real < g) nOK = 1; found = true; W1 = w1; W2 = w2; g = real; }
            };
            fillK();
            invDK(X, dX, [&](u64 w) { offer(w, 0, 1); });
            if (!found || g > 1) {
                if (f >= 2 || up1) {
                    int off = rng(nk);
                    for (int ii = 0; ii < nk && nh < 400; ii++) { int i = ii + off; if (i >= nk) i -= nk;
                        invD(X, dX, kv[i], kd[i], L, [&](u64 w2) { if (nh > 400 || w2 == X || look(w2) >= 0) return; const Dv d2 = mkDv(w2); invDK(w2, d2, [&](u64 w1) { offer(w1, w2, 2); }); }); }
                    size_t ns1 = s1.size(), o2 = ns1 ? rng(ns1) : 0;
                    for (size_t q = 0; q < ns1 && nh < 400; q++) { u64 w1 = s1[q + o2 < ns1 ? q + o2 : q + o2 - ns1]; invX(X, dX, w1, L, [&](u64 w2) { if (bit(w2) && w2 != w1) offer(w1, w2, 3); }); }
                }
            }
            // three or four new values: product near-misses x = A*B +- R and sampled longer chains
            int lim = f + (up1 ? 1 : 0); lastF[min(f, 7)]++;
            if (!found && lim >= 3 && f >= 2 && rng.u() < deepP) {
                stDeep++; double td0 = now();
                // sorted_ = the values <= X of S1(K) u K in increasing order, then the (up to) 4 smallest values > X; nb = |S1(K) u K|.
                // Only these positions are ever read below (X / B <= X / 2 for B >= 2, so every lower_bound is <= nlo and its window
                // ends by nlo + 3; the stride loop stops at the first value > X), so the result is that of sorting the whole union.
                size_t nlo = 0, nhi = 0; u64 h4[4]; int nh4 = 0;
                { size_t cap = s1.size() + nk; if (sorted_.size() < cap + 4) sorted_.resize(cap + 4); if (hiBuf.size() < cap) hiBuf.resize(cap);
                  u64* lo = sorted_.data(); u64* hi = hiBuf.data();
                  for (u64 v : s1) { lo[nlo] = v; hi[nhi] = v; bool b = v <= X; nlo += b; nhi += !b; }
                  for (int i = 0; i < nk; i++) { u64 v = kv[i]; if (inS1K(v)) continue; lo[nlo] = v; hi[nhi] = v; bool b = v <= X; nlo += b; nhi += !b; }
                  for (size_t k = 0; k < nhi; k++) { u64 v = hi[k]; if (nh4 == 4 && v >= h4[3]) continue; int p = nh4 < 4 ? nh4++ : 3; while (p > 0 && h4[p - 1] > v) { h4[p] = h4[p - 1]; p--; } h4[p] = v; }
                  radixSortN(lo, nlo); for (int k = 0; k < nh4; k++) lo[nlo + k] = h4[k]; }
                auto inK = [&](u64 v) { int z = look(v); return z >= 0 && vis[z]; };
                int bestN = lim + 1, ties = 0, checks = 0;
                auto take = [&](initializer_list<u64> l) {   // values needed; those in K are free, others must be in S1(K) unless listed last (the product)
                    u64 nv[4]; int n = 0; size_t i = 0; for (u64 v : l) { i++; if (v == X) return; if (inK(v)) continue; if (look(v) >= 0 && !gone[look(v)]) return; if (find(nv, nv + n, v) != nv + n) continue; if (i < l.size() && !inS1K(v)) return; nv[n++] = v; }
                    if (n > lim || n > bestN) return;
                    bool old = true; for (int k = 0; k < n; k++) if (look(nv[k]) < 0) old = false; if (old) return;
                    if (n < bestN) { bestN = n; ties = 0; } if (rng(++ties) == 0) Wn.assign(nv, nv + n); };
                // A*B +- R with B in K or S1, A near X/B in S1+K, R in K or S1
                size_t nb = nlo + nhi; size_t st = nb > 6000 ? nb / 6000 : 1, o = rng(st);
                auto tryBc = [&](u64 B, size_t c) {   // c = lower_bound(sorted_, X / B)
                    for (int d = -3; d <= 3; d++) { ll ix = (ll)c + d; if (ix < 0 || ix >= (ll)nb) continue; u64 A = sorted_[ix]; if (A < 2 || !mulLE(A, B, L)) continue; u64 Pp = A * B; if (Pp == X || Pp == 0) continue; u64 R = Pp > X ? Pp - X : X - Pp;
                        if (R != X && (inK(R) || bit(R)) && checks < 20000) { checks++; take({A, B, R, Pp}); } } };
                for (int i = 0; i < nk; i++) { u64 B = kv[i]; if (B < 2 || B > X) continue; tryBc(B, lower_bound(sorted_.begin(), sorted_.begin() + nlo, X / B) - sorted_.begin()); }
                // B ascends along sorted_, so X / B descends and its lower_bound only moves left; B > X ends the loop (no effect)
                for (size_t i = o, cp = nlo; i < nb && checks < 20000; i += st) { if (i >= nlo) break; u64 B = sorted_[i]; if (B < 2) continue; if (B > X) break;
                    u64 q = X / B; while (cp > 0 && sorted_[cp - 1] >= q) cp--; tryBc(B, cp); }
                // (w1 op w2) op a for sampled a; ((w1 op c) op b) op a for sampled a
                if (lim >= 3 && X < (1ULL << 40)) for (int rep = 0; rep < 6; rep++) { int ia = rng(nk); u64 a = kv[ia];
                    invD(X, dX, a, kd[ia], L, [&](u64 y) { if (look(y) >= 0) return;
                        if (rep < 2) { const Dv dy = mkDv(y); for (u64 w1 : s1) invX(y, dy, w1, L, [&](u64 w2) { if (w2 != w1 && bit(w2) && checks < 20000) { checks++; take({w1, w2, y}); } }); }
                        else { const Dv dy = mkDv(y); for (int r2 = 0; r2 < 12; r2++) { int ib = rng(nk); invD(y, dy, kv[ib], kd[ib], L, [&](u64 z) { if (look(z) >= 0) return; const Dv dz = mkDv(z); invDK(z, dz, [&](u64 w1) { if (checks < 20000) { checks++; if (inS1K(w1)) { u64 nv[3] = {w1, z, y}; bool bad = false; for (u64 v : nv) if (v == X || (look(v) >= 0 && !gone[look(v)])) bad = true; if (bad) return; bool old = true; for (u64 v : nv) if (look(v) < 0) old = false; if (old || 3 > lim || 3 > bestN) return; if (3 < bestN) { bestN = 3; ties = 0; } if (rng(++ties) == 0) Wn.assign(nv, nv + 3); } } }); }); } } }); }
                if (!Wn.empty() && bestN <= lim) { found = true; g = bestN; stDeepHit++; } else Wn.clear();
                deepTime += now() - td0;
            }
        }
        // restore
        for (size_t i = undo.size(); i-- > 0;) setSup(undo[i].first, undo[i].second);
        for (int r : Rm) gone[r] = lost[r] = false;
        nGone = 0;
        freeX = -1;
        if (!found) return false;
        stRbHit++;
        // apply for real: add the new values, then remove what became unnecessary
        added.clear(); zeroed.clear();
        auto addReal = [&](u64 w) { if (look(w) >= 0) return; enumerate(w); int s = addLight(w); int sp = -1, nd = 0; for (int t : inc[s]) if (derives(t, s) && rng(++nd) == 0) sp = t; setSup(s, sp);
            posv[s] = posv[x] - 1e-3 * (1 + rng.u()); if (sup[s] < 0) { delLight(s); return; } pairs<true>(w); added.push_back(s); };
        if (!Wn.empty()) { for (u64 w : Wn) addReal(w); if ((int)added.size() < (int)Wn.size()) { /* some value could not be derived in this order */ for (u64 w : Wn) if (look(w) < 0) addReal(w); } }
        else { addReal(W1); if (W2) addReal(W2); }
        if (nal >= MV - 4) return false;
        int removed = 0;
        for (int r : Rm) if (alive[r] && removable(r) && find(added.begin(), added.end(), r) == added.end() && crit[r] == 0 && tryRemove(r)) { commitRemove(r); removed++; }
        int net = (int)added.size() - removed;
        if (net > (up1 ? 1 : 0)) { for (size_t i = added.size(); i-- > 0;) if (alive[added[i]] && tryRemove(added[i])) commitRemove(added[i]); zeroed.clear(); return false; }
        stRbAcc++; if (!Wn.empty()) stDeepAcc++; int r2 = pruneZeroed(-1); if (net - r2 < 0) { stRbGain++; }
        onState(); return true;
    }
    ll stRecFail = 0; int dumpFail = 0;
    // shorter sets that no scheduler fitted into the registers ("walls"), smallest cost first, printed at the end as W lines
    struct Wall { int c; u64 h; vector<u64> v; }; vector<Wall> walls; int wallMax = 8; ll strongChk = 100000, strongOs = 1000000;
    void addWall(int c) {
        vector<u64> v = (int)sc.seq.size() == nal - nStart ? orderedSet() : curSet(), k = v; sort(k.begin(), k.end());
        u64 h = 1469598103934665603ULL; for (u64 x : k) { h ^= x; h *= 1099511628211ULL; h ^= h >> 29; }
        for (auto& w : walls) if (w.h == h) return;
        walls.push_back({c, h, move(v)}); sort(walls.begin(), walls.end(), [](const Wall& a, const Wall& b) { return a.c < b.c; });
        if ((int)walls.size() > wallMax) walls.pop_back();
    }
    void onState() {
        int c = cost();
        if (c < best) {
            vector<array<int, 4>> out;
            if (schedule(out, 3, 60000) || (strongOs > 0 && strongSchedule(out, strongOs))) { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; }
            else if ((wallMax > 0 && (addWall(c), false)) || stRecFail++ < dumpFail) {   // rex instrumentation (PLAN idea 4): a set below best that the scheduler could not fit
                cerr << "F " << P.id << " " << c << " best " << best; for (u64 v : curSet()) cerr << " " << v; cerr << "\n"; }
        }
    }
    double pu0 = 0, pu1 = 0; int cycles = 1, trace = 0, chkEvery = 0, chkIters = 4000; ll stBack = 0;
    // ---------------------------------------------------------------- rex: triwalk's run() as startRun() + step()
    ll it = 0; double tRun = 0, pUpCur = 0, rbFracLast = -1; bool chkOn = true;
    // exploration probe (instrumentation, no rng): largest number of values outside the input set s0 in a visited state of cost
    // <= best (maxNew[0]) or <= best + 1 (maxNew[1]); sampled every 64 iterations
    vector<u64> s0; int maxNew[2] = {0, 0};
    void probe() { int c = cost(); if (c > best + 1 || s0.empty()) return; int n = 0;
        for (int i = 0; i < nal; i++) if (!isS[al[i]] && !binary_search(s0.begin(), s0.end(), av[i])) n++;
        if (c <= best) maxNew[0] = max(maxNew[0], n); maxNew[1] = max(maxNew[1], n); }
    void startRun() {   // what run() did before its loop
        memset(mark, 0, sizeof mark); memset(mark2, 0, sizeof mark2); memset(mark3, 255, sizeof mark3);
        feasSet = bestSet; if (nal >= 150) chkEvery = 400; it = 0; tRun = 0; rbTime = 0; rbFracLast = rbFrac;
    }
    // nIter iterations of run()'s loop body in --pu0 mode with the up-move probability fixed at pUp (stops early at the deadline).
    // The rebuild time share is measured on this engine's own clock (tRun = time spent inside its steps). Returns false when the
    // walk has no candidates left (run() stopped there too).
    bool step(ll nIter, double pUp, double deadline) {
        const double ts = now(), tr0 = tRun; pUpCur = pUp;
        if (rbFrac != rbFracLast) { rbTime = rbFrac * tRun; rbFracLast = rbFrac; }   // new share (ladder-dependent --rbhot): no catch-up burst
        bool alive_ = true;
        for (ll k = 0; k < nIter; k++, it++) {
            if ((it & 63) == 0) { if (STOP || now() > deadline) break; probe(); }
            if (pt.cand.empty()) { alive_ = false; break; }
            if (pt.used > pt.mask * 0.6) rebuildPairs();
            if (rbFrac > 0 && (it & 15) == 0 && rbTime < rbFrac * (tr0 + now() - ts)) { double tb0 = now(); rebuildMove(); rbTime += now() - tb0; if (pt.used > pt.mask * 0.6) rebuildPairs(); }
            u64 w = pt.cand[rng(pt.cand.size())];
            if (big > 0 && rng.u() < big) for (int q = 0; q < 5; q++) { u64 w2 = pt.cand[rng(pt.cand.size())]; if (w2 > w) w = w2; }
            if (w == 1 || look(w) >= 0) continue;
            stProp++;
            enumerate(w);
            bool der = false; for (int i = 0; i < nrel; i++) if (rel[i].k < 4) { der = true; break; }
            if (!der || nrel < 2) continue;
            if (nal >= MV - 2 || nTri + nrel > MT - 8) continue;
            // values that w helps: the partners in their current support may become unnecessary
            lst.clear(); U.clear(); ep++;
            auto gain = [&](int x) { if (fre(x) || mark[x] == ep) return; mark[x] = ep;
                int t = sup[x]; for (int p : {ta[t], tb[t], tc[t]}) if (p != x && removable(p) && mark2[p] != ep) { mark2[p] = ep; lst.push_back(p); } };
            for (int i = 0; i < nrel; i++) { auto& r = rel[i]; if (r.k < 4) { gain(r.y); gain(r.z); } else gain(r.z); }
            // hard filter: p may still be the only way to somebody that w does not help
            for (int p : lst) { int c = crit[p]; if (c) for (int t : inc[p]) { for (int x : {ta[t], tb[t], tc[t]}) if (x != p && !fre(x) && deg[x] == 1 && mark[x] == ep && derives(t, x) && mark3[x] != p) { mark3[x] = p; c--; } } for (int t : inc[p]) for (int x : {ta[t], tb[t], tc[t]}) mark3[x] = -1; if (c <= 0) U.push_back(p); }
            bool upOK = rng.u() < pUpCur;   // --pu0 mode of run()
            if (U.empty() && !upOK) continue;
            zeroed.clear();
            int s = addLight(w); int u = -1;
            { int sp = -1, nd = 0; for (int t : inc[s]) if (derives(t, s) && rng(++nd) == 0) sp = t; setSup(s, sp);
              double pm = -1, um = 1e18; for (int y : {ta[sup[s]], tb[sup[s]], tc[sup[s]]}) if (y != s) pm = max(pm, posv[y]);
              for (int t : inc[s]) for (int y : {ta[t], tb[t], tc[t]}) if (y != s && posv[y] > pm) um = min(um, posv[y]);
              posv[s] = um < 1e17 ? (rng(2) ? um - 1e-3 * rng.u() : pm + (um - pm) * rng.u()) : pm + 1e-3 * rng.u(); }
            if (!U.empty()) { stU++; for (size_t i = U.size(); i > 1; i--) swap(U[i - 1], U[rng(i)]); propS = s; for (int x : U) if (crit[x] == 0 && tryRemove(x)) { u = x; break; } propS = -1; }
            if (u < 0 && !upOK) { delLight(s); zeroed.clear(); continue; }
            pairs<true>(w);
            if (u >= 0) {
                stSwap++; commitRemove(u); accSince++;
                int r = pruneZeroed(s);
                if (accSince % critFull == 0) r += pruneAll(s);
                if (r) onState();
                if (chkOn && chkEvery > 0 && accSince % chkEvery == 0 && cost() <= best + 1) {   // stay where a 48-register schedule exists
                    vector<array<int, 4>> o2; if (schedule(o2, 1, chkIters) || (strongChk > 0 && strongSchedule(o2, strongChk))) feasSet = orderedSet(); else { stBack++; loadSet(feasSet); } }
            } else { stUp++; zeroed.clear(); }
        }
        tRun = tr0 + now() - ts;
        return alive_;
    }
};

int main(int argc, char** argv) {
    double tper = 10, T = 0.25; u64 seed = 1; int cap = 2, verbose = 0, trace = 0; double big = 0, rbFrac = 0, deepP = 0;
    ll strongChk = 100000, strongOs = 1000000; int wallMax = 8; double strongShare = 0.25;
    int R = 6, chkCold = 2, dumpFail = 0, adapt = 1; double pmin = 3e-4, pmax = 3e-2, rbHot = -1, eta = 0.05; ll xevery = 4000;
    for (int i = 1; i < argc; i++) { string a = argv[i];
        auto nx = [&]() -> const char* { if (i + 1 >= argc) { cerr << "missing value for " << a << "\n"; exit(2); } return argv[++i]; };
        if (a == "--time") tper = atof(nx()); else if (a == "--seed") seed = atoll(nx()); else if (a == "--T") T = atof(nx());
        else if (a == "--cap") cap = atoi(nx()); else if (a == "--verbose") verbose = 1; else if (a == "--cpu") CPU_CLOCK = true;
        else if (a == "--big") big = atof(nx()); else if (a == "--rb") rbFrac = atof(nx()); else if (a == "--deep") deepP = atof(nx()); else if (a == "--trace") trace = atoi(nx());
        else if (a == "--reps") R = atoi(nx()); else if (a == "--pmin") pmin = atof(nx()); else if (a == "--pmax") pmax = atof(nx());
        else if (a == "--xevery") xevery = atoll(nx()); else if (a == "--chkcold") chkCold = atoi(nx()); else if (a == "--rbhot") rbHot = atof(nx());
        else if (a == "--dumpfail") dumpFail = atoi(nx()); else if (a == "--adapt") adapt = atoi(nx()); else if (a == "--eta") eta = atof(nx());
        else if (a == "--strong") strongChk = atoll(nx()); else if (a == "--strongos") strongOs = atoll(nx()); else if (a == "--walls") wallMax = atoi(nx()); else if (a == "--strongshare") strongShare = atof(nx());
        else if (a == "--pu0" || a == "--pu1" || a == "--reset" || a == "--cycles") nx();   // triwalk schedule options: no meaning here (fixed ladder)
        else cerr << "tw_rex: unknown option " << a << " ignored\n"; }
    R = max(1, min(R, 64)); xevery = max(xevery, 64LL); if (pmin <= 0 || pmax < pmin) { cerr << "tw_rex: need 0 < pmin <= pmax\n"; return 2; }
    vector<double> pk0(R); for (int k = 0; k < R; k++) pk0[k] = R == 1 ? pmin : pmin * pow(pmax / pmin, k / (R - 1.0));
    signal(SIGTERM, onSignal); signal(SIGINT, onSignal);
    ios::sync_with_stdio(false);
    Puzzle p; u64 idx = 0;
    while (readPuzzle(cin, p)) {
        const u64 base = (seed * 0x9E3779B97F4A7C15ULL) ^ (hash<string>{}(p.id) + idx++);
        vector<double> pk = pk0;   // the ladder (adapted per puzzle)
        double t0 = now();
        vector<u64> regs(p.regs, 0), S; for (size_t i = 0; i < p.start.size(); i++) regs[i] = p.start[i];
        bool bad = false; set<u64> seen(p.start.begin(), p.start.end());
        for (auto& x : p.prog) { u64 a = regs[x[1]], b = regs[x[2]], r = x[0] == '+' ? a + b : x[0] == '-' ? a - b : x[0] == '*' ? a * b : (b ? a / b : 0); regs[x[3]] = r; if (!r) bad = true; if (seen.insert(r).second) S.push_back(r); }
        for (u64 t : p.targets) if (!seen.count(t)) bad = true;
        if (bad || S.size() + p.start.size() > MV - 8) { cerr << p.id << " skipped\n"; continue; }
        // replicas: same start state, own rng streams
        int best = p.prog.size(); vector<array<int, 4>> bestProg = p.prog; int c0 = 0, tri0 = 0, cand0 = 0, z = 0; bool fail = false;
        vector<unique_ptr<Engine>> E;
        for (int r = 0; r < R; r++) {
            auto e = make_unique<Engine>(p);
            e->rng.s = splitmix(base + (u64)r * 0xD1B54A32D192ED03ULL); if (!e->rng.s) e->rng.s = 1; for (int i = 0; i < 10; i++) e->rng.next();
#ifdef EQUIV   // equivalence test against triwalk (build both with -DVIRT): replica 0 gets triwalk's rng stream
            if (r == 0) { e->rng.s = (seed * 0x9E3779B97F4A7C15ULL) ^ (hash<string>{}(p.id) + idx - 1); if (!e->rng.s) e->rng.s = 1; for (int i = 0; i < 10; i++) e->rng.next(); }
#endif
            e->T = T; e->big = big; e->rbFrac = rbFrac; e->deepP = deepP; e->cap = cap; e->pu0 = pmax; e->pu1 = pmin; e->dumpFail = dumpFail;
            e->strongShare = strongShare / R; e->strongChk = strongChk; e->strongOs = strongOs; e->wallMax = wallMax; e->srng.s = e->rng.s ^ 0x9E3779B97F4A7C15ULL;
            e->best = best; e->bestProg = bestProg; e->bestSet = S; e->s0 = S; sort(e->s0.begin(), e->s0.end());
            e->loadSet(S);
            if (r == 0) { if (!e->closureOK(-1)) { cerr << p.id << " closure-fail\n"; fail = true; break; } c0 = e->cost(); }
            e->pruneAll(-1); e->onState();
            if (e->best < best) { best = e->best; bestProg = e->bestProg; }
            if (r == 0) { tri0 = e->nTri; cand0 = e->pt.cand.size(); for (int i = 0; i < e->nal; i++) if (e->removable(e->al[i]) && e->crit[e->al[i]] == 0) z++; }
            E.push_back(move(e));
        }
        if (fail) continue;
        for (auto& e : E) { e->best = best; e->startRun(); }
        // ---- replica exchange
        vector<int> lad(R), rep(R), dir(R, 0); iota(lad.begin(), lad.end(), 0); iota(rep.begin(), rep.end(), 0);
        vector<ll> xTry(R, 0), xAcc(R, 0); vector<double> cSum(R, 0); vector<char> dead(R, 0); int nAlive = R; ll rounds = 0, cross = 0;
        // adaptive ladder (--adapt 1): beta_k = -ln p_k with fixed ends; the gaps g_k = beta_k - beta_{k+1} move (in log) towards equal
        // exchange acceptance: log g_k += eta * (A_k - mean A), A_k an EMA of the Metropolis acceptance probability of pair k
        const double b0 = -log(pmin), G = log(pmax / pmin); vector<double> lg(max(R - 1, 1), log(max(G, 1e-12) / max(R - 1, 1))), aE(max(R - 1, 1), -1);
        vector<array<double, 3>> recs;   // time, cost, ladder index of the finder
        Rng xr{splitmix(base ^ 0x5851F42D4C957F2DULL) | 1};
#ifdef EQUIV   // ... and the budget starts after the init, where triwalk's run() starts its clock (2 clock calls before step())
        const double deadline = now() + tper + 2e-4; int lastTr = -1;
#else
        const double deadline = t0 + tper; int lastTr = -1;
#endif
        for (ll round = 0; !STOP && nAlive > 0 && now() < deadline; round++) {
            for (int r = 0; r < R && !STOP; r++) {
                if (dead[r]) continue;
                Engine& e = *E[r]; int k = lad[r];
                e.best = best; e.chkOn = k < chkCold; e.rbFrac = (rbHot >= 0 && 2 * k >= R) ? rbHot : rbFrac;
                if (!e.step(xevery, pk[k], deadline)) { dead[r] = 1; nAlive--; }
                if (e.best < best) { best = e.best; bestProg = e.bestProg; recs.push_back({now() - t0, (double)best, (double)k}); }
                if (now() > deadline) break;
            }
            if (now() > deadline || STOP) break;
            for (int k = round & 1; k + 1 < R; k += 2) {   // Metropolis exchange of neighbouring temperatures
                int a = rep[k], b = rep[k + 1]; if (dead[a] || dead[b]) continue;
                int dE = E[b]->cost() - E[a]->cost(); xTry[k]++;
                double pa = dE <= 0 ? 1.0 : pow(pk[k] / pk[k + 1], dE); aE[k] = aE[k] < 0 ? pa : 0.9 * aE[k] + 0.1 * pa;
                if (dE <= 0 || xr.u() < pa) { swap(rep[k], rep[k + 1]); lad[a] = k + 1; lad[b] = k; xAcc[k]++; }
            }
            if (adapt && R > 2 && round >= 20 && G > 0) {
                double m = 0; for (int k = 0; k + 1 < R; k++) m += aE[k]; m /= R - 1;
                double sg = 0; for (int k = 0; k + 1 < R; k++) { lg[k] += max(-0.05, min(0.05, eta * (aE[k] - m))); sg += exp(lg[k]); }
                double sh = log(G / sg), bk = b0; for (int k = 0; k + 1 < R; k++) { lg[k] += sh; pk[k] = exp(-bk); bk -= exp(lg[k]); }
                pk[R - 1] = pmax;
            }
            rounds++; for (int k = 0; k < R; k++) cSum[k] += E[rep[k]]->cost() - best;
            if (R > 1) { if (dir[rep[0]] == 2) cross++; dir[rep[0]] = 1; if (dir[rep[R - 1]] == 1) cross++; dir[rep[R - 1]] = 2; }
            if (trace) { double t = now() - t0; int tr = (int)(t / tper * trace); if (tr != lastTr) { lastTr = tr;
                cerr << "  t " << fixed << setprecision(1) << t << " best " << best << " cost-by-ladder"; for (int k = 0; k < R; k++) cerr << " " << E[rep[k]]->cost();
                cerr << " rep"; for (int k = 0; k < R; k++) cerr << " " << rep[k]; cerr << "\n"; } }
        }
        // ---- equal-length end state (as triwalk): the lowest-cost replica whose pruned set schedules, else the coldest one's last feasible set
        vector<array<int, 4>> endProg;
        if (best == (int)p.prog.size()) {
            vector<int> ord(R); iota(ord.begin(), ord.end(), 0); sort(ord.begin(), ord.end(), [&](int a, int b) { int ca = E[a]->cost(), cb = E[b]->cost(); return ca != cb ? ca < cb : lad[a] < lad[b]; });
            for (int r : ord) { Engine& e = *E[r]; e.best = best; e.pruneAll(-1); vector<array<int, 4>> o;
                if (e.cost() <= best && (e.schedule(o, 2, 20000) || (e.strongChk > 0 && e.strongSchedule(o, e.strongChk))) && (int)o.size() <= best) { endProg = o; break; } }
            if (endProg.empty()) { Engine& e = *E[rep[0]]; e.loadSet(e.feasSet.empty() ? e.bestSet : e.feasSet); e.pruneAll(-1); vector<array<int, 4>> o;
                if (e.cost() <= best && (e.schedule(o, 2, 20000) || (e.strongChk > 0 && e.strongSchedule(o, e.strongChk))) && (int)o.size() <= best) endProg = o; }
        }
        double dt = now() - t0;
        if (verbose) {
            ll sP = 0, sU = 0, sS = 0, sUp = 0, sC = 0, sC2 = 0, sReb = 0, sSch = 0, sSF = 0, sRb = 0, sRbH = 0, sRbA = 0, sRbG = 0, sD = 0, sDH = 0, sDA = 0, sBack = 0, sRF = 0, sIt = 0;
            double rbT = 0, dT = 0, scT = 0; ll f[8] = {};
            for (auto& e : E) { sP += e->stProp; sU += e->stU; sS += e->stSwap; sUp += e->stUp; sC += e->stClos; sC2 += e->stClos2; sReb += e->stReb; sSch += e->stSched; sSF += e->stSchedFail;
                sRb += e->stRb; sRbH += e->stRbHit; sRbA += e->stRbAcc; sRbG += e->stRbGain; sD += e->stDeep; sDH += e->stDeepHit; sDA += e->stDeepAcc; sBack += e->stBack; sRF += e->stRecFail; sIt += e->it;
                rbT += e->rbTime; dT += e->deepTime; scT += e->schedTime; for (int q = 0; q < 8; q++) f[q] += e->lastF[q]; }
            cerr << p.id << " prog " << p.prog.size() << " set " << c0 << " tri " << tri0 << " cand " << cand0 << " crit0 " << z << " | prop/s " << (ll)(sP / dt) << " U/s " << (ll)(sU / dt) << " swap/s " << (ll)(sS / dt)
                << " up/s " << (ll)(sUp / dt) << " clos/s " << (ll)(sC / dt) << "(" << (ll)(sC2 / dt) << ")" << " rebuilds " << sReb << " sched " << sSch << " fail " << sSF << " rb " << sRb << "/" << sRbH << "/" << sRbA << "/" << sRbG << " rbT " << fixed << setprecision(1) << rbT << " deep " << sD << "/" << sDH << "/" << sDA << " deepT " << dT << " f " << f[2] << "," << f[3] << "," << f[4] << "," << f[5] << "," << f[6] << " back " << sBack << " schedT " << fixed << setprecision(2) << scT << "\n";
            cerr << "  rex R " << R << " xevery " << xevery << " rounds " << rounds << " it/s " << (ll)(sIt / dt) << " crossings " << cross << " recfail " << sRF;
            { ll a = 0, b = 0; double t = 0; for (auto& e : E) { a += e->stStrong; b += e->stStrongOk; t += e->strongTime; } cerr << " strong " << a << "/" << b << " strongT " << setprecision(2) << t; }
            cerr << " | pUp";
            for (int k = 0; k < R; k++) cerr << " " << setprecision(5) << pk[k];
            cerr << " | acc"; for (int k = 0; k + 1 < R; k++) cerr << " " << setprecision(2) << (xTry[k] ? (double)xAcc[k] / xTry[k] : 0.0);
            cerr << " | mean cost-best"; for (int k = 0; k < R; k++) cerr << " " << setprecision(1) << (rounds ? cSum[k] / rounds : 0.0);
            cerr << " | end"; for (int k = 0; k < R; k++) cerr << " " << E[rep[k]]->cost();
            { int m0 = 0, m1 = 0; for (auto& e : E) { m0 = max(m0, e->maxNew[0]); m1 = max(m1, e->maxNew[1]); } cerr << " | explore " << m0 << " " << m1 << " of " << S.size(); }
            cerr << " | records"; for (auto& q : recs) cerr << " " << setprecision(0) << q[0] << "s:" << (int)q[1] << "@" << (int)q[2];
            cerr << " ->";
        }
        cerr << " " << p.id << " " << p.prog.size() << " -> " << best << "\n";
        if (best < (int)p.prog.size()) {
            cout << "R " << p.id << " " << p.prog.size() << " " << bestProg.size() << "\n";
            for (auto& x : bestProg) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n";
            cout.flush();
        } else if (!endProg.empty() && endProg.size() <= p.prog.size()) {   // "R" if it is even shorter, "V" for an equal-length variant
            cout << (endProg.size() < p.prog.size() ? "R " : "V ") << p.id << " " << p.prog.size() << " " << endProg.size() << "\n";
            for (auto& x : endProg) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n";
            cout.flush();
        }
        {   // walls of all replicas below the final best, deduplicated, smallest cost first
            vector<Engine::Wall> W; for (auto& e : E) for (auto& w : e->walls) if (w.c < best) { bool dup = false; for (auto& q : W) if (q.h == w.h) dup = true; if (!dup) W.push_back(w); }
            sort(W.begin(), W.end(), [](const Engine::Wall& a, const Engine::Wall& b) { return a.c < b.c; }); if ((int)W.size() > wallMax) W.resize(wallMax);
            for (auto& w : W) { cout << "W " << p.id << " " << w.c << " " << w.v.size(); for (u64 x : w.v) cout << " " << x; cout << "\n"; }
            cout.flush(); }
    }
}
