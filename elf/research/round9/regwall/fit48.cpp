// fit48.cpp - simulated annealing over evaluation order + recipe choice for the 48-register fit.
// Written for research/round9/regwall (own code; the move set is in the spirit of
// johntaylorai's pebble48_flex.cpp, CC0, but nothing is copied).
//
// Model (matches src/validate.py): node x occupies a register from the step after it is made
// (starts: from step 0) until its last read; a step needs (#values alive across it) + 1 <= nreg.
// Targets only have to be produced once. A non-target node without active readers is dead
// (dropped; that would shorten the program).
//
// stdin:
//   k m nreg
//   for each computed node i = k .. k+m-1:  is_target R cur  then R triples "op a b"
//   initial order: m node indices (topological for the cur recipes)
//   optional: nfree then nfree node indices that cost no register (analysis of the bottleneck)
// argv: secs seed [base T0 T1 cycles dragp]
// stdout: "peak active over npeak E" then one line per active node in order: "node op a b"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <random>
#include <vector>
using namespace std;

struct Rec { char op; int a, b; };

static int k, m, N, NREG, C;
static vector<vector<Rec>> alts;
static vector<int> is_target;
static vector<int> ord, pos, ridx;
static vector<vector<int>> users;   // consumers under current recipes (one entry per consumer)
static vector<int> act, stp, lastu, diff_, live;
static vector<char> freev;           // nodes that cost no register (analysis only)
static int M;                        // active count
static double BASE = 6.0;
static vector<double> wtab;          // energy weight by live count
static mt19937_64 rng;

static inline uint64_t rnd() { return rng(); }
static inline int rndi(int n) { return (int)(rng() % (uint64_t)n); }
static inline double rndu() { return (rng() >> 11) * (1.0 / 9007199254740992.0); }

static void add_user(int x, int u) { users[x].push_back(u); }
static void del_user(int x, int u) {
    auto& v = users[x];
    for (size_t i = 0; i < v.size(); i++) if (v[i] == u) { v[i] = v.back(); v.pop_back(); return; }
}
static void set_recipe(int u, int r) {
    const Rec& o = alts[u][ridx[u]];
    del_user(o.a, u); if (o.b != o.a) del_user(o.b, u);
    ridx[u] = r;
    const Rec& n = alts[u][r];
    add_user(n.a, u); if (n.b != n.a) add_user(n.b, u);
}

static void compute_act() {
    for (int i = 0; i < N; i++) act[i] = (i >= k) ? is_target[i] : 0;
    for (int t = m - 1; t >= 0; t--) {
        int u = ord[t];
        if (!act[u]) continue;
        const Rec& r = alts[u][ridx[u]];
        act[r.a] = 1; act[r.b] = 1;
    }
}

struct Ev { double E; int peak, npeak, over; };

static Ev eval() {
    int e = 0;
    for (int i = 0; i < k; i++) { stp[i] = -1; lastu[i] = -1; }
    for (int t = 0; t < m; t++) {
        int u = ord[t];
        lastu[u] = -1;
        if (act[u]) {
            stp[u] = e;
            const Rec& r = alts[u][ridx[u]];
            lastu[r.a] = e; lastu[r.b] = e;   // in order, so the last write is the max
            e++;
        } else stp[u] = -2;
    }
    M = e;
    for (int i = 0; i <= M; i++) diff_[i] = 0;
    for (int i = 0; i < k; i++) if (lastu[i] > 0 && !freev[i]) { diff_[0]++; diff_[lastu[i]]--; }
    for (int t = 0; t < m; t++) {
        int u = ord[t];
        if (!act[u]) continue;
        int s = stp[u];
        if (lastu[u] > s + 1 && !freev[u]) { diff_[s + 1]++; diff_[lastu[u]]--; }
    }
    Ev r{0.0, 0, 0, 0};
    int cur = 0;
    for (int i = 0; i < M; i++) {
        cur += diff_[i];
        live[i] = cur;
        r.E += wtab[cur];
        if (cur > r.peak) { r.peak = cur; r.npeak = 1; }
        else if (cur == r.peak) r.npeak++;
        if (cur > C) r.over += cur - C;
    }
    r.peak += 1;   // + result register
    return r;
}

// move node at position t to position t2 (shifting the nodes in between)
static void shift(int t, int t2) {
    int u = ord[t];
    if (t2 > t) { for (int i = t; i < t2; i++) { ord[i] = ord[i + 1]; pos[ord[i]] = i; } }
    else { for (int i = t; i > t2; i--) { ord[i] = ord[i - 1]; pos[ord[i]] = i; } }
    ord[t2] = u; pos[u] = t2;
}
static inline int lo_of(int u, int r) {
    const Rec& x = alts[u][r];
    return max(x.a >= k ? pos[x.a] : -1, x.b >= k ? pos[x.b] : -1) + 1;
}
static inline int hi_of(int u) {
    int h = m - 1;
    for (int w : users[u]) if (pos[w] - 1 < h) h = pos[w] - 1;
    return h;
}

// drag: move the node at t to t2; when moving earlier its ancestors in [t2, t) come along (before
// it), when moving later its descendants in (t, t2] come along (after it). Relative order kept.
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
        const Rec& r = alts[u][ridx[u]];
        flag[r.a] = 1; flag[r.b] = 1;
        for (int i = t - 1; i >= t2; i--) {
            int x = ord[i];
            if (flag[x]) { segA.push_back(x); const Rec& q = alts[x][ridx[x]]; flag[q.a] = 1; flag[q.b] = 1; }
            else segB.push_back(x);
        }
        for (int i = t2; i <= t; i++) { int x = ord[i]; const Rec& q = alts[x][ridx[x]]; flag[q.a] = 0; flag[q.b] = 0; }
        int w = t2;
        for (int i = (int)segA.size() - 1; i >= 0; i--) ord[w++] = segA[i];
        ord[w++] = u;
        for (int i = (int)segB.size() - 1; i >= 0; i--) ord[w++] = segB[i];
    } else {
        flag[u] = 1;
        for (int i = t + 1; i <= t2; i++) {
            int x = ord[i];
            const Rec& q = alts[x][ridx[x]];
            if (flag[q.a] || flag[q.b]) { segA.push_back(x); flag[x] = 1; }
            else segB.push_back(x);
        }
        flag[u] = 0;
        for (int x : segA) flag[x] = 0;
        int w = t;
        for (int x : segB) ord[w++] = x;
        ord[w++] = u;
        for (int x : segA) ord[w++] = x;
    }
    for (int i = lo; i <= hi; i++) pos[ord[i]] = i;
}
static void undrag() {
    for (size_t i = 0; i < saved.size(); i++) { ord[seg_lo + i] = saved[i]; pos[saved[i]] = seg_lo + (int)i; }
}

int main(int argc, char** argv) {
    ios::sync_with_stdio(false);
    double secs = argc > 1 ? atof(argv[1]) : 10;
    uint64_t seed = argc > 2 ? strtoull(argv[2], 0, 10) : 1;
    BASE = argc > 3 ? atof(argv[3]) : 6.0;
    double T0 = argc > 4 ? atof(argv[4]) : 3.0;
    double T1 = argc > 5 ? atof(argv[5]) : 0.05;
    int cycles = argc > 6 ? atoi(argv[6]) : 8;
    int dragp = argc > 7 ? atoi(argv[7]) : 25;      // percent of moves that are drag moves
    rng.seed(seed * 0x9E3779B97F4A7C15ULL + 12345);
    if (!(cin >> k >> m >> NREG)) return 1;
    C = NREG - 1;
    N = k + m;
    alts.assign(N, {}); is_target.assign(N, 0); ridx.assign(N, 0);
    for (int i = k; i < N; i++) {
        int R, cur; cin >> is_target[i] >> R >> cur;
        alts[i].resize(R);
        for (int r = 0; r < R; r++) cin >> alts[i][r].op >> alts[i][r].a >> alts[i][r].b;
        ridx[i] = cur;
    }
    ord.resize(m); pos.assign(N, -1);
    for (int t = 0; t < m; t++) { cin >> ord[t]; pos[ord[t]] = t; }
    freev.assign(N, 0);
    { int nf = 0; if (cin >> nf) for (int i = 0; i < nf; i++) { int x; cin >> x; if (x >= 0 && x < N) freev[x] = 1; } }
    users.assign(N, {});
    for (int i = k; i < N; i++) { const Rec& r = alts[i][ridx[i]]; add_user(r.a, i); if (r.b != r.a) add_user(r.b, i); }
    flag.assign(N, 0);
    act.assign(N, 0); stp.assign(N, 0); lastu.assign(N, -1); diff_.assign(m + 2, 0); live.assign(m + 2, 0);
    // energy weights: overflow dominates, then a soft push away from the cap
    wtab.assign(N + 4, 0.0);
    for (int x = 0; x < (int)wtab.size(); x++) {
        if (x > C) wtab[x] = 40.0 * (x - C) + 20.0 * (x - C) * (x - C);
        else wtab[x] = pow(BASE, (double)(x - C)) * (x >= C - 6 ? 1.0 : 0.0);
    }
    vector<int> multi;
    for (int i = k; i < N; i++) if (alts[i].size() > 1) multi.push_back(i);
    // sanity: order topological
    for (int t = 0; t < m; t++) { int u = ord[t]; if (lo_of(u, ridx[u]) > t) { fprintf(stderr, "bad initial order\n"); return 2; } }
    compute_act();
    Ev cur = eval();
    vector<int> best_ord = ord, best_ridx = ridx;
    Ev best = cur;
    int best_M = M;
    auto better = [&](const Ev& a, int aM, const Ev& b, int bM) {
        if (aM != bM) return aM < bM;            // dead node -> shorter program
        if (a.peak != b.peak) return a.peak < b.peak;
        if (a.over != b.over) return a.over < b.over;
        if (a.npeak != b.npeak) return a.npeak < b.npeak;
        return a.E < b.E;
    };
    auto t0 = chrono::steady_clock::now();
    uint64_t it = 0, acc = 0;
    double T = T0;
    vector<int> cand; cand.reserve(N);
    vector<int> hs; hs.reserve(m);
    double last_report = 0;
    while (true) {
        if ((it & 1023) == 0) {
            double el = chrono::duration<double>(chrono::steady_clock::now() - t0).count();
            if (el >= secs) break;
            if (best.peak <= NREG && best_M < m) break;
            if (best.peak <= NREG && el > 0.5) break;
            double frac = el / secs;
            double cyc = fmod(frac * cycles, 1.0);
            T = T0 * pow(T1 / T0, cyc);
            if (el - last_report > 30) {
                last_report = el;
                fprintf(stderr, "[%.0fs] it=%llu acc=%llu T=%.3f cur peak=%d over=%d np=%d E=%.2f | best peak=%d over=%d np=%d\n",
                        el, (unsigned long long)it, (unsigned long long)acc, T, cur.peak, cur.over, cur.npeak, cur.E,
                        best.peak, best.over, best.npeak);
            }
        }
        it++;
        // collect high steps lazily: pick a step near the top
        int mv = rndi(100);
        int u = -1, t = -1, t2 = -1, newr = -1;
        // choose a focus step among the highest live steps
        int focus = -1;
        if (rndi(4) != 0) {
            int thr = cur.peak - 1 - (rndi(3) == 0 ? 1 : 0);
            hs.clear();
            for (int i = 0; i < M; i++) if (live[i] >= thr) hs.push_back(i);
            if (!hs.empty()) focus = hs[rndi((int)hs.size())];
        }
        if (mv < dragp) {
            // drag move: a node jumps far, taking its ancestors (earlier) / descendants (later)
            if (focus >= 0 && rndi(2)) {
                cand.clear();
                for (int x = k; x < N; x++) {
                    if (!act[x]) continue;
                    if (stp[x] < focus && lastu[x] > focus) cand.push_back(x);       // alive across: later
                    else if (stp[x] > focus) {                                       // reads an alive value: earlier
                        const Rec& q = alts[x][ridx[x]];
                        int sa = q.a < k ? -1 : stp[q.a], sb = q.b < k ? -1 : stp[q.b];
                        if (sa < focus || sb < focus) cand.push_back(x);
                    }
                }
                if (cand.empty()) continue;
                u = cand[rndi((int)cand.size())];
                t = pos[u];
                if (stp[u] < focus) t2 = min(m - 1, focus + 1 + rndi(max(1, m - focus - 1)));
                else t2 = max(0, focus - rndi(focus + 1));
            } else {
                t = rndi(m); u = ord[t];
                if (rndi(2)) t2 = rndi(m);
                else t2 = min(m - 1, max(0, t + rndi(41) - 20));
            }
            if (t2 == t) continue;
            drag(t, t2);
            Ev ne = eval();
            double dE = ne.E - cur.E;
            if (dE <= 0 || rndu() < exp(-dE / T)) {
                cur = ne; acc++;
                if (better(cur, M, best, best_M)) { best = cur; best_M = M; best_ord = ord; best_ridx = ridx; }
            } else { undrag(); eval(); }
        } else if (mv < 70) {
            // order move
            if (focus >= 0) {
                // pick a value alive across focus, or the node at focus
                cand.clear();
                for (int x = 0; x < N; x++) {
                    if (x >= k && !act[x]) continue;
                    int s = x < k ? -1 : stp[x];
                    if (s < focus && lastu[x] > focus) cand.push_back(x);
                }
                if (cand.empty()) continue;
                int x = cand[rndi((int)cand.size())];
                int c = rndi(3);
                if (c == 0 && x >= k) {
                    // move definition of x later (past focus if possible)
                    u = x; t = pos[u];
                    int hi = hi_of(u);
                    if (hi <= t) continue;
                    t2 = t + 1 + rndi(hi - t);
                } else {
                    // move a reader of x that is after focus earlier
                    cand.clear();
                    for (int w : users[x]) if (act[w] && stp[w] > focus) cand.push_back(w);
                    if (cand.empty()) continue;
                    u = cand[rndi((int)cand.size())];
                    t = pos[u];
                    int lo = lo_of(u, ridx[u]);
                    if (lo >= t) continue;
                    t2 = lo + rndi(t - lo);
                }
            } else {
                t = rndi(m); u = ord[t];
                int lo = lo_of(u, ridx[u]), hi = hi_of(u);
                if (hi <= lo) continue;
                int c = rndi(4);
                if (c == 0) t2 = lo; else if (c == 1) t2 = hi;
                else if (c == 2) t2 = t + (rndi(2) ? 1 : -1);
                else t2 = lo + rndi(hi - lo + 1);
                if (t2 < lo || t2 > hi || t2 == t) continue;
            }
            shift(t, t2);
            Ev ne = eval();
            double dE = ne.E - cur.E;
            if (dE <= 0 || rndu() < exp(-dE / T)) {
                cur = ne; acc++;
                if (better(cur, M, best, best_M)) { best = cur; best_M = M; best_ord = ord; best_ridx = ridx; }
            } else { shift(t2, t); eval(); }
        } else {
            // recipe move
            if (multi.empty()) continue;
            if (focus >= 0 && rndi(3) != 0) {
                // a reader after focus of a value alive across focus
                cand.clear();
                for (int x = 0; x < N; x++) {
                    if (x >= k && !act[x]) continue;
                    int s = x < k ? -1 : stp[x];
                    if (s < focus && lastu[x] > focus)
                        for (int w : users[x]) if (act[w] && stp[w] > focus && alts[w].size() > 1) cand.push_back(w);
                }
                if (cand.empty()) continue;
                u = cand[rndi((int)cand.size())];
            } else u = multi[rndi((int)multi.size())];
            int R = (int)alts[u].size();
            newr = rndi(R - 1); if (newr >= ridx[u]) newr++;
            t = pos[u];
            int lo = lo_of(u, newr), hi = hi_of(u);
            if (lo > hi) continue;
            // a recipe must not read u itself (excluded at input) and must be acyclic: operands
            // positioned before hi guarantee that (they precede every reader of u).
            int oldr = ridx[u];
            // when moving later, the nodes in (t, t2] shift down by one: an operand at position
            // lo-1 > t ends up at lo-2, so u may go to lo-1 (pre-shift coordinates).
            if (t >= lo && t <= hi) t2 = t;
            else if (t < lo) t2 = (lo - 1) + (rndi(2) ? rndi(hi - lo + 2) : 0);
            else t2 = hi;
            int tt = t2;
            set_recipe(u, newr);
            if (tt != t) shift(t, tt);
            // verify (cheap) that u is after its operands and before its readers
            int lo2 = lo_of(u, newr), hi2 = hi_of(u);
            if (pos[u] < lo2 || pos[u] > hi2) { if (tt != t) shift(tt, t); set_recipe(u, oldr); continue; }
            compute_act();
            Ev ne = eval();
            double dE = ne.E - cur.E;
            if (M < best_M) dE = -1e9;
            if (dE <= 0 || rndu() < exp(-dE / T)) {
                cur = ne; acc++;
                if (better(cur, M, best, best_M)) { best = cur; best_M = M; best_ord = ord; best_ridx = ridx; }
            } else {
                if (tt != t) shift(tt, t);
                set_recipe(u, oldr);
                compute_act();
                eval();
            }
        }
    }
    // restore best
    for (int i = k; i < N; i++) if (ridx[i] != best_ridx[i]) set_recipe(i, best_ridx[i]);
    ord = best_ord; for (int t2 = 0; t2 < m; t2++) pos[ord[t2]] = t2;
    compute_act();
    Ev f = eval();
    fprintf(stderr, "done it=%llu acc=%llu peak=%d over=%d npeak=%d active=%d\n", (unsigned long long)it,
            (unsigned long long)acc, f.peak, f.over, f.npeak, M);
    printf("%d %d %d %d %.6f\n", f.peak, M, f.over, f.npeak, f.E);
    for (int t2 = 0; t2 < m; t2++) {
        int u = ord[t2];
        if (!act[u]) continue;
        const Rec& r = alts[u][ridx[u]];
        printf("%d %c %d %d\n", u, r.op, r.a, r.b);
    }
    return 0;
}
