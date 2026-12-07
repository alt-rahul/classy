// land48.cpp - register landing for value sets that are shorter than the store but do not fit 48
// registers. Own code (round 12 regwall). The order/recipe annealer core (shift, drag, recipe
// switch, overflow energy) is the round 9 fit48.cpp (research/round9/regwall, our own code). New:
//   * superset annealing: the node universe is the current set plus "spare" values (values one step
//     from the set that give some value of the set a new recipe). Only ACTIVE nodes are in the order.
//     A recipe switch that reads an inactive node activates it (and the inactive nodes its recipe
//     needs), inserted right before the reader; values that lose their last reader drop out. So the
//     value set is chosen by the recipes, inside the annealer, with a cap on the number of active
//     values (length cap Lt, soft penalty LAMBDA per value above it).
//   * rounds: after each round the spares are regenerated around the current active set, aimed at the
//     readers of the values alive across overflow steps (the register bottleneck).
//   * optional rematerialisation clones (--remat R): R extra copies of hot values may be computed a
//     second time; readers may read either copy. A copy costs one instruction like any value.
//
// Model (= src/validate.py): a value occupies a register from the step after it is made (starts: from
// step 0) until its last read; a step needs (#values alive across it) + 1 <= NREG.
//
// stdin:  L k nt Lt
//         k start values
//         nt targets
//         n, then n lines "v op a b" (initial set, by value, in a valid order)
// args:   --secs S --seed X --round R(secs per round) --spares K --lambda X --T0 --T1 --cycles
//         --dragp P --recp P --remat R --nreg 48 --log 1
// stdout: "RESULT peak M over npeak E" then M lines "v op a b" (best state with M <= Lt)
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64;
typedef unsigned __int128 u128;

struct Rec { char op; int a, b; };

static u64 LIM;
static int K0, NREG = 48, C = 47, Lt;
static vector<u64> startv, targetv;
static double LAMBDA = 30.0, BASE = 6.0;
static mt19937_64 rng;
static inline int rndi(int n) { return (int)(rng() % (u64)n); }
static inline double rndu() { return (rng() >> 11) * (1.0 / 9007199254740992.0); }
static double now_s() { return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }

// ---------------------------------------------------------------- node universe of a round
static int N;                                  // nodes: 0..K0-1 starts, then computed
static vector<u64> val;
static unordered_map<u64, int> vidx;
static vector<char> is_target;
static vector<int> clone_of;                   // -1, or the node this one is a copy of
static vector<vector<Rec>> alts;
static vector<vector<pair<int, int>>> readUse;  // node x -> (v, r): alts[v][r] reads x
static vector<int> ridx;
static vector<char> act;
static vector<int> ord, pos;
static vector<vector<int>> users;              // active users (current recipes of active nodes)
static vector<int> stp, lastu, diff_, live;
static vector<double> wtab;
static int M;

static inline const Rec& rec(int u) { return alts[u][ridx[u]]; }

static void rebuild_pos() {
    for (int i = 0; i < N; i++) pos[i] = -1;
    for (int t = 0; t < (int)ord.size(); t++) pos[ord[t]] = t;
    M = (int)ord.size();
}
static void rebuild_users() {
    for (int i = 0; i < N; i++) users[i].clear();
    for (int u : ord) { const Rec& r = rec(u); users[r.a].push_back(u); if (r.b != r.a) users[r.b].push_back(u); }
}

struct Ev { double E; int peak, npeak, over; };
static Ev eval() {
    M = (int)ord.size();
    for (int i = 0; i < N; i++) { lastu[i] = -1; stp[i] = -2; }
    for (int t = 0; t < M; t++) {
        int u = ord[t]; stp[u] = t;
        const Rec& r = rec(u); lastu[r.a] = t; lastu[r.b] = t;
    }
    for (int i = 0; i <= M; i++) diff_[i] = 0;
    for (int i = 0; i < K0; i++) { stp[i] = -1; if (lastu[i] > 0) { diff_[0]++; diff_[lastu[i]]--; } }
    for (int t = 0; t < M; t++) { int u = ord[t]; if (lastu[u] > t + 1) { diff_[t + 1]++; diff_[lastu[u]]--; } }
    Ev r{0.0, 0, 0, 0};
    int cur = 0;
    for (int i = 0; i < M; i++) {
        cur += diff_[i]; live[i] = cur; r.E += wtab[cur];
        if (cur > r.peak) { r.peak = cur; r.npeak = 1; } else if (cur == r.peak) r.npeak++;
        if (cur > C) r.over += cur - C;
    }
    r.peak += 1;
    if (M > Lt) r.E += LAMBDA * (M - Lt);
    return r;
}

static void shift(int t, int t2) {
    int u = ord[t];
    if (t2 > t) { for (int i = t; i < t2; i++) { ord[i] = ord[i + 1]; pos[ord[i]] = i; } }
    else { for (int i = t; i > t2; i--) { ord[i] = ord[i - 1]; pos[ord[i]] = i; } }
    ord[t2] = u; pos[u] = t2;
}
static inline int lo_of(int u) {
    const Rec& x = rec(u);
    return max(x.a >= K0 ? pos[x.a] : -1, x.b >= K0 ? pos[x.b] : -1) + 1;
}
static inline int hi_of(int u) {
    int h = M - 1;
    for (int w : users[u]) if (pos[w] - 1 < h) h = pos[w] - 1;
    return h;
}
static vector<char> flag;
static vector<int> segA, segB, saved;
static int seg_lo;
static void drag(int t, int t2) {
    int u = ord[t];
    int lo = min(t, t2), hi = max(t, t2);
    seg_lo = lo;
    saved.assign(ord.begin() + lo, ord.begin() + hi + 1);
    segA.clear(); segB.clear();
    if (t2 < t) {
        const Rec& r = rec(u); flag[r.a] = 1; flag[r.b] = 1;
        for (int i = t - 1; i >= t2; i--) {
            int x = ord[i];
            if (flag[x]) { segA.push_back(x); const Rec& q = rec(x); flag[q.a] = 1; flag[q.b] = 1; }
            else segB.push_back(x);
        }
        flag[r.a] = 0; flag[r.b] = 0;
        for (int i = t2; i <= t; i++) { int x = ord[i]; const Rec& q = rec(x); flag[q.a] = 0; flag[q.b] = 0; flag[x] = 0; }
        int w = t2;
        for (int i = (int)segA.size() - 1; i >= 0; i--) ord[w++] = segA[i];
        ord[w++] = u;
        for (int i = (int)segB.size() - 1; i >= 0; i--) ord[w++] = segB[i];
    } else {
        flag[u] = 1;
        for (int i = t + 1; i <= t2; i++) {
            int x = ord[i]; const Rec& q = rec(x);
            if (flag[q.a] || flag[q.b]) { segA.push_back(x); flag[x] = 1; } else segB.push_back(x);
        }
        flag[u] = 0; for (int x : segA) flag[x] = 0;
        int w = t;
        for (int x : segB) ord[w++] = x;
        ord[w++] = u;
        for (int x : segA) ord[w++] = x;
    }
    for (int i = lo; i <= hi; i++) pos[ord[i]] = i;
}
static void undrag() { for (size_t i = 0; i < saved.size(); i++) { ord[seg_lo + i] = saved[i]; pos[saved[i]] = seg_lo + (int)i; } }

static bool check_state(const char* where) {
    vector<char> seen(N, 0);
    for (int i = 0; i < K0; i++) seen[i] = 1;
    for (int t = 0; t < (int)ord.size(); t++) {
        int u = ord[t];
        if (!act[u]) { fprintf(stderr, "[%s] inactive in ord\n", where); return false; }
        const Rec& r = rec(u);
        if (!seen[r.a] || !seen[r.b]) { fprintf(stderr, "[%s] operand not before node %d\n", where, u); return false; }
        seen[u] = 1;
    }
    int na = 0; for (int i = K0; i < N; i++) if (act[i]) na++;
    if (na != (int)ord.size()) { fprintf(stderr, "[%s] act count\n", where); return false; }
    for (int i = K0; i < N; i++) if (is_target[i] && !act[i]) { fprintf(stderr, "[%s] target inactive\n", where); return false; }
    for (int u : ord) if (!is_target[u] && users[u].empty()) { fprintf(stderr, "[%s] dead active node\n", where); return false; }
    return true;
}

// ---------------------------------------------------------------- recipe move with (de)activation
static vector<int> sv_ord, sv_ridx; static vector<char> sv_act;
static vector<char> inCone; static vector<int> cone;
static int coneRoot;
static bool need(int x, int depth) {
    if (x < K0 || act[x] || inCone[x]) return x != coneRoot;
    if (depth > 3) return false;
    // prefer a recipe whose operands are all present (starts / active / already in cone), not the root
    vector<int> opts;
    for (int r = 0; r < (int)alts[x].size(); r++) {
        const Rec& q = alts[x][r];
        if (q.a == coneRoot || q.b == coneRoot) continue;
        bool ok = (q.a < K0 || act[q.a] || inCone[q.a] == 1) && (q.b < K0 || act[q.b] || inCone[q.b] == 1);
        if (ok) opts.push_back(r);
    }
    inCone[x] = 2;   // in progress (cycle guard)
    if (!opts.empty()) ridx[x] = opts[rndi((int)opts.size())];
    else {
        const Rec& q = rec(x);
        if (q.a == coneRoot || q.b == coneRoot) { inCone[x] = 0; return false; }
        for (int y : {q.a, q.b}) {
            if (y >= K0 && inCone[y] == 2) { inCone[x] = 0; return false; }
            if (!need(y, depth + 1)) { inCone[x] = 0; return false; }
        }
    }
    inCone[x] = 1; cone.push_back(x);
    return true;
}
static vector<char> rmFlag;
// switch active node u to recipe nr; returns false (state unchanged) if impossible
static bool recipe_switch(int u, int nr) {
    sv_ord = ord; sv_ridx = ridx; sv_act = act;
    int p = pos[u];
    int oldr = ridx[u];
    ridx[u] = nr;
    const Rec& q = alts[u][nr];
    cone.clear(); coneRoot = u;
    bool ok = true;
    for (int y : {q.a, q.b}) if (!need(y, 0)) { ok = false; break; }
    for (int x : cone) inCone[x] = 0;
    if (!ok) { ridx = sv_ridx; for (int x : cone) inCone[x] = 0; return false; }
    // insertion window (coordinates of ord without u)
    int loO = -1;
    auto upd = [&](int y) { if (y >= K0 && act[y]) { if (y == u) loO = INT_MAX; else loO = max(loO, pos[y]); } };
    upd(q.a); upd(q.b);
    for (int x : cone) { const Rec& r = rec(x); upd(r.a); upd(r.b); }
    if (loO == INT_MAX) { ridx = sv_ridx; return false; }
    int lo = (loO > p ? loO - 1 : loO) + 1;
    int hi = M - 1;   // insertion index in ord-without-u (size M-1): 0..M-1
    for (int w : users[u]) hi = min(hi, pos[w] - 1);
    if (lo > hi) { ridx = sv_ridx; return false; }
    int t2;
    int pp = min(max(p, lo), hi);
    if (rndi(2)) t2 = pp; else t2 = lo + rndi(hi - lo + 1);
    // build the new order
    vector<int> no; no.reserve(M + cone.size());
    for (int t = 0; t < M; t++) {
        if (t == p) continue;
        if ((int)no.size() == t2) { for (int x : cone) no.push_back(x); no.push_back(u); }
        no.push_back(ord[t]);
    }
    if ((int)no.size() == t2) { for (int x : cone) no.push_back(x); no.push_back(u); }
    for (int x : cone) act[x] = 1;
    ord.swap(no);
    rebuild_pos(); rebuild_users();
    // deactivate operands that lost their last reader (cascade)
    const Rec& o = alts[u][oldr];
    vector<int> qu = {o.a, o.b};
    bool removed = false;
    while (!qu.empty()) {
        int x = qu.back(); qu.pop_back();
        if (x < K0 || !act[x] || is_target[x] || !users[x].empty()) continue;
        act[x] = 0; rmFlag[x] = 1; removed = true;
        const Rec& r = rec(x);
        for (int y : {r.a, r.b}) { auto& v = users[y]; for (size_t i = 0; i < v.size(); i++) if (v[i] == x) { v[i] = v.back(); v.pop_back(); break; } qu.push_back(y); }
    }
    if (removed) {
        int w = 0;
        for (int t = 0; t < (int)ord.size(); t++) if (!rmFlag[ord[t]]) ord[w++] = ord[t]; else rmFlag[ord[t]] = 0;
        ord.resize(w);
        rebuild_pos();
    }
    return true;
}
static void recipe_undo() { ord = sv_ord; ridx = sv_ridx; act = sv_act; rebuild_pos(); rebuild_users(); }

// ---------------------------------------------------------------- building a round's universe
struct State { vector<u64> ordv; vector<Rec> recv; /* recipes by value */ vector<pair<char, pair<u64, u64>>> rv; };

static bool build_universe(const vector<u64>& activeOrd, const vector<array<u64, 3>>& activeRec, const vector<char>& activeOp,
                           const vector<u64>& spares, const vector<u64>& clones) {
    // nodes
    val.clear(); vidx.clear(); is_target.clear(); clone_of.clear();
    unordered_set<u64> tset(targetv.begin(), targetv.end());
    for (u64 s : startv) { vidx[s] = (int)val.size(); val.push_back(s); }
    K0 = (int)val.size();
    for (u64 v : activeOrd) { if (vidx.count(v)) continue; vidx[v] = (int)val.size(); val.push_back(v); }
    for (u64 v : spares) { if (vidx.count(v)) continue; vidx[v] = (int)val.size(); val.push_back(v); }
    int nReal = (int)val.size();
    // clones are extra nodes with the same value as an existing node
    vector<int> cl;
    for (u64 v : clones) { auto it = vidx.find(v); if (it == vidx.end() || it->second < K0) continue; cl.push_back((int)val.size()); val.push_back(v); }
    N = (int)val.size();
    is_target.assign(N, 0); clone_of.assign(N, -1);
    for (int i = K0; i < nReal; i++) is_target[i] = tset.count(val[i]) ? 1 : 0;
    for (int c : cl) clone_of[c] = vidx[val[c]];
    alts.assign(N, {});
    // recipes among real nodes
    for (int i = 0; i < nReal; i++) {
        u64 a = val[i];
        for (int j = i; j < nReal; j++) {
            u64 b = val[j];
            if (b <= LIM - a) {
                auto it = vidx.find(a + b);
                if (it != vidx.end()) {
                    int c = it->second;
                    if (c >= K0 && c != i && c != j) alts[c].push_back({'+', i, j});
                    if (i != j) {
                        if (i >= K0 && c != i) alts[i].push_back({'-', c, j});
                        if (j >= K0 && c != j) alts[j].push_back({'-', c, i});
                    }
                }
            }
            if (a > 1 && b > 1 && (u128)a * b <= (u128)LIM) {
                auto it = vidx.find(a * b);
                if (it != vidx.end()) {
                    int c = it->second;
                    if (c >= K0 && c != i && c != j) alts[c].push_back({'*', i, j});
                    if (i != j) {
                        if (i >= K0 && c != i) alts[i].push_back({'/', c, j});
                        if (j >= K0 && c != j) alts[j].push_back({'/', c, i});
                    }
                }
            }
        }
    }
    {   // value 1 = x / x
        auto it = vidx.find(1);
        if (it != vidx.end() && it->second >= K0) {
            int one = it->second;
            for (int x = 0; x < nReal; x++) if (x != one) alts[one].push_back({'/', x, x});
        }
    }
    // clones: same recipes as the original (operands real nodes); every recipe that reads the
    // original gets a twin reading the clone
    for (int c : cl) {
        int o = clone_of[c];
        for (const Rec& r : alts[o]) alts[c].push_back(r);
        for (int v = K0; v < nReal; v++) {
            size_t R = alts[v].size();
            for (size_t r = 0; r < R; r++) {
                Rec q = alts[v][r];
                if (q.a == o || q.b == o) { if (q.a == o) q.a = c; if (q.b == o) q.b = c; alts[v].push_back(q); }
            }
        }
    }
    readUse.assign(N, {});
    for (int v = K0; v < N; v++) for (int r = 0; r < (int)alts[v].size(); r++) {
        const Rec& q = alts[v][r]; readUse[q.a].push_back({v, r}); if (q.b != q.a) readUse[q.b].push_back({v, r});
    }
    // state: active nodes in given order with given recipes
    ridx.assign(N, 0); act.assign(N, 0);
    ord.clear();
    for (size_t t = 0; t < activeOrd.size(); t++) {
        int u = vidx[activeOrd[t]];
        if (u < K0) continue;
        int a = vidx.count(activeRec[t][1]) ? vidx[activeRec[t][1]] : -1, b = vidx.count(activeRec[t][2]) ? vidx[activeRec[t][2]] : -1;
        int found = -1;
        for (int r = 0; r < (int)alts[u].size(); r++) {
            const Rec& q = alts[u][r];
            if (q.op == activeOp[t] && ((q.a == a && q.b == b) || (q.a == b && q.b == a && (q.op == '+' || q.op == '*')))) { found = r; break; }
        }
        if (found < 0) { fprintf(stderr, "recipe not found for %llu\n", (unsigned long long)activeOrd[t]); return false; }
        ridx[u] = found; act[u] = 1; ord.push_back(u);
    }
    // inactive nodes: a random recipe (preferring operands that are starts or active)
    for (int x = K0; x < N; x++) if (!act[x]) {
        vector<int> opts;
        for (int r = 0; r < (int)alts[x].size(); r++) { const Rec& q = alts[x][r]; if ((q.a < K0 || act[q.a]) && (q.b < K0 || act[q.b])) opts.push_back(r); }
        ridx[x] = opts.empty() ? (alts[x].empty() ? 0 : rndi((int)alts[x].size())) : opts[rndi((int)opts.size())];
        if (alts[x].empty()) alts[x].push_back({'+', 0, 0});   // never usable (dummy); inactive forever
    }
    pos.assign(N, -1); users.assign(N, {});
    stp.assign(N, 0); lastu.assign(N, -1); diff_.assign(N + 2, 0); live.assign(N + 2, 0);
    flag.assign(N, 0); inCone.assign(N, 0); rmFlag.assign(N, 0);
    rebuild_pos(); rebuild_users();
    // prune active non-targets without readers (cascade)
    for (bool ch = true; ch;) {
        ch = false;
        for (int x = K0; x < N; x++) if (act[x] && !is_target[x] && users[x].empty()) { act[x] = 0; ch = true; }
        if (ch) { vector<int> no; for (int x : ord) if (act[x]) no.push_back(x); ord.swap(no); rebuild_pos(); rebuild_users(); }
    }
    return check_state("build");
}

// spares: values w not in the set, derivable in one step from the set, that give some value v of the
// set a new recipe (v = w op y). Scored by how hot the helped values are.
static vector<u64> make_spares(const vector<u64>& setv, const vector<int>& hotw, int K, double randFrac) {
    // setv: starts + active values; hotw[i]: weight of setv[i] (0 = none)
    unordered_set<u64> S(setv.begin(), setv.end());
    unordered_set<u64> P1; P1.reserve(setv.size() * setv.size() * 2);
    int n = (int)setv.size();
    for (int i = 0; i < n; i++) for (int j = i; j < n; j++) {
        u64 a = setv[i], b = setv[j], hi = max(a, b), lo = min(a, b);
        if (hi <= LIM - lo && !S.count(hi + lo)) P1.insert(hi + lo);
        if (hi > lo && !S.count(hi - lo)) P1.insert(hi - lo);
        if (lo > 1 && (u128)hi * lo <= (u128)LIM && !S.count(hi * lo)) P1.insert(hi * lo);
        if (lo > 1 && hi % lo == 0 && !S.count(hi / lo)) P1.insert(hi / lo);
    }
    unordered_map<u64, double> score;
    unordered_set<u64> startSet(startv.begin(), startv.end());
    for (int i = 0; i < n; i++) {
        u64 v = setv[i];
        if (startSet.count(v)) continue;
        double wv = 1.0 + hotw[i];
        for (int j = 0; j < n; j++) {
            u64 y = setv[j];
            u64 c[6]; int nc = 0;
            if (v > y) c[nc++] = v - y;            // v = w + y
            if (y > v) c[nc++] = y - v;            // v = y - w
            if (v <= LIM - y) c[nc++] = v + y;     // v = w - y
            if (y > 1 && (u128)v * y <= (u128)LIM) c[nc++] = v * y;   // v = w / y
            if (y > 1 && v % y == 0) c[nc++] = v / y;                 // v = w * y
            if (v > 1 && y % v == 0 && y / v > 1) c[nc++] = y / v;    // v = y / w
            for (int q = 0; q < nc; q++) { u64 w = c[q]; if (w >= 1 && w <= LIM && !S.count(w) && P1.count(w)) score[w] += wv; }
        }
    }
    vector<pair<double, u64>> cand;
    for (auto& kv : score) cand.push_back({kv.second * (0.5 + rndu()), kv.first});
    sort(cand.rbegin(), cand.rend());
    vector<u64> out;
    int nTop = (int)(K * (1.0 - randFrac));
    for (int i = 0; i < (int)cand.size() && (int)out.size() < nTop; i++) out.push_back(cand[i].second);
    // random rest
    vector<u64> rest; for (int i = nTop; i < (int)cand.size(); i++) rest.push_back(cand[i].second);
    shuffle(rest.begin(), rest.end(), rng);
    for (u64 w : rest) { if ((int)out.size() >= K) break; out.push_back(w); }
    fprintf(stderr, "  spares: %zu candidates, took %zu\n", cand.size(), out.size());
    return out;
}

// ---------------------------------------------------------------- main
int main(int argc, char** argv) {
    double secs = 60, roundSecs = 20, T0 = 3.0, T1 = 0.05, randFrac = 0.3; int cycles = 4, dragp = 25, recp = 40, nspare = 120, remat = 0, logl = 1;
    u64 seed = 1; int debug = 0;
    for (int i = 1; i < argc; i++) {
        string a = argv[i];
        auto nx = [&]() { return string(argv[++i]); };
        if (a == "--secs") secs = stod(nx()); else if (a == "--round") roundSecs = stod(nx());
        else if (a == "--seed") seed = stoull(nx()); else if (a == "--spares") nspare = stoi(nx());
        else if (a == "--lambda") LAMBDA = stod(nx()); else if (a == "--T0") T0 = stod(nx()); else if (a == "--T1") T1 = stod(nx());
        else if (a == "--cycles") cycles = stoi(nx()); else if (a == "--dragp") dragp = stoi(nx()); else if (a == "--recp") recp = stoi(nx());
        else if (a == "--remat") remat = stoi(nx()); else if (a == "--nreg") NREG = stoi(nx()); else if (a == "--log") logl = stoi(nx());
        else if (a == "--base") BASE = stod(nx()); else if (a == "--randfrac") randFrac = stod(nx()); else if (a == "--debug") debug = stoi(nx());
    }
    C = NREG - 1;
    rng.seed(seed * 0x9E3779B97F4A7C15ULL + 777);
    int k, nt, n;
    if (!(cin >> LIM >> k >> nt >> Lt)) return 1;
    startv.resize(k); for (auto& x : startv) cin >> x;
    targetv.resize(nt); for (auto& x : targetv) cin >> x;
    cin >> n;
    vector<u64> curOrd; vector<array<u64, 3>> curRec; vector<char> curOp;
    {
        unordered_set<u64> seenv(startv.begin(), startv.end());
        for (int i = 0; i < n; i++) {
            u64 v, a, b; string op; cin >> v >> op >> a >> b;
            if (seenv.count(v)) continue;     // repeats / starts dropped (first derivation kept)
            seenv.insert(v);
            curOrd.push_back(v); curRec.push_back({v, a, b}); curOp.push_back(op[0]);
        }
    }
    wtab.assign(4096, 0.0);
    for (int x = 0; x < (int)wtab.size(); x++) {
        if (x > C) wtab[x] = 40.0 * (x - C) + 20.0 * (x - C) * (x - C);
        else wtab[x] = pow(BASE, (double)(x - C)) * (x >= C - 6 ? 1.0 : 0.0);
    }
    double tStart = now_s();
    // global best (M <= Lt)
    struct Snap { int peak = 1 << 30, over = 1 << 30, npeak = 1 << 30, M = 0; double E = 1e300; vector<u64> o; vector<array<u64, 3>> r; vector<char> op; };
    Snap gbest;
    auto keyLess = [](int p1, int o1, int n1, double e1, int p2, int o2, int n2, double e2) {
        if (p1 != p2) return p1 < p2; if (o1 != o2) return o1 < o2; if (n1 != n2) return n1 < n2; return e1 < e2; };
    vector<u64> spares, clones;
    int round = 0;
    vector<int> hotNodesPrev;
    while (now_s() - tStart < secs) {
        // hot weights from the current state (needs a universe: on round 0 build without spares first)
        if (!build_universe(curOrd, curRec, curOp, {}, {})) return 3;
        Ev e0 = eval();
        vector<u64> setv; vector<int> hotw;
        {
            vector<int> hot(N, 0);
            for (int i = 0; i < M; i++) if (live[i] + 1 > NREG - 1) {     // at or above the cap (peak steps)
                int sev = live[i] + 1 > NREG ? 3 : 1;
                for (int x = 0; x < N; x++) {
                    int s = x < K0 ? -1 : stp[x];
                    if (s == -2) continue;
                    if (s < i && lastu[x] > i) {
                        hot[x] += sev;
                        for (int w : users[x]) if (stp[w] > i) hot[w] += sev;    // late readers
                    }
                }
            }
            for (int x = 0; x < N; x++) { setv.push_back(val[x]); hotw.push_back(min(hot[x], 20)); }
            if (remat > 0) {   // clones of the hottest non-start values
                vector<pair<int, int>> hs; for (int x = K0; x < N; x++) if (hot[x] > 0 && !is_target[x]) hs.push_back({-hot[x] + rndi(3), x});
                sort(hs.begin(), hs.end()); clones.clear();
                for (int i = 0; i < (int)hs.size() && (int)clones.size() < remat; i++) clones.push_back(val[hs[i].second]);
            }
        }
        if (logl) fprintf(stderr, "round %d t=%.1f: M=%d peak=%d over=%d npeak=%d\n", round, now_s() - tStart, M, e0.peak, e0.over, e0.npeak);
        spares = nspare > 0 ? make_spares(setv, hotw, nspare, randFrac) : vector<u64>();
        if (!build_universe(curOrd, curRec, curOp, spares, clones)) return 3;
        vector<int> multi;
        Ev cur = eval();
        Ev best = cur; vector<int> best_ord = ord, best_ridx = ridx; vector<char> best_act = act; bool bestValid = (M <= Lt);
        if (!bestValid) best.E = 1e300;
        double rEnd = min(now_s() + roundSecs, tStart + secs), rT0 = now_s();
        u64 it = 0, acc = 0, nrec = 0, nrecOk = 0, nact = 0;
        vector<int> cand, hs;
        double T = T0;
        bool found = false;
        while (true) {
            if ((it & 1023) == 0) {
                double tn = now_s();
                if (tn >= rEnd) break;
                double frac = (tn - rT0) / max(1e-9, rEnd - rT0);
                double cyc = fmod(frac * cycles, 1.0);
                T = T0 * pow(T1 / T0, cyc);
                if (bestValid && best.peak <= NREG) { found = true; break; }
                if (debug && !check_state("loop")) return 5;
            }
            it++;
            int mv = rndi(100);
            int focus = -1;
            if (rndi(4) != 0) {
                int thr = cur.peak - 1 - (rndi(3) == 0 ? 1 : 0);
                hs.clear();
                for (int i = 0; i < M; i++) if (live[i] >= thr) hs.push_back(i);
                if (!hs.empty()) focus = hs[rndi((int)hs.size())];
            }
            int u = -1, t = -1, t2 = -1;
            if (mv < dragp) {
                if (focus >= 0 && rndi(2)) {
                    cand.clear();
                    for (int x : ord) {
                        if (stp[x] < focus && lastu[x] > focus) cand.push_back(x);
                        else if (stp[x] > focus) {
                            const Rec& q = rec(x);
                            int sa = q.a < K0 ? -1 : stp[q.a], sb = q.b < K0 ? -1 : stp[q.b];
                            if (sa < focus || sb < focus) cand.push_back(x);
                        }
                    }
                    if (cand.empty()) continue;
                    u = cand[rndi((int)cand.size())]; t = pos[u];
                    if (stp[u] < focus) t2 = min(M - 1, focus + 1 + rndi(max(1, M - focus - 1)));
                    else t2 = max(0, focus - rndi(focus + 1));
                } else {
                    t = rndi(M); u = ord[t];
                    if (rndi(2)) t2 = rndi(M); else t2 = min(M - 1, max(0, t + rndi(41) - 20));
                }
                if (t2 == t) continue;
                drag(t, t2);
                Ev ne = eval();
                double dE = ne.E - cur.E;
                if (dE <= 0 || rndu() < exp(-dE / T)) { cur = ne; acc++; }
                else { undrag(); eval(); continue; }
            } else if (mv < 100 - recp) {
                if (focus >= 0) {
                    cand.clear();
                    for (int x = 0; x < N; x++) {
                        if (x >= K0 && !act[x]) continue;
                        int s = x < K0 ? -1 : stp[x];
                        if (s < focus && lastu[x] > focus) cand.push_back(x);
                    }
                    if (cand.empty()) continue;
                    int x = cand[rndi((int)cand.size())];
                    if (rndi(3) == 0 && x >= K0) {
                        u = x; t = pos[u]; int hi = hi_of(u); if (hi <= t) continue; t2 = t + 1 + rndi(hi - t);
                    } else {
                        cand.clear();
                        for (int w : users[x]) if (stp[w] > focus) cand.push_back(w);
                        if (cand.empty()) continue;
                        u = cand[rndi((int)cand.size())]; t = pos[u];
                        int lo = lo_of(u); if (lo >= t) continue; t2 = lo + rndi(t - lo);
                    }
                } else {
                    t = rndi(M); u = ord[t];
                    int lo = lo_of(u), hi = hi_of(u); if (hi <= lo) continue;
                    int c = rndi(4);
                    if (c == 0) t2 = lo; else if (c == 1) t2 = hi; else if (c == 2) t2 = t + (rndi(2) ? 1 : -1); else t2 = lo + rndi(hi - lo + 1);
                    if (t2 < lo || t2 > hi || t2 == t) continue;
                }
                shift(t, t2);
                Ev ne = eval();
                double dE = ne.E - cur.E;
                if (dE <= 0 || rndu() < exp(-dE / T)) { cur = ne; acc++; }
                else { shift(t2, t); eval(); continue; }
            } else {
                // recipe move
                int nr = -1; int kind = rndi(10);
                if (kind < 4 && focus >= 0) {
                    cand.clear();
                    for (int x = 0; x < N; x++) {
                        if (x >= K0 && !act[x]) continue;
                        int s = x < K0 ? -1 : stp[x];
                        if (s < focus && lastu[x] > focus) for (int w : users[x]) if (stp[w] > focus && alts[w].size() > 1) cand.push_back(w);
                    }
                    if (cand.empty()) continue;
                    u = cand[rndi((int)cand.size())];
                } else if (kind < 7) {
                    u = ord[rndi(M)];
                    if (alts[u].size() < 2) continue;
                } else {
                    // activate an inactive node: pick one with an active reader recipe
                    int x = K0 + rndi(N - K0);
                    if (act[x] || readUse[x].empty()) continue;
                    auto& ru = readUse[x];
                    auto pr = ru[rndi((int)ru.size())];
                    if (!act[pr.first] || pr.second == ridx[pr.first]) continue;
                    u = pr.first; nr = pr.second; nact++;
                }
                if (nr < 0) { int R = (int)alts[u].size(); nr = rndi(R - 1); if (nr >= ridx[u]) nr++; }
                nrec++;
                if (!recipe_switch(u, nr)) continue;
                nrecOk++;
                Ev ne = eval();
                double dE = ne.E - cur.E;
                if (dE <= 0 || rndu() < exp(-dE / T)) { cur = ne; acc++; }
                else { recipe_undo(); eval(); continue; }
            }
            // accepted: best tracking (only M <= Lt)
            if (M <= Lt && (!bestValid || keyLess(cur.peak, cur.over, cur.npeak, cur.E, best.peak, best.over, best.npeak, best.E))) {
                best = cur; best_ord = ord; best_ridx = ridx; best_act = act; bestValid = true;
            }
        }
        // round result: carry the end state if it respects the cap, else the round best
        auto snapshot = [&](vector<u64>& o, vector<array<u64, 3>>& r, vector<char>& op) {
            o.clear(); r.clear(); op.clear();
            for (int x : ord) { const Rec& q = rec(x); o.push_back(val[x]); r.push_back({val[x], val[q.a], val[q.b]}); op.push_back(q.op); }
        };
        if (bestValid) {
            vector<int> eo = ord, er = ridx; vector<char> ea = act; Ev ec = cur;
            ord = best_ord; ridx = best_ridx; act = best_act; rebuild_pos(); rebuild_users();
            Ev bchk = eval();
            if (!check_state("best")) return 6;
            if (keyLess(bchk.peak, bchk.over, bchk.npeak, bchk.E, gbest.peak, gbest.over, gbest.npeak, gbest.E)) {
                gbest.peak = bchk.peak; gbest.over = bchk.over; gbest.npeak = bchk.npeak; gbest.E = bchk.E; gbest.M = M;
                snapshot(gbest.o, gbest.r, gbest.op);
                // clones: give them distinct identity in output (same value; the python side handles repeats)
                fprintf(stderr, "  NEW BEST t=%.1f round %d: peak %d over %d npeak %d M %d (Lt %d)\n", now_s() - tStart, round, bchk.peak, bchk.over, bchk.npeak, M, Lt);
            }
            // next round starts from: end state if valid and not much worse, else best
            if (ec.E < 1e299 && (int)eo.size() <= Lt && rndi(2)) { ord = eo; ridx = er; act = ea; rebuild_pos(); rebuild_users(); eval(); }
            snapshot(curOrd, curRec, curOp);
        }
        if (logl) fprintf(stderr, "  round %d done: it=%llu acc=%llu rec %llu/%llu act-moves %llu  best peak %d over %d np %d\n", round,
                          (unsigned long long)it, (unsigned long long)acc, (unsigned long long)nrecOk, (unsigned long long)nrec, (unsigned long long)nact,
                          best.peak, best.over, best.npeak);
        round++;
        if (found || (gbest.peak <= NREG)) break;
    }
    printf("RESULT %d %d %d %d %.4f\n", gbest.peak, gbest.M, gbest.over, gbest.npeak, gbest.E);
    for (size_t i = 0; i < gbest.o.size(); i++) printf("%llu %c %llu %llu\n", (unsigned long long)gbest.o[i], gbest.op[i], (unsigned long long)gbest.r[i][1], (unsigned long long)gbest.r[i][2]);
    return 0;
}
