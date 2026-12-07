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
// budgets are in CPU seconds of this process (the machine is shared; wall time is not a fair clock)
static double now_s() { timespec ts; clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &ts); return ts.tv_sec + ts.tv_nsec * 1e-9; }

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
static int coneRoot, banNode = -1;
static bool need(int x, int depth) {
    if (x < K0 || act[x] || inCone[x]) return x != coneRoot;
    if (depth > 3 || alts[x].empty()) return false;
    // prefer a recipe whose operands are all present (starts / active / already in cone), not the root
    vector<int> opts;
    for (int r = 0; r < (int)alts[x].size(); r++) {
        const Rec& q = alts[x][r];
        if (q.a == coneRoot || q.b == coneRoot) continue;
        if (q.a == banNode || q.b == banNode) continue;
        bool ok = (q.a < K0 || act[q.a] || inCone[q.a] == 1) && (q.b < K0 || act[q.b] || inCone[q.b] == 1);
        if (ok) opts.push_back(r);
    }
    inCone[x] = 2;   // in progress (cycle guard)
    if (!opts.empty()) ridx[x] = opts[rndi((int)opts.size())];
    else {
        const Rec& q = rec(x);
        if (q.a == coneRoot || q.b == coneRoot || q.a == banNode || q.b == banNode) { inCone[x] = 0; return false; }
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
static void save_state() { sv_ord = ord; sv_ridx = ridx; sv_act = act; }
static int keepPosP = 50;   // percent: keep the reader near its position
// switch active node u to recipe nr (no save; on false the caller restores with recipe_undo)
static bool recipe_switch(int u, int nr) {
    int p = pos[u];
    int oldr = ridx[u];
    ridx[u] = nr;
    const Rec& q = alts[u][nr];
    cone.clear(); coneRoot = u;
    bool ok = true;
    for (int y : {q.a, q.b}) if (!need(y, 0)) { ok = false; break; }
    for (int x : cone) inCone[x] = 0;
    if (!ok) return false;
    // insertion window (coordinates of ord without u)
    int loO = -1;
    auto upd = [&](int y) { if (y >= K0 && act[y]) { if (y == u) loO = INT_MAX; else loO = max(loO, pos[y]); } };
    upd(q.a); upd(q.b);
    for (int x : cone) { const Rec& r = rec(x); upd(r.a); upd(r.b); }
    if (loO == INT_MAX) return false;
    int lo = (loO > p ? loO - 1 : loO) + 1;
    int hi = M - 1;   // insertion index in ord-without-u (size M-1): 0..M-1
    for (int w : users[u]) hi = min(hi, pos[w] - 1);
    if (lo > hi) return false;
    int t2;
    int pp = min(max(p, lo), hi);
    if (rndi(100) < keepPosP) t2 = pp; else t2 = lo + rndi(hi - lo + 1);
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
// switch every active reader of x positioned after 'after' to a recipe that does not read x
static vector<int> rdTmp, optTmp;
// exchange: retire the non-target value x by switching all its readers to recipes that read only
// starts / active values / ONE common inactive value w whose own recipe reads starts / active values
// (not x). Length stays equal (x out, w in) or drops (no w needed, or x's operands die too).
static inline bool activatable(int w, int x) {
    for (const Rec& q : alts[w]) if (q.a != x && q.b != x && (q.a < K0 || act[q.a]) && (q.b < K0 || act[q.b])) return true;
    return false;
}
static u64 xchTry = 0, xchFeas = 0; static int xchMaxReaders = 4;
static bool exchange(int x) {
    if (x < K0 || !act[x] || is_target[x]) return false;
    vector<int> R = users[x];
    if (R.empty() || (int)R.size() > xchMaxReaders) return false;
    sort(R.begin(), R.end(), [](int a, int b) { return pos[a] < pos[b]; });
    xchTry++;
    // per reader: options (recipe, new node or -1)
    vector<vector<pair<int, int>>> opt(R.size());
    unordered_map<int, int> cntW;
    for (size_t i = 0; i < R.size(); i++) {
        int v = R[i];
        unordered_set<int> ws;
        for (int r = 0; r < (int)alts[v].size(); r++) {
            const Rec& q = alts[v][r];
            if (q.a == x || q.b == x) continue;
            int nw = -1, bad = 0;
            for (int y : {q.a, q.b}) {
                if (y < K0 || act[y]) continue;
                if (nw >= 0 && nw != y) { bad = 1; break; }
                nw = y;
            }
            if (bad) continue;
            if (nw >= 0 && !activatable(nw, x)) continue;
            opt[i].push_back({r, nw});
            if (nw >= 0) ws.insert(nw);
        }
        if (opt[i].empty()) return false;
        for (int w : ws) cntW[w]++;
    }
    // readers that can do without a new value
    vector<char> free_(R.size(), 0); int nFree = 0;
    for (size_t i = 0; i < R.size(); i++) for (auto& o : opt[i]) if (o.second < 0) { free_[i] = 1; nFree++; break; }
    vector<int> Wc;
    for (auto& kv : cntW) { int need_ = 0; for (size_t i = 0; i < R.size(); i++) if (!free_[i]) need_++; (void)need_; }
    for (auto& kv : cntW) {
        bool ok = true;
        for (size_t i = 0; i < R.size() && ok; i++) {
            if (free_[i]) continue;
            bool has = false; for (auto& o : opt[i]) if (o.second == kv.first) { has = true; break; }
            ok = has;
        }
        if (ok) Wc.push_back(kv.first);
    }
    int w = -2;
    if (nFree == (int)R.size() && (Wc.empty() || rndi(4) == 0)) w = -1;
    else if (!Wc.empty()) w = Wc[rndi((int)Wc.size())];
    else return false;
    xchFeas++;
    banNode = x;
    for (size_t i = 0; i < R.size(); i++) {
        int v = R[i];
        vector<int> ch;
        for (auto& o : opt[i]) if (o.second == -1 || o.second == w) ch.push_back(o.first);
        // prefer the option that uses w when w was chosen (otherwise w may stay unused)
        int r = ch[rndi((int)ch.size())];
        if (!act[v]) { banNode = -1; return false; }
        if (!recipe_switch(v, r)) { banNode = -1; return false; }
    }
    banNode = -1;
    return !act[x];
}
static bool retire(int x, int after) {
    rdTmp.clear();
    for (int w : users[x]) if (pos[w] > after) rdTmp.push_back(w);
    if (rdTmp.empty()) return false;
    sort(rdTmp.begin(), rdTmp.end(), [](int a, int b) { return pos[a] < pos[b]; });
    vector<int> rd = rdTmp;
    for (int v : rd) {
        if (!act[v]) return false;
        bool reads = false; { const Rec& q = rec(v); reads = (q.a == x || q.b == x); }
        if (!reads) continue;
        optTmp.clear(); int nAct = 0;
        for (int r = 0; r < (int)alts[v].size(); r++) {
            const Rec& q = alts[v][r];
            if (q.a == x || q.b == x) continue;
            bool pres = (q.a < K0 || act[q.a]) && (q.b < K0 || act[q.b]);
            optTmp.push_back(r * 2 + (pres ? 1 : 0)); if (pres) nAct++;
        }
        if (optTmp.empty()) return false;
        int pick = -1;
        if (nAct > 0 && rndi(10) < 6) { int c = rndi(nAct); for (int o : optTmp) if ((o & 1) && c-- == 0) { pick = o >> 1; break; } }
        else pick = optTmp[rndi((int)optTmp.size())] >> 1;
        if (!recipe_switch(v, pick)) return false;
    }
    return true;
}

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
    return activeOrd.empty() ? true : check_state("build");
}

// spares: values w not in the set, derivable in one step from the set, that give some value v of the
// set a new recipe (v = w op y). Scored by how hot the helped values are.
static bool spareLog = true;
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
    if (spareLog) fprintf(stderr, "  spares: %zu candidates, took %zu\n", cand.size(), out.size());
    return out;
}


// quench after a compound move: move each changed node (new or re-wired) to its best position in its
// window (up to 48 probes), quenchQ passes. recipe_undo restores everything if the move is rejected.
static int quenchQ = 0;
static Ev quench(Ev cur) {
    vector<int> ch;
    for (int x = K0; x < N; x++) if (act[x] && (!sv_act[x] || ridx[x] != sv_ridx[x])) ch.push_back(x);
    for (int rep = 0; rep < quenchQ; rep++) for (int u : ch) {
        if (!act[u]) continue;
        int t = pos[u], lo = lo_of(u), hi = hi_of(u);
        if (hi <= lo) continue;
        int bestT = t; double bestE = cur.E;
        int span = hi - lo + 1, st = max(1, span / 48);
        for (int t2 = lo + rndi(st); t2 <= hi; t2 += st) {
            if (t2 == t) continue;
            shift(t, t2); Ev e = eval(); if (e.E < bestE) { bestE = e.E; bestT = t2; } shift(t2, t);
        }
        if (bestT != t) shift(t, bestT);
        cur = eval();
    }
    return eval();
}

// ---------------------------------------------------------------- annealer (order + recipe + implied set)
struct SAParams { double secs = 1; double T0 = 3, T1 = 0.05; int cycles = 2; double lam0 = 0, lam1 = 0; int dragp = 25, recp = 40, debug = 0; u64 maxIt = 0; bool stopOnFit = true; int drift = -1; };
struct SAStats { u64 it = 0, acc = 0, nrec = 0, nrecOk = 0, nact = 0, ncomp = 0, ncompOk = 0, ncompAcc = 0; };
static SAStats sast;
static bool keyLess(int p1, int o1, int n1, double e1, int p2, int o2, int n2, double e2) {
    if (p1 != p2) return p1 < p2; if (o1 != o2) return o1 < o2; if (n1 != n2) return n1 < n2; return e1 < e2; }
// Runs from the current state. Leaves the state at the best state with M <= Lt (if any) and returns it.
static bool sa_run(const SAParams& P, Ev& bestOut) {
        Ev cur = eval();
        Ev best = cur; vector<int> best_ord = ord, best_ridx = ridx; vector<char> best_act = act; bool bestValid = (M <= Lt);
        if (!bestValid) best.E = 1e300;
        bool improved = false; int startPeak = bestValid ? cur.peak : 1 << 30, startOver = bestValid ? cur.over : 1 << 30;
        double rT0 = now_s(), rEnd = rT0 + P.secs;
        double T0 = P.T0, T1 = P.T1, lam0 = P.lam0, lam1 = P.lam1; int cycles = P.cycles, dragp = P.dragp, recp = P.recp, debug = P.debug;
        u64 it = 0, acc = 0, nrec = 0, nrecOk = 0, nact = 0, ncomp = 0, ncompOk = 0, ncompAcc = 0;
        vector<int> cand, hs;
        double T = T0;
        bool found = false;
        while (true) {
            if ((it & 1023) == 0) {
                double tn = now_s();
                if (tn >= rEnd || (P.maxIt && it >= P.maxIt)) break;
                double frac = P.maxIt ? (double)it / P.maxIt : (tn - rT0) / max(1e-9, rEnd - rT0);
                double cyc = fmod(frac * cycles, 1.0);
                T = T0 * pow(T1 / T0, cyc);
                if (lam0 > 0) { LAMBDA = lam0 * pow(lam1 / lam0, cyc); cur = eval(); }
                if (P.stopOnFit && bestValid && best.peak <= NREG) { found = true; break; }
                if (debug && !check_state("loop")) exit(5);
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
                if (kind >= 7 && focus < 0) {
                    int x = ord[rndi(M)];
                    nrec++; ncomp++;
                    save_state();
                    if (!exchange(x)) { recipe_undo(); continue; }
                    nrecOk++; ncompOk++;
                    Ev ne = quenchQ ? quench(eval()) : eval();
                    double dE = ne.E - cur.E;
                    if (dE <= 0 || rndu() < exp(-dE / T)) { cur = ne; acc++; ncompAcc++; }
                    else { recipe_undo(); eval(); continue; }
                    goto accepted;
                }
                if (kind >= 7 && focus >= 0) {
                    // compound: retire a value alive across the focus from its late readers (kind 7-8),
                    // or from all its readers (kind 9: the value drops out if it is not a target)
                    cand.clear();
                    for (int x = 0; x < N; x++) {
                        if (x >= K0 && !act[x]) continue;
                        int s = x < K0 ? -1 : stp[x];
                        if (s < focus && lastu[x] > focus) cand.push_back(x);
                    }
                    if (cand.empty()) continue;
                    int x = cand[rndi((int)cand.size())];
                    nrec++; ncomp++;
                    save_state();
                    bool okm = (kind == 9 || rndi(3) != 0) ? exchange(x) : retire(x, focus);
                    if (!okm) { recipe_undo(); continue; }
                    nrecOk++; ncompOk++;
                    Ev ne = quenchQ ? quench(eval()) : eval();
                    double dE = ne.E - cur.E;
                    if (dE <= 0 || rndu() < exp(-dE / T)) { cur = ne; acc++; ncompAcc++; }
                    else { recipe_undo(); eval(); continue; }
                    goto accepted;
                }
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
                save_state();
                if (!recipe_switch(u, nr)) { recipe_undo(); continue; }
                nrecOk++;
                Ev ne = eval();
                double dE = ne.E - cur.E;
                if (dE <= 0 || rndu() < exp(-dE / T)) { cur = ne; acc++; }
                else { recipe_undo(); eval(); continue; }
            }
            accepted:
            // accepted: best tracking (only M <= Lt)
            if (M <= Lt && (!bestValid || keyLess(cur.peak, cur.over, cur.npeak, cur.E, best.peak, best.over, best.npeak, best.E))) {
                best = cur; best_ord = ord; best_ridx = ridx; best_act = act; if (!bestValid || cur.peak < startPeak || (cur.peak == startPeak && cur.over < startOver)) improved = true; bestValid = true;
            }
        }
        sast.it += it; sast.acc += acc; sast.nrec += nrec; sast.nrecOk += nrecOk; sast.nact += nact; sast.ncomp += ncomp; sast.ncompOk += ncompOk; sast.ncompAcc += ncompAcc;
        (void)found;
        if (!bestValid) return false;
        // drift: end in the final state (plateau walk across rounds) when it is close to the best
        // (only when the run did not improve on its start, so the caller's best tracking stays exact)
        if (P.drift >= 0 && !improved && M <= Lt && cur.peak == best.peak && cur.over <= best.over + P.drift) { bestOut = eval(); return true; }
        ord = best_ord; ridx = best_ridx; act = best_act; rebuild_pos(); rebuild_users();
        bestOut = eval();
        return true;
}

// ---------------------------------------------------------------- set walk: inject + exact collapse
// rho[x] bit j (j = node - K0): x stays derivable when node j is removed (least fixed point over the
// recipes of the present nodes; the bit-parallel removability of Ross Wade's "Theorem 5" as used in
// xinzex's notebook, own implementation).
static const int RW = 8;   // up to 512 computed nodes
typedef array<u64, RW> Bits;
static vector<Bits> rho;
static vector<char> present;
static void compute_rho(const vector<int>& sweepOrd) {
    int m = N - K0;
    Bits all; for (int w = 0; w < RW; w++) { int rem = m - w * 64; all[w] = rem >= 64 ? ~0ULL : (rem > 0 ? ((1ULL << rem) - 1) : 0ULL); }
    rho.assign(N, Bits{});
    for (int i = 0; i < K0; i++) rho[i] = all;
    for (bool ch = true; ch;) {
        ch = false;
        for (int c : sweepOrd) {
            if (!present[c]) continue;
            int bc = c - K0;
            for (const Rec& r : alts[c]) {
                if (!present[r.a] || !present[r.b]) continue;
                for (int w = 0; w < RW; w++) {
                    u64 nw = rho[r.a][w] & rho[r.b][w];
                    if (w == (bc >> 6)) nw &= ~(1ULL << (bc & 63));
                    if (nw & ~rho[c][w]) { rho[c][w] |= nw; ch = true; }
                }
            }
        }
    }
}
static vector<int> removable_list(const vector<int>& sweepOrd) {
    compute_rho(sweepOrd);
    Bits ok; for (int w = 0; w < RW; w++) ok[w] = ~0ULL;
    int m = N - K0;
    for (int c = K0; c < N; c++) {
        if (!present[c]) continue;
        int bc = c - K0;
        // every present node must stay derivable; c itself is excused
        for (int w = 0; w < RW; w++) { u64 x = rho[c][w]; if (w == (bc >> 6)) x |= (1ULL << (bc & 63)); ok[w] &= x; }
    }
    vector<int> out;
    for (int c = K0; c < N; c++) {
        int bc = c - K0;
        if (bc >= m || !present[c] || is_target[c]) continue;
        if ((ok[bc >> 6] >> (bc & 63)) & 1ULL) out.push_back(c);
    }
    return out;
}
static bool all_derivable(const vector<int>& sweepOrd) {
    compute_rho(sweepOrd);
    for (int c = K0; c < N; c++) if (present[c]) { bool any = false; for (int w = 0; w < RW; w++) if (rho[c][w]) any = true; if (!any) return false; }
    return true;
}

// warm order for the present set: greedy topological order by priority; keeps a node's current recipe
// when its operands are already placed, otherwise a random placed recipe.
static bool warm_order(const vector<double>& prio) {
    vector<char> placed(N, 0);
    for (int i = 0; i < K0; i++) placed[i] = 1;
    vector<int> left; for (int c = K0; c < N; c++) if (present[c]) left.push_back(c);
    ord.clear();
    vector<int> opts;
    while (!left.empty()) {
        int bi = -1; double bp = 1e300;
        for (int j = 0; j < (int)left.size(); j++) {
            int c = left[j];
            if (prio[c] >= bp) continue;
            bool rd = false;
            for (const Rec& r : alts[c]) if (placed[r.a] && placed[r.b] && present[r.a] && present[r.b]) { rd = true; break; }
            if (rd) { bi = j; bp = prio[c]; }
        }
        if (bi < 0) return false;
        int c = left[bi]; left[bi] = left.back(); left.pop_back();
        const Rec& cr = rec(c);
        if (!(placed[cr.a] && placed[cr.b] && present[cr.a] && present[cr.b])) {
            opts.clear();
            for (int r = 0; r < (int)alts[c].size(); r++) { const Rec& q = alts[c][r]; if (placed[q.a] && placed[q.b] && present[q.a] && present[q.b]) opts.push_back(r); }
            ridx[c] = opts[rndi((int)opts.size())];
        }
        placed[c] = 1; ord.push_back(c);
    }
    for (int c = 0; c < N; c++) act[c] = (c >= K0 && present[c]) ? 1 : 0;
    rebuild_pos(); rebuild_users();
    // prune nodes without readers (cannot happen after a full collapse, but be safe)
    for (bool ch = true; ch;) {
        ch = false;
        for (int x : ord) if (!is_target[x] && users[x].empty()) { act[x] = 0; present[x] = 0; ch = true; }
        if (ch) { vector<int> no; for (int x : ord) if (act[x]) no.push_back(x); ord.swap(no); rebuild_pos(); rebuild_users(); }
    }
    return true;
}

// demand-driven order ("nothing is computed until something needs it"): targets in the order of
// prio (plus noise), each computed by a depth-first walk over recipes; a recipe whose operands are
// already computed is preferred, then the current recipe, then fewer missing operands. Operands that
// need more work are computed first (Sethi-Ullman flavour, by a cheap size estimate).
static vector<char> dd_done, dd_prog;
static vector<int> dd_ord;
static int dd_budget;
static bool dd_compute(int v, int depth) {
    if (v < K0 || dd_done[v]) return true;
    if (dd_prog[v] || depth > 400 || --dd_budget < 0) return false;
    dd_prog[v] = 1;
    // candidate recipes ranked
    vector<pair<double, int>> rk;
    for (int r = 0; r < (int)alts[v].size(); r++) {
        const Rec& q = alts[v][r];
        if (!present[q.a] || !present[q.b]) continue;
        if ((q.a >= K0 && dd_prog[q.a]) || (q.b >= K0 && dd_prog[q.b])) continue;
        int miss = (q.a >= K0 && !dd_done[q.a]) + (q.b >= K0 && q.b != q.a && !dd_done[q.b]);
        double sc = miss * 10 + (r == ridx[v] ? -3 : 0) + rndu() * 4;
        rk.push_back({sc, r});
    }
    sort(rk.begin(), rk.end());
    for (auto& pr : rk) {
        const Rec& q = alts[v][pr.second];
        size_t mark = dd_ord.size();
        int x = q.a, y = q.b;
        if (rndi(2)) swap(x, y);
        bool ok = dd_compute(x, depth + 1) && dd_compute(y, depth + 1);
        if (ok) { ridx[v] = pr.second; dd_prog[v] = 0; dd_done[v] = 1; dd_ord.push_back(v); return true; }
        // roll back what this attempt computed
        for (size_t i = mark; i < dd_ord.size(); i++) dd_done[dd_ord[i]] = 0;
        dd_ord.resize(mark);
    }
    dd_prog[v] = 0;
    return false;
}
static bool demand_order(const vector<double>& prio, double noise) {
    dd_done.assign(N, 0); dd_prog.assign(N, 0); dd_ord.clear(); dd_budget = 200000;
    vector<pair<double, int>> tg;
    for (int c = K0; c < N; c++) if (present[c] && is_target[c]) tg.push_back({prio[c] + noise * rndu(), c});
    sort(tg.begin(), tg.end());
    for (auto& t : tg) if (!dd_compute(t.second, 0)) return false;
    ord = dd_ord;
    for (int c = 0; c < N; c++) act[c] = 0;
    for (int x : ord) act[x] = 1;
    rebuild_pos(); rebuild_users();
    return true;
}

// hotness of the current scheduled state, by node: values alive across steps at or above the cap,
// and their readers after such a step.
static vector<int> hotness() {
    vector<int> hot(N, 0);
    for (int i = 0; i < M; i++) if (live[i] + 1 >= NREG) {
        int sev = live[i] + 1 > NREG ? 3 : 1;
        for (int x = 0; x < N; x++) {
            int s = x < K0 ? -1 : stp[x];
            if (s == -2) continue;
            if (s < i && lastu[x] > i) { hot[x] += sev; for (int w : users[x]) if (stp[w] > i) hot[w] += sev; }
        }
    }
    return hot;
}

static void snapshot(vector<u64>& o, vector<array<u64, 3>>& r, vector<char>& op) {
    o.clear(); r.clear(); op.clear();
    for (int x : ord) { const Rec& q = rec(x); o.push_back(val[x]); r.push_back({val[x], val[q.a], val[q.b]}); op.push_back(q.op); }
}
static u64 set_hash(const vector<u64>& o) {
    vector<u64> v = o; sort(v.begin(), v.end()); u64 h = 1469598103934665603ULL;
    for (u64 x : v) { h ^= x + 0x9E3779B97F4A7C15ULL + (h << 6) + (h >> 2); h *= 1099511628211ULL; }
    return h;
}

// ---------------------------------------------------------------- main
int main(int argc, char** argv) {
    double secs = 60, roundSecs = 20, randFrac = 0.3; int nspare = 120, remat = 0, logl = 1;
    u64 seed = 1; string mode = "walk", setsPath, refPath; int nStarts = 6, chain = 0;
    SAParams SP; SP.secs = 20; SP.cycles = 4; SP.T0 = 3; SP.T1 = 0.05;
    double evalSecs = 0.6, firstSecs = 20, Tw = 20, landSecs = 4, landP = 1; int landOver = 2; int kmax = 6, evalCycles = 2; double hotBias = 4, injBias = 0.3;
    for (int i = 1; i < argc; i++) {
        string a = argv[i];
        auto nx = [&]() { return string(argv[++i]); };
        if (a == "--secs") secs = stod(nx()); else if (a == "--round") roundSecs = stod(nx());
        else if (a == "--seed") seed = stoull(nx()); else if (a == "--spares") nspare = stoi(nx());
        else if (a == "--lambda") LAMBDA = stod(nx()); else if (a == "--T0") SP.T0 = stod(nx()); else if (a == "--T1") SP.T1 = stod(nx());
        else if (a == "--cycles") SP.cycles = stoi(nx()); else if (a == "--dragp") SP.dragp = stoi(nx()); else if (a == "--recp") SP.recp = stoi(nx());
        else if (a == "--remat") remat = stoi(nx()); else if (a == "--nreg") NREG = stoi(nx()); else if (a == "--log") logl = stoi(nx());
        else if (a == "--lam0") SP.lam0 = stod(nx()); else if (a == "--lam1") SP.lam1 = stod(nx()); else if (a == "--keeppos") keepPosP = stoi(nx());
        else if (a == "--base") BASE = stod(nx()); else if (a == "--randfrac") randFrac = stod(nx()); else if (a == "--debug") SP.debug = stoi(nx());
        else if (a == "--mode") mode = nx(); else if (a == "--eval") evalSecs = stod(nx()); else if (a == "--first") firstSecs = stod(nx());
        else if (a == "--Tw") Tw = stod(nx()); else if (a == "--kmax") kmax = stoi(nx()); else if (a == "--evalcycles") evalCycles = stoi(nx());
        else if (a == "--ref") refPath = nx(); else if (a == "--chain") chain = stoi(nx());
        else if (a == "--sets") setsPath = nx(); else if (a == "--starts") nStarts = stoi(nx());
        else if (a == "--hotbias") hotBias = stod(nx()); else if (a == "--injbias") injBias = stod(nx());
        else if (a == "--drift") SP.drift = stoi(nx());
        else if (a == "--quench") quenchQ = stoi(nx()); else if (a == "--xr") xchMaxReaders = stoi(nx());
        else if (a == "--landsecs") landSecs = stod(nx()); else if (a == "--landover") landOver = stoi(nx()); else if (a == "--landp") landP = stod(nx());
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
    unordered_set<u64> inputSet(curOrd.begin(), curOrd.end());
    struct Snap { int peak = 1 << 30, over = 1 << 30, npeak = 1 << 30, M = 0; double E = 1e300; vector<u64> o; vector<array<u64, 3>> r; vector<char> op; };
    Snap gbest;
    auto take_best = [&](const Ev& e, const char* tag) {
        if (keyLess(e.peak, e.over, e.npeak, e.E, gbest.peak, gbest.over, gbest.npeak, gbest.E)) {
            gbest.peak = e.peak; gbest.over = e.over; gbest.npeak = e.npeak; gbest.E = e.E; gbest.M = M;
            snapshot(gbest.o, gbest.r, gbest.op);
            int same = 0; for (int x : ord) if (inputSet.count(val[x])) same++;
            fprintf(stderr, "  NEW BEST t=%.1f %s: peak %d over %d npeak %d M %d (Lt %d) shared-with-input %d\n", now_s() - tStart, tag, e.peak, e.over, e.npeak, M, Lt, same);
        }
    };
    auto shared = [&]() { int same = 0; for (int x : ord) if (inputSet.count(val[x])) same++; return same; };

    if (mode == "batch") {
        // score value sets from a file (tw_dump format: "id tag n v1 .. vn", values in a valid order)
        ifstream fin(setsPath);
        unordered_map<u64, double> chainPos; unordered_map<u64, pair<char, pair<u64, u64>>> chainRec;
        if (!refPath.empty()) {   // reference schedule ("v op a b" lines) for the chain warm start
            ifstream rf(refPath); u64 v, a, b; string op; int t = 0;
            while (rf >> v >> op >> a >> b) { chainPos[v] = t++; chainRec[v] = {op[0], {a, b}}; }
        }
        string line; int idx = 0; Ev bestE; bestE.E = 1e300; bestE.peak = 1 << 30; bestE.over = 1 << 30; bestE.npeak = 1 << 30;
        while (getline(fin, line) && now_s() - tStart < secs) {
            istringstream is(line); string id, tag; int nv; if (!(is >> id >> tag >> nv)) continue;
            vector<u64> vs(nv); for (auto& x : vs) is >> x;
            if (!build_universe({}, {}, {}, vs, {})) return 3;
            present.assign(N, 1);
            vector<double> prio(N, 1e9); for (int i = 0; i < nv; i++) { auto it = vidx.find(vs[i]); if (it != vidx.end()) prio[it->second] = i; }
            // starts: the given order (Kahn by prio) and demand-driven orders; keep the best by energy, then anneal
            LAMBDA = 1000;
            vector<int> bo, br; vector<char> ba; double bE = 1e300; int bM = 0;
            // chain warm start: positions of the previous set's best schedule; new values just before
            // their first possible reader
            vector<double> cprio(N, 1e9);
            if (!chainPos.empty()) {
                for (int c = K0; c < N; c++) { auto it = chainPos.find(val[c]); if (it != chainPos.end()) cprio[c] = it->second; }
                for (int c = K0; c < N; c++) if (cprio[c] >= 1e9) {
                    double mn = 1e9;
                    for (auto& pr : readUse[c]) if (cprio[pr.first] < 1e9) mn = min(mn, cprio[pr.first]);
                    cprio[c] = mn < 1e9 ? mn - 0.5 : 1e8;
                }
                // recipes: keep the previous recipe when its operands exist
                for (int c = K0; c < N; c++) { auto it = chainRec.find(val[c]); if (it == chainRec.end()) continue;
                    for (int r = 0; r < (int)alts[c].size(); r++) { const Rec& q = alts[c][r];
                        if (q.op == it->second.first && ((val[q.a] == it->second.second.first && val[q.b] == it->second.second.second) ||
                            (val[q.b] == it->second.second.first && val[q.a] == it->second.second.second))) { ridx[c] = r; break; } } }
            }
            for (int st = (chainPos.empty() ? 0 : -1); st < nStarts; st++) {
                bool okc = st == -1 ? warm_order(cprio) : st == 0 ? warm_order(prio) : demand_order(prio, st == 1 ? 0.0 : (double)nv * 0.3);
                if (!okc) continue;
                Ev e0 = eval();
                if (e0.E < bE) { bE = e0.E; bo = ord; br = ridx; ba = act; bM = M; }
            }
            if (bE >= 1e300) { printf("SET %d %s FAIL\n", idx++, tag.c_str()); continue; }
            ord = bo; ridx = br; act = ba; rebuild_pos(); rebuild_users(); (void)bM;
            Ev e; SAParams P = SP; P.secs = evalSecs; P.cycles = evalCycles; P.lam0 = 0;
            bool ok = sa_run(P, e);
            int cnt = M;
            printf("SET %d %s n %d M %d peak %d over %d npeak %d E %.2f\n", idx, tag.c_str(), nv, cnt, ok ? e.peak : -1, ok ? e.over : -1, ok ? e.npeak : -1, ok ? e.E : -1.0);
            fflush(stdout);
            if (ok && M <= Lt) take_best(e, tag.c_str());
            if (ok && chain) { chainPos.clear(); chainRec.clear(); for (int x : ord) { chainPos[val[x]] = pos[x]; const Rec& q = rec(x); chainRec[val[x]] = {q.op, {val[q.a], val[q.b]}}; } }
            idx++;
            if (gbest.peak <= NREG) break;
        }
    } else if (mode == "super") {
        int round = 0;
        vector<u64> spares, clones;
        while (now_s() - tStart < secs) {
            if (!build_universe(curOrd, curRec, curOp, {}, {})) return 3;
            Ev e0 = eval();
            vector<int> hot = hotness();
            vector<u64> setv; vector<int> hotw;
            for (int x = 0; x < N; x++) { setv.push_back(val[x]); hotw.push_back(min(hot[x], 20)); }
            if (remat > 0) {
                vector<pair<int, int>> hs; for (int x = K0; x < N; x++) if (hot[x] > 0 && !is_target[x]) hs.push_back({-hot[x] + rndi(3), x});
                sort(hs.begin(), hs.end()); clones.clear();
                for (int i = 0; i < (int)hs.size() && (int)clones.size() < remat; i++) clones.push_back(val[hs[i].second]);
            }
            if (logl) fprintf(stderr, "round %d t=%.1f: M=%d peak=%d over=%d npeak=%d\n", round, now_s() - tStart, M, e0.peak, e0.over, e0.npeak);
            spares = nspare > 0 ? make_spares(setv, hotw, nspare, randFrac) : vector<u64>();
            if (!build_universe(curOrd, curRec, curOp, spares, clones)) return 3;
            SAParams P = SP; P.secs = min(roundSecs, secs - (now_s() - tStart));
            Ev b;
            if (sa_run(P, b)) { take_best(b, "super"); snapshot(curOrd, curRec, curOp); }
            if (logl) fprintf(stderr, "  round %d done: best peak %d over %d np %d M %d shared %d | it %llu rec %llu/%llu comp %llu/%llu/%llu\n", round, b.peak, b.over, b.npeak, M, shared(),
                              (unsigned long long)sast.it, (unsigned long long)sast.nrecOk, (unsigned long long)sast.nrec, (unsigned long long)sast.ncomp, (unsigned long long)sast.ncompOk, (unsigned long long)sast.ncompAcc);
            round++;
            if (gbest.peak <= NREG) break;
        }
    } else if (mode == "xwalk") {
        // ---- exchange walk: force kk exchanges (hot values out, one spare in each), re-optimise the
        // order with a short anneal, accept by Metropolis on the energy (temperature Tw)
        spareLog = false;
        if (!build_universe(curOrd, curRec, curOp, {}, {})) return 3;
        SAParams P0 = SP; P0.secs = firstSecs; P0.cycles = max(2, SP.cycles);
        Ev curE;
        if (!sa_run(P0, curE)) return 4;
        take_best(curE, "first");
        snapshot(curOrd, curRec, curOp);
        fprintf(stderr, "xwalk start: peak %d over %d npeak %d E %.2f M %d\n", curE.peak, curE.over, curE.npeak, curE.E, M);
        u64 nprop = 0, nnone = 0, nsame = 0, nevals = 0, nacc = 0, nland = 0; double lastLog = now_s();
        vector<u64> tmpO; vector<array<u64, 3>> tmpR; vector<char> tmpP;
        while (now_s() - tStart < secs && gbest.peak > NREG) {
            if (!build_universe(curOrd, curRec, curOp, {}, {})) return 3;
            eval();
            vector<int> hot = hotness();
            vector<u64> setv; vector<int> hotw;
            for (int x = 0; x < N; x++) { setv.push_back(val[x]); hotw.push_back(min(hot[x], 20)); }
            vector<u64> spares = make_spares(setv, hotw, nspare, randFrac);
            if (!build_universe(curOrd, curRec, curOp, spares, {})) return 3;
            Ev e0 = eval();
            int kk = 1 + rndi(kmax), done = 0;
            nprop++;
            for (int tries = 0; tries < 300 && done < kk; tries++) {
                vector<int> hs; for (int i = 0; i < M; i++) if (live[i] + 1 >= e0.peak - 1) hs.push_back(i);
                int x = -1;
                if (!hs.empty() && rndi(4) != 0) {
                    int f = hs[rndi((int)hs.size())];
                    vector<int> cx; for (int y : ord) if (!is_target[y] && stp[y] < f && lastu[y] > f) cx.push_back(y);
                    if (!cx.empty()) x = cx[rndi((int)cx.size())];
                }
                if (x < 0) x = ord[rndi(M)];
                save_state();
                if (exchange(x) && M <= Lt) { done++; e0 = eval(); } else { recipe_undo(); eval(); }
            }
            if (!done) { nnone++; continue; }
            snapshot(tmpO, tmpR, tmpP);
            if (set_hash(tmpO) == set_hash(curOrd)) { nsame++; continue; }
            SAParams P = SP; P.secs = evalSecs; P.cycles = evalCycles; P.lam0 = 0; double sv = LAMBDA; LAMBDA = 1000;
            Ev ne; bool ok = sa_run(P, ne); nevals++;
            if (ok && ne.peak == NREG + 1 && ne.over <= landOver && rndu() < landP) {   // close: a longer landing attempt
                SAParams PL = SP; PL.secs = landSecs; PL.cycles = 4; PL.lam0 = 0; Ev le; nland++;
                if (sa_run(PL, le) && keyLess(le.peak, le.over, le.npeak, le.E, ne.peak, ne.over, ne.npeak, ne.E)) ne = le;
            }
            LAMBDA = sv;
            if (ok) {
                if (ne.peak <= NREG) { take_best(ne, "xwalk"); break; }
                bool accept = ne.E <= curE.E || rndu() < exp(-(ne.E - curE.E) / Tw);
                if (accept) { nacc++; curE = ne; snapshot(curOrd, curRec, curOp); take_best(ne, "xwalk"); }
            }
            if (logl && now_s() - lastLog > 30) {
                lastLog = now_s();
                fprintf(stderr, "[%.0fs] prop %llu evals %llu acc %llu (none %llu same %llu) | cur peak %d over %d np %d E %.1f shared %d | best peak %d over %d np %d\n",
                        now_s() - tStart, (unsigned long long)nprop, (unsigned long long)nevals, (unsigned long long)nacc, (unsigned long long)nnone, (unsigned long long)nsame,
                        curE.peak, curE.over, curE.npeak, curE.E, (int)count_if(curOrd.begin(), curOrd.end(), [&](u64 v) { return inputSet.count(v) > 0; }), gbest.peak, gbest.over, gbest.npeak);
            }
        }
        fprintf(stderr, "xwalk end: prop %llu evals %llu acc %llu (none %llu same %llu) landing tries %llu\n", (unsigned long long)nprop, (unsigned long long)nevals, (unsigned long long)nacc,
                (unsigned long long)nnone, (unsigned long long)nsame, (unsigned long long)nland);
    } else {
        // ---- set walk
        spareLog = false;
        if (!build_universe(curOrd, curRec, curOp, {}, {})) return 3;
        SAParams P0 = SP; P0.secs = firstSecs; P0.cycles = max(2, SP.cycles);
        Ev curE;
        if (!sa_run(P0, curE)) return 4;
        take_best(curE, "first");
        snapshot(curOrd, curRec, curOp);
        fprintf(stderr, "walk start: peak %d over %d npeak %d E %.2f M %d\n", curE.peak, curE.over, curE.npeak, curE.E, M);
        unordered_map<u64, double> seen;
        seen[set_hash(curOrd)] = curE.E;
        u64 nprop = 0, nrej_len = 0, nrej_same = 0, nrej_seen = 0, nevals = 0, nacc = 0, nfail = 0;
        double lastLog = now_s();
        while (now_s() - tStart < secs && gbest.peak > NREG) {
            // current state universe (no spares) for hotness and candidates
            if (!build_universe(curOrd, curRec, curOp, {}, {})) return 3;
            eval();
            vector<int> hot = hotness();
            unordered_map<u64, int> hotByVal; for (int x = 0; x < N; x++) if (hot[x]) hotByVal[val[x]] = hot[x];
            unordered_map<u64, double> prioByVal; for (int x = K0; x < N; x++) prioByVal[val[x]] = pos[x];
            vector<u64> setv; vector<int> hotw;
            for (int x = 0; x < N; x++) { setv.push_back(val[x]); hotw.push_back(min(hot[x], 20)); }
            // injection candidates (scored by hotness of the helped values)
            int kk = 1 + (int)(-log(1.0 - rndu() * 0.999) * (kmax / 3.0)); kk = min(kk, kmax);
            vector<u64> inj = make_spares(setv, hotw, kk, randFrac);
            nprop++;
            if (inj.empty()) { nfail++; continue; }
            if (!build_universe(curOrd, curRec, curOp, inj, {})) return 3;
            present.assign(N, 1);   // set + injected
            vector<int> sweep = ord; { vector<char> inO(N, 0); for (int x : ord) inO[x] = 1; for (int c = K0; c < N; c++) if (!inO[c]) sweep.push_back(c); }
            // injected values sit after their operands in the sweep (they are derivable from the set)
            int nInit = 0; for (int c = K0; c < N; c++) nInit++;
            vector<char> isInj(N, 0); for (u64 w : inj) { auto it = vidx.find(w); if (it != vidx.end()) isInj[it->second] = 1; }
            // collapse: remove removable values one at a time, biased to hot ones, away from injected ones
            int cnt = nInit;
            while (true) {
                vector<int> R = removable_list(sweep);
                if (SP.debug >= 2) fprintf(stderr, "dbg collapse cnt %d removable %zu (inj %zu)\n", cnt, R.size(), inj.size());
                if (R.empty()) break;
                double tot = 0; vector<double> wv(R.size());
                for (size_t i = 0; i < R.size(); i++) {
                    int c = R[i]; auto it = hotByVal.find(val[c]);
                    double w = 1.0 + hotBias * (it != hotByVal.end() ? min(it->second, 10) : 0);
                    if (isInj[c]) w *= injBias;
                    wv[i] = w; tot += w;
                }
                double r = rndu() * tot; size_t pick = 0;
                for (; pick + 1 < R.size(); pick++) { r -= wv[pick]; if (r <= 0) break; }
                present[R[pick]] = 0; cnt--;
            }
            if (cnt > Lt) { nrej_len++; continue; }
            // new set
            vector<u64> nv; for (int c = K0; c < N; c++) if (present[c]) nv.push_back(val[c]);
            u64 h = set_hash(nv);
            if (h == set_hash(curOrd)) { nrej_same++; continue; }
            // warm order: old position for kept values, new values just before their first possible reader
            vector<double> prio(N, 1e9);
            for (int c = K0; c < N; c++) { auto it = prioByVal.find(val[c]); if (it != prioByVal.end()) prio[c] = it->second; }
            for (int c = K0; c < N; c++) if (present[c] && prio[c] >= 1e9) {
                double mn = 1e9;
                for (auto& pr : readUse[c]) if (present[pr.first] && prio[pr.first] < 1e9) mn = min(mn, prio[pr.first]);
                prio[c] = mn < 1e9 ? mn - 0.5 : 1e8;
            }
            if (!warm_order(prio)) { nfail++; continue; }
            if (SP.debug && !check_state("warm")) return 7;
            double cachedE = 0; bool wasSeen = false;
            { auto it = seen.find(h); if (it != seen.end()) { wasSeen = true; cachedE = it->second; } }
            Ev ne; bool ok;
            if (wasSeen && rndi(4) != 0) { nrej_seen++; ne.E = cachedE; ok = false; }
            else {
                SAParams P = SP; P.secs = evalSecs; P.cycles = evalCycles; P.lam0 = 0; double sv = LAMBDA; LAMBDA = 1000;
                ok = sa_run(P, ne); LAMBDA = sv; nevals++;
                if (ok) { seen[h] = min(ne.E, wasSeen ? cachedE : 1e300); }
            }
            if (ok) {
                if (ne.peak <= NREG) { take_best(ne, "walk"); break; }
                bool accept = ne.E <= curE.E || rndu() < exp(-(ne.E - curE.E) / Tw);
                if (accept) {
                    nacc++; curE = ne; snapshot(curOrd, curRec, curOp);
                    take_best(ne, "walk");
                }
            }
            if (logl && now_s() - lastLog > 30) {
                lastLog = now_s();
                fprintf(stderr, "[%.0fs] prop %llu evals %llu acc %llu rej(len %llu same %llu seen %llu fail %llu) | cur peak %d over %d np %d E %.1f shared %d | best peak %d over %d np %d\n",
                        now_s() - tStart, (unsigned long long)nprop, (unsigned long long)nevals, (unsigned long long)nacc, (unsigned long long)nrej_len,
                        (unsigned long long)nrej_same, (unsigned long long)nrej_seen, (unsigned long long)nfail, curE.peak, curE.over, curE.npeak, curE.E,
                        (int)count_if(curOrd.begin(), curOrd.end(), [&](u64 v) { return inputSet.count(v) > 0; }), gbest.peak, gbest.over, gbest.npeak);
            }
        }
        fprintf(stderr, "walk end: prop %llu evals %llu acc %llu rej(len %llu same %llu seen %llu fail %llu)\n", (unsigned long long)nprop, (unsigned long long)nevals,
                (unsigned long long)nacc, (unsigned long long)nrej_len, (unsigned long long)nrej_same, (unsigned long long)nrej_seen, (unsigned long long)nfail);
    }
    printf("RESULT %d %d %d %d %.4f\n", gbest.peak, gbest.M, gbest.over, gbest.npeak, gbest.E);
    for (size_t i = 0; i < gbest.o.size(); i++) printf("%llu %c %llu %llu\n", (unsigned long long)gbest.o[i], gbest.op[i], (unsigned long long)gbest.r[i][1], (unsigned long long)gbest.r[i][2]);
    return 0;
}
