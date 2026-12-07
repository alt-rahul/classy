// Modified by us (2026-12-07, research/round11/d2): + a CPU port of the depth-2 lateral rebuild of nagendraadisesha's GPU D2 notebook
// (Apache-2.0): d2oracle.hpp, Engine::d2Move / d2Scan, --d2 MODE (0 off = stock, 1 counted in the CPU budget, 2 free oracle:
// its CPU time is not counted, to emulate a GPU), --d2per, --d2frac, --scan. With --d2 0 the search is the stock one.
// Modified by us (2026-12-07): the deep step's std::sort is replaced by an equivalent LSD radix sort (radixSort); outputs are identical.
// Modified by us (2026-12-07): hot-path speed-ups, outputs identical: sparse reset of the bits_ bloom filter, one hash per S1 put, reused scratch buffers, flat users lists in annealOrder (ideas from johntaylorai's triwalk2.cpp, CC0); ours: tryRemove decides the outcome order-free from kids lists and partner pairs (original order rerun on success), division-free divisibility tests, resizable prefetched S1 table, packed and prefetched pair table, monotone lower_bound in the deep step.
// triwalk: annealing over VALUE SETS instead of programs.
// A state is only the set V of values a program computes. a+b=c and a*b=c inside V are "triples": any two members give the third
// (c=a+b, a=c-b, b=c-a; c=a*b, a=c/b, b=c/a), so V is a valid program iff the triple closure of the starting values is V.
// Cost = |V \ starts|. Derivation choice and instruction order are implicit, so all programs with the same values are one state.
// Moves: add a value w that takes part in >= 2 triples of V (one to derive it, one to help somebody else), then drop a value that
// is no longer needed. Candidates w are kept incrementally in a pair table (counts of every y+z, |y-z|, y*z, y/z over V).
// Input: our P-block text format (src/pfmt.py); output: R blocks for strictly shorter, register-feasible programs.
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64; typedef long long ll;
static bool CPU_CLOCK = false;
static inline double now() { timespec t; clock_gettime(CPU_CLOCK ? CLOCK_PROCESS_CPUTIME_ID : CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }
struct Rng { u64 s; u64 next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s; } u64 operator()(u64 n) { return (u64)(((unsigned __int128)next() * n) >> 64); } double u() { return (next() >> 11) * 0x1.0p-53; } } rng{88172645463325252ULL};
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
// LSD radix sort of u64 (11-bit digits, only as many passes as the largest value needs); same result as std::sort
static void radixSort(vector<u64>& v) {
    size_t n = v.size(); if (n < 64) { sort(v.begin(), v.end()); return; }
    static vector<u64> tmp; tmp.resize(n); u64 orv = 0; for (u64 x : v) orv |= x;
    int bits = 64 - __builtin_clzll(orv | 1); u64* src = v.data(); u64* dst = tmp.data(); int passes = 0;
    for (int sh = 0; sh < bits; sh += 11) { uint32_t cnt[2048] = {0};
        for (size_t i = 0; i < n; i++) cnt[(src[i] >> sh) & 2047]++;
        uint32_t sum = 0; for (int d = 0; d < 2048; d++) { uint32_t c = cnt[d]; cnt[d] = sum; sum += c; }
        for (size_t i = 0; i < n; i++) dst[cnt[(src[i] >> sh) & 2047]++] = src[i];
        swap(src, dst); passes++; }
    if (passes & 1) memcpy(v.data(), tmp.data(), n * sizeof(u64));
}
static inline u64 hsh(u64 v) { return v * 0x9E3779B97F4A7C15ULL; }
// exact divisibility without a hardware divide (Granlund-Montgomery): d = 2^k * o, o odd, inv = o^-1 mod 2^64, lim = (2^64-1)/o;
// d | n  <=>  the low k bits of n are 0 and (n >> k) * inv (mod 2^64) <= lim, and then that product is n / d
struct Dv { u64 inv, lim; u64 kmask; int k; };
static inline Dv mkDv(u64 d) { Dv r; r.k = __builtin_ctzll(d); u64 o = d >> r.k, x = o; for (int i = 0; i < 5; i++) x *= 2 - o * x; r.inv = x; r.lim = ~0ULL / o; r.kmask = (1ULL << r.k) - 1; return r; }
static inline bool dvd(u64 n, const Dv& v, u64& q) { if (n & v.kmask) return false; u64 t = (n >> v.k) * v.inv; if (t > v.lim) return false; q = t; return true; }
static inline bool mulLE(u64 x, u64 a, u64 L) { return (unsigned __int128)x * a <= L; }   // x <= L / a for a >= 1
#include "d2oracle.hpp"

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
    ll stProp = 0, stU = 0, stSwap = 0, stUp = 0, stClos = 0, stClos2 = 0, stDown = 0, stReb = 0, stSched = 0, stSchedFail = 0;

    Engine(const Puzzle& p) : P(p), L(p.L) {
        memset(hk, 0, sizeof hk); memset(alive, 0, sizeof alive); memset(isS, 0, sizeof isS); memset(isT, 0, sizeof isT);
        for (int i = MV - 1; i >= 0; i--) freeS.push_back(i);
        for (int i = 0; i < MV; i++) { kc[i] = 0; for (int j = 0; j < 4; j++) { incPA[i][j] = SENTP; kidsA[i][j] = SENT; } }   // sentinels: branch-free blocks of 4 below
        for (int i = MT - 1; i >= 0; i--) freeT.push_back(i);
        memset(deg, 0, sizeof deg); memset(crit, 0, sizeof crit);
        memset(sup, 255, sizeof sup); memset(smask, 0, sizeof smask); memset(lost, 0, sizeof lost); lost[SENT] = true;
        bits_.assign((1ULL << BB) >> 6, 0); bitsBlk.assign((1ULL << BB) >> 12, 0); s1k.assign(1 << SBX, 0); s1Blk.assign((1 << SBX) >> 6, 0);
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
        sup[y] = t; if (t >= 0) { int bt = tbits(t, y); if (bt && !(smask[t] & bt)) { smask[t] |= bt; kidsOp(t, y, true); } }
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
        ta[t] = a; tb[t] = b; tc[t] = c; tt[t] = type; tx[t] = a ^ b ^ c;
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
        int s = freeS.back(); freeS.pop_back(); val[s] = w; alive[s] = true; apos[s] = nal; al[nal] = s; av[nal] = w; avd[nal] = mkDv(w); nal++; hput(w, s); deg[s] = 0; crit[s] = 0; inc[s].clear();
        if (w == 1) one = s;
        for (int i = 0; i < nrel; i++) { auto& r = rel[i];
            switch (r.k) { case 0: addTri(r.y, s, r.z, 0); break; case 1: addTri(r.y, r.z, s, 0); break; case 2: addTri(r.y, s, r.z, 1); break;
                           case 3: addTri(r.y, r.z, s, 1); break; case 4: addTri(s, s, r.z, 0); break; case 5: addTri(s, s, r.z, 1); break; } }
        return s;
    }
    void delLight(int s) {
        while (!inc[s].empty()) delTri(inc[s].back());
        hdel(val[s]); int p = apos[s]; nal--; if (p != nal) { al[p] = al[nal]; av[p] = av[nal]; avd[p] = avd[nal]; apos[al[p]] = p; }
        alive[s] = false; freeS.push_back(s); if (s == one) one = -1;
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
    bool tryRemove(int u) {
        stClos++;
        stClos2++;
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
    vector<u64> bits_; vector<uint8_t> bitsBlk; vector<u64> s1; vector<u64> sorted_; double deepP = 0.2, deepTime = 0; ll stDeep = 0, stDeepHit = 0, stDeepAcc = 0, lastF[8] = {}; ll stRb = 0, stRbHit = 0, stRbAcc = 0, stRbGain = 0; double rbTime = 0;
    static const int BB = 21;
    inline bool bit(u64 v) const { u64 h = hsh(v) >> (64 - BB); return bits_[h >> 6] >> (h & 63) & 1; }
    // S1(K) as a set: open addressing with 2^sb slots, sb sized from nk and doubled when it gets 5/8 full (membership and the order
    // of s1 do not depend on the table size; the original 2^18-slot table stopped accepting after (2^18)*3/4 values, kept as S1CAP)
    u64 kv[MV]; int nk = 0; static const int SB = 18, SBX = 19; static const size_t S1CAP = (1u << SB) * 3 / 4; int sb = 12; vector<u64> s1k; vector<uint8_t> s1Blk;
    inline bool s1hasH(u64 v, u64 h) const { size_t m = ((size_t)1 << sb) - 1, i = h >> (64 - sb); while (s1k[i]) { if (s1k[i] == v) return true; i = (i + 1) & m; } return false; }
    inline void s1ins(u64 v, u64 h) { size_t m = ((size_t)1 << sb) - 1, i = h >> (64 - sb); while (s1k[i]) i = (i + 1) & m; s1k[i] = v; s1Blk[i >> 6] = 1; }
    void s1clear() { for (size_t b = 0, nb = ((size_t)1 << sb) >> 6; b < nb; b++) if (s1Blk[b]) { s1Blk[b] = 0; memset(&s1k[b << 6], 0, 64 * sizeof(u64)); } }
    inline bool s1putH(u64 v, u64 h) { size_t m = ((size_t)1 << sb) - 1, i = h >> (64 - sb); while (s1k[i]) { if (s1k[i] == v) return false; i = (i + 1) & m; } if (s1.size() > S1CAP) return false;
        if ((s1.size() + 1) * 8 > ((size_t)5 << sb) && sb < SBX) { s1clear(); sb++; for (u64 x : s1) s1ins(x, hsh(x)); s1ins(v, h); return true; }   // grow
        s1k[i] = v; s1Blk[i >> 6] = 1; return true; }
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
    inline bool inS1K(u64 w) const { u64 h = hsh(w), hb = h >> (64 - BB); return (bits_[hb >> 6] >> (hb & 63) & 1) && s1hasH(w, h); }
    static const int PFD = 16; u64 rowV[4 * MV], rowH[4 * MV];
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
            if (tryRemove(r)) { for (int i = 0; i < nns; i++) { int y = nsX[i]; undo.push_back({y, sup[y]}); pushT(sup[y]); setSup(y, nsT[i]); } pushT(sup[r]); gone[r] = lost[r] = true; Rm.push_back(r); }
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
            for (size_t b = 0; b < bitsBlk.size(); b++) if (bitsBlk[b]) { bitsBlk[b] = 0; memset(&bits_[b << 6], 0, 64 * sizeof(u64)); }
            s1clear(); s1.clear(); { int b = 12; while (b < SBX && ((size_t)1 << b) < (size_t)nk * (nk + 1) * 2) b++; sb = b; }
            auto put = [&](u64 r, u64 h) { u64 hb = h >> (64 - BB); bits_[hb >> 6] |= 1ULL << (hb & 63); bitsBlk[hb >> 12] = 1; if (s1putH(r, h)) s1.push_back(r); };
            for (int i = 0; i < nk; i++) { u64 y = kv[i]; const Dv& dy = kd[i]; int nr = 0;   // one row of values, then put in the same order
                for (int j = 0; j <= i; j++) { u64 z = kv[j];
                    if (z <= L - y) rowV[nr++] = y + z; if (z > 1 && y > 1 && mulLE(z, y, L)) rowV[nr++] = y * z;
                    if (y > z) { rowV[nr++] = y - z; if (z > 1) { u64 q; if (dvd(y, kd[j], q)) rowV[nr++] = q; } } else if (z > y) { rowV[nr++] = z - y; if (y > 1) { u64 q; if (dvd(z, dy, q)) rowV[nr++] = q; } } }
                for (int k = 0; k < nr; k++) rowH[k] = hsh(rowV[k]);
                for (int k = 0; k < nr; k++) { if (k + PFD < nr) { u64 h = rowH[k + PFD]; __builtin_prefetch(&bits_[h >> (64 - BB + 6)], 1); __builtin_prefetch(&s1k[h >> (64 - sb)], 1); }
                    put(rowV[k], rowH[k]); } }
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
            for (int i = 0; i < nk; i++) invD(X, dX, kv[i], kd[i], L, [&](u64 w) { if (bit(w)) offer(w, 0, 1); });
            if (!found || g > 1) {
                if (f >= 2 || up1) {
                    int off = rng(nk);
                    for (int ii = 0; ii < nk && nh < 400; ii++) { int i = ii + off; if (i >= nk) i -= nk;
                        invD(X, dX, kv[i], kd[i], L, [&](u64 w2) { if (w2 == X || look(w2) >= 0) return; const Dv d2 = mkDv(w2); for (int j = 0; j < nk; j++) invD(w2, d2, kv[j], kd[j], L, [&](u64 w1) { if (bit(w1)) offer(w1, w2, 2); }); }); }
                    size_t ns1 = s1.size(), o2 = ns1 ? rng(ns1) : 0;
                    for (size_t q = 0; q < ns1 && nh < 400; q++) { u64 w1 = s1[q + o2 < ns1 ? q + o2 : q + o2 - ns1]; invX(X, dX, w1, L, [&](u64 w2) { if (bit(w2) && w2 != w1) offer(w1, w2, 3); }); }
                }
            }
            // three or four new values: product near-misses x = A*B +- R and sampled longer chains
            int lim = f + (up1 ? 1 : 0); lastF[min(f, 7)]++;
            if (!found && lim >= 3 && f >= 2 && rng.u() < deepP) {
                stDeep++; double td0 = now();
                sorted_.assign(s1.begin(), s1.end()); sorted_.insert(sorted_.end(), kv, kv + nk); radixSort(sorted_); sorted_.erase(unique(sorted_.begin(), sorted_.end()), sorted_.end());
                auto inK = [&](u64 v) { int z = look(v); return z >= 0 && vis[z]; };
                int bestN = lim + 1, ties = 0, checks = 0;
                auto take = [&](initializer_list<u64> l) {   // values needed; those in K are free, others must be in S1(K) unless listed last (the product)
                    u64 nv[4]; int n = 0; size_t i = 0; for (u64 v : l) { i++; if (v == X) return; if (inK(v)) continue; if (look(v) >= 0 && !gone[look(v)]) return; if (find(nv, nv + n, v) != nv + n) continue; if (i < l.size() && !inS1K(v)) return; nv[n++] = v; }
                    if (n > lim || n > bestN) return;
                    bool old = true; for (int k = 0; k < n; k++) if (look(nv[k]) < 0) old = false; if (old) return;
                    if (n < bestN) { bestN = n; ties = 0; } if (rng(++ties) == 0) Wn.assign(nv, nv + n); };
                // A*B +- R with B in K or S1, A near X/B in S1+K, R in K or S1
                size_t nb = sorted_.size(); size_t st = nb > 6000 ? nb / 6000 : 1, o = rng(st);
                auto tryBc = [&](u64 B, size_t c) {   // c = lower_bound(sorted_, X / B)
                    for (int d = -3; d <= 3; d++) { ll ix = (ll)c + d; if (ix < 0 || ix >= (ll)nb) continue; u64 A = sorted_[ix]; if (A < 2 || !mulLE(A, B, L)) continue; u64 Pp = A * B; if (Pp == X || Pp == 0) continue; u64 R = Pp > X ? Pp - X : X - Pp;
                        if (R != X && (inK(R) || bit(R)) && checks < 20000) { checks++; take({A, B, R, Pp}); } } };
                for (int i = 0; i < nk; i++) { u64 B = kv[i]; if (B < 2 || B > X) continue; tryBc(B, lower_bound(sorted_.begin(), sorted_.end(), X / B) - sorted_.begin()); }
                // B ascends along sorted_, so X / B descends and its lower_bound only moves left; B > X ends the loop (no effect)
                for (size_t i = o, cp = nb; i < nb && checks < 20000; i += st) { u64 B = sorted_[i]; if (B < 2) continue; if (B > X) break;
                    u64 q = X / B; while (cp > 0 && sorted_[cp - 1] >= q) cp--; tryBc(B, cp); }
                // (w1 op w2) op a for sampled a; ((w1 op c) op b) op a for sampled a
                if (lim >= 3 && X < (1ULL << 40)) for (int rep = 0; rep < 6; rep++) { int ia = rng(nk); u64 a = kv[ia];
                    invD(X, dX, a, kd[ia], L, [&](u64 y) { if (look(y) >= 0) return;
                        if (rep < 2) { const Dv dy = mkDv(y); for (u64 w1 : s1) invX(y, dy, w1, L, [&](u64 w2) { if (w2 != w1 && bit(w2) && checks < 20000) { checks++; take({w1, w2, y}); } }); }
                        else { const Dv dy = mkDv(y); for (int r2 = 0; r2 < 12; r2++) { int ib = rng(nk); invD(y, dy, kv[ib], kd[ib], L, [&](u64 z) { if (look(z) >= 0) return; const Dv dz = mkDv(z); for (int j = 0; j < nk; j++) invD(z, dz, kv[j], kd[j], L, [&](u64 w1) { if (bit(w1) && checks < 20000) { checks++; if (inS1K(w1)) { u64 nv[3] = {w1, z, y}; bool bad = false; for (u64 v : nv) if (v == X || (look(v) >= 0 && !gone[look(v)])) bad = true; if (bad) return; bool old = true; for (u64 v : nv) if (look(v) < 0) old = false; if (old || 3 > lim || 3 > bestN) return; if (3 < bestN) { bestN = 3; ties = 0; } if (rng(++ties) == 0) Wn.assign(nv, nv + 3); } } }); }); } } }); }
                if (!Wn.empty() && bestN <= lim) { found = true; g = bestN; stDeepHit++; } else Wn.clear();
                deepTime += now() - td0;
            }
        }
        // restore
        for (size_t i = undo.size(); i-- > 0;) setSup(undo[i].first, undo[i].second);
        for (int r : Rm) gone[r] = lost[r] = false;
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
        { ostringstream o; o << "rb f=" << f << " g=" << g << " add=" << added.size() << " rem=" << removed << " prune=" << r2 << " deep=" << (Wn.empty() ? 0 : 1) << " X=" << val[x] << " new:"; for (int a : added) if (alive[a]) o << " " << val[a]; ctx = o.str(); }
        nAcc++; maxC = max(maxC, cost());
        onState(); return true;
    }
    // ---------------------------------------------------------------- depth-2 rebuild of one value (the notebook's gpuRebuildMove)
    D2Oracle orc; vector<D2Hit> d2hits; vector<u64> d2sh, d2K_, d2raw, d2clean, d2best; vector<int> d2Rm_, d2RmT, d2BestRm; vector<pair<int, int>> d2undo; vector<int> d2qu;
    int d2Mode = 0; double d2Per = 0.28, d2Frac = 0.5, d2Time = 0; size_t d2Cap = 4096; int d2Log = 0;
    ll d2Calls = 0, d2NoX = 0, d2Found = 0, d2Acc = 0, d2Lat = 0, d2UpAcc = 0, d2Drop = 0, d2Rev = 0, d2HitsTot = 0, d2CapN = 0, d2Kind[5] = {}, d2ByC[12] = {};
    unordered_set<u64> d2Vals; ll d2LastProp = -1; double d2LastT = -1;
    // values that become removable once x is free (random order, at most maxRm), as gpuRebuildMove's trial loop
    void d2RmOf(int x, int maxRm, vector<int>& Rmo) {
        Rmo.clear(); d2undo.clear(); d2qu.clear(); freeX = x;
        auto pushT = [&](int t) { if (t < 0) return; int m[3] = {ta[t], tb[t], tc[t]}; for (int y : m) if (y != x) d2qu.push_back(y); };
        pushT(sup[x]);
        while (!d2qu.empty() && (int)Rmo.size() < maxRm) {
            int j = rng(d2qu.size()), r = d2qu[j]; d2qu[j] = d2qu.back(); d2qu.pop_back();
            if (gone[r] || !removable(r)) continue;
            if (tryRemove(r)) { for (int i = 0; i < nns; i++) { int y = nsX[i]; d2undo.push_back({y, sup[y]}); pushT(sup[y]); setSup(y, nsT[i]); } pushT(sup[r]); gone[r] = lost[r] = true; Rmo.push_back(r); }
        }
        for (size_t i = d2undo.size(); i-- > 0;) setSup(d2undo[i].first, d2undo[i].second);
        for (int r : Rmo) gone[r] = lost[r] = false;
        freeX = -1;
    }
    // K = values derivable without x and Rm
    void d2KOf(int x, const vector<int>& Rmv, vector<u64>& K) {
        for (int r : Rmv) gone[r] = true;
        memcpy(rem_, tx, sizeof(int16_t) * tHigh); memset(tk, 0, tHigh); memset(vis, 0, sizeof vis); int qh = 0, qt = 0;
        for (int s : startSlots) { vis[s] = true; que[qt++] = s; }
        if (one >= 0 && !vis[one] && !gone[one] && one != x) { vis[one] = true; que[qt++] = one; }
        while (qh < qt) { int v = que[qh++];
            for (int t : inc[v]) { int th; if (ta[t] == tb[t]) { if (ta[t] != v) continue; th = tc[t]; } else { rem_[t] ^= v; if (++tk[t] != 2) continue; th = rem_[t]; }
                if (!vis[th] && th != x && !gone[th]) { vis[th] = true; que[qt++] = th; } } }
        K.clear(); for (int i = 0; i < qt; i++) K.push_back(val[que[i]]);
        for (int r : Rmv) gone[r] = false;
    }
    // the notebook's offer(): drop values in K / X, reject a value that exists outside Rm (it would need X: a cycle); returns c or -1
    int d2CleanOf(const vector<u64>& raw, u64 X, const vector<u64>& rmV, vector<u64>& clean, int& newNotOld) {
        clean.clear(); newNotOld = 0;
        for (u64 v : raw) {
            if (v < 1ULL || v > L || v == X || orc.inK(v)) continue;
            bool inRm = find(rmV.begin(), rmV.end(), v) != rmV.end();
            if (look(v) >= 0 && !inRm) return -1;
            if (find(clean.begin(), clean.end(), v) == clean.end()) { clean.push_back(v); if (!inRm) newNotOld++; }
        }
        return (int)clean.size();
    }
    // non-start values ordered by posv (the schedule hint), the new values put just before X; Rm dropped
    vector<u64> d2NextSet(int x, const vector<u64>& rmV, const vector<u64>& nw) {
        vector<pair<double, int>> o; for (int i = 0; i < nal; i++) { int s = al[i]; if (!isS[s]) o.push_back({posv[s], s}); } sort(o.begin(), o.end());
        vector<u64> r; for (auto& pr : o) { int s = pr.second; if (s == x) for (u64 v : nw) if (look(v) < 0 || find(rmV.begin(), rmV.end(), v) != rmV.end()) { if (find(r.begin(), r.end(), v) == r.end()) r.push_back(v); }
            if (find(rmV.begin(), rmV.end(), val[s]) != rmV.end() && find(nw.begin(), nw.end(), val[s]) == nw.end()) continue;
            if (find(r.begin(), r.end(), val[s]) == r.end()) r.push_back(val[s]); }
        return r;
    }
    vector<u64> d2OrderedCur() { vector<pair<double, int>> o; for (int i = 0; i < nal; i++) { int s = al[i]; if (!isS[s]) o.push_back({posv[s], s}); } sort(o.begin(), o.end()); vector<u64> r; for (auto& pr : o) r.push_back(val[pr.second]); return r; }
    // one move: 0 none, 1 lateral / uphill accepted, 2 strict drop
    int d2Move(int slack) {
        d2Calls++; double tc0 = now();
        vector<int> cands; for (int i = 0; i < nal; i++) { int s = al[i]; if (!fre(s) && isT[s]) cands.push_back(s); }
        if (cands.empty()) { d2NoX++; return 0; }
        int bestX = -1, bestF = 0;
        for (int tr = 0; tr < 6; tr++) { int x = cands[rng(cands.size())]; d2RmOf(x, 9, d2RmT); if ((int)d2RmT.size() > bestF) { bestF = d2RmT.size(); bestX = x; d2BestRm = d2RmT; } }
        if (bestX < 0 || bestF < 3) { d2NoX++; return 0; }
        int x = bestX; u64 X = val[x]; vector<u64> rmV; for (int r : d2BestRm) rmV.push_back(val[r]);
        d2KOf(x, d2BestRm, d2K_); orc.build(d2K_, L); orc.shiftsFor(X, d2sh);
        int lim = bestF + slack; bool do6op = lim >= 5;
        ll nh = orc.query(X, d2sh, do6op, d2Cap, rng, d2hits, d2Kind); d2HitsTot += nh; if (nh > (ll)d2Cap) d2CapN++;
        int bestCost = lim + 1, ties = 0; d2best.clear();
        for (const auto& h : d2hits) { if (!orc.expand(h, d2sh, d2raw)) continue; int nno; int c = d2CleanOf(d2raw, X, rmV, d2clean, nno);
            if (c < 0 || c > lim || c > bestCost) continue; if (c >= bestF && nno == 0) continue;
            if (c < bestCost) { bestCost = c; ties = 1; d2best = d2clean; } else if (rng(++ties) == 0) d2best = d2clean; }
        int res = 0, prevCost = cost(), newCost = prevCost;
        if (bestCost <= lim) { d2Found++; d2ByC[min(11, bestCost - bestF + 4)]++;
            vector<u64> prevSet = d2OrderedCur(), nextSet = d2NextSet(x, rmV, d2best);
            loadSet(nextSet);
            if (!closureOK(-1)) { loadSet(prevSet); d2Rev++; }
            else { pruneAll(-1); newCost = cost();
                if (newCost > prevCost + slack) { loadSet(prevSet); d2Rev++; newCost = prevCost; }
                else { res = newCost < prevCost ? 2 : 1; d2Acc++; if (res == 2) d2Drop++; else if (newCost == prevCost) d2Lat++; else d2UpAcc++;
                    for (u64 v : d2best) if (!S0.count(v)) d2Vals.insert(v);
                    { ostringstream o; o << "d2 f=" << bestF << " c=" << bestCost << " net=" << newCost - prevCost << " X=" << X << " new:"; for (u64 v : d2best) o << " " << v; ctx = o.str(); }
                    nAcc++; maxC = max(maxC, cost()); d2LastProp = stProp; d2LastT = now() - tStart; onState(); } } }
        if (d2Log) cerr << "D2CALL t " << fixed << setprecision(2) << now() - tStart << " f " << bestF << " nK " << orc.K.size() << " nS1 " << orc.s1.size() << " nD2 " << orc.Du.size() << " hits " << nh
                        << " bestc " << (bestCost <= lim ? bestCost : -1) << " slack " << slack << " prop " << stProp << " res " << res << " cost " << prevCost << "->" << newCost << " best " << best << " dt " << setprecision(3) << now() - tc0 << "\n";
        return res;
    }
    // stage 1 (one-shot): every non-free value X of the current set. Rm = the largest of `tries` random trials (at most 9 values,
    // as the notebook), K, all hits (uniform sample of at most cap), the distinct new-value sets with c <= f (strict: c < f;
    // lateral: c == f with >= 1 value not in Rm). Every strict set and up to latApply laterals are applied for real: closure check,
    // pruneAll, and for shorter sets a 48-register schedule.
    void d2Scan(int tries, size_t cap, int latApply, int& bestLen, vector<array<int, 4>>& bestP) {
        vector<u64> orig = d2OrderedCur(); int c0 = cost();
        vector<u64> xv; for (int i = 0; i < nal; i++) if (!fre(al[i])) xv.push_back(val[al[i]]);
        sort(xv.begin(), xv.end());
        ll sumLat = 0, sumStrict = 0, nScanned = 0, sumLatApplied = 0, sumLatToStrict = 0, sumStrictReal = 0; double sumT = 0;
        for (u64 X : xv) {
            int x = look(X); if (x < 0) { cerr << "SCANERR lost " << X << "\n"; break; }
            double t0 = now();
            vector<int> bRm; for (int tr = 0; tr < tries; tr++) { d2RmOf(x, 9, d2RmT); if (d2RmT.size() > bRm.size()) bRm = d2RmT; }
            int f = bRm.size(); bool isTx = isT[x];
            if (f < 3) { cerr << "SCANX X " << X << " T " << isTx << " f " << f << " skip\n"; continue; }
            vector<u64> rmV; for (int r : bRm) rmV.push_back(val[r]);
            d2KOf(x, bRm, d2K_); orc.build(d2K_, L); orc.shiftsFor(X, d2sh);
            bool do6op = f >= 5; ll nk[5] = {0, 0, 0, 0, 0};
            ll nh = orc.query(X, d2sh, do6op, cap, rng, d2hits, nk);
            set<vector<u64>> strictS, latS; int minc = 99; ll nRecon = 0;
            for (const auto& h : d2hits) { if (!orc.expand(h, d2sh, d2raw)) continue; int nno; int c = d2CleanOf(d2raw, X, rmV, d2clean, nno); if (c < 0) continue; nRecon++;
                if (c >= f && nno == 0) continue; minc = min(minc, c); if (c > f) continue;
                vector<u64> k2 = d2clean; sort(k2.begin(), k2.end()); if (c < f) strictS.insert(k2); else latS.insert(k2); }
            double tq = now() - t0; sumT += tq; nScanned++;
            // apply
            int nStrictReal = 0, nLatApplied = 0, nLatToStrict = 0, bestAfter = c0, nLatNeg = 0;
            auto tryApply = [&](const vector<u64>& nw, bool lateral) {
                int xx = look(X); vector<u64> nextSet = d2NextSet(xx, rmV, nw);
                loadSet(nextSet); int nc = 9999;
                if (closureOK(-1)) { pruneAll(-1); nc = cost(); }
                if (nc < c0) { vector<array<int, 4>> o; bool ok = schedule(o, 10, 100000);
                    if (lateral) nLatToStrict++; else nStrictReal++;
                    cerr << "SCANWIN X " << X << " f " << f << " c " << nw.size() << " lateral " << lateral << " cost " << c0 << "->" << nc << " sched " << ok << " new:"; for (u64 v : nw) cerr << " " << v; cerr << "\n";
                    if (ok && (int)o.size() < bestLen) { bestLen = o.size(); bestP = o; } }
                if (nc < bestAfter) bestAfter = nc;
                if (nc == 9999) nLatNeg++;
                loadSet(orig);
            };
            for (auto& nw : strictS) tryApply(nw, false);
            { vector<vector<u64>> lv(latS.begin(), latS.end()); for (size_t i = lv.size(); i > 1; i--) swap(lv[i - 1], lv[rng(i)]);
              for (size_t i = 0; i < lv.size() && (int)i < latApply; i++) { nLatApplied++; tryApply(lv[i], true); } }
            sumLat += latS.size(); sumStrict += strictS.size(); sumLatApplied += nLatApplied; sumLatToStrict += nLatToStrict; sumStrictReal += nStrictReal;
            cerr << "SCANX X " << X << " T " << isTx << " f " << f << " nK " << orc.K.size() << " nS1 " << orc.s1.size() << " nD2 " << orc.Du.size() << " nM " << orc.Mu.size()
                 << " hits " << nh << " k " << nk[0] << "," << nk[1] << "," << nk[2] << "," << nk[3] << "," << nk[4] << " recon " << nRecon << " minc " << (minc == 99 ? -1 : minc)
                 << " strict " << strictS.size() << " lat " << latS.size() << " strictReal " << nStrictReal << " latApplied " << nLatApplied << " latToStrict " << nLatToStrict
                 << " closureFail " << nLatNeg << " bestAfter " << bestAfter << " tq " << fixed << setprecision(3) << tq << "\n";
        }
        cerr << "SCANSUM " << P.id << " cost " << c0 << " values " << xv.size() << " scanned " << nScanned << " strictSets " << sumStrict << " strictReal " << sumStrictReal
             << " latSets " << sumLat << " latApplied " << sumLatApplied << " latToStrict " << sumLatToStrict << " cpu " << fixed << setprecision(2) << sumT
             << " cpuPerX " << setprecision(4) << (nScanned ? sumT / nScanned : 0) << " build " << setprecision(2) << orc.tBuild << " (s1 " << orc.tB[0] << " enum " << orc.tB[1] << " sort " << orc.tB[2] << " uniq+merge " << orc.tB[3] << " bloom " << orc.tB[4] << ") probe " << orc.tProbe << "\n";
    }
    string ctx; unordered_set<u64> S0; int maxC = 0; double tStart = 0; ll nAcc = 0, nAccBest = 0;
    void onState() {
        int c = cost();
        if (c < best) {
            vector<array<int, 4>> out;
            if (!schedule(out, 3, 60000)) { cerr << "REGFAIL " << c << " t " << now() - tStart << "\n"; return; }
            { int d0 = 0; for (int i = 0; i < nal; i++) if (!S0.count(val[al[i]])) d0++;
              cerr << "BEST " << c << " t " << now() - tStart << " dist0 " << d0 << " maxC " << maxC << " accSinceBest " << nAcc - nAccBest;
              if (d2Mode) { int na = 0; for (int i = 0; i < nal; i++) if (d2Vals.count(val[al[i]])) na++; cerr << " prop " << stProp << " d2anc " << na << " d2since " << (d2LastProp < 0 ? -1 : stProp - d2LastProp) << " d2sinceT " << (d2LastT < 0 ? -1.0 : now() - tStart - d2LastT); }
              cerr << " ctx " << ctx << "\n"; maxC = c; nAccBest = nAcc; }
            { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; }
        }
    }
    double pu0 = 0, pu1 = 0; int cycles = 1, trace = 0, chkEvery = 0, chkIters = 4000; ll stBack = 0;
    void run(double secs, double resetEvery) {
        double t0 = now(), tReset = t0, pUpCur = 0, d2Next = t0 + d2Per; int cyc = 0, lastTr = -1; memset(mark, 0, sizeof mark); memset(mark2, 0, sizeof mark2); memset(mark3, 255, sizeof mark3);
        const double pUp0 = exp(-1.0 / T); feasSet = bestSet; if (nal >= 150) chkEvery = 400;
        for (ll it = 0;; it++) {
            if ((it & 63) == 0) { double t = now() - (d2Mode == 2 ? d2Time : 0.0); if (t - t0 > secs) break;
                if (d2Mode && t >= d2Next && (d2Mode == 2 || d2Time < d2Frac * (now() - t0))) { d2Next = t + d2Per;
                    int sl = (cost() <= best + 1 && rng(4) == 0) ? 1 : 0; double td = now(); d2Move(sl); d2Time += now() - td; if (pt.cand.empty()) break; }
                if (pu0 > 0) {   // annealing cycles: up-move probability decays geometrically from pu0 to pu1
                    double f = (t - t0) / secs * cycles; int c = min((int)f, cycles - 1); f = min(1.0, f - c);
                    if (c != cyc) { cyc = c; loadSet(bestSet); }
                    pUpCur = pu0 * pow(pu1 / pu0, f);
                    if (trace) { int tr = (int)((t - t0) / secs * trace); if (tr != lastTr) { lastTr = tr; cerr << "  t " << fixed << setprecision(1) << t - t0 << " pUp " << setprecision(5) << pUpCur << " cost " << cost() << " best " << best << " cand " << pt.cand.size() << " tri " << nTri << "\n"; } }
                } else if (t - tReset > resetEvery) { tReset = t; loadSet(chkEvery ? feasSet : bestSet); } }
            if (pt.cand.empty()) { break; }
            if (pt.used > pt.mask * 0.6) rebuildPairs();
            if (rbFrac > 0 && (it & 15) == 0 && rbTime < rbFrac * (now() - t0 - d2Time)) { double tb0 = now(); rebuildMove(); rbTime += now() - tb0; if (pt.used > pt.mask * 0.6) rebuildPairs(); }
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
            bool upOK = pu0 > 0 ? rng.u() < pUpCur : (cost() + 1 <= best + cap && rng.u() < pUp0);
            if (U.empty() && !upOK) continue;
            zeroed.clear();
            int s = addLight(w); int u = -1;
            { int sp = -1, nd = 0; for (int t : inc[s]) if (derives(t, s) && rng(++nd) == 0) sp = t; setSup(s, sp);
              double pm = -1, um = 1e18; for (int y : {ta[sup[s]], tb[sup[s]], tc[sup[s]]}) if (y != s) pm = max(pm, posv[y]);
              for (int t : inc[s]) for (int y : {ta[t], tb[t], tc[t]}) if (y != s && posv[y] > pm) um = min(um, posv[y]);
              posv[s] = um < 1e17 ? (rng(2) ? um - 1e-3 * rng.u() : pm + (um - pm) * rng.u()) : pm + 1e-3 * rng.u(); }
            if (!U.empty()) { stU++; for (size_t i = U.size(); i > 1; i--) swap(U[i - 1], U[rng(i)]); for (int x : U) if (crit[x] == 0 && tryRemove(x)) { u = x; break; } }
            if (u < 0 && !upOK) { delLight(s); zeroed.clear(); continue; }
            pairs<true>(w);
            if (u >= 0) {
                stSwap++; commitRemove(u); accSince++;
                int r = pruneZeroed(s);
                if (accSince % critFull == 0) r += pruneAll(s);
                nAcc++; if (r) { ostringstream o; o << "swap w=" << w << " prune=" << r; ctx = o.str(); onState(); }
                if (chkEvery > 0 && accSince % chkEvery == 0 && cost() <= best + 1) {   // stay where a 48-register schedule exists
                    vector<array<int, 4>> o2; if (schedule(o2, 1, chkIters)) feasSet = orderedSet(); else { stBack++; loadSet(feasSet); } }
            } else { stUp++; zeroed.clear(); nAcc++; maxC = max(maxC, cost()); }
        }
    }
};

int main(int argc, char** argv) {
    double tper = 10, T = 0.25, reset = 5; u64 seed = 1; int cap = 2, verbose = 0, cycles = 1, trace = 0; double pu0 = 0, pu1 = 1e-5, big = 0, rbFrac = 0, deepP = 0;
    int d2Mode = 0, d2Log = 0, scan = 0, scanTries = 6, latApply = 40; double d2Per = 0.28, d2Frac = 0.5; size_t d2Cap = 4096, scanCap = 65536;
    for (int i = 1; i < argc; i++) { string a = argv[i];
        if (a == "--d2") { d2Mode = atoi(argv[++i]); continue; } if (a == "--d2per") { d2Per = atof(argv[++i]); continue; } if (a == "--d2frac") { d2Frac = atof(argv[++i]); continue; }
        if (a == "--d2cap") { d2Cap = atol(argv[++i]); continue; } if (a == "--d2log") { d2Log = 1; continue; } if (a == "--scan") { scan = 1; continue; }
        if (a == "--scancap") { scanCap = atol(argv[++i]); continue; } if (a == "--scantries") { scanTries = atoi(argv[++i]); continue; } if (a == "--latapply") { latApply = atoi(argv[++i]); continue; }
        if (a == "--time") tper = atof(argv[++i]); else if (a == "--seed") seed = atoll(argv[++i]); else if (a == "--T") T = atof(argv[++i]);
        else if (a == "--cap") cap = atoi(argv[++i]); else if (a == "--reset") reset = atof(argv[++i]); else if (a == "--verbose") verbose = 1; else if (a == "--cpu") CPU_CLOCK = true;
        else if (a == "--pu0") pu0 = atof(argv[++i]); else if (a == "--pu1") pu1 = atof(argv[++i]); else if (a == "--big") big = atof(argv[++i]); else if (a == "--rb") rbFrac = atof(argv[++i]); else if (a == "--deep") deepP = atof(argv[++i]); else if (a == "--cycles") cycles = atoi(argv[++i]); else if (a == "--trace") trace = atoi(argv[++i]); }
    ios::sync_with_stdio(false);
    Puzzle p; u64 idx = 0;
    while (readPuzzle(cin, p)) {
        rng.s = (seed * 0x9E3779B97F4A7C15ULL) ^ (hash<string>{}(p.id) + idx++); if (!rng.s) rng.s = 1; for (int i = 0; i < 10; i++) rng.next();
        auto E = make_unique<Engine>(p); double t0 = now();
        vector<u64> regs(p.regs, 0), S; for (size_t i = 0; i < p.start.size(); i++) regs[i] = p.start[i];
        bool bad = false; set<u64> seen(p.start.begin(), p.start.end());
        for (auto& x : p.prog) { u64 a = regs[x[1]], b = regs[x[2]], r = x[0] == '+' ? a + b : x[0] == '-' ? a - b : x[0] == '*' ? a * b : (b ? a / b : 0); regs[x[3]] = r; if (!r) bad = true; if (seen.insert(r).second) S.push_back(r); }
        for (u64 t : p.targets) if (!seen.count(t)) bad = true;
        if (bad || S.size() + p.start.size() > MV - 8) { cerr << p.id << " skipped\n"; continue; }
        E->T = T; E->big = big; E->rbFrac = rbFrac; E->deepP = deepP; E->cap = cap; E->pu0 = pu0; E->pu1 = pu1; E->cycles = cycles; E->trace = trace; E->best = p.prog.size(); E->bestProg = p.prog; E->bestSet = S;
        E->loadSet(S); E->S0.insert(S.begin(), S.end()); E->S0.insert(p.start.begin(), p.start.end()); E->S0.insert(1); E->tStart = now(); E->maxC = E->cost();
        if (!E->closureOK(-1)) { cerr << p.id << " closure-fail\n"; continue; }
        int c0 = E->cost(); E->pruneAll(-1); E->onState();
        int tri0 = E->nTri, cand0 = E->pt.cand.size(); int z = 0; for (int i = 0; i < E->nal; i++) if (E->removable(E->al[i]) && E->crit[E->al[i]] == 0) z++;
        E->d2Mode = d2Mode; E->d2Per = d2Per; E->d2Frac = d2Frac; E->d2Cap = d2Cap; E->d2Log = d2Log;
        if (scan) {   // stage 1: one-shot scan, no walk
            int bl = E->best; vector<array<int, 4>> bp; double ts0 = now(); E->d2Scan(scanTries, scanCap, latApply, bl, bp);
            cerr << "SCANDONE " << p.id << " " << p.prog.size() << " -> " << bl << " cpu " << fixed << setprecision(2) << now() - ts0 << "\n";
            if (bl < (int)p.prog.size()) { cout << "R " << p.id << " " << p.prog.size() << " " << bp.size() << "\n"; for (auto& x : bp) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n"; cout.flush(); }
            continue; }
        E->run(tper, reset);
        // equal-length end state (for the archive / the next round)
        if (E->best == (int)p.prog.size()) { for (int k = 0; k < 2 && E->endProg.empty(); k++) { if (k) E->loadSet(E->feasSet.empty() ? E->bestSet : E->feasSet); E->pruneAll(-1);
            vector<array<int, 4>> o; if (E->cost() <= E->best && E->schedule(o, 2, 20000) && (int)o.size() <= E->best) E->endProg = o; } }
        double dt = now() - t0;
        if (verbose) cerr << p.id << " prog " << p.prog.size() << " set " << c0 << " tri " << tri0 << " cand " << cand0 << " crit0 " << z << " | prop/s " << (ll)(E->stProp / dt) << " U/s " << (ll)(E->stU / dt) << " swap/s " << (ll)(E->stSwap / dt)
            << " up/s " << (ll)(E->stUp / dt) << " clos/s " << (ll)(E->stClos / dt) << "(" << (ll)(E->stClos2 / dt) << ")" << " rebuilds " << E->stReb << " sched " << E->stSched << " fail " << E->stSchedFail << " rb " << E->stRb << "/" << E->stRbHit << "/" << E->stRbAcc << "/" << E->stRbGain << " rbT " << fixed << setprecision(1) << E->rbTime << " deep " << E->stDeep << "/" << E->stDeepHit << "/" << E->stDeepAcc << " deepT " << E->deepTime << " f " << E->lastF[2] << "," << E->lastF[3] << "," << E->lastF[4] << "," << E->lastF[5] << "," << E->lastF[6] << " back " << E->stBack << " schedT " << fixed << setprecision(2) << E->schedTime << " ->";
        if (d2Mode) cerr << " d2 calls/noX/found/acc/lat/up/drop/rev " << E->d2Calls << "/" << E->d2NoX << "/" << E->d2Found << "/" << E->d2Acc << "/" << E->d2Lat << "/" << E->d2UpAcc << "/" << E->d2Drop << "/" << E->d2Rev
            << " hits " << E->d2HitsTot << " capped " << E->d2CapN << " kinds " << E->d2Kind[0] << "," << E->d2Kind[1] << "," << E->d2Kind[2] << "," << E->d2Kind[3] << "," << E->d2Kind[4]
            << " c-f+4 " << E->d2ByC[1] << "," << E->d2ByC[2] << "," << E->d2ByC[3] << "," << E->d2ByC[4] << "," << E->d2ByC[5] << " d2T " << setprecision(1) << E->d2Time << " build " << E->orc.tBuild << " probe " << E->orc.tProbe;
        cerr << " " << p.id << " " << p.prog.size() << " -> " << E->best << "\n";
        if (E->best < (int)p.prog.size()) {
            cout << "R " << p.id << " " << p.prog.size() << " " << E->bestProg.size() << "\n";
            for (auto& x : E->bestProg) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n";
            cout.flush();
        } else if (!E->endProg.empty() && E->endProg.size() <= p.prog.size()) {   // "R" if it is even shorter, "V" for an equal-length variant
            cout << (E->endProg.size() < p.prog.size() ? "R " : "V ") << p.id << " " << p.prog.size() << " " << E->endProg.size() << "\n";
            for (auto& x : E->endProg) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n";
            cout.flush();
        }
    }
}
