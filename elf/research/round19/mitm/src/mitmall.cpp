// mitm.cpp - exact single-target rebuild search (round 19 "mitm" agent; our own code, no third-party source).
//
// Question per query: can value X be produced from the pool P (values the program already has, minus X's own private
// chain and minus everything that depends on X) with k new instructions, k <= K? Answer the smallest such k and the
// chain. New instructions form a tree over pool leaves (a DAG that shares a new value is found as a tree of the same or
// larger size, so the answer is exact for trees and an upper bound otherwise).
//
// Method: per query exact level sets over P: L0 = P, L1 = one new instruction, L2 = two (u op p, u op u); one table
// value -> level. A value of cost <= b is found by "following the bigger child": peel one side operand w of cost c
// (c <= the remaining budget of the other child) off the top, recurse on the other child x; holes of cost <= 2 are
// table lookups; a hole of cost 3 made of two L1 values (u op v) is the "M check" (optional Bloom filter over
// L<=1 (x) L<=1 of the whole program, then an exact two-pointer / divisor check). This covers every tree of cost <= 6
// and every tree of cost 7 except those whose top split is (3,3) (stated in the output as coverage "7-").
//
// Input (stdin):  LIMIT NTHREADS BLOOM_LOG2BITS(0 = no Bloom) TIME_PER_QUERY
//                 NS s_1 .. s_NS            (all values of the program: for the Bloom filter)
//                 NQ, then per query: QID X K N p_1 .. p_N
// Output (stdout): per query "R qid X found k secs lookups" + k lines "I value op a b" (bottom-up), or
//                  "R qid X none K secs lookups" / "R qid X timeout k secs lookups" (k = deepest depth completed).
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64;
typedef __uint128_t u128;

static u64 LIM;
static inline u64 mix64(u64 x) { x ^= x >> 30; x *= 0xbf58476d1ce4e5b9ULL; x ^= x >> 27; x *= 0x94d049bb133111ebULL; return x ^ (x >> 31); }
static double now() { return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }

// ---------------- value -> level table (open addressing, linear probing) ----------------
#include <sys/mman.h>
struct HugeVec {   // zeroed u64 array backed by transparent huge pages (fewer TLB misses on random probes)
    u64* p = nullptr; size_t n = 0, bytes = 0;
    void assign(size_t cnt) { if (cnt != n) { if (p) munmap(p, bytes); bytes = ((cnt * 8 + (2u << 20) - 1) >> 21) << 21; p = (u64*)mmap(nullptr, bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); madvise(p, bytes, MADV_HUGEPAGE); n = cnt; } else memset(p, 0, cnt * 8); }
    size_t size() const { return n; }
    u64& operator[](size_t i) { return p[i]; } const u64& operator[](size_t i) const { return p[i]; }
};
struct Table {
    HugeVec t; u64 mask = 0;
    void init(size_t expect) { size_t cap = 1 << 16; while (cap < expect * 5 / 2) cap <<= 1; t.assign(cap); mask = cap - 1; }
    inline bool insert(u64 v, int lv) { u64 key = (v << 2) | (u64)lv; u64 h = mix64(v) & mask; for (;;) { u64 e = t[h]; if (e == 0) { t[h] = key; return true; } if ((e >> 2) == v) return false; h = (h + 1) & mask; } }
    inline int get(u64 v) const { u64 h = mix64(v) & mask; for (;;) { u64 e = t[h]; if (e == 0) return 3; if ((e >> 2) == v) return (int)(e & 3); h = (h + 1) & mask; } }
    inline void pf(u64 v) const { __builtin_prefetch(&t[mix64(v) & mask]); }
};

// ---------------- blocked Bloom filter (512-bit blocks, 5 bits) ----------------
struct Bloom {
    vector<u64> b; u64 nblk = 0; bool on = false;
    void init(int log2bits) { if (log2bits <= 0) { on = false; return; } u64 bits = 1ULL << log2bits; nblk = bits / 512; b.assign(nblk * 8, 0); on = true; }
    inline void add(u64 v) { u64 h = mix64(v ^ 0x9e3779b97f4a7c15ULL), g = mix64(v + 0x632be59bd9b4e019ULL); u64* B = &b[((h >> 32) * nblk >> 32) * 8];
        for (int i = 0; i < 5; i++) { unsigned k = (g >> (9 * i)) & 511; __atomic_fetch_or(&B[k >> 6], 1ULL << (k & 63), __ATOMIC_RELAXED); } }
    inline bool has(u64 v) const { u64 h = mix64(v ^ 0x9e3779b97f4a7c15ULL), g = mix64(v + 0x632be59bd9b4e019ULL); const u64* B = &b[((h >> 32) * nblk >> 32) * 8];
        for (int i = 0; i < 5; i++) { unsigned k = (g >> (9 * i)) & 511; if (!(B[k >> 6] >> (k & 63) & 1)) return false; } return true; }
};

// ---------------- divisibility by precomputed inverse ----------------
struct Div { u64 inv, bound; int s; u64 d; };
static inline Div mkdiv(u64 d) { Div r; r.d = d; r.s = __builtin_ctzll(d); u64 o = d >> r.s; u64 x = o; for (int i = 0; i < 6; i++) x *= 2 - o * x; r.inv = x; r.bound = ~0ULL / o; return r; }
static inline bool isdiv(const Div& D, u64 n) { if (n & ((1ULL << D.s) - 1)) return false; return (n >> D.s) * D.inv <= D.bound; }

// ---------------- factorisation (Pollard-Brent) for divisor enumeration ----------------
static inline u64 mulmod(u64 a, u64 b, u64 m) { return (u64)((u128)a * b % m); }
static u64 powmod(u64 a, u64 e, u64 m) { u64 r = 1; a %= m; while (e) { if (e & 1) r = mulmod(r, a, m); a = mulmod(a, a, m); e >>= 1; } return r; }
static bool isprime(u64 n) { if (n < 2) return false; for (u64 p : {2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37}) { if (n % p == 0) return n == p; }
    u64 d = n - 1; int s = 0; while (!(d & 1)) { d >>= 1; s++; }
    for (u64 a : {2, 325, 9375, 28178, 450775, 9780504, 1795265022}) { u64 x = powmod(a % n, d, n); if (a % n == 0 || x == 1 || x == n - 1) continue; bool comp = true; for (int r = 1; r < s; r++) { x = mulmod(x, x, n); if (x == n - 1) { comp = false; break; } } if (comp) return false; }
    return true; }
static u64 rho(u64 n) { if (n % 2 == 0) return 2; static thread_local mt19937_64 rg(12345);
    for (;;) { u64 x = rg() % n, y = x, c = rg() % (n - 1) + 1, d = 1, q = 1, ys = 0; int m = 64; u64 r = 1;
        do { x = y; for (u64 i = 0; i < r; i++) y = (mulmod(y, y, n) + c) % n; u64 k = 0;
            do { ys = y; for (int i = 0; i < m && i < (int)(r - k); i++) { y = (mulmod(y, y, n) + c) % n; q = mulmod(q, x > y ? x - y : y - x, n); } d = __gcd(q, n); k += m; } while (k < r && d == 1);
            r <<= 1; } while (d == 1);
        if (d == n) { do { ys = (mulmod(ys, ys, n) + c) % n; d = __gcd(x > ys ? x - ys : ys - x, n); } while (d == 1); }
        if (d != n) return d; } }
static void factor(u64 n, vector<u64>& f) { if (n == 1) return; for (u64 p : {2ULL, 3ULL, 5ULL, 7ULL, 11ULL, 13ULL, 17ULL, 19ULL, 23ULL, 29ULL, 31ULL, 37ULL, 41ULL, 43ULL, 47ULL}) while (n % p == 0) { f.push_back(p); n /= p; }
    if (n == 1) return; if (isprime(n)) { f.push_back(n); return; } u64 d = rho(n); factor(d, f); factor(n / d, f); }
static void divisors(u64 n, vector<u64>& out) { vector<u64> f; factor(n, f); sort(f.begin(), f.end()); out.assign(1, 1);
    for (size_t i = 0; i < f.size();) { size_t j = i; while (j < f.size() && f[j] == f[i]) j++; size_t sz = out.size(); u64 pk = 1; for (size_t e = i; e < j; e++) { pk *= f[i]; for (size_t q = 0; q < sz; q++) out.push_back(out[q] * pk); } i = j; } }

// ---------------- per-query state ----------------
struct Der { u64 v, a, b; char op; };
static Table T;            // per query
static Bloom MB;           // per program (superset over all program values)
static vector<u64> P;      // pool
static vector<Div> Pdiv;
static vector<u64> S1; static vector<Div> S1div; static unordered_map<u64, Der> D1;   // L1 values with derivation
static vector<u64> S2;     // L2 values
static vector<u64> S01;    // sorted L0 u L1
static vector<Div> S01div;
static atomic<bool> STOP; static double DEADLINE;
static atomic<long long> NLOOK;

static inline bool opval(char op, u64 a, u64 b, u64& r) {
    switch (op) { case '+': r = a + b; return r <= LIM;
        case '-': if (a <= b) return false; r = a - b; return true;
        case '*': { u128 m = (u128)a * b; if (m > LIM) return false; r = (u64)m; return true; }
        case '/': if (b == 0 || a % b) return false; r = a / b; return r >= 1; }
    return false; }

static void buildLevels(int nth) {
    size_t n = P.size();
    size_t est = (size_t)(1.2 * n * n * n) + (1 << 20);
    T.init(est);
    S1.clear(); S2.clear(); D1.clear(); S01.clear();
    for (u64 p : P) T.insert(p, 0);
    for (size_t i = 0; i < n; i++) for (size_t j = 0; j < n; j++) {
        u64 a = P[i], b = P[j], r;
        const char ops[4] = {'+', '-', '*', '/'};
        for (char op : ops) { if ((op == '+' || op == '*') && i > j) continue; if (!opval(op, a, b, r)) continue; if (T.insert(r, 1)) { S1.push_back(r); D1[r] = {r, a, b, op}; } }
    }
    // L2: u op p, p op u, u op u   (single thread: the table is shared; fast enough)
    for (u64 u : S1) {
        for (u64 p : P) {
            u64 r;
            r = u + p; if (r <= LIM && T.insert(r, 2)) S2.push_back(r);
            if (u > p) { r = u - p; if (T.insert(r, 2)) S2.push_back(r); } else if (p > u) { r = p - u; if (T.insert(r, 2)) S2.push_back(r); }
            u128 m = (u128)u * p; if (m <= LIM && T.insert((u64)m, 2)) S2.push_back((u64)m);
            if (p > 1 && u % p == 0) { r = u / p; if (T.insert(r, 2)) S2.push_back(r); }
            if (u > 1 && p % u == 0) { r = p / u; if (r >= 1 && T.insert(r, 2)) S2.push_back(r); }
        }
        u64 r = u + u; if (r <= LIM && T.insert(r, 2)) S2.push_back(r);
        u128 m = (u128)u * u; if (m <= LIM && T.insert((u64)m, 2)) S2.push_back((u64)m);
    }
    (void)nth;
    S01 = P; S01.insert(S01.end(), S1.begin(), S1.end()); sort(S01.begin(), S01.end()); S01.erase(unique(S01.begin(), S01.end()), S01.end());
    S01div.resize(S01.size()); for (size_t i = 0; i < S01.size(); i++) S01div[i] = mkdiv(S01[i]);
    Pdiv.resize(P.size()); for (size_t i = 0; i < P.size(); i++) Pdiv[i] = mkdiv(P[i]);
    S1div.resize(S1.size()); for (size_t i = 0; i < S1.size(); i++) S1div[i] = mkdiv(S1[i]);
}

// exact: y = u op v with u, v in L<=1 (at least one of them in L1, else y would be in L1)
static bool mcheckExact(u64 y, u64& U, u64& V, char& OP) {
    const vector<u64>& A = S01; size_t m = A.size(); if (!m) return false;
    // u + v = y
    { size_t i = 0, j = m; while (j > 0 && A[j - 1] >= y) j--; if (j > 0) { size_t hi = j - 1; while (i <= hi) { u64 s = A[i] + A[hi]; if (s == y) { U = A[i]; V = A[hi]; OP = '+'; return true; } if (s < y) i++; else { if (hi == 0) break; hi--; } } } }
    // u - v = y  (u = v + y)
    { size_t i = 0, j = 0; while (i < m && j < m) { u64 t = A[i] + y; if (t > LIM) break; if (A[j] == t) { U = A[j]; V = A[i]; OP = '-'; return true; } if (A[j] < t) j++; else i++; } }
    // u * v = y, u <= v
    { for (size_t i = 0; i < m; i++) { u64 u = A[i]; if (u < 2) continue; if ((u128)u * u > y) break; if (isdiv(S01div[i], y)) { u64 v = y / u; if (binary_search(A.begin(), A.end(), v)) { U = u; V = v; OP = '*'; return true; } } } }
    // u / v = y  (u = y * v)
    { for (size_t i = 0; i < m; i++) { u64 v = A[i]; if (v < 2) continue; u128 t = (u128)y * v; if (t > LIM) break; if (binary_search(A.begin(), A.end(), (u64)t)) { U = (u64)t; V = v; OP = '/'; return true; } } }
    return false;
}

struct Step { u64 y, w; int c; int f; };   // y = combine(x, w) by form f; x is the next spine value
struct Ctx { vector<vector<Der>> sols; unordered_set<u64> solh; vector<u64> memo; u64 memoMask = 0; size_t memoN = 0; vector<u64> defer; vector<Step> path; u64 hole = 0; int holeKind = -1; u64 mu = 0, mv = 0; char mop = 0; long long look = 0, mex = 0, mbpos = 0; };

// forms: 0: y = x + w   1: y = x - w   2: y = w - x   3: y = x * w   4: y = x / w   5: y = w / x
static inline u64 fwd(int f, u64 x, u64 w) { switch (f) { case 0: return x + w; case 1: return x - w; case 2: return w - x; case 3: return x * w; case 4: return x / w; default: return w / x; } }

static bool chk(u64 y, int b, Ctx& C);
static long long ALLCAP = 0, ALLKEEP = 0;   // all-solutions mode: stop after ALLCAP distinct new-value sets, keep ALLKEEP chains
static bool record(Ctx& C);

static inline bool hole(u64 y, int b, Ctx& C) { C.look++; int lv = T.get(y); if (lv <= b) { C.hole = y; C.holeKind = lv; return ALLCAP ? record(C) : true; } return false; }

static int MMODE = 0;
static atomic<long long> TOPI(0); static atomic<int> TOPC(-1); static atomic<long long> TOPN(0);   // 0: exact M check now, 1: defer (collect y, answer later in the batched pass), 2: targeted (y in HITS)
struct Hit { u64 x, u, v; char op; };
static unordered_map<u64, Hit> HITS;
static bool mcheckAll(u64 y, Ctx& C) {   // all-solutions mode: every (u, v) pair of L<=1 values with u op v = y
    const vector<u64>& A = S01; size_t m = A.size(); if (!m) return false;
    auto rec = [&](u64 u, u64 v, char op) { C.hole = y; C.holeKind = 3; C.mu = u; C.mv = v; C.mop = op; return record(C); };
    { size_t i = 0, j = m; while (j > 0 && A[j - 1] >= y) j--; if (j > 0) { size_t hi = j - 1; while (i <= hi) { u64 s = A[i] + A[hi]; if (s == y) { if (rec(A[i], A[hi], '+')) return true; i++; if (hi == 0) break; hi--; } else if (s < y) i++; else { if (hi == 0) break; hi--; } } } }
    { size_t i = 0, j = 0; while (i < m && j < m) { u64 t = A[i] + y; if (t > LIM) break; if (A[j] == t) { if (rec(A[j], A[i], '-')) return true; i++; j++; } else if (A[j] < t) j++; else i++; } }
    { for (size_t i = 0; i < m; i++) { u64 u = A[i]; if (u < 2) continue; if ((u128)u * u > y) break; if (isdiv(S01div[i], y)) { u64 v = y / u; if (binary_search(A.begin(), A.end(), v)) { if (rec(u, v, '*')) return true; } } } }
    { for (size_t i = 0; i < m; i++) { u64 v = A[i]; if (v < 2) continue; u128 t = (u128)y * v; if (t > LIM) break; if (binary_search(A.begin(), A.end(), (u64)t)) { if (rec((u64)t, v, '/')) return true; } } }
    return false;
}
static inline bool mcheck(u64 y, Ctx& C) {
    if (MMODE == 3) return false;
    if (ALLCAP && MMODE == 0) { C.mex++; return mcheckAll(y, C); }
    if (MMODE == 1) { C.defer.push_back(y); return false; }
    if (MMODE == 2) { auto it = HITS.find(y); if (it == HITS.end()) return false; C.hole = y; C.holeKind = 3; C.mu = it->second.u; C.mv = it->second.v; C.mop = it->second.op; return true; }
    if (MB.on) { if (!MB.has(y)) return false; C.mbpos++; }
    C.mex++;
    u64 u, v; char op; if (mcheckExact(y, u, v, op)) { C.hole = y; C.holeKind = 3; C.mu = u; C.mv = v; C.mop = op; return ALLCAP ? record(C) : true; } return false;
}

// iterate the inverse children x of y for side w (side level c); call F(x, form); stop when F returns true
template <class F> static inline bool inverses(u64 y, u64 w, F&& f, bool mulAlso, const Div* wd, const Div& yd) {
    if (w < y) { if (f(y - w, 0)) return true; } else if (w > y) { if (f(w - y, 2)) return true; }
    if (w <= LIM - y) { if (f(y + w, 1)) return true; }
    if (w >= 2) {
        if (mulAlso) { bool dv = wd ? isdiv(*wd, y) : (y % w == 0); if (dv) { u64 x = y / w; if (x != y && x >= 1) { if (f(x, 3)) return true; } } }
        u128 t = (u128)y * w; if (t <= LIM) { if (f((u64)t, 4)) return true; }
        if (w >= 2 * y && y >= 2 && isdiv(yd, w)) { u64 x = w / y; if (x >= 2) { if (f(x, 5)) return true; } }
    }
    return false;
}

// side loop over level-c values; children get budget cb
static bool sideLoop(u64 y, int c, int cb, Ctx& C, size_t tid, size_t nth) {
    Div yd = mkdiv(y);
    auto child = [&](u64 x, int f, u64 w) -> bool {
        if (x == y) return false;
        C.path.push_back({y, w, c, f});
        bool ok = (cb <= 2) ? hole(x, cb, C) : chk(x, cb, C);
        if (ok) return true; C.path.pop_back(); return false; };
    if (cb <= 2 && c <= 1) {   // batched lookups with prefetch (children are table lookups)
        const vector<u64>& W = c == 0 ? P : S1; const vector<Div>& WD = c == 0 ? Pdiv : S1div;
        const size_t B = 32; u64 xs[6 * B]; int fs[6 * B]; u64 ws[6 * B]; size_t i = tid; const size_t nw = W.size();
        while (i < nw) {
            if (STOP.load(memory_order_relaxed)) return false;
            size_t q = 0;
            for (size_t k = 0; k < B && i < nw; k++, i += nth) { u64 w = W[i];
                inverses(y, w, [&](u64 x, int f) { if (x != y) { xs[q] = x; fs[q] = f; ws[q++] = w; } return false; }, true, &WD[i], yd); }
            for (size_t k = 0; k < q; k++) T.pf(xs[k]);
            for (size_t k = 0; k < q; k++) { C.look++; int lv = T.get(xs[k]); if (lv <= cb) { C.path.push_back({y, ws[k], c, fs[k]}); C.hole = xs[k]; C.holeKind = lv; if (!ALLCAP || record(C)) return true; C.path.pop_back(); } }
        }
        return false;
    }
    const bool top = C.path.empty() && tid == 0 && !STOP.load();
    if (top) { TOPC = c; TOPN = (long long)(c == 0 ? P.size() : c == 1 ? S1.size() : S2.size()); TOPI = 0; fprintf(stderr, "[mitm]     top stage c=%d items %lld look %lld t %.1f\n", c, (long long)TOPN, C.look, now()); }
    if (c == 0) {
        for (size_t i = tid; i < P.size(); i += nth) { u64 w = P[i]; if (STOP.load(memory_order_relaxed)) return false; if (top) TOPI = (long long)i;
            if (inverses(y, w, [&](u64 x, int f) { return child(x, f, w); }, true, &Pdiv[i], yd)) return true; }
        return false;
    }
    if (c == 1) {
        for (size_t i = tid; i < S1.size(); i += nth) { u64 w = S1[i]; if ((i & 63) == 0 && STOP.load(memory_order_relaxed)) return false; if (top) TOPI = (long long)i;
            if (inverses(y, w, [&](u64 x, int f) { return child(x, f, w); }, true, &S1div[i], yd)) return true; }
        return false;
    }
    // c == 2: multiplicative "y = x * w" via the divisors of y (w must be a level-2 value)
    if (tid == 0) { vector<u64> ds; divisors(y, ds); for (u64 d : ds) { if (d < 2 || d >= y) continue; if (T.get(d) != 2) continue; u64 x = y / d; if (child(x, 3, d)) return true; } }
    if (cb <= 2) {   // batched lookups with prefetch
        const size_t B = 16; u64 xs[3 * B]; int fs[3 * B]; u64 ws[3 * B];
        size_t i = tid; const size_t n2 = S2.size();
        while (i < n2) {
            if (STOP.load(memory_order_relaxed)) return false;
            size_t q = 0;
            for (size_t k = 0; k < B && i < n2; k++, i += nth) { u64 w = S2[i];
                if (w < y) { xs[q] = y - w; fs[q] = 0; ws[q++] = w; } else if (w > y) { xs[q] = w - y; fs[q] = 2; ws[q++] = w; }
                if (w <= LIM - y) { xs[q] = y + w; fs[q] = 1; ws[q++] = w; }
                if (w >= 2) { u128 t = (u128)y * w; if (t <= LIM) { xs[q] = (u64)t; fs[q] = 4; ws[q++] = w; }
                    if (w >= 2 * y && y >= 2 && isdiv(yd, w)) { u64 x = w / y; if (x >= 2) { xs[q] = x; fs[q] = 5; ws[q++] = w; } } } }
            for (size_t k = 0; k < q; k++) T.pf(xs[k]);
            for (size_t k = 0; k < q; k++) { C.look++; int lv = T.get(xs[k]); if (lv <= cb) { C.path.push_back({y, ws[k], 2, fs[k]}); C.hole = xs[k]; C.holeKind = lv; if (!ALLCAP || record(C)) return true; C.path.pop_back(); } }
        }
        return false;
    }
    for (size_t i = tid; i < S2.size(); i += nth) { u64 w = S2[i]; if ((i & 255) == 0 && STOP.load(memory_order_relaxed)) return false; if (top) TOPI = (long long)i;
        if (w < y) { if (child(y - w, 0, w)) return true; } else if (w > y) { if (child(w - y, 2, w)) return true; }
        if (w <= LIM - y) { if (child(y + w, 1, w)) return true; }
        if (w >= 2) { u128 t = (u128)y * w; if (t <= LIM) { if (child((u64)t, 4, w)) return true; }
            if (w >= 2 * y && y >= 2 && isdiv(yd, w)) { u64 x = w / y; if (x >= 2 && child(x, 5, w)) return true; } } }
    return false;
}

static bool chkTop(u64 y, int b, Ctx& C, size_t tid, size_t nth);
static bool chk(u64 y, int b, Ctx& C) { return chkTop(y, b, C, 0, 1); }

// memo of budget-3 children already searched in this (query, depth): x = X op p op p' repeats under commuting pool steps
static inline bool memoSeen(u64 y, Ctx& C) {
    if (C.memo.empty()) { C.memo.assign(1 << 21, 0); C.memoMask = (1 << 21) - 1; C.memoN = 0; }
    if (C.memoN * 2 > C.memo.size()) return false;   // full: stop memoising (still exact)
    u64 h = mix64(y ^ 0x1234567ULL) & C.memoMask; for (;;) { u64 e = C.memo[h]; if (e == y) return true; if (e == 0) { C.memo[h] = y; C.memoN++; return false; } h = (h + 1) & C.memoMask; } }
static bool chkTop(u64 y, int b, Ctx& C, size_t tid, size_t nth) {
    if (!ALLCAP && b == 3 && nth == 1 && !C.path.empty() && MMODE != 2 && memoSeen(y, C)) return false;
    if (tid == 0) { C.look++; int lv = T.get(y); if (lv <= 2 && lv <= b) { C.hole = y; C.holeKind = lv; if (!ALLCAP || record(C)) return true; } }
    if (b <= 2) return false;
    if (b == 3) {
        if (sideLoop(y, 0, 2, C, tid, nth)) return true;
        if (tid == 0 && mcheck(y, C)) return true;
        return false;
    }
    for (int c = 0; c <= 2; c++) { int cb = b - 1 - c; if (c > cb) break; if (sideLoop(y, c, cb, C, tid, nth)) return true; }
    return false;
}

// ---------------- reconstruction ----------------
static void deriveL2(u64 v, vector<Der>& out);
static void derive(u64 v, int lv, vector<Der>& out) {
    if (lv == 0) return;
    if (lv == 1) { out.push_back(D1.at(v)); return; }
    deriveL2(v, out);
}
static void deriveL2(u64 v, vector<Der>& out) {
    // v = u op p or p op u (u in L1, p in L0), or u op u
    for (u64 p : P) {
        u64 cand[6]; char op[6]; int nc = 0; bool uleft[6];
        if (v > p) { cand[nc] = v - p; op[nc] = '+'; uleft[nc++] = true; }
        if (v <= LIM - p) { cand[nc] = v + p; op[nc] = '-'; uleft[nc++] = true; }
        if (p > v) { cand[nc] = p - v; op[nc] = '-'; uleft[nc++] = false; }
        if (p >= 2 && v % p == 0) { cand[nc] = v / p; op[nc] = '*'; uleft[nc++] = true; }
        if (p >= 2 && (u128)v * p <= LIM) { cand[nc] = v * p; op[nc] = '/'; uleft[nc++] = true; }
        if (v >= 2 && p % v == 0 && p / v >= 2) { cand[nc] = p / v; op[nc] = '/'; uleft[nc++] = false; }
        for (int k = 0; k < nc; k++) if (T.get(cand[k]) == 1) { u64 u = cand[k]; out.push_back(D1.at(u)); out.push_back(uleft[k] ? Der{v, u, p, op[k]} : Der{v, p, u, op[k]}); return; }
    }
    if (v % 2 == 0 && T.get(v / 2) == 1) { u64 u = v / 2; out.push_back(D1.at(u)); out.push_back({v, u, u, '+'}); return; }
    u64 r = (u64)sqrtl((long double)v); while (r * r > v) r--; while ((r + 1) * (r + 1) <= v) r++;
    if (r * r == v && T.get(r) == 1) { out.push_back(D1.at(r)); out.push_back({v, r, r, '*'}); return; }
    fprintf(stderr, "deriveL2 failed for %llu\n", v); exit(3);
}
static vector<Der> rebuild(const Ctx& C) {
    vector<Der> out;
    if (C.holeKind == 3) { derive(C.mu, T.get(C.mu), out); derive(C.mv, T.get(C.mv), out); out.push_back({C.hole, C.mu, C.mv, C.mop}); }
    else derive(C.hole, C.holeKind, out);
    u64 x = C.hole;
    for (int i = (int)C.path.size() - 1; i >= 0; i--) { const Step& s = C.path[i]; derive(s.w, T.get(s.w), out);
        static const char OPS[6] = {'+', '-', '-', '*', '/', '/'}; u64 a = x, b = s.w; if (s.f == 2 || s.f == 5) swap(a, b);
        out.push_back({s.y, a, b, OPS[s.f]}); x = s.y; }
    return out;
}

// all derivations of a level-2 value v as sub-chains: v = u op p (u in L1, p in L0, both orders) or u + u, u * u
static void alts2(u64 v, vector<vector<Der>>& out) {
    out.clear();
    for (u64 p : P) {
        u64 cand[6]; char op[6]; bool uleft[6]; int nc = 0;
        if (v > p) { cand[nc] = v - p; op[nc] = '+'; uleft[nc++] = true; }
        if (v <= LIM - p) { cand[nc] = v + p; op[nc] = '-'; uleft[nc++] = true; }
        if (p > v) { cand[nc] = p - v; op[nc] = '-'; uleft[nc++] = false; }
        if (p >= 2 && v % p == 0) { cand[nc] = v / p; op[nc] = '*'; uleft[nc++] = true; }
        if (p >= 2 && (u128)v * p <= LIM) { cand[nc] = v * p; op[nc] = '/'; uleft[nc++] = true; }
        if (v >= 2 && p % v == 0 && p / v >= 2) { cand[nc] = p / v; op[nc] = '/'; uleft[nc++] = false; }
        for (int k = 0; k < nc; k++) if (T.get(cand[k]) == 1) { u64 u = cand[k]; out.push_back({D1.at(u), uleft[k] ? Der{v, u, p, op[k]} : Der{v, p, u, op[k]}}); }
    }
    if (v % 2 == 0 && T.get(v / 2) == 1) { u64 u = v / 2; out.push_back({D1.at(u), Der{v, u, u, '+'}}); }
    u64 r = (u64)sqrtl((long double)v); while (r * r > v) r--; while ((r + 1) * (r + 1) <= v) r++;
    if (r * r == v && T.get(r) == 1) out.push_back({D1.at(r), Der{v, r, r, '*'}});
    if (out.empty()) { vector<Der> one; deriveL2(v, one); out.push_back(one); }
}
// record every distinct new-value set of the current solution, expanding the level-2 components (hole and sides)
static bool record(Ctx& C) {
    vector<vector<vector<Der>>> comp;   // components in bottom-up order; each a list of alternative sub-chains
    vector<vector<Der>> tmp;
    if (C.holeKind == 3) { vector<Der> o; derive(C.mu, T.get(C.mu), o); derive(C.mv, T.get(C.mv), o); o.push_back({C.hole, C.mu, C.mv, C.mop}); comp.push_back({o}); }
    else if (C.holeKind == 2) { alts2(C.hole, tmp); comp.push_back(tmp); }
    else { vector<Der> o; derive(C.hole, C.holeKind, o); comp.push_back({o}); }
    u64 x = C.hole;
    static const char OPS[6] = {'+', '-', '-', '*', '/', '/'};
    for (int i = (int)C.path.size() - 1; i >= 0; i--) { const Step& st = C.path[i]; int lw = T.get(st.w);
        if (lw == 2) { alts2(st.w, tmp); comp.push_back(tmp); } else { vector<Der> o; derive(st.w, lw, o); comp.push_back({o}); }
        u64 a = x, b = st.w; if (st.f == 2 || st.f == 5) swap(a, b);
        comp.push_back({{Der{st.y, a, b, OPS[st.f]}}}); x = st.y; }
    // product over components (capped)
    vector<size_t> ix(comp.size(), 0); long long made = 0;
    for (;;) {
        vector<Der> ch; for (size_t j = 0; j < comp.size(); j++) for (auto& d : comp[j][ix[j]]) ch.push_back(d);
        vector<u64> vs; for (auto& d : ch) vs.push_back(d.v); sort(vs.begin(), vs.end()); vs.erase(unique(vs.begin(), vs.end()), vs.end());
        u64 h = 0x9E3779B97F4A7C15ULL; for (u64 v : vs) h = mix64(h ^ v) + 0x632BE59BD9B4E019ULL;
        if (C.solh.insert(h).second && (long long)C.sols.size() < ALLKEEP) C.sols.push_back(ch);
        if ((long long)C.solh.size() >= ALLCAP) return true;
        if (++made > 100000) break;
        size_t j = 0; while (j < comp.size() && ++ix[j] == comp[j].size()) { ix[j] = 0; j++; }
        if (j == comp.size()) break;
    }
    return false; }
int main(int argc, char** argv) {
    (void)argc; (void)argv;
    if (getenv("MITM_ALL")) ALLCAP = atoll(getenv("MITM_ALL")); if (getenv("MITM_KEEP")) ALLKEEP = atoll(getenv("MITM_KEEP"));
    int nth, blog; double tpq; if (scanf("%llu %d %d %lf", &LIM, &nth, &blog, &tpq) != 4) return 1;
    int ns; if (scanf("%d", &ns) != 1) return 1; vector<u64> SV(ns); for (auto& v : SV) if (scanf("%llu", &v) != 1) return 1;
    double tb = now();
    MB.init(blog);
    if (MB.on) {   // Bloom over (L0 u L1 of the whole program) (x) itself
        vector<u64> A = SV; { unordered_set<u64> s(A.begin(), A.end());
            for (int i = 0; i < ns; i++) for (int j = 0; j < ns; j++) { u64 a = SV[i], b = SV[j], r; for (char op : {'+', '-', '*', '/'}) { if ((op == '+' || op == '*') && i > j) continue; if (opval(op, a, b, r) && s.insert(r).second) A.push_back(r); } } }
        sort(A.begin(), A.end());
        size_t m = A.size(); vector<thread> th; atomic<long long> cnt(0);
        for (int t = 0; t < nth; t++) th.emplace_back([&, t]() { long long c = 0; for (size_t i = t; i < m; i += nth) { u64 a = A[i];
                for (size_t j = i; j < m; j++) { u64 b = A[j]; u64 s = a + b; if (s <= LIM) { MB.add(s); c++; } if (b > a) { MB.add(b - a); c++; } u128 p = (u128)a * b; if (p <= LIM) { MB.add((u64)p); c++; }
                    if (a >= 2 && b % a == 0) { MB.add(b / a); c++; } } } cnt += c; });
        for (auto& x : th) x.join();
        fprintf(stderr, "[mitm] bloom: L<=1 of program %zu values, %lld inserts, %.1f s\n", m, (long long)cnt, now() - tb);
    }
    int nq; if (scanf("%d", &nq) != 1) return 1;
    struct Q { long long qid; u64 X; int K; vector<u64> pool; string status; int k = -1, done = 0; double secs = 0; long long look = 0; vector<Der> chain; unordered_map<u64, int> defer; };
    vector<Q> Qs(nq);
    for (int q = 0; q < nq; q++) { Q& R = Qs[q]; int n; if (scanf("%lld %llu %d %d", &R.qid, &R.X, &R.K, &n) != 4) return 1; R.pool.resize(n); for (auto& v : R.pool) if (scanf("%llu", &v) != 1) return 1; }
    auto search = [&](Q& R, int k, int mmode) -> int {   // returns winning thread or -1; fills ctx
        MMODE = mmode; STOP = false; int ne = (k <= 3 || nth == 1) ? 1 : nth; vector<Ctx> ctx(ne); vector<thread> th; atomic<int> win(-1);
        auto run = [&](int t) { bool ok = chkTop(R.X, k, ctx[t], t, ne); if (ok) { int e = -1; if (win.compare_exchange_strong(e, t)) STOP = true; } };
        atomic<bool> watch(true);
        thread wd([&]() { while (watch) { if (now() > DEADLINE) { STOP = true; break; } this_thread::sleep_for(chrono::milliseconds(20)); } });
        if (ne == 1) run(0); else { for (int t = 0; t < ne; t++) th.emplace_back(run, t); for (auto& x : th) x.join(); }
        watch = false; wd.join();
        for (auto& c : ctx) { R.look += c.look; if (mmode == 1) for (u64 y : c.defer) { auto it = R.defer.find(y); if (it == R.defer.end()) R.defer[y] = k; } }
        if (win >= 0) R.chain = rebuild(ctx[win]);
        return win;
    };
    // ---- phase A: per query, iterative deepening, (u op v) holes deferred
    for (int q = 0; q < nq; q++) {
        Q& R = Qs[q]; P = R.pool;
        double t0 = now(); buildLevels(nth); double tbuild = now() - t0;
        fprintf(stderr, "[mitm] q %lld X %llu K %d n %zu L1 %zu L2 %zu build %.2f s\n", R.qid, R.X, R.K, P.size(), S1.size(), S2.size(), tbuild);
        DEADLINE = t0 + tpq; R.status = "none";
        if (ALLCAP) {
            int k = R.K; MMODE = k <= 4 ? 0 : 3; STOP = false; int ne = (k <= 3 || nth == 1) ? 1 : nth; vector<Ctx> ctx(ne); vector<thread> th;
            atomic<bool> watch(true); thread wd([&]() { while (watch) { if (now() > DEADLINE) { STOP = true; break; } this_thread::sleep_for(chrono::milliseconds(20)); } });
            auto run = [&](int t) { if (chkTop(R.X, k, ctx[t], t, ne)) STOP = true; };
            if (ne == 1) run(0); else { for (int t = 0; t < ne; t++) th.emplace_back(run, t); for (auto& x : th) x.join(); }
            watch = false; wd.join();
            unordered_set<u64> all; vector<vector<Der>> keep; long long lk = 0;
            for (auto& c : ctx) { lk += c.look; for (u64 h : c.solh) all.insert(h); }
            { unordered_set<u64> seen; for (auto& c : ctx) for (auto& ch : c.sols) { vector<u64> vs; for (auto& d : ch) vs.push_back(d.v); sort(vs.begin(), vs.end()); vs.erase(unique(vs.begin(), vs.end()), vs.end());
                u64 h = 0x9E3779B97F4A7C15ULL; for (u64 v : vs) h = mix64(h ^ v) + 0x632BE59BD9B4E019ULL; if (seen.insert(h).second && (long long)keep.size() < ALLKEEP) keep.push_back(ch); } }
            const char* st = now() > DEADLINE ? "timeout" : ((long long)all.size() >= ALLCAP ? "capped" : "complete");
            printf("A %lld %llu %d %zu %s %.3f %lld\n", R.qid, R.X, k, all.size(), st, now() - t0, lk);
            for (auto& ch : keep) { printf("S %lld %zu", R.qid, ch.size()); for (auto& d : ch) printf(" %llu %c %llu %llu", d.v, d.op, d.a, d.b); printf("\n"); }
            fflush(stdout); R.status = "all"; R.secs = now() - t0; continue;
        }
        for (int k = 1; k <= R.K; k++) {
            double tk = now();
            int w = search(R, k, k <= 4 ? 0 : (k == 5 ? 1 : 3));
            fprintf(stderr, "[mitm]   depth %d: %s %.2f s look %lld deferred %zu\n", k, w >= 0 ? "FOUND" : (now() > DEADLINE ? "timeout" : "none"), now() - tk, R.look, R.defer.size());
            if (w >= 0) { R.status = "found"; R.k = k; break; }
            if (now() > DEADLINE) { R.status = "timeout"; fprintf(stderr, "[mitm]   timeout at top stage c=%d item %lld of %lld\n", (int)TOPC, (long long)TOPI, (long long)TOPN); break; }
            R.done = k;
        }
        R.secs = now() - t0;
    }
    // ---- phase B: one pass over (L<=1 of the whole program) x itself against every deferred value of every query.
    // Each value a of the pass carries mask[a]: bit q set iff a is in L<=1 of query q's own pool (so pairs that read X, its
    // cut or its descendants never count for q). Up to 64 queries per call.
    double tB = now(); size_t ndef = 0; for (auto& R : Qs) ndef += R.defer.size();
    vector<Hit> hits; vector<u64> hitmask;
    if (ALLCAP) ndef = 0;
    { size_t useful = 0; for (auto& R : Qs) for (auto& kv : R.defer) if (R.status != "found" || kv.second < R.k) useful++; if (!useful) ndef = 0; }
    if (ndef) {
        unordered_map<u64, int> sidx; for (int i = 0; i < ns; i++) sidx.emplace(SV[i], i);
        vector<u64> m0(ns, 0); for (int q = 0; q < nq; q++) for (u64 v : Qs[q].pool) { auto it = sidx.find(v); if (it != sidx.end()) m0[it->second] |= 1ULL << q; }
        unordered_map<u64, u64> amask; amask.reserve(ns * ns * 2);
        for (int i = 0; i < ns; i++) amask[SV[i]] |= m0[i];
        for (int i = 0; i < ns; i++) for (int j = 0; j < ns; j++) { u64 mm = m0[i] & m0[j]; if (!mm) continue; u64 a = SV[i], b = SV[j], r; for (char op : {'+', '-', '*', '/'}) { if ((op == '+' || op == '*') && i > j) continue; if (opval(op, a, b, r)) amask[r] |= mm; } }
        vector<u64> A; A.reserve(amask.size()); for (auto& kv : amask) if (kv.second) A.push_back(kv.first); sort(A.begin(), A.end());
        size_t m = A.size(); vector<u64> AM(m); for (size_t i = 0; i < m; i++) AM[i] = amask[A[i]];
        Table AS; AS.init(m); unordered_map<u64, size_t> apos; apos.reserve(m * 2); for (size_t i = 0; i < m; i++) { AS.insert(A[i], 0); apos[A[i]] = i; }
        // deferred values -> owner mask
        unordered_map<u64, u64> own; own.reserve(ndef * 2); for (int q = 0; q < nq; q++) for (auto& kv : Qs[q].defer) if (Qs[q].status != "found" || kv.second < Qs[q].k) own[kv.first] |= 1ULL << q;
        size_t gcap = 1; while (gcap < own.size() * 2) gcap <<= 1; vector<u64> gk(gcap, 0), gv(gcap, 0); u64 gmask = gcap - 1;
        for (auto& kv : own) { u64 h = mix64(kv.first) & gmask; while (gk[h]) h = (h + 1) & gmask; gk[h] = kv.first; gv[h] = kv.second; }
        auto gget = [&](u64 x) -> u64 { u64 h = mix64(x) & gmask; for (;;) { u64 e = gk[h]; if (e == 0) return 0; if (e == x) return gv[h]; h = (h + 1) & gmask; } };
        // value-ordered bitmap (bit = x >> SH): u + A[j], A[j] - u, u * A[j] are monotone in j, so the probes walk the bitmap in order
        const int FB = 27; int SH = 0; while ((LIM >> SH) >= (1ULL << FB)) SH++;
        vector<u64> bits((1ULL << FB) / 64 + 1, 0); auto fbit = [&](u64 v) { return v >> SH; };
        for (auto& kv : own) { u64 h = fbit(kv.first); bits[h >> 6] |= 1ULL << (h & 63); }
        const int FB2 = 24; vector<u64> bits2((1ULL << FB2) / 64, 0); auto hbit = [&](u64 v) { return (v * 0x9E3779B97F4A7C15ULL) >> (64 - FB2); };
        for (auto& kv : own) { u64 h = hbit(kv.first); bits2[h >> 6] |= 1ULL << (h & 63); }
        vector<vector<Hit>> th_hits(nth); vector<vector<u64>> th_hm(nth); vector<thread> th; atomic<long long> npre(0);
        for (int t = 0; t < nth; t++) th.emplace_back([&, t]() { long long pre = 0;
            auto probe = [&](u64 x, u64 u, u64 v, char op, u64 mm) { u64 h = fbit(x); if (!(bits[h >> 6] >> (h & 63) & 1)) return; h = hbit(x); if (!(bits2[h >> 6] >> (h & 63) & 1)) return; pre++; u64 o = gget(x) & mm; if (!o) return; th_hits[t].push_back({x, u, v, op}); th_hm[t].push_back(o); };
            for (size_t i = t; i < m; i += nth) { u64 u = A[i], mu = AM[i];
                for (size_t j = i; j < m; j++) { u64 mm = mu & AM[j]; if (!mm) continue; u64 v = A[j]; u64 s = u + v; if (s <= LIM) probe(s, u, v, '+', mm); if (v > u) probe(v - u, v, u, '-', mm); }
                for (size_t j = i; j < m; j++) { u128 p = (u128)u * A[j]; if (p > LIM) break; u64 mm = mu & AM[j]; if (mm) probe((u64)p, u, A[j], '*', mm); } }
            size_t gi = 0; for (auto& kv : own) { if ((gi++ % nth) != (size_t)t) continue; u64 x = kv.first;
                for (size_t j = 0; j < m; j++) { u64 b = A[j]; if (b < 2) continue; u128 a = (u128)x * b; if (a > LIM) break; if (AS.get((u64)a) == 0) { u64 o = kv.second & AM[j] & AM[apos[(u64)a]]; if (o) { th_hits[t].push_back({x, (u64)a, b, '/'}); th_hm[t].push_back(o); } } } }
            npre += pre; });
        for (auto& x : th) x.join();
        for (int t = 0; t < nth; t++) { hits.insert(hits.end(), th_hits[t].begin(), th_hits[t].end()); hitmask.insert(hitmask.end(), th_hm[t].begin(), th_hm[t].end()); }
        fprintf(stderr, "[mitm] phase B: %zu deferred values (%zu distinct), L<=1 %zu, prefilter pass %lld, %zu hits, %.1f s\n", ndef, own.size(), m, (long long)npre, hits.size(), now() - tB);
    }
    // ---- phase C: verify hits against each query's own pool, recover the chain with a targeted re-run
    if (!hits.empty()) {
        for (int q = 0; q < nq; q++) {
            Q& R = Qs[q]; vector<pair<int, Hit>> cand;
            for (size_t hi = 0; hi < hits.size(); hi++) if (hitmask[hi] >> q & 1) { auto it = R.defer.find(hits[hi].x); if (it != R.defer.end()) cand.push_back({it->second, hits[hi]}); }
            if (cand.empty()) continue;
            P = R.pool; buildLevels(nth); HITS.clear(); int best = 1 << 30;
            for (auto& c : cand) { const Hit& h = c.second; if (T.get(h.u) <= 1 && T.get(h.v) <= 1 && T.get(h.x) == 3) { if (c.first < best) { best = c.first; HITS.clear(); } if (c.first == best) HITS[h.x] = h; } }
            fprintf(stderr, "[mitm] q %lld phase C: %zu candidate hits, best verified depth %d\n", R.qid, cand.size(), best == (1 << 30) ? -1 : best);
            if (best == (1 << 30) || (R.status == "found" && R.k <= best)) continue;
            DEADLINE = now() + 3600; long long lk = R.look; int w = search(R, best, 2); R.look = lk;
            if (w >= 0) { R.status = "found"; R.k = best; } else fprintf(stderr, "[mitm] q %lld targeted re-run did not recover the chain\n", R.qid);
        }
    }
    for (auto& R : Qs) {
        if (R.status == "all") continue;
        if (R.status == "found") { printf("R %lld %llu found %d %.3f %lld %zu\n", R.qid, R.X, R.k, R.secs, R.look, R.chain.size()); for (auto& d : R.chain) printf("I %llu %c %llu %llu\n", d.v, d.op, d.a, d.b); }
        else if (R.status == "none") printf("R %lld %llu none %d %.3f %lld\n", R.qid, R.X, R.K, R.secs, R.look);
        else printf("R %lld %llu timeout %d %.3f %lld\n", R.qid, R.X, R.done, R.secs, R.look);
    }
    fprintf(stderr, "[mitm] program done, phase B+C %.1f s\n", now() - tB);
    return 0;
}
