// joint.cpp - exhaustive joint-replacement probe on a value set (triwalk's state model).
// State: set V of values; a+b=c / a*b=c triples; valid iff closure of the starts is V; cost = |V \ starts|.
// Demand side: f(S) = number of values that can be dropped if every x in S got a new derivation for free (greedy cascade).
// Supply side: all rebuilds of a value x with <= 2 new values over the remaining pool K (g1: one value of S1(K);
//   g2: chain w->y->x or tree x = w1 op w2), then for every such rebuild all second values x2 that become
//   derivable with 0 or 1 further new value THROUGH the new values (shared hub).
// Win: |new values| < f(S), verified by a from-scratch closure on the final set. Registers are NOT checked.
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64; typedef bitset<512> BS;
static u64 L; static int n, nS; static vector<u64> val; static vector<char> isT, isS; static unordered_map<u64, int> idx;
struct Tri { int a, b, c; }; static vector<Tri> tri; static vector<vector<int>> inc_;
static inline int look(u64 v) { auto it = idx.find(v); return it == idx.end() ? -1 : it->second; }
static void buildTriples(const vector<u64>& v, vector<Tri>& T, vector<vector<int>>& I) {
    unordered_map<u64, int> ix; for (size_t i = 0; i < v.size(); i++) ix[v[i]] = i;
    T.clear(); I.assign(v.size(), {});
    for (size_t i = 0; i < v.size(); i++) for (size_t j = i; j < v.size(); j++) {
        u64 a = v[i], b = v[j];
        auto add = [&](u64 c) { auto it = ix.find(c); if (it == ix.end()) return; int k = it->second; int t = T.size(); T.push_back({(int)i, (int)j, k}); I[i].push_back(t); if (j != i) I[j].push_back(t); I[k].push_back(t); };
        if (a + b <= L) add(a + b);
        if (a > 1 && b > 1 && a <= L / b) add(a * b);
    }
}
// closure from the starts (+ given), never deriving removed values; returns known mask
static vector<int> cnt_, que_;
static BS closureG(const vector<Tri>& T, const vector<vector<int>>& I, int m, const BS& rm, const BS& given, const BS& starts, const vector<u64>& v) {
    BS known; cnt_.assign(T.size(), 0); que_.clear();
    for (int i = 0; i < m; i++) if (!rm[i] && (starts[i] || given[i] || v[i] == 1)) { known[i] = 1; que_.push_back(i); }
    for (size_t h = 0; h < que_.size(); h++) { int x = que_[h];
        for (int t : I[x]) { const Tri& r = T[t]; int th;
            if (r.a == r.b) { if (x != r.a) continue; th = r.c; }
            else { if (++cnt_[t] != 2) continue; th = !known[r.a] ? r.a : !known[r.b] ? r.b : r.c; if (known[th]) continue; }
            if (!known[th] && !rm[th]) { known[th] = 1; que_.push_back(th); } } }
    return known;
}
static BS startsM, allM; static long nClos = 0;
static inline BS clo(const BS& rm, const BS& given) { nClos++; return closureG(tri, inc_, n, rm, given, startsM, val); }
static inline bool validR(const BS& rm, const BS& given) { BS k = clo(rm, given); return (k | rm) == allM; }
static BS cascade(const BS& S, BS rm) {   // greedy maximal removal set given S free
    if (rm.any() && !validR(rm, S)) rm.reset();
    bool ch = true; while (ch) { ch = false;
        for (int r = n - 1; r >= 0; r--) { if (isS[r] || isT[r] || S[r] || rm[r]) continue; rm[r] = 1; if (validR(rm, S)) ch = true; else rm[r] = 0; } }
    return rm;
}
// S1 table
struct S1E { u64 key; int ng; int g[3][2]; };
static vector<S1E> s1; static u64 s1mask; static vector<u64> s1list;
static inline u64 hsh(u64 v) { return v * 0x9E3779B97F4A7C15ULL; }
static inline S1E* s1find(u64 v) { size_t i = hsh(v) >> 44 & s1mask; while (s1[i].key && s1[i].key != v) i = (i + 1) & s1mask; return &s1[i]; }
static void s1put(u64 r, int i, int j) { if (r < 1 || r > L) return; S1E* e = s1find(r); if (!e->key) { e->key = r; e->ng = 0; s1list.push_back(r); } if (e->ng < 3) { e->g[e->ng][0] = i; e->g[e->ng][1] = j; e->ng++; } }
template <class F> static inline void inv(u64 x, u64 a, F f) {   // all w with x derivable from (w, a) in one triple
    if (x > a) f(x - a); else if (a > x) f(a - x);
    if (x <= L - a) f(x + a);
    if (a > 1) { u64 q = x / a; if (q * a == x) f(q); if (a > x && a % x == 0) f(a / x); if (x <= L / a) f(x * a); }
}
template <class F> static inline void fwd(u64 y, u64 z, F f) {   // all results of one op on (y, z)
    if (z <= L - y) f(y + z); if (y > z) f(y - z); else if (z > y) f(z - y);
    if (y > 1 && z > 1) { if (z <= L / y) f(y * z); if (y % z == 0) f(y / z); else if (z % y == 0) f(z / y); }
}
struct Sol { u64 w[2]; int nw; int ing[6]; };
static vector<vector<Sol>> sols; static const size_t SOLCAP = 300000; static vector<char> capped;
static inline bool ingOK(const Sol& s, const BS& K) { for (int i = 0; i < 6; i++) if (s.ing[i] >= 0 && !K[s.ing[i]]) return false; return true; }
struct PairInfo { int f; BS R, K; };
static vector<PairInfo> pcache; static size_t npc = 0; static vector<BS> R1; static vector<int> f1;
static PairInfo& pinfo(int a, int b) { if (a > b) swap(a, b); if (pcache.empty()) { pcache.resize((size_t)n * n); for (auto& q : pcache) q.f = -1; } PairInfo& p = pcache[(size_t)a * n + b]; if (p.f >= 0) return p; npc++;
    BS S; S[a] = 1; S[b] = 1; p.R = cascade(S, R1[a] | R1[b]); p.R[a] = 0; p.R[b] = 0; p.f = p.R.count(); BS none; p.K = clo(p.R | S, none); return p; }
static bool verify(const BS& R, const vector<u64>& W, int& finalCost) {
    vector<u64> v; BS st; for (int i = 0; i < n; i++) if (!R[i]) { if (isS[i]) st[v.size()] = 1; v.push_back(val[i]); }
    for (u64 w : W) v.push_back(w);
    vector<Tri> T; vector<vector<int>> I; buildTriples(v, T, I); BS rm, gv; BS k = closureG(T, I, v.size(), rm, gv, st, v);
    finalCost = (int)v.size() - nS; return (int)k.count() == (int)v.size();
}
int main(int argc, char** argv) {
    int nT, nV; if (scanf("%llu %d %d %d", &L, &nS, &nT, &nV) != 4) return 1;
    vector<u64> st(nS), tg(nT), ov(nV); for (auto& x : st) scanf("%llu", &x); for (auto& x : tg) scanf("%llu", &x); for (auto& x : ov) scanf("%llu", &x);
    for (u64 x : st) if (!idx.count(x)) { idx[x] = val.size(); val.push_back(x); } nS = val.size();
    for (u64 x : ov) if (!idx.count(x)) { idx[x] = val.size(); val.push_back(x); }
    n = val.size(); isT.assign(n, 0); isS.assign(n, 0); for (int i = 0; i < nS; i++) { isS[i] = 1; startsM[i] = 1; } for (u64 t : tg) { int i = look(t); if (i < 0) { printf("target missing\n"); return 1; } if (!isS[i]) isT[i] = 1; }
    for (int i = 0; i < n; i++) allM[i] = 1;
    buildTriples(val, tri, inc_); BS none;
    printf("n=%d starts=%d cost=%d triples=%zu valid=%d\n", n, nS, n - nS, tri.size(), (int)validR(none, none));
    int rem0 = 0; for (int r = nS; r < n; r++) if (!isT[r]) { BS rm; rm[r] = 1; if (validR(rm, none)) rem0++; } printf("directly removable values: %d\n", rem0);
    // S1
    int sb = 16; while ((1u << sb) < (unsigned)n * n * 6) sb++; s1.assign(1ULL << sb, S1E{0, 0, {}}); s1mask = (1ULL << sb) - 1;
    for (int i = 0; i < n; i++) for (int j = i; j < n; j++) fwd(val[i], val[j], [&](u64 r) { s1put(r, i, j); });
    printf("S1 size %zu\n", s1list.size());
    // demand side, singles
    R1.resize(n); f1.assign(n, 0); vector<BS> K1(n); map<int, int> fh;
    for (int x = nS; x < n; x++) { BS S; S[x] = 1; R1[x] = cascade(S, none); f1[x] = R1[x].count(); K1[x] = clo(R1[x] | S, none); fh[f1[x]]++; }
    printf("f(x) histogram:"); for (auto& [k, c] : fh) printf(" %d:%d", k, c); printf("\n");
    // supply side, per value
    sols.resize(n); capped.assign(n, 0); double t0 = clock();
    auto gensOf = [&](u64 w, int x, vector<array<int, 2>>& out) { out.clear(); S1E* e = s1find(w); if (!e->key) return; for (int q = 0; q < e->ng; q++) if (e->g[q][0] != x && e->g[q][1] != x) out.push_back({e->g[q][0], e->g[q][1]}); };
    vector<array<int, 2>> G, G2; size_t totSol = 0;
    for (int x = nS; x < n; x++) { u64 X = val[x]; auto& SV = sols[x];
        auto push = [&](Sol s) { if (SV.size() < SOLCAP) SV.push_back(s); else capped[x] = 1; };
        { gensOf(X, x, G); for (auto& g : G) push(Sol{{0, 0}, 0, {g[0], g[1], -1, -1, -1, -1}}); }
        for (int k = 0; k < n; k++) if (k != x) inv(X, val[k], [&](u64 y) {
            if (look(y) >= 0) return;
            gensOf(y, x, G); for (auto& g : G) push(Sol{{y, 0}, 1, {k, g[0], g[1], -1, -1, -1}});
            for (int k2 = 0; k2 < n; k2++) if (k2 != x) inv(y, val[k2], [&](u64 w) { if (w == y || w == X || look(w) >= 0) return; gensOf(w, x, G2); for (auto& g : G2) push(Sol{{w, y}, 2, {k, k2, g[0], g[1], -1, -1}}); }); });
        for (u64 w1 : s1list) { if (look(w1) >= 0) continue; inv(X, w1, [&](u64 w2) { if (w2 <= w1 || look(w2) >= 0) return; gensOf(w2, x, G2); if (G2.empty()) return; gensOf(w1, x, G); for (auto& a : G) for (auto& b : G2) push(Sol{{w1, w2}, 2, {a[0], a[1], b[0], b[1], -1, -1}}); }); }
        totSol += SV.size(); }
    printf("rebuild solutions (<=2 new, any pool): %zu, capped values %d, %.1fs\n", totSol, (int)count(capped.begin(), capped.end(), 1), (clock() - t0) / CLOCKS_PER_SEC);
    // single wins / neutral
    int w1n = 0, neu = 0; map<int, int> slackH; vector<int> g1(n, 9);
    for (int x = nS; x < n; x++) { int g = 9; for (auto& s : sols[x]) if (s.nw < g && ingOK(s, K1[x])) g = s.nw; g1[x] = g;
        if (g < f1[x]) { w1n++; printf("SINGLE WIN x=%llu f=%d g=%d\n", val[x], f1[x], g); } else if (g == f1[x]) neu++; slackH[g == 9 ? 9 : g - f1[x]]++; }
    printf("single: wins %d neutral %d ; (g - f) histogram:", w1n, neu); for (auto& [k, c] : slackH) printf(" %d:%d", k, c); printf("\n");
    // demand synergy for all pairs + independent supply
    t0 = clock(); int syn = 0, synWin = 0, nPairs = 0; map<int, int> synH; set<vector<u64>> seenWin; int wins = 0, neutralPairs = 0;
    auto report = [&](const char* kind, int a, int b, PairInfo& p, vector<u64> W) {
        sort(W.begin(), W.end()); W.erase(unique(W.begin(), W.end()), W.end()); int fc; bool ok = verify(p.R, W, fc);
        vector<u64> key = W; key.push_back(min(val[a], val[b])); key.push_back(max(val[a], val[b])); if (!ok || fc >= n - nS) return; if (!seenWin.insert(key).second) return;
        wins++; if (wins <= 40) { printf("WIN[%s] x1=%llu x2=%llu f12=%d (f1=%d f2=%d) new=%zu cost %d -> %d  W:", kind, val[a], val[b], p.f, f1[a], f1[b], W.size(), n - nS, fc); for (u64 w : W) printf(" %llu", w); printf("\n"); } };
    for (int a = nS; a < n; a++) for (int b = a + 1; b < n; b++) { nPairs++; PairInfo& p = pinfo(a, b); int s = p.f - (R1[a] | R1[b]).count() + (R1[a][b] ? 1 : 0) + (R1[b][a] ? 1 : 0); synH[min(s, 5)]++;
        if (p.f < 2) continue;
        const Sol* ba = 0; const Sol* bb = 0; for (auto& q : sols[a]) if ((!ba || q.nw < ba->nw) && ingOK(q, p.K)) ba = &q; for (auto& q : sols[b]) if ((!bb || q.nw < bb->nw) && ingOK(q, p.K)) bb = &q;
        if (ba && bb) { vector<u64> W; for (int i = 0; i < ba->nw; i++) W.push_back(ba->w[i]); for (int i = 0; i < bb->nw; i++) W.push_back(bb->w[i]);
            sort(W.begin(), W.end()); W.erase(unique(W.begin(), W.end()), W.end()); if ((int)W.size() < p.f) { synWin++; report("indep", a, b, p, W); } else if ((int)W.size() == p.f) neutralPairs++; } }
    printf("pairs %d, demand synergy histogram (f12 - |R1 u R2|):", nPairs); for (auto& [k, c] : synH) printf(" %d:%d", k, c);
    printf("\nindependent-supply pair wins %d (verified %d), neutral pairs %d, %.1fs, closures %ld\n", synWin, wins, neutralPairs, (clock() - t0) / CLOCKS_PER_SEC, nClos);
    // shared-hub supply: x1 rebuilt with W1, then x2 through the new values with 0 or 1 more
    t0 = clock(); unordered_multimap<u64, pair<int, int>> ginv; ginv.reserve((size_t)n * n * 6);
    for (int x = nS; x < n; x++) for (int k = 0; k < n; k++) if (k != x) inv(val[x], val[k], [&](u64 y) { if (look(y) < 0) ginv.insert({y, {x, k}}); });
    static set<vector<u64>> ladder[6]; long hubHits = 0, hubWins0 = wins, hubNeutral = 0, hubNeutralOK = 0, tested = 0;
    for (int a = nS; a < n; a++) for (auto& s : sols[a]) { if (s.nw == 0) continue; if (!ingOK(s, K1[a] | R1[a])) { /* must at least be buildable when only a is free */ }
        u64 N[3]; int nn = 0; for (int i = 0; i < s.nw; i++) N[nn++] = s.w[i]; N[nn++] = val[a]; tested++;
        auto consider = [&](int b, int extraIng1, int extraIng2, u64 ynew) {
            if (b == a || isS[b]) return; hubHits++; PairInfo& p = pinfo(a, b); int tot = s.nw + (ynew ? 1 : 0); if (tot > p.f + 2) return;
            if (!ingOK(s, p.K)) return; if (extraIng1 >= 0 && !p.K[extraIng1]) return; if (extraIng2 >= 0 && !p.K[extraIng2]) return;
            { vector<u64> W; for (int i = 0; i < s.nw; i++) W.push_back(s.w[i]); if (ynew) W.push_back(ynew); sort(W.begin(), W.end()); W.push_back(min(val[a], val[b])); W.push_back(max(val[a], val[b])); if (ladder[tot - p.f + 3].size() < 3000000) ladder[tot - p.f + 3].insert(W); }
            if (tot > p.f) return;
            if (tot == p.f) { vector<u64> W; for (int i = 0; i < s.nw; i++) W.push_back(s.w[i]); if (ynew) W.push_back(ynew); int fc; if (hubNeutral < 2000 && verify(p.R, W, fc) && fc == n - nS) hubNeutralOK++; hubNeutral++; return; }
            vector<u64> W; for (int i = 0; i < s.nw; i++) W.push_back(s.w[i]); if (ynew) W.push_back(ynew); report("hub", a, b, p, W); };
        for (int ni = 0; ni < nn; ni++) { u64 nv = N[ni];
            auto each = [&](u64 y, int k) { int b = look(y);
                if (b >= 0) { if (ni < nn - 1 && b >= nS && b != a) consider(b, k, -1, 0); return; }   // x2 directly from a new value (not from x1 itself: that triple is already in V)
                bool isN = false; for (int q = 0; q < nn; q++) if (N[q] == y) isN = true; if (isN) return;
                auto rg = ginv.equal_range(y); for (auto it = rg.first; it != rg.second; ++it) consider(it->second.first, k, it->second.second, y);
                for (int q = 0; q < nn - 1; q++) inv(y, N[q], [&](u64 X2) { int b2 = look(X2); if (b2 >= nS) consider(b2, k, -1, y); }); };
            for (int k = 0; k < n; k++) if (k != a) fwd(nv, val[k], [&](u64 y) { each(y, k); });
            for (int q = 0; q < nn; q++) fwd(nv, N[q], [&](u64 y) { each(y, -1); }); } }
    printf("hub search: rebuilds tested %ld, hub hits %ld, hub wins %ld, hub neutral %ld (verified equal-cost valid: %ld of first 2000), pairs cached %zu, %.1fs\n", tested, hubHits, (long)wins - hubWins0, hubNeutral, hubNeutralOK, npc, (clock() - t0) / CLOCKS_PER_SEC);
    printf("hub ladder (distinct {W, pair}; new - f12 = -1,0,+1,+2): %zu %zu %zu %zu\n", ladder[2].size(), ladder[3].size(), ladder[4].size(), ladder[5].size());
    printf("TOTAL verified wins %d\n", wins);
}
