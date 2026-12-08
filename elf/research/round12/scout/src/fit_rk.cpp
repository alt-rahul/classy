// Source: rajakalavala, Kaggle notebook "Santa 2026: fitting a value set into 48 registers" v1 (Apache 2.0),
// https://www.kaggle.com/code/rajakalavala/santa-2026-fitting-a-value-set-into-48-registers . Unmodified below this header.
// fit.cpp — own work (Kaggle bot, 2026-12-03). Fits a fixed value set into R registers.
// Problem: every value of the set is computed exactly once (one instruction each); find an order
// (and a derivation per value) so that at most R registers are ever in use.
// Method: breadth-first beam over "downsets" (the set of values computed so far). With one fixed
// derivation per value the register content is fully determined by the downset, so states are
// deduplicated by downset; if no level is ever cut, the search is exact (it proves infeasibility).
// Dominance: a move that frees at least one operand (or a leaf target that fits) never hurts, so
// such moves are taken at once and do not branch.
// Input lines:  S <id> <limit> <ns> starts.. <nt> targets.. <nv> values..
// Output:       OK <id> <n> then n lines "<op> <a> <b> <v>" (values), or NO <id> ...
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>
using namespace std;
typedef uint64_t u64;
static const int NMAX = 320;
static double now() { return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }
struct Der { char op; int a, b; };
struct St { u64 comp[5]; uint8_t cnt[NMAX]; uint16_t ord[NMAX]; int16_t live, nc; u64 h; };
struct Cand { uint32_t par; uint16_t v; int16_t live; u64 h; uint32_t rnd; int32_t sc; };
int N, ns, R = 48; u64 L; vector<u64> val; vector<char> isT; vector<vector<Der>> ders;
int da[NMAX], db[NMAX]; char dop[NMAX]; uint8_t cnt0[NMAX]; u64 zob[NMAX];
mt19937_64 rng(12345); int SOFT2 = 0; double T2 = 1.0;
static inline bool accept(int c2, int cost);
int BLK = 0; long bk = 0, bkAcc = 0; int CONE = 0; long cn = 0, cnAcc = 0; int RELOC = 300; double TEMP = -1; int penTab[512]; int OVER = 1; bool SOFT = false;
unordered_map<u64, array<u64, 3>> hint;   // value -> (op, a, b) preferred derivation
int hintIdx[NMAX]; unordered_map<u64, int> hintPos;
static inline bool has(const St& s, int i) { return s.comp[i >> 6] >> (i & 63) & 1; }
// acyclic start assignment: prefer the hinted derivation (from a known program), else any ready one
bool hintAssign() {
    vector<char> done(N, 0); for (int i = 0; i < ns; i++) done[i] = 1; int left = N - ns;
    while (left) {
        bool prog = false;
        for (int i = ns; i < N; i++) if (!done[i] && hintIdx[i] >= 0) { auto& d = ders[i][hintIdx[i]]; if (done[d.a] && done[d.b]) { da[i] = d.a; db[i] = d.b; dop[i] = d.op; done[i] = 1; left--; prog = true; } }
        if (prog) continue;
        vector<pair<int, int>> rdy;
        for (int i = ns; i < N; i++) if (!done[i]) for (size_t k = 0; k < ders[i].size(); k++) if (done[ders[i][k].a] && done[ders[i][k].b]) rdy.push_back({i, (int)k});
        if (rdy.empty()) return false;
        auto [i, k] = rdy[rng() % rdy.size()]; auto& d = ders[i][k]; da[i] = d.a; db[i] = d.b; dop[i] = d.op; done[i] = 1; left--;
    }
    return true;
}
bool acyclic() {   // Kahn over the current assignment
    static int indeg[NMAX]; static vector<int> us[NMAX]; for (int i = 0; i < N; i++) { us[i].clear(); indeg[i] = 0; }
    for (int i = ns; i < N; i++) { us[da[i]].push_back(i); indeg[i]++; if (db[i] != da[i]) { us[db[i]].push_back(i); indeg[i]++; } }
    vector<int> q; for (int i = 0; i < ns; i++) q.push_back(i); int seen = 0;
    while (!q.empty()) { int x = q.back(); q.pop_back(); seen++; for (int u : us[x]) if (--indeg[u] == 0) q.push_back(u); }
    return seen == N;
}
void counts() { memset(cnt0, 0, sizeof cnt0); for (int i = ns; i < N; i++) { cnt0[da[i]]++; if (db[i] != da[i]) cnt0[db[i]]++; } }
// one beam run with the current assignment; returns true and fills order on success
int reachedLevel, maxLevelSize; bool cutHappened;
bool beam(int W, vector<int>& order, int tieMode) {
    counts(); int n = N - ns;
    vector<St> cur(1), nxt; St& s0 = cur[0]; memset(&s0, 0, sizeof s0);
    for (int i = 0; i < ns; i++) { s0.comp[i >> 6] |= 1ULL << (i & 63); s0.h ^= zob[i]; }
    memcpy(s0.cnt, cnt0, sizeof cnt0); s0.live = 0; for (int i = 0; i < ns; i++) if (cnt0[i]) s0.live++;
    if (s0.live > R) return false;
    reachedLevel = 0; maxLevelSize = 1; cutHappened = false;
    vector<Cand> cands;
    for (int lvl = 0; lvl < n; lvl++) {
        cands.clear();
        for (uint32_t si = 0; si < cur.size(); si++) {
            const St& s = cur[si]; size_t base = cands.size(); bool eager = false;
            for (int v = ns; v < N; v++) {
                if (has(s, v)) continue; int a = da[v], b = db[v]; if (!has(s, a) || !has(s, b)) continue;
                int dying = (s.cnt[a] == 1) + (b != a && s.cnt[b] == 1);
                bool leaf = cnt0[v] == 0;
                if (s.live - dying + 1 > R) continue;
                int lv = s.live - dying + (leaf ? 0 : 1);
                // secondary score: prefer opening values whose consumers are few (close sooner)
                int sc = tieMode == 1 ? cnt0[v] : tieMode == 2 ? -(int)cnt0[v] : 0;
                Cand c{si, (uint16_t)v, (int16_t)lv, s.h ^ zob[v], (uint32_t)rng(), sc};
                if (dying >= 1 || leaf) { cands.resize(base); cands.push_back(c); eager = true; break; }
                cands.push_back(c);
            }
            (void)eager;
        }
        if (cands.empty()) { reachedLevel = lvl; return false; }
        // dedup by hash (same downset), keep the best W by (live, sc, rnd)
        sort(cands.begin(), cands.end(), [](const Cand& x, const Cand& y) { return x.h < y.h; });
        size_t m = 0; for (size_t i = 0; i < cands.size(); i++) if (i == 0 || cands[i].h != cands[i - 1].h) cands[m++] = cands[i];
        cands.resize(m); maxLevelSize = max(maxLevelSize, (int)m);
        if ((int)m > W) { cutHappened = true;
            nth_element(cands.begin(), cands.begin() + W, cands.end(), [](const Cand& x, const Cand& y) { if (x.live != y.live) return x.live < y.live; if (x.sc != y.sc) return x.sc < y.sc; return x.rnd < y.rnd; });
            cands.resize(W); }
        nxt.resize(cands.size());
        for (size_t i = 0; i < cands.size(); i++) {
            const Cand& c = cands[i]; St& t = nxt[i]; t = cur[c.par]; int v = c.v, a = da[v], b = db[v];
            t.cnt[a]--; if (b != a) t.cnt[b]--; t.comp[v >> 6] |= 1ULL << (v & 63); t.ord[t.nc++] = v; t.live = c.live; t.h = c.h;
        }
        cur.swap(nxt); reachedLevel = lvl + 1;
    }
    order.clear(); for (int i = 0; i < n; i++) order.push_back(cur[0].ord[i]);
    return true;
}
// ---------------------------------------------------------------- set swaps: replace one single-use helper value by a new one
unordered_map<u64, int> IX; int SWP = 0;
void rebuildDers() {
    IX.clear(); for (int i = 0; i < N; i++) IX[val[i]] = i;
    ders.assign(N, {});
    auto add = [&](u64 r, char op, int a, int b) { if (r == 0 || r > L) return; auto it = IX.find(r); if (it == IX.end() || it->second < ns || it->second == a || it->second == b) return; ders[it->second].push_back({op, a, b}); };
    for (int a = 0; a < N; a++) for (int b = a; b < N; b++) { u64 x = val[a], y = val[b];
        add(x + y, '+', a, b); if (y <= L / x) add(x * y, '*', a, b);
        if (x > y) { add(x - y, '-', a, b); if (x % y == 0) add(x / y, '/', a, b); }
        else if (y > x) { add(y - x, '-', b, a); if (y % x == 0) add(y / x, '/', b, a); }
        else add(1, '/', a, b); }
}
struct Sw { int x, u; u64 y; char opy; int p, q; char opu; int ua, ub, r; };
unordered_map<u64, vector<Der>> PT;   // every value outside the set that one instruction can make from two set values
void buildPT() {
    PT.clear(); PT.reserve(N * N * 2);
    auto add = [&](u64 r, char op, int a, int b) { if (r == 0 || r > L || IX.count(r)) return; PT[r].push_back({op, a, b}); };
    for (int a = 0; a < N; a++) for (int b = a; b < N; b++) { u64 x = val[a], y = val[b];
        add(x + y, '+', a, b); if (y <= L / x) add(x * y, '*', a, b);
        if (x > y) { add(x - y, '-', a, b); if (x % y == 0) add(x / y, '/', a, b); }
        else if (y > x) { add(y - x, '-', b, a); if (y % x == 0) add(y / x, '/', b, a); } }
}
void buildSwaps(vector<Sw>& out) {
    out.clear(); static int uc[NMAX], uu[NMAX]; for (int i = 0; i < N; i++) uc[i] = 0;
    for (int u = ns; u < N; u++) { uc[da[u]]++; uu[da[u]] = u; if (db[u] != da[u]) { uc[db[u]]++; uu[db[u]] = u; } }
    for (int x = ns; x < N; x++) { if (isT[x] || uc[x] != 1) continue; int u = uu[x]; if (da[u] == db[u]) continue; u64 U = val[u];
        for (int r = 0; r < N; r++) { if (r == x || r == u) continue; u64 Rr = val[r];
            auto tryY = [&](u64 y, char opu, int ua, int ub) { if (y == 0 || y > L || IX.count(y)) return; auto it = PT.find(y); if (it == PT.end()) return;
                for (auto& d : it->second) { if (d.a == x || d.b == x || d.a == u || d.b == u) continue; out.push_back({x, u, y, d.op, d.a, d.b, opu, ua, ub, r}); } };
            if (U > Rr) tryY(U - Rr, '+', x, r);
            if (U + Rr <= L) tryY(U + Rr, '-', x, r);
            if (Rr > U) tryY(Rr - U, '-', r, x);
            if (U % Rr == 0) tryY(U / Rr, '*', x, r);
            if (Rr <= L / U) tryY(U * Rr, '/', x, r);
            if (Rr % U == 0) tryY(Rr / U, '/', r, x);
        } }
}
static inline bool accept(int c2, int cost) {
    auto u = []() { return (double)(rng() >> 11) / 9007199254740992.0; };
    if (!SOFT2) return c2 <= cost || u() < exp((cost - c2) / TEMP);
    int dO = c2 / 1000 - cost / 1000, dT = c2 % 1000 - cost % 1000;
    if (dO < 0) return true; if (dO > 0) return u() < exp(-dO / TEMP);
    return dT <= 0 || u() < exp(-dT / T2);
}
// ---------------------------------------------------------------- LNS with an exact window search
// cost of a full order = sum over steps of max(0, registers needed in that step - R)
int seqCost(const vector<int>& seq, vector<int>* need = nullptr) {
    static uint8_t c[NMAX]; memcpy(c, cnt0, sizeof cnt0); int live = 0; for (int i = 0; i < ns; i++) if (cnt0[i]) live++; int cost = 0;
    if (need) need->clear();
    for (int v : seq) { int a = da[v], b = db[v]; int dying = (c[a] == 1) + (b != a && c[b] == 1); int nd = live - dying + 1;
        cost += penTab[nd]; if (need) need->push_back(nd); c[a]--; if (b != a) c[b]--; live = live - dying + (cnt0[v] ? 1 : 0); }
    return cost;
}
struct WC { uint32_t par; uint16_t v; int16_t live; int32_t cost; u64 h; uint32_t rnd; };
// re-orders seq[lo, hi) optimally (exactly when no level is cut) for the soft cost; returns the new window cost
int windowOpt(vector<int>& seq, int lo, int hi, int W, bool& exact) {
    int n = seq.size(); static char inW[NMAX]; memset(inW, 0, sizeof inW); for (int i = lo; i < hi; i++) inW[seq[i]] = 1;
    vector<St> cur(1), nxt; St& s0 = cur[0]; memset(&s0, 0, sizeof s0);
    for (int i = 0; i < ns; i++) s0.comp[i >> 6] |= 1ULL << (i & 63);
    memcpy(s0.cnt, cnt0, sizeof cnt0); int live = 0; for (int i = 0; i < ns; i++) if (cnt0[i]) live++;
    for (int i = 0; i < lo; i++) { int v = seq[i], a = da[v], b = db[v]; int dying = (s0.cnt[a] == 1) + (b != a && s0.cnt[b] == 1); s0.cnt[a]--; if (b != a) s0.cnt[b]--; live = live - dying + (cnt0[v] ? 1 : 0); s0.comp[v >> 6] |= 1ULL << (v & 63); }
    s0.live = live; s0.h = 0; s0.nc = 0; vector<int> costs(1, 0), ncosts; vector<WC> cands; exact = true; (void)n;
    vector<int> wv(seq.begin() + lo, seq.begin() + hi);
    for (int lvl = 0; lvl < hi - lo; lvl++) {
        cands.clear();
        for (uint32_t si = 0; si < cur.size(); si++) {
            const St& s = cur[si]; size_t base = cands.size();
            for (int v : wv) {
                if (has(s, v)) continue; int a = da[v], b = db[v]; if (!has(s, a) || !has(s, b)) continue;
                int dying = (s.cnt[a] == 1) + (b != a && s.cnt[b] == 1); bool leaf = cnt0[v] == 0; int nd = s.live - dying + 1;
                WC c{si, (uint16_t)v, (int16_t)(s.live - dying + (leaf ? 0 : 1)), costs[si] + penTab[nd], s.h ^ zob[v], (uint32_t)rng()};
                if (dying >= 1 || (leaf && nd <= R)) { cands.resize(base); cands.push_back(c); break; }
                cands.push_back(c);
            }
        }
        if (cands.empty()) return 1 << 29;
        sort(cands.begin(), cands.end(), [](const WC& x, const WC& y) { if (x.h != y.h) return x.h < y.h; if (x.cost != y.cost) return x.cost < y.cost; return x.rnd < y.rnd; });
        size_t m = 0; for (size_t i = 0; i < cands.size(); i++) if (i == 0 || cands[i].h != cands[i - 1].h) cands[m++] = cands[i];
        cands.resize(m);
        if ((int)m > W) { exact = false; nth_element(cands.begin(), cands.begin() + W, cands.end(), [](const WC& x, const WC& y) { if (x.cost != y.cost) return x.cost < y.cost; if (x.live != y.live) return x.live < y.live; return x.rnd < y.rnd; }); cands.resize(W); }
        nxt.resize(cands.size()); ncosts.resize(cands.size());
        for (size_t i = 0; i < cands.size(); i++) { const WC& c = cands[i]; St& t = nxt[i]; t = cur[c.par]; int v = c.v, a = da[v], b = db[v];
            t.cnt[a]--; if (b != a) t.cnt[b]--; t.comp[v >> 6] |= 1ULL << (v & 63); t.ord[t.nc++] = v; t.live = c.live; t.h = c.h; ncosts[i] = c.cost; }
        cur.swap(nxt); costs.swap(ncosts);
    }
    size_t bi = 0; for (size_t i = 1; i < cur.size(); i++) if (costs[i] < costs[bi]) bi = i;
    for (int i = lo; i < hi; i++) seq[i] = cur[bi].ord[i - lo];
    return costs[bi];
}
// start order: Kahn with priority = position in the hinted program (new values right after their operands)
vector<int> startOrder(const vector<double>& prio) {
    vector<int> seq; vector<char> done(N, 0); for (int i = 0; i < ns; i++) done[i] = 1;
    for (int k = ns; k < N; k++) { int best = -1; for (int i = ns; i < N; i++) if (!done[i] && done[da[i]] && done[db[i]] && (best < 0 || prio[i] < prio[best])) best = i; if (best < 0) return {}; done[best] = 1; seq.push_back(best); }
    return seq;
}
bool lns(vector<int>& seq, int W, int wmin, int wmax, double tmax, const string& id) {
    counts(); int n = seq.size(); int cost = seqCost(seq); double t0 = now(), lastRep = t0; long it = 0, win = 0, sw = 0, swAcc = 0, inexact = 0, rl = 0, rlAcc = 0; int bestCost = cost;
    cerr << id << " lns start cost " << cost << endl; vector<int> need;
    vector<int> flexv; for (int i = ns; i < N; i++) if (ders[i].size() > 1) flexv.push_back(i);
    vector<int> pos(N, -1); vector<Sw> swaps; long swTry = 0, swAcc2 = 0, swapsBuiltAt = -1000;
    if (SWP) { rebuildDers(); buildPT(); }
    while (cost >= OVER && now() - t0 < tmax) {
        it++;
        // window around an overflowing step (2 of 3) or anywhere
        seqCost(seq, &need); int w = wmin + rng() % (wmax - wmin + 1); if (w > n) w = n; int c0;
        if (rng() % 3) { vector<int> hot; for (int i = 0; i < n; i++) if (need[i] > R) hot.push_back(i); c0 = hot[rng() % hot.size()] - (int)(rng() % w); } else c0 = rng() % n;
        int lo = max(0, min(n - w, c0)), hi = lo + w;
        int before = 0; for (int i = lo; i < hi; i++) before += penTab[need[i]];
        vector<int> save(seq.begin() + lo, seq.begin() + hi); bool exact; int after = windowOpt(seq, lo, hi, W, exact); win++; if (!exact) inexact++;
        if (after > before) copy(save.begin(), save.end(), seq.begin() + lo); else cost += after - before;
        // derivation switches: keep if the full cost does not get worse
        for (int i = 0; i < n; i++) pos[seq[i]] = i; for (int i = 0; i < ns; i++) pos[i] = -1;
        for (int k = 0; k < 60 && cost >= OVER && !flexv.empty(); k++) {
            int i = flexv[rng() % flexv.size()]; auto& d = ders[i][rng() % ders[i].size()]; if (d.a == da[i] && d.b == db[i] && d.op == dop[i]) continue;
            if (pos[d.a] >= pos[i] || pos[d.b] >= pos[i]) continue; sw++;
            int oa = da[i], ob = db[i]; char oo = dop[i]; da[i] = d.a; db[i] = d.b; dop[i] = d.op; counts(); int c2 = seqCost(seq);
            if (c2 <= cost) { if (c2 < cost || rng() % 4 == 0) { cost = c2; swAcc++; continue; } }
            da[i] = oa; db[i] = ob; dop[i] = oo; counts();
        }
        // long-range moves: relocate one value anywhere between its operands and its first use, optionally with another derivation
        {
            auto refresh = [&]() { for (int i = 0; i < ns; i++) pos[i] = -1; for (int i = 0; i < n; i++) pos[seq[i]] = i; };
            refresh(); seqCost(seq, &need); vector<int> hot; for (int i = 0; i < n; i++) if (need[i] > R) hot.push_back(i);
            static int lu[NMAX], cul[NMAX], us[NMAX];
            if (SWP && it - swapsBuiltAt >= 50) { buildSwaps(swaps); swapsBuiltAt = it; }
            for (int k = 0; k < RELOC && cost >= OVER; k++) {
                if (SWP && !swaps.empty() && (int)(rng() % 100) < SWP) {
                    const Sw c = swaps[rng() % swaps.size()]; int x = c.x, u = c.u;
                    if (!((da[u] == x) ^ (db[u] == x))) continue; int nuse = 0; for (int w = ns; w < N; w++) if (da[w] == x || db[w] == x) nuse++; if (nuse != 1) continue;
                    if (IX.count(c.y)) continue;
                    int p = pos[x]; auto pp = [&](int w) { int q = pos[w]; return q > p ? q - 1 : q; };
                    int lo = max(pp(c.p), pp(c.q)) + 1, hi = pp(u); if (pp(c.r) >= hi || lo > hi) continue;
                    int q = (rng() & 1) ? hi : lo + rng() % (hi - lo + 1);
                    u64 ov = val[x]; int oa = da[x], ob = db[x], ua = da[u], ub = db[u]; char oo = dop[x], uo = dop[u];
                    seq.erase(seq.begin() + p); seq.insert(seq.begin() + q, x);
                    val[x] = c.y; da[x] = c.p; db[x] = c.q; dop[x] = c.opy; da[u] = c.ua; db[u] = c.ub; dop[u] = c.opu; counts(); swTry++;
                    int c2 = seqCost(seq);
                    if (c2 == cost ? rng() % 10 == 0 : accept(c2, cost)) {
                        swAcc2++; cost = c2; if (cost < bestCost) bestCost = cost; rebuildDers(); buildPT(); buildSwaps(swaps); swapsBuiltAt = it;
                        flexv.clear(); for (int i = ns; i < N; i++) if (ders[i].size() > 1) flexv.push_back(i);
                        refresh(); seqCost(seq, &need); hot.clear(); for (int i = 0; i < n; i++) if (need[i] > R) hot.push_back(i);
                    } else { seq.erase(seq.begin() + q); seq.insert(seq.begin() + p, x); val[x] = ov; da[x] = oa; db[x] = ob; dop[x] = oo; da[u] = ua; db[u] = ub; dop[u] = uo; counts(); }
                    continue;
                }
                if ((int)(rng() % 100) < BLK) {
                    // block move: a contiguous run, or one value plus everything that exists only to build it, moved as one piece
                    static char inB[NMAX]; static int inUse[NMAX], posR[NMAX]; memset(inB, 0, sizeof inB); vector<int> B, rest;
                    int kind = CONE ? rng() % 4 : rng() % 2, tpos = -1; if (hot.empty() && kind >= 2) kind -= 2;
                    if (kind >= 2) {
                        // cone moves at an overflow step t: (2) push a live value and everything built from it so far to after t,
                        // (3) pull the later users of a live value, with whatever they still need, to before t
                        int t = hot[rng() % hot.size()]; int nc = 0; tpos = t;
                        for (int i = 0; i < N; i++) lu[i] = -1;
                        for (int u = ns; u < N; u++) { int p = pos[u]; if (p > lu[da[u]]) lu[da[u]] = p; if (p > lu[db[u]]) lu[db[u]] = p; }
                        for (int i = 0; i < N; i++) if (pos[i] <= t && lu[i] > t && (kind == 3 || i >= ns)) cul[nc++] = i;
                        if (!nc) continue; int x = cul[rng() % nc];
                        if (kind == 2) { inB[x] = 1; B.push_back(x); for (int i = pos[x] + 1; i <= t; i++) { int w = seq[i]; if (inB[da[w]] || inB[db[w]]) { inB[w] = 1; B.push_back(w); } } }
                        else { for (int u = ns; u < N; u++) if ((da[u] == x || db[u] == x) && pos[u] > t) inB[u] = 1;
                            for (int i = n - 1; i > t; i--) { int w = seq[i]; if (!inB[w]) continue; int o = da[w]; if (o >= ns && pos[o] > t) inB[o] = 1; o = db[w]; if (o >= ns && pos[o] > t) inB[o] = 1; }
                            for (int i = t + 1; i < n; i++) if (inB[seq[i]]) B.push_back(seq[i]); }
                        if (B.empty() || (int)B.size() > CONE) continue; cn++;
                    }
                    else if (kind == 0) { int len = 2 + rng() % 14; if (len >= n) continue; int i0 = rng() % (n - len + 1); for (int i = i0; i < i0 + len; i++) { B.push_back(seq[i]); inB[seq[i]] = 1; } }
                    else {
                        int v = seq[rng() % n];
                        if (!hot.empty() && (rng() & 1)) { int t = hot[rng() % hot.size()]; int lo2 = max(0, t - 5), hi2 = min(n - 1, t + 60); v = seq[lo2 + rng() % (hi2 - lo2 + 1)]; }
                        memset(inUse, 0, sizeof(int) * N); vector<int> rb; rb.push_back(v); inB[v] = 1; inUse[da[v]]++; if (db[v] != da[v]) inUse[db[v]]++;
                        for (int i = pos[v] - 1; i >= 0 && (int)rb.size() < 40; i--) { int w = seq[i]; if (cnt0[w] && inUse[w] == cnt0[w]) { inB[w] = 1; rb.push_back(w); inUse[da[w]]++; if (db[w] != da[w]) inUse[db[w]]++; } }
                        B.assign(rb.rbegin(), rb.rend());
                    }
                    for (int i = 0; i < n; i++) if (!inB[seq[i]]) { posR[seq[i]] = rest.size(); rest.push_back(seq[i]); }
                    int lo = 0, hi = rest.size();
                    for (int m : B) { int o = da[m]; if (o >= ns && !inB[o]) lo = max(lo, posR[o] + 1); o = db[m]; if (o >= ns && !inB[o]) lo = max(lo, posR[o] + 1); }
                    for (int u : rest) if (inB[da[u]] || inB[db[u]]) hi = min(hi, posR[u]);
                    if (lo > hi) continue; int rr = rng() % 4; int q = rr == 0 ? hi : rr == 1 ? lo : lo + rng() % (hi - lo + 1);
                    if (kind == 2) { int tq = 0; for (int i = 0; i <= tpos; i++) if (!inB[seq[i]]) tq++; int l2 = max(lo, tq); if (l2 > hi) continue; q = (rng() & 1) ? l2 : l2 + rng() % (hi - l2 + 1); }
                    if (kind == 3) { int tq = 0; for (int i = 0; i < tpos; i++) if (!inB[seq[i]]) tq++; int h2 = min(hi, tq); if (lo > h2) continue; q = (rng() & 1) ? h2 : lo + rng() % (h2 - lo + 1); }
                    vector<int> ns2; ns2.reserve(n); ns2.insert(ns2.end(), rest.begin(), rest.begin() + q); ns2.insert(ns2.end(), B.begin(), B.end()); ns2.insert(ns2.end(), rest.begin() + q, rest.end());
                    if (ns2 == seq) continue; bk++; int c2 = seqCost(ns2);
                    if (accept(c2, cost)) { if (c2 != cost) bkAcc++; if (kind >= 2 && c2 != cost) cnAcc++; cost = c2; seq.swap(ns2); if (cost < bestCost) bestCost = cost; refresh(); seqCost(seq, &need); hot.clear(); for (int i = 0; i < n; i++) if (need[i] > R) hot.push_back(i); }
                    continue;
                }
                int v = -1, mode = rng() % 3, x = -1;
                if (!hot.empty() && rng() % 10 < 7) {
                    int t = hot[rng() % hot.size()]; int nc = 0;
                    for (int i = 0; i < N; i++) lu[i] = -1;
                    for (int u = ns; u < N; u++) { int p = pos[u]; if (p > lu[da[u]]) lu[da[u]] = p; if (p > lu[db[u]]) lu[db[u]] = p; }
                    for (int i = 0; i < N; i++) if (pos[i] <= t && lu[i] > t) cul[nc++] = i;
                    if (!nc) continue; x = cul[rng() % nc];
                    if (mode == 0 && x < ns) mode = 1;
                    if (mode == 0) v = x; else { int nu = 0; for (int u = ns; u < N; u++) if ((da[u] == x || db[u] == x) && pos[u] > t) us[nu++] = u; if (!nu) continue; v = us[rng() % nu]; }
                } else v = seq[rng() % n];
                int nd = -1;
                if (mode == 2) { if (ders[v].size() < 2) continue; for (int tr = 0; tr < 4; tr++) { nd = rng() % ders[v].size(); auto& d = ders[v][nd]; if (x >= 0 && (d.a == x || d.b == x)) continue; break; }
                    auto& d = ders[v][nd]; if (d.a == da[v] && d.b == db[v] && d.op == dop[v]) continue; }
                int A = nd < 0 ? da[v] : ders[v][nd].a, B = nd < 0 ? db[v] : ders[v][nd].b; int p = pos[v];
                auto pp = [&](int u) { int q = pos[u]; return q > p ? q - 1 : q; };
                if (A == v || B == v) continue;
                int lo = max(pp(A), pp(B)) + 1, hi = n - 1;
                for (int u = ns; u < N; u++) if (da[u] == v || db[u] == v) hi = min(hi, pp(u));
                if (lo > hi) continue;
                int q; int r = rng() % 2;
                if (x >= 0 && mode == 0 && r) q = hi; else if (x >= 0 && mode == 1 && r) q = lo; else if (mode == 2 && r && p >= lo && p <= hi) q = p; else q = lo + rng() % (hi - lo + 1);
                if (q == p && nd < 0) continue;
                rl++; seq.erase(seq.begin() + p); seq.insert(seq.begin() + q, v);
                int oa = da[v], ob = db[v]; char oo = dop[v]; if (nd >= 0) { da[v] = A; db[v] = B; dop[v] = ders[v][nd].op; counts(); }
                int c2 = seqCost(seq);
                if (accept(c2, cost)) { if (c2 != cost) rlAcc++; cost = c2; refresh(); seqCost(seq, &need); hot.clear(); for (int i = 0; i < n; i++) if (need[i] > R) hot.push_back(i); if (cost < bestCost) bestCost = cost; }
                else { seq.erase(seq.begin() + q); seq.insert(seq.begin() + p, v); if (nd >= 0) { da[v] = oa; db[v] = ob; dop[v] = oo; counts(); } }
            }
        }
        if (now() - lastRep > 15) { lastRep = now(); cerr << id << " t " << (int)(now() - t0) << " windows " << win << " (cut " << inexact << ") switches " << sw << "/" << swAcc << " cost " << cost << " best " << bestCost << " reloc " << rl << "/" << rlAcc << " blk " << bk << "/" << bkAcc << " cone " << cn << "/" << cnAcc << " swaps " << swaps.size() << " tried " << swTry << " acc " << swAcc2 << endl; }
    }
    cerr << id << " lns end best " << bestCost << " reloc " << rl << "/" << rlAcc << " cost " << cost << " windows " << win << " (cut " << inexact << ") switches " << sw << "/" << swAcc << " secs " << now() - t0 << endl;
    return cost < OVER;
}
int main(int argc, char** argv) {
    int W = 20000, Wn = 300; double tmax = 120; int onlyR = 0; bool LNS = false; int wmin = 20, wmax = 45;
    for (int i = 1; i < argc; i++) { string a = argv[i];
        if (a == "--cone") CONE = atoi(argv[++i]); else if (a == "--W") W = atoi(argv[++i]); else if (a == "--Wn") Wn = atoi(argv[++i]); else if (a == "--lns") LNS = true; else if (a == "--soft") SOFT = true; else if (a == "--soft2") SOFT2 = 1; else if (a == "--T2") T2 = atof(argv[++i]); else if (a == "--blk") BLK = atoi(argv[++i]); else if (a == "--swp") SWP = atoi(argv[++i]); else if (a == "--reloc") RELOC = atoi(argv[++i]); else if (a == "--T") TEMP = atof(argv[++i]); else if (a == "--wmin") wmin = atoi(argv[++i]); else if (a == "--wmax") wmax = atoi(argv[++i]); else if (a == "--tmax") tmax = atof(argv[++i]);
        else if (a == "--R") onlyR = atoi(argv[++i]); else if (a == "--seed") rng.seed(atoll(argv[++i])); }
    for (int i = 0; i < NMAX; i++) zob[i] = rng();
    string line;
    while (getline(cin, line)) {
        istringstream is(line); string tag, id; is >> tag;
        if (tag == "H") { hint.clear(); hintPos.clear(); int k; is >> id >> k; for (int i = 0; i < k; i++) { string op; u64 a, b, v; is >> op >> a >> b >> v; if (!hint.count(v)) { hint[v] = {(u64)op[0], a, b}; hintPos[v] = i; } } continue; }
        if (tag != "S") continue; is >> id >> L;
        int k; is >> k; ns = k; val.clear(); for (int i = 0; i < k; i++) { u64 v; is >> v; val.push_back(v); }
        is >> k; vector<u64> tg(k); for (auto& t : tg) is >> t;
        is >> k; for (int i = 0; i < k; i++) { u64 v; is >> v; if (find(val.begin(), val.end(), v) == val.end()) val.push_back(v); }
        N = val.size(); if (N > NMAX) { cout << "NO " << id << " too-big" << endl; continue; }
        unordered_map<u64, int> ix; for (int i = 0; i < N; i++) ix[val[i]] = i;
        isT.assign(N, 0); bool miss = false; for (u64 t : tg) { auto it = ix.find(t); if (it == ix.end()) miss = true; else isT[it->second] = 1; }
        if (miss) { cout << "NO " << id << " target-missing" << endl; continue; }
        ders.assign(N, {}); int nd = 0;
        auto add = [&](u64 r, char op, int a, int b) { if (r == 0 || r > L) return; auto it = ix.find(r); if (it == ix.end() || it->second < ns || it->second == a || it->second == b) return; ders[it->second].push_back({op, a, b}); nd++; };
        for (int a = 0; a < N; a++) for (int b = a; b < N; b++) { u64 x = val[a], y = val[b];
            add(x + y, '+', a, b); if (y <= L / x) add(x * y, '*', a, b);
            if (x > y) { add(x - y, '-', a, b); if (x % y == 0) add(x / y, '/', a, b); }
            else if (y > x) { add(y - x, '-', b, a); if (y % x == 0) add(y / x, '/', b, a); }
            else add(1, '/', a, b); }
        int flex = 0; for (int i = ns; i < N; i++) if (ders[i].size() > 1) flex++;
        for (int i = 0; i < N; i++) { hintIdx[i] = -1; auto it = hint.find(val[i]); if (it == hint.end() || i < ns) continue;
            for (size_t k = 0; k < ders[i].size(); k++) { auto& d = ders[i][k]; u64 x = val[d.a], y = val[d.b]; bool comm = d.op == '+' || d.op == '*';
                if ((u64)d.op == it->second[0] && ((x == it->second[1] && y == it->second[2]) || (comm && x == it->second[2] && y == it->second[1]))) hintIdx[i] = k; } }
        int nh = 0; for (int i = ns; i < N; i++) if (hintIdx[i] >= 0) nh++;
        double t0 = now(); bool ok = false; vector<int> order; R = onlyR ? onlyR : 48; int tr = 0, bestLvl = 0;
        if (!hintAssign()) { cout << "NO " << id << " not-derivable" << endl; continue; }
        if (LNS) {
            OVER = (SOFT || SOFT2) ? 1000 : 1; if (TEMP < 0) TEMP = SOFT ? 5 : 0.25;
            for (int nd = 0; nd < 512; nd++) { int ov = max(0, nd - R); penTab[nd] = SOFT ? 1000 * ov + (nd >= R ? 10 : 0) + (nd >= R - 1 ? 3 : 0) + (nd >= R - 2 ? 1 : 0) : SOFT2 ? 1000 * ov + (nd >= R ? 2 : 0) + (nd == R - 1 ? 1 : 0) : ov; }
            vector<double> prio(N, 0); vector<char> dn(N, 0);
            for (int i = ns; i < N; i++) { auto it = hintPos.find(val[i]); prio[i] = it == hintPos.end() ? -1 : it->second; }
            for (int rep = 0; rep < N; rep++) for (int i = ns; i < N; i++) if (prio[i] < 0) { double pa = da[i] < ns ? 0 : prio[da[i]], pb = db[i] < ns ? 0 : prio[db[i]]; if (pa >= 0 && pb >= 0) prio[i] = max(pa, pb) + 0.5; }
            counts(); vector<int> seq = startOrder(prio); if (seq.empty()) { cout << "NO " << id << " no-start-order" << endl; continue; }
            ok = lns(seq, W, wmin, wmax, tmax, id); order = seq;
            if (ok) { cout << "OK " << id << " " << N - ns << endl; for (int v : order) cout << dop[v] << " " << val[da[v]] << " " << val[db[v]] << " " << val[v] << endl; }
            else { cout << "NO " << id << " n " << N - ns << " lns R " << R << " secs " << now() - t0 << endl; cout << "PART " << id << " " << N - ns << endl; for (int v : order) cout << dop[v] << " " << val[da[v]] << " " << val[db[v]] << " " << val[v] << endl; }
            cout.flush(); continue;
        }
        // stage 1: the start assignment with the wide beam
        for (int m = 0; m < 3 && !ok; m++) { ok = beam(W, order, m); bestLvl = max(bestLvl, reachedLevel); cerr << id << " start mode " << m << " level " << reachedLevel << "/" << N - ns << " maxLevel " << maxLevelSize << (cutHappened ? "" : " EXACT") << endl; }
        // stage 2: local search over the assignment, scored by how far a narrow beam gets
        auto eval = [&](int& lvl) { bool o = false; lvl = 0; for (int m = 0; m < 2 && !o; m++) { o = beam(Wn, order, m); lvl = max(lvl, reachedLevel); } return o; };
        int curL = 0; if (!ok) ok = eval(curL);
        int acc = 0, rej = 0; double lastRep = now(); vector<int> flexv; for (int i = ns; i < N; i++) if (ders[i].size() > 1) flexv.push_back(i);
        while (!ok && now() - t0 < tmax && !flexv.empty()) {
            tr++; int i = flexv[rng() % flexv.size()]; auto& d = ders[i][rng() % ders[i].size()]; if (d.a == da[i] && d.b == db[i] && d.op == dop[i]) continue;
            int oa = da[i], ob = db[i]; char oo = dop[i]; da[i] = d.a; db[i] = d.b; dop[i] = d.op;
            if (!acyclic()) { da[i] = oa; db[i] = ob; dop[i] = oo; continue; }
            int l2; bool o2 = eval(l2);
            if (o2) { ok = true; break; }
            double T = 3.0 * (1.0 - (now() - t0) / tmax) + 0.3;
            if (l2 >= curL || (double)(rng() % 1000000) / 1e6 < exp((l2 - curL) / T)) { curL = l2; acc++; if (l2 > bestLvl) { bestLvl = l2; } }
            else { da[i] = oa; db[i] = ob; dop[i] = oo; rej++; }
            if (now() - lastRep > 20) { lastRep = now(); cerr << id << " t " << (int)(now() - t0) << " iters " << tr << " acc " << acc << " cur " << curL << " best " << bestLvl << "/" << N - ns << endl;
                bool o3 = beam(W, order, tr % 3); if (o3) { ok = true; break; } }
        }
        cerr << id << " hints " << nh << " flex " << flex << " derivs " << nd << endl;
        if (ok) { cout << "OK " << id << " " << N - ns << endl; for (int v : order) cout << dop[v] << " " << val[da[v]] << " " << val[db[v]] << " " << val[v] << endl; }
        else cout << "NO " << id << " n " << N - ns << " iters " << tr << " bestLevel " << bestLvl << " R " << R << " secs " << now() - t0 << endl;
        cout.flush();
    }
}