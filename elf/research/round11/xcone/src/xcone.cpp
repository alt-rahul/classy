// xcone.cpp - round 11 kill test of the "cross-cone cascade" scan on triwalk plateau variants.
// Modified by us (2026-12-07): ported from cascade_horner3_standalone.cpp in the public Kaggle notebook
// xinzex/santa-2026-cross-cone-cascade-lb-125-061 (Apache License 2.0, Kaggle default for public notebooks; the API shows
// no explicit licence field). Everything above the "driver" section is the notebook's code unchanged except that the
// OpenMP include is dropped; the notebook's ValueSetEngine itself follows goodpjw2008's triwalk (Apache License 2.0).
// The driver (main) is ours: one thread, deterministic, programs or value-set variants as input, counts of equal-length
// rewrites, every strict gain logged with its value set and (if it fits 48 registers) a verified program.
// Build: g++ -O2 -std=c++20 xcone.cpp -o xcone
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <queue>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <vector>

using namespace std;
using u64 = uint64_t;
using u128 = unsigned __int128;

static inline double nowSec() {
    using namespace chrono;
    return duration<double>(steady_clock::now().time_since_epoch()).count();
}

struct Rng {
    u64 s = 88172645463325252ULL;
    inline u64 next() { s ^= s << 13; s ^= s >> 7; s ^= s << 17; return s; }
    inline u64 operator()(u64 n) { return (u64)(((u128)next() * n) >> 64); }
    inline double u() { return (next() >> 11) * 0x1.0p-53; }
};

struct Puzzle {
    string id;
    vector<u64> start, targets;
    u64 L = 0;
    int regs = 48;
    vector<array<int, 4>> prog;
};

static bool readPuzzle(istream& in, Puzzle& p) {
    string tag;
    if (!(in >> tag) || tag != "P") return false;
    int k, m, n;
    in >> p.id >> k;
    p.start.resize(k);
    for (auto& x : p.start) in >> x;
    in >> m;
    p.targets.resize(m);
    for (auto& x : p.targets) in >> x;
    in >> p.L >> p.regs >> n;
    p.prog.resize(n);
    for (auto& x : p.prog) {
        string op;
        in >> op >> x[1] >> x[2] >> x[3];
        x[0] = (int)op[0];
    }
    return true;
}

// Exact zero-trust 48-register program verifier
static bool verifyProgStrict(const Puzzle& P, const vector<array<int, 4>>& prog) {
    if ((int)prog.size() > 4096) return false;
    vector<u64> reg(P.regs, 0);
    vector<bool> valid(P.regs, false);
    for (size_t i = 0; i < P.start.size(); i++) { reg[i] = P.start[i]; valid[i] = true; }
    unordered_set<u64> hit(P.start.begin(), P.start.end());
    for (const auto& ins : prog) {
        int op = ins[0], i = ins[1], j = ins[2], d = ins[3];
        if (i < 0 || i >= P.regs || j < 0 || j >= P.regs || d < 0 || d >= P.regs) return false;
        if (!valid[i] || !valid[j]) return false;
        u64 a = reg[i], b = reg[j], r = 0;
        if (op == '+') { if (b > P.L - a) return false; r = a + b; }
        else if (op == '-') { if (a <= b) return false; r = a - b; }
        else if (op == '*') { if ((u128)a * b > (u128)P.L) return false; r = a * b; }
        else if (op == '/') { if (b == 0 || a % b != 0) return false; r = a / b; }
        else return false;
        if (r == 0 || r > P.L) return false;
        reg[d] = r; valid[d] = true; hit.insert(r);
    }
    for (u64 t : P.targets) if (!hit.count(t)) return false;
    return true;
}

// Minimal Value-Set Triple Closure, Pruning, and 48-Register Scheduler (after goodpjw2008's triwalk)
struct ValueSetEngine {
    static constexpr int MV = 512, MT = 1 << 14, HC = 4096;
    static inline u64 hsh(u64 v) { return v * 0x9E3779B97F4A7C15ULL; }

    const Puzzle& P;
    u64 L;
    Rng rng;
    u64 val[MV];
    bool alive[MV], isS[MV], isT[MV];
    int apos[MV], al[MV];
    u64 av[MV];
    int nal = 0, nStart = 0, one = -1;
    vector<int> freeS, startSlots;
    u64 hk[HC]; int16_t hv[HC];
    int16_t ta[MT], tb[MT], tc[MT], tx[MT];
    uint8_t tt[MT];
    int16_t tpa[MT], tpb[MT], tpc[MT];
    vector<int> freeT;
    int tHigh = 0;
    vector<int> inc[MV];
    int deg[MV], crit[MV], sup[MV];
    double posv[MV];
    struct Rel { int y, z, k; } rel[4 * MV];
    int nrel = 0;

    int16_t rem_[MT]; uint8_t tk[MT]; bool vis[MV], lost[MV];
    int que[MV];
    vector<int> L1, Q1; vector<pair<int, int>> ns;

    struct Sch { vector<int> seq; int da[MV], db[MV]; uint8_t op[MV]; } sc;
    int idxOf[MV], lastU[MV]; vector<int> die_;

    explicit ValueSetEngine(const Puzzle& p, u64 seed = 1) : P(p), L(p.L) {
        rng.s = seed ? seed : 1;
        memset(hk, 0, sizeof hk); memset(alive, 0, sizeof alive);
        memset(isS, 0, sizeof isS); memset(isT, 0, sizeof isT);
        memset(deg, 0, sizeof deg); memset(crit, 0, sizeof crit);
        memset(lost, 0, sizeof lost);
        for (int i = MV - 1; i >= 0; i--) freeS.push_back(i);
        for (int i = MT - 1; i >= 0; i--) freeT.push_back(i);
    }

    inline int look(u64 v) const {
        size_t i = hsh(v) >> 52;
        while (hk[i]) { if (hk[i] == v) return hv[i]; i = (i + 1) & (HC - 1); }
        return -1;
    }
    void hput(u64 v, int s) { size_t i = hsh(v) >> 52; while (hk[i]) i = (i + 1) & (HC - 1); hk[i] = v; hv[i] = (int16_t)s; }
    void hdel(u64 v) {
        size_t i = hsh(v) >> 52; while (hk[i] != v) i = (i + 1) & (HC - 1);
        size_t j = i;
        for (;;) {
            j = (j + 1) & (HC - 1); if (!hk[j]) break;
            size_t k = hsh(hk[j]) >> 52;
            if (((j - k) & (HC - 1)) >= ((j - i) & (HC - 1))) { hk[i] = hk[j]; hv[i] = hv[j]; i = j; }
        }
        hk[i] = 0;
    }
    inline bool fre(int x) const { return isS[x] || x == one; }
    inline bool removable(int x) const { return !isS[x] && !isT[x]; }
    inline bool derives(int t, int x) const { return ta[t] != tb[t] || tc[t] == x; }
    int sole(int x) const { for (int t : inc[x]) if (derives(t, x)) return t; return -1; }
    inline void critAdd(int t, int x, int d) {
        int a = ta[t], b = tb[t], c = tc[t];
        if (a != x) crit[a] += d;
        if (b != x && b != a) crit[b] += d;
        if (c != x) crit[c] += d;
    }
    void addTri(int a, int b, int c, int type) {
        int t = freeT.back(); freeT.pop_back(); tHigh = max(tHigh, t + 1);
        int D[3], nd = 0; if (a == b) D[nd++] = c; else { D[0] = a; D[1] = b; D[2] = c; nd = 3; }
        for (int i = 0; i < nd; i++) if (!fre(D[i]) && deg[D[i]] == 1) critAdd(sole(D[i]), D[i], -1);
        ta[t] = (int16_t)a; tb[t] = (int16_t)b; tc[t] = (int16_t)c; tt[t] = (uint8_t)type; tx[t] = (int16_t)(a ^ b ^ c);
        tpa[t] = (int16_t)inc[a].size(); inc[a].push_back(t);
        if (b != a) { tpb[t] = (int16_t)inc[b].size(); inc[b].push_back(t); }
        tpc[t] = (int16_t)inc[c].size(); inc[c].push_back(t);
        for (int i = 0; i < nd; i++) { deg[D[i]]++; if (!fre(D[i]) && deg[D[i]] == 1) critAdd(t, D[i], +1); }
    }
    inline void unlinkAt(int x, int p) {
        int l = inc[x].back(); inc[x].pop_back(); if (p == (int)inc[x].size()) return;
        inc[x][p] = l; if (ta[l] == x) tpa[l] = (int16_t)p; else if (tb[l] == x) tpb[l] = (int16_t)p; else tpc[l] = (int16_t)p;
    }
    void delTri(int t) {
        int a = ta[t], b = tb[t], c = tc[t];
        int D[3], nd = 0; if (a == b) D[nd++] = c; else { D[0] = a; D[1] = b; D[2] = c; nd = 3; }
        for (int i = 0; i < nd; i++) if (!fre(D[i]) && deg[D[i]] == 1) critAdd(t, D[i], -1);
        unlinkAt(a, tpa[t]); if (b != a) unlinkAt(b, tpb[t]); unlinkAt(c, tpc[t]);
        for (int i = 0; i < nd; i++) { deg[D[i]]--; if (!fre(D[i]) && deg[D[i]] == 1) critAdd(sole(D[i]), D[i], +1); }
        freeT.push_back(t);
    }
    void enumerate(u64 w) {
        nrel = 0; u64 Lw = L / w; int z;
        for (int i = 0; i < nal; i++) {
            u64 y = av[i]; int s = al[i];
            if (y <= L - w && (z = look(w + y)) >= 0) rel[nrel++] = {s, z, 0};
            if (w > y) {
                u64 d = w - y;
                if (d >= y && (z = look(d)) >= 0) rel[nrel++] = {s, z, 1};
                if (y > 1) { u64 q = w / y; if (q >= y && q * y == w && (z = look(q)) >= 0) rel[nrel++] = {s, z, 3}; }
            }
            if (w > 1 && y > 1 && y <= Lw && (z = look(w * y)) >= 0) rel[nrel++] = {s, z, 2};
        }
        if (w <= L - w && (z = look(w + w)) >= 0) rel[nrel++] = {-1, z, 4};
        if (w <= Lw && w > 1 && (z = look(w * w)) >= 0) rel[nrel++] = {-1, z, 5};
    }
    int addLight(u64 w) {
        int s = freeS.back(); freeS.pop_back();
        val[s] = w; alive[s] = true; apos[s] = nal; al[nal] = s; av[nal] = w; nal++;
        hput(w, s); deg[s] = 0; crit[s] = 0; inc[s].clear();
        if (w == 1) one = s;
        for (int i = 0; i < nrel; i++) {
            auto& r = rel[i];
            switch (r.k) {
                case 0: addTri(r.y, s, r.z, 0); break;
                case 1: addTri(r.y, r.z, s, 0); break;
                case 2: addTri(r.y, s, r.z, 1); break;
                case 3: addTri(r.y, r.z, s, 1); break;
                case 4: addTri(s, s, r.z, 0); break;
                case 5: addTri(s, s, r.z, 1); break;
            }
        }
        return s;
    }
    void delLight(int s) {
        while (!inc[s].empty()) delTri(inc[s].back());
        hdel(val[s]); int p = apos[s]; nal--;
        if (p != nal) { al[p] = al[nal]; av[p] = av[nal]; apos[al[p]] = p; }
        alive[s] = false; freeS.push_back(s); if (s == one) one = -1;
    }
    int cost() const { return nal - nStart; }
    bool closureOK() {
        memcpy(rem_, tx, sizeof(int16_t) * tHigh); memset(tk, 0, tHigh); memset(vis, 0, sizeof vis);
        int qh = 0, qt = 0;
        for (int s : startSlots) { vis[s] = true; que[qt++] = s; }
        if (one >= 0 && !vis[one]) { vis[one] = true; que[qt++] = one; }
        while (qh < qt) {
            int v = que[qh++];
            for (int t : inc[v]) {
                int th;
                if (ta[t] == tb[t]) { if (ta[t] != v) continue; th = tc[t]; }
                else { rem_[t] ^= v; if (++tk[t] != 2) continue; th = rem_[t]; }
                if (!vis[th]) { vis[th] = true; que[qt++] = th; }
            }
        }
        return qt == nal;
    }
    void buildSupport() {
        for (int i = 0; i < nal; i++) sup[al[i]] = -1;
        vector<int> q; memset(vis, 0, sizeof vis); memcpy(rem_, tx, sizeof(int16_t) * tHigh); memset(tk, 0, tHigh);
        for (int s : startSlots) { vis[s] = true; q.push_back(s); }
        if (one >= 0 && !vis[one]) { vis[one] = true; q.push_back(one); }
        for (size_t h = 0; h < q.size(); h++) {
            int v = q[h];
            for (int t : inc[v]) {
                int th;
                if (ta[t] == tb[t]) { if (ta[t] != v) continue; th = tc[t]; }
                else { rem_[t] ^= v; if (++tk[t] != 2) continue; th = rem_[t]; }
                if (!vis[th]) { vis[th] = true; sup[th] = t; q.push_back(th); }
            }
        }
    }
    inline bool partnersOK(int t, int x) const {
        int a = ta[t], b = tb[t], c = tc[t];
        if (a == b) return c == x && !lost[a];
        return (a == x || !lost[a]) && (b == x || !lost[b]) && (c == x || !lost[c]);
    }
    bool tryRemove(int u) {
        L1.clear(); ns.clear(); L1.push_back(u); lost[u] = true;
        for (size_t h = 0; h < L1.size(); h++) {
            int v = L1[h];
            for (int t : inc[v]) {
                int a = ta[t], b = tb[t], c = tc[t];
                if (a != v && sup[a] == t && !lost[a]) { lost[a] = true; L1.push_back(a); }
                if (b != v && sup[b] == t && !lost[b]) { lost[b] = true; L1.push_back(b); }
                if (c != v && sup[c] == t && !lost[c]) { lost[c] = true; L1.push_back(c); }
            }
        }
        size_t need = L1.size() - 1; Q1.clear();
        for (size_t i = 1; i < L1.size(); i++) {
            int x = L1[i]; if (!lost[x]) continue;
            for (int t : inc[x]) if (partnersOK(t, x)) { lost[x] = false; ns.push_back({x, t}); Q1.push_back(x); break; }
            while (!Q1.empty()) {
                int v = Q1.back(); Q1.pop_back();
                for (int t : inc[v]) {
                    for (int y : {(int)ta[t], (int)tb[t], (int)tc[t]})
                        if (y != v && y != u && lost[y] && partnersOK(t, y)) { lost[y] = false; ns.push_back({y, t}); Q1.push_back(y); }
                }
            }
        }
        bool ok = ns.size() == need;
        for (int x : L1) lost[x] = false;
        return ok;
    }
    void loadSet(const vector<u64>& S) {
        while (nal) delLight(al[nal - 1]);
        memset(isS, 0, sizeof isS); memset(isT, 0, sizeof isT); nStart = 0; startSlots.clear(); one = -1;
        vector<u64> st;
        for (u64 v : P.start) if (find(st.begin(), st.end(), v) == st.end()) st.push_back(v);
        for (u64 v : st) {
            int s = freeS.back(); isS[s] = true; enumerate(v); int s2 = addLight(v);
            assert(s == s2); startSlots.push_back(s2); nStart++; posv[s2] = -1;
        }
        int ix = 0;
        for (u64 v : S) if (look(v) < 0) { enumerate(v); int sl = addLight(v); posv[sl] = ix++; }
        for (u64 t : P.targets) { int s = look(t); assert(s >= 0); isT[s] = true; }
        memset(lost, 0, sizeof lost); buildSupport();
    }
    int pruneAll() {
        int removed = 0; bool ch = true;
        while (ch) {
            ch = false; vector<int> o;
            for (int i = 0; i < nal; i++) if (removable(al[i]) && crit[al[i]] == 0) o.push_back(al[i]);
            for (size_t i = o.size(); i > 1; i--) swap(o[i - 1], o[rng(i)]);
            for (int u : o) if (alive[u] && crit[u] == 0 && tryRemove(u)) {
                for (auto& [x, t] : ns) sup[x] = t;
                delLight(u); removed++; ch = true;
            }
        }
        return removed;
    }
    static inline int opOf(int t2, int kind) { return t2 == 0 ? (kind == 0 ? '+' : '-') : (kind == 0 ? '*' : '/'); }
    bool initSchedule() {
        sc.seq.clear();
        using PD = pair<double, int>;
        priority_queue<PD, vector<PD>, greater<PD>> pq;
        vector<char> inq(MV, 0), done(MV, 0);
        int anyS = startSlots[0];
        auto pushReady = [&](int v) {
            for (int t : inc[v]) {
                int a = ta[t], b = tb[t], c = tc[t];
                if (a == b) { if (a == v && !inq[c]) { inq[c] = 1; pq.push({posv[c], c}); } continue; }
                if (done[a] + done[b] + done[c] != 2) continue;
                int th = !done[a] ? a : !done[b] ? b : c;
                if (!inq[th]) { inq[th] = 1; pq.push({posv[th], th}); }
            }
        };
        for (int s : startSlots) { done[s] = 1; inq[s] = 1; }
        for (int s : startSlots) pushReady(s);
        if (one >= 0 && !isS[one] && !inq[one]) { inq[one] = 1; pq.push({posv[one], one}); }
        while (!pq.empty()) {
            int x = pq.top().second; pq.pop(); bool ok = false;
            if (x == one) { sc.da[x] = sc.db[x] = anyS; sc.op[x] = '/'; ok = true; }
            int nd = 0;
            for (int t : inc[x]) {
                int a = ta[t], b = tb[t], c = tc[t], p = -1, q = -1, op = 0;
                if (a == b) { if (c != x || !done[a]) continue; p = q = a; op = opOf(tt[t], 0); }
                else if (c == x) { if (!done[a] || !done[b]) continue; p = a; q = b; op = opOf(tt[t], 0); }
                else { int o = a == x ? b : a; if (!done[c] || !done[o]) continue; p = c; q = o; op = opOf(tt[t], 1); }
                if (rng(++nd) == 0) { sc.da[x] = p; sc.db[x] = q; sc.op[x] = (uint8_t)op; ok = true; }
            }
            if (!ok) return false;
            done[x] = 1; sc.seq.push_back(x); pushReady(x);
        }
        return (int)sc.seq.size() == nal - nStart;
    }
    int overflow(int limit) {
        int n = (int)sc.seq.size(); if ((int)die_.size() < n + 1) die_.assign(n + 1, 0);
        memset(lastU, 255, sizeof lastU);
        for (int i = 0; i < n; i++) { int x = sc.seq[i]; lastU[sc.da[x]] = i; lastU[sc.db[x]] = i; }
        fill(die_.begin(), die_.begin() + n + 1, 0); int cur = 0, ov = 0;
        for (int s : startSlots) if (lastU[s] >= 0) { cur++; die_[lastU[s]]++; }
        for (int i = 0; i < n; i++) {
            int x = sc.seq[i]; int need = cur - die_[i] + 1;
            if (need > limit) ov += (need - limit);
            cur -= die_[i]; if (lastU[x] > i) { cur++; die_[lastU[x]]++; }
        }
        return ov;
    }
    bool annealOrder(int iters) {
        int n = (int)sc.seq.size(), cur = overflow(P.regs); if (!cur) return true;
        for (int i = 0; i < n; i++) idxOf[sc.seq[i]] = i;
        for (int s : startSlots) idxOf[s] = -1;
        vector<vector<int>> users(MV);
        for (int x : sc.seq) { users[sc.da[x]].push_back(x); if (sc.db[x] != sc.da[x]) users[sc.db[x]].push_back(x); }
        auto rmUser = [&](int p, int x) { auto& v = users[p]; for (size_t i = 0; i < v.size(); i++) if (v[i] == x) { v[i] = v.back(); v.pop_back(); return; } };
        for (int it = 0; it < iters; it++) {
            double T = 1.5 * (1.0 - (double)it / iters) + 0.05;
            int i = (int)rng(n), x = sc.seq[i];
            if (rng(8) == 0 && x != one) {
                auto& I = inc[x]; if (I.size() < 2) continue;
                int t = I[rng(I.size())], a = ta[t], b = tb[t], c = tc[t], p, q, op;
                if (a == b) { if (c != x) continue; p = q = a; op = opOf(tt[t], 0); }
                else if (c == x) { p = a; q = b; op = opOf(tt[t], 0); }
                else { p = c; q = (a == x ? b : a); op = opOf(tt[t], 1); }
                if (idxOf[p] >= i || idxOf[q] >= i || (p == sc.da[x] && q == sc.db[x])) continue;
                int oa = sc.da[x], ob = sc.db[x], oo = sc.op[x];
                sc.da[x] = p; sc.db[x] = q; sc.op[x] = (uint8_t)op; int c2 = overflow(P.regs);
                if (c2 <= cur || rng.u() < exp((cur - c2) / T)) {
                    cur = c2; rmUser(oa, x); if (ob != oa) rmUser(ob, x);
                    users[p].push_back(x); if (q != p) users[q].push_back(x);
                    if (!cur) return true;
                } else { sc.da[x] = oa; sc.db[x] = ob; sc.op[x] = (uint8_t)oo; }
                continue;
            }
            int lo = max(idxOf[sc.da[x]], idxOf[sc.db[x]]) + 1, hi = n - 1;
            for (int u : users[x]) hi = min(hi, idxOf[u] - 1);
            if (hi <= lo) continue;
            int j = lo + (int)rng(hi - lo + 1); if (j == i) continue;
            auto mv = [&](int f, int t) {
                if (f < t) rotate(sc.seq.begin() + f, sc.seq.begin() + f + 1, sc.seq.begin() + t + 1);
                else rotate(sc.seq.begin() + t, sc.seq.begin() + f, sc.seq.begin() + f + 1);
            };
            mv(i, j); int c2 = overflow(P.regs);
            if (c2 <= cur || rng.u() < exp((cur - c2) / T)) {
                cur = c2; for (int k = min(i, j); k <= max(i, j); k++) idxOf[sc.seq[k]] = k;
                if (!cur) return true;
            } else mv(j, i);
        }
        return false;
    }
    bool emitSchedule(vector<array<int, 4>>& out) {
        int n = (int)sc.seq.size(); memset(lastU, 255, sizeof lastU);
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
    bool schedule(vector<array<int, 4>>& out, int tries = 6, int iters = 120000) {
        for (int i = 0; i < tries; i++)
            if (initSchedule() && (overflow(P.regs) == 0 || annealOrder(iters)) && emitSchedule(out)) return true;
        return false;
    }
};

struct DagNode { u64 v; int a, b; char op; };
struct SimpleDag { vector<DagNode> nodes; int nStart = 0; };

static bool extractDag(const Puzzle& P, const vector<array<int, 4>>& prog, SimpleDag& D) {
    D.nodes.clear(); unordered_map<u64, int> idx; vector<u64> reg(P.regs, 0);
    for (size_t i = 0; i < P.start.size(); i++) {
        reg[i] = P.start[i];
        if (!idx.count(P.start[i])) { idx[P.start[i]] = (int)D.nodes.size(); D.nodes.push_back({P.start[i], -1, -1, 0}); }
    }
    D.nStart = (int)D.nodes.size();
    for (const auto& ins : prog) {
        u64 a = reg[ins[1]], b = reg[ins[2]], r = 0; char op = (char)ins[0];
        if (op == '+') r = a + b; else if (op == '-') r = a - b; else if (op == '*') r = a * b; else if (op == '/') r = a / b; else return false;
        reg[ins[3]] = r;
        if (!idx.count(r)) { idx[r] = (int)D.nodes.size(); D.nodes.push_back({r, idx.at(a), idx.at(b), op}); }
    }
    return true;
}

// L3-resident K u D1(K) dictionary tracking exact triple multiplicity cnt[w] -> C_hot = {w : cnt[w] >= 2}
struct KD1Cascade {
    static constexpr uint32_t BITS = 19, MASK = (1u << BITS) - 1u;
    vector<u64> key; vector<int8_t> cost; vector<uint8_t> cnt; vector<uint32_t> used;
    vector<u64> K, CHot;

    KD1Cascade() : key(1u << BITS, 0), cost(1u << BITS, -1), cnt(1u << BITS, 0) { used.reserve(160000); }
    static inline uint32_t slot0(u64 x) { x ^= x >> 30; x *= 0xbf58476d1ce4e5b9ULL; x ^= x >> 27; return (uint32_t)x & MASK; }
    inline int getCost(u64 v) const {
        if (!v) return -1;
        uint32_t i = slot0(v);
        while (key[i]) { if (key[i] == v) return cost[i]; i = (i + 1u) & MASK; }
        return -1;
    }
    inline void addD1(u64 v, u64 L) {
        if (!v || v > L) return;
        uint32_t i = slot0(v);
        while (key[i]) {
            if (key[i] == v) {
                if (cost[i] == 1 && cnt[i] < 250 && ++cnt[i] == 2) CHot.push_back(v);
                return;
            }
            i = (i + 1u) & MASK;
        }
        if (used.size() * 4 >= key.size() * 3) return;
        key[i] = v; cost[i] = 1; cnt[i] = 1; used.push_back(i);
    }
    inline void addK(u64 v, u64 L) {
        if (!v || v > L) return;
        uint32_t i = slot0(v);
        while (key[i]) { if (key[i] == v) return; i = (i + 1u) & MASK; }
        key[i] = v; cost[i] = 0; cnt[i] = 0; used.push_back(i);
        K.push_back(v);
    }
    void build(const vector<u64>& baseK, u64 L) {
        for (uint32_t i : used) { key[i] = 0; cost[i] = -1; cnt[i] = 0; }
        used.clear(); K.clear(); CHot.clear();
        for (u64 x : baseK) addK(x, L);
        int nK = (int)K.size();
        if (nK > 0) addD1(1, L);
        for (int i = 0; i < nK; i++) {
            u64 x = K[i];
            if (x <= L - x) addD1(x + x, L);
            if (x > 1 && x <= L / x) addD1(x * x, L);
            if ((x & 1ULL) == 0 && (x >> 1) > 0) addD1(x >> 1, L);
            for (int j = 0; j < i; j++) {
                u64 y = K[j]; u64 hi = x > y ? x : y, lo = x > y ? y : x;
                if (hi <= L - lo) addD1(hi + lo, L);
                addD1(hi - lo, L);
                if (lo > 1 && hi <= L / lo) addD1(hi * lo, L);
                if (lo > 1 && hi % lo == 0) addD1(hi / lo, L);
            }
        }
        sort(CHot.begin(), CHot.end());
    }
};

// ---------------------------------------------------------------- driver (ours, round 11 xcone)
// Same scan as the notebook's main() (MFFC of each target with >= min-mffc nodes, K = the rest, C_hot = D1(K) values in
// >= 2 triples, T = r0 +- A*(r1 +- B*C), prune, keep if shorter), but single-threaded and deterministic, on programs (P blocks)
// or on value-set variants (lines "id tag n v1 .. vn"), counting equal-length rewrites and logging every strict gain.
struct QTask { u64 A, Q, r0, P; int baseOps; };

struct Stats { long items = 0, bad = 0, selfPruned = 0, cones = 0, qtasks = 0, sols = 0, tested = 0, closFail = 0, eq = 0, eqSame = 0, below = 0, strict = 0, strictSched = 0; };
static double cpuSec() { timespec t; clock_gettime(CLOCK_PROCESS_CPUTIME_ID, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }

static u64 setHash(vector<u64> v) {
    sort(v.begin(), v.end()); u64 h = 1469598103934665603ULL;
    for (u64 x : v) { h ^= x; h *= 1099511628211ULL; h ^= h >> 29; }
    return h;
}
static vector<u64> curSetOf(const ValueSetEngine& E) {
    vector<u64> r; for (int i = 0; i < E.nal; i++) if (!E.isS[E.al[i]]) r.push_back(E.av[i]); return r;
}

struct Win { vector<u64> set; vector<array<int, 4>> prog; int newCost = 0; bool sched = false; u64 T = 0; int mffc = 0, pruned = 0; };

// DAG of a value set: one derivation per value from the engine's guided closure (priority = input order, random derivation)
static bool dagFromSet(const Puzzle& P, const vector<u64>& vals, u64 seed, SimpleDag& D, int& selfPruned, vector<u64>& baseSet) {
    auto E = make_unique<ValueSetEngine>(P, seed);
    E->loadSet(vals);
    if (!E->closureOK()) return false;
    selfPruned = E->pruneAll();
    baseSet = curSetOf(*E);
    if (!E->initSchedule()) return false;
    vector<int> idx(ValueSetEngine::MV, -1); D.nodes.clear();
    for (int s : E->startSlots) { idx[s] = (int)D.nodes.size(); D.nodes.push_back({E->val[s], -1, -1, 0}); }
    D.nStart = (int)D.nodes.size();
    for (int x : E->sc.seq) {
        int a = idx[E->sc.da[x]], b = idx[E->sc.db[x]];
        if (a < 0 || b < 0) return false;
        idx[x] = (int)D.nodes.size(); D.nodes.push_back({E->val[x], a, b, (char)E->sc.op[x]});
    }
    return true;
}

static bool scanDag(const Puzzle& P, const SimpleDag& D, int baseCost, int thr, u64 baseHash, int cap, int minMffc, u64 seed, Stats& S,
                    Win& W, unordered_set<u64>& eqSeen, KD1Cascade& tbl, int sTries, int sIters, int hTries, int hIters) {
    int N = (int)D.nodes.size();
    unordered_set<u64> tset(P.targets.begin(), P.targets.end());
    vector<int> od(N, 0);
    for (int i = D.nStart; i < N; i++) { od[D.nodes[i].a]++; if (D.nodes[i].b != D.nodes[i].a) od[D.nodes[i].b]++; }
    for (int x = D.nStart; x < N; x++) {
        if (!tset.count(D.nodes[x].v)) continue;
        vector<int> remOd = od; vector<uint8_t> inCone(N, 0); vector<int> st = {x}; inCone[x] = 1; int mffc = 0;
        while (!st.empty()) {
            int u = st.back(); st.pop_back(); mffc++;
            int pa = D.nodes[u].a, pb = D.nodes[u].b; int ps[2] = {pa, pb}; int np = (pa == pb) ? 1 : 2;
            for (int k = 0; k < np; k++) {
                int p = ps[k];
                if (p < D.nStart || tset.count(D.nodes[p].v)) continue;
                if (--remOd[p] == 0 && !inCone[p]) { inCone[p] = 1; st.push_back(p); }
            }
        }
        if (mffc < minMffc) continue;
        S.cones++;
        u64 T = D.nodes[x].v;
        vector<uint8_t> desc(N, 0); desc[x] = 1;
        for (int i = x + 1; i < N; i++) if (desc[D.nodes[i].a] || desc[D.nodes[i].b]) desc[i] = 1;
        vector<u64> Ka, Kf;
        for (int i = 0; i < N; i++) if (!inCone[i]) { Kf.push_back(D.nodes[i].v); if (!desc[i]) Ka.push_back(D.nodes[i].v); }
        tbl.build(Ka, P.L);
        int nHot = (int)tbl.CHot.size();
        if (nHot == 0) continue;
        // Stage 1 (verbatim logic): T = A * Q +- r0
        vector<QTask> qtasks;
        for (u64 A : tbl.K) {
            if (A < 2 || A > T / 4) continue;
            if (T % A == 0) qtasks.push_back({A, T / A, 0, T, 1});
            u64 tm = T % A, tmNeg = tm ? (A - tm) : 0;
            for (u64 r0 : tbl.K) {
                u64 rm = (r0 < A) ? r0 : (r0 % A);
                if (rm == tm && T > r0) qtasks.push_back({A, (T - r0) / A, r0, T - r0, 2});
                if (rm == tmNeg && T <= P.L - r0) qtasks.push_back({A, (T + r0) / A, r0, T + r0, 2});
            }
        }
        S.qtasks += qtasks.size();
        // Stage 2 (verbatim logic, one thread): Q = B * C +- r1 with B in C_hot. The notebook then tested at most cap candidates
        // per cone that pass its na <= mffc filter (taken from its threads' lists in thread order); here the filter is applied
        // while collecting and collection stops at cap, which equals the notebook run with one thread.
        unordered_set<u64> Kset(Kf.begin(), Kf.end());
        vector<vector<u64>> sols; long rawN = 0;
        auto addSol = [&](initializer_list<u64> raw) {
            rawN++; vector<u64> nv; unordered_set<u64> seen;
            for (u64 v : raw) if (v > 0 && !Kset.count(v) && seen.insert(v).second) nv.push_back(v);
            if ((int)nv.size() > mffc || (int)(Kf.size() + nv.size()) >= ValueSetEngine::MV - 8) return;
            sols.push_back(nv);
        };
        for (size_t qi = 0; qi < qtasks.size() && (int)sols.size() < cap; qi++) {
            const auto& tk = qtasks[qi];
            u64 Q = tk.Q; int remB = mffc - tk.baseOps;
            if (Q < 4 || remB < 2) continue;
            for (int hi = 0; hi < nHot && (int)sols.size() < cap; hi++) {
                u64 B = tbl.CHot[hi];
                if (B < 2 || B > Q / 2) break;
                if (Q % B == 0) {
                    u64 C = Q / B; int cC = tbl.getCost(C);
                    if (cC >= 0 && 1 + (C == B ? 0 : cC) + 1 <= remB) addSol({B, C, Q, tk.P, T});
                }
                if (remB < 4) continue;
                u64 qm = Q % B, qmNeg = qm ? (B - qm) : 0;
                for (u64 r1 : tbl.K) {
                    u64 rm = (r1 < B) ? r1 : (r1 % B);
                    if (rm == qm && Q > r1) {
                        u64 Qp = Q - r1, C = Qp / B; int cC = tbl.getCost(C);
                        if (cC >= 0 && 1 + (C == B ? 0 : cC) + 2 <= remB) addSol({B, C, Qp, Q, tk.P, T});
                    }
                    if (rm == qmNeg && Q <= P.L - r1) {
                        u64 Qp = Q + r1, C = Qp / B; int cC = tbl.getCost(C);
                        if (cC >= 0 && 1 + (C == B ? 0 : cC) + 2 <= remB) addSol({B, C, Qp, Q, tk.P, T});
                    }
                }
            }
        }
        S.sols += rawN;
        // Stage 3: rebuild the set, prune, compare
        int tested = 0;
        for (const auto& nv : sols) {
            if (tested >= cap) break;
            vector<u64> full = Kf; full.insert(full.end(), nv.begin(), nv.end());
            tested++; S.tested++;
            auto E = make_unique<ValueSetEngine>(P, seed ^ 0x123456789ABCDEFULL ^ ((u64)x * 1000003ULL) ^ (u64)tested);
            E->loadSet(full);
            if (!E->closureOK()) { S.closFail++; continue; }
            int pruned = E->pruneAll();
            int c = E->cost();
            if (c < baseCost && c >= thr) S.below++;   // shorter than the variant, not than the frontier (best+1 variants)
            if (c < thr) {
                S.strict++;
                W.set = curSetOf(*E); W.newCost = c; W.T = T; W.mffc = mffc; W.pruned = pruned; W.sched = false;
                vector<array<int, 4>> prog;
                if ((E->schedule(prog, sTries, sIters) || E->schedule(prog, hTries, hIters)) && (int)prog.size() == c && verifyProgStrict(P, prog)) {
                    W.sched = true; W.prog = prog; S.strictSched++;
                }
                return true;
            }
            if (c == baseCost) {
                u64 h = setHash(curSetOf(*E));
                if (h != baseHash) { S.eq++; eqSeen.insert(h); } else S.eqSame++;
            }
        }
    }
    return false;
}

int main(int argc, char** argv) {
    string puzPath, varPath, outPath = "xcone_wins.jsonl", statPath;
    int minMffc = 6, cap = 40, sTries = 6, sIters = 120000, hTries = 8, hIters = 1000000, dagTries = 1; u64 seed = 1;
    for (int i = 1; i < argc; i++) {
        string a = argv[i];
        if (a == "--puz" && i + 1 < argc) puzPath = argv[++i];
        else if (a == "--var" && i + 1 < argc) varPath = argv[++i];
        else if (a == "--out" && i + 1 < argc) outPath = argv[++i];
        else if (a == "--stats" && i + 1 < argc) statPath = argv[++i];
        else if (a == "--min-mffc" && i + 1 < argc) minMffc = stoi(argv[++i]);
        else if (a == "--cap" && i + 1 < argc) cap = stoi(argv[++i]);
        else if (a == "--seed" && i + 1 < argc) seed = stoull(argv[++i]);
        else if (a == "--dag-tries" && i + 1 < argc) dagTries = stoi(argv[++i]);
        else if (a == "--heavy" && i + 2 < argc) { hTries = stoi(argv[++i]); hIters = stoi(argv[++i]); }
    }
    if (puzPath.empty()) { cerr << "usage: xcone --puz P.txt [--var V.txt] [--out W.jsonl] [--stats S.tsv] [--cap 40] [--min-mffc 6] [--seed 1] [--dag-tries 1]\n"; return 1; }
    ifstream fin(puzPath); vector<Puzzle> puzs; Puzzle pz;
    while (readPuzzle(fin, pz)) puzs.push_back(move(pz));
    unordered_map<string, int> pidx; for (size_t i = 0; i < puzs.size(); i++) pidx[puzs[i].id] = (int)i;
    // items: (puzzle index, tag, values or empty = use the program)
    struct Item { int pi; string tag; vector<u64> vals; };
    vector<Item> items;
    if (varPath.empty()) { for (size_t i = 0; i < puzs.size(); i++) items.push_back({(int)i, "prog", {}}); }
    else {
        ifstream vin(varPath); string id, tag; int n;
        while (vin >> id >> tag >> n) { Item it; it.tag = tag; it.vals.resize(n); for (auto& v : it.vals) vin >> v;
            auto f = pidx.find(id); if (f == pidx.end()) { cerr << "unknown puzzle " << id << "\n"; continue; } it.pi = f->second; items.push_back(move(it)); }
    }
    KD1Cascade tbl; ofstream fout(outPath); ofstream fst; if (!statPath.empty()) fst.open(statPath);
    if (fst) fst << "id\ttag\tstore\tbase\tselfpruned\tcones\tqtasks\tsols\ttested\tclosfail\teq\teqdistinct\tbelow\tstrict\tsched\tnew\tcpusec\n";
    Stats G; double t0 = nowSec(); unordered_map<string, unordered_set<u64>> eqByPuz;
    for (size_t ii = 0; ii < items.size(); ii++) {
        const Item& it = items[ii]; const Puzzle& P = puzs[it.pi]; int storeLen = (int)P.prog.size();
        double ti = cpuSec(); Stats S; S.items = 1; Win W; bool won = false; int base = -1, selfP = 0;
        auto& eqSeen = eqByPuz[P.id]; size_t eq0 = eqSeen.size();
        for (int d = 0; d < dagTries && !won; d++) {
            SimpleDag D; vector<u64> baseSet;
            u64 sd = seed * 0x9E3779B97F4A7C15ULL ^ (u64)(ii * 7919 + d * 104729 + 1);
            if (it.vals.empty()) {
                if (!extractDag(P, P.prog, D)) { S.bad++; break; }
                for (int i = D.nStart; i < (int)D.nodes.size(); i++) baseSet.push_back(D.nodes[i].v);
            } else {
                if (!dagFromSet(P, it.vals, sd, D, selfP, baseSet)) { S.bad++; break; }
                if (selfP) S.selfPruned = 1;
            }
            base = (int)D.nodes.size() - D.nStart;
            won = scanDag(P, D, base, min(base, storeLen), setHash(baseSet), cap, minMffc, sd, S, W, eqSeen, tbl, sTries, sIters, hTries, hIters);
        }
        double dt = cpuSec() - ti;
        G.items++; G.bad += S.bad; G.selfPruned += S.selfPruned; G.cones += S.cones; G.qtasks += S.qtasks; G.sols += S.sols; G.tested += S.tested;
        G.closFail += S.closFail; G.eq += S.eq; G.eqSame += S.eqSame; G.below += S.below; G.strict += S.strict; G.strictSched += S.strictSched;
        if (fst) fst << P.id << "\t" << it.tag << "\t" << storeLen << "\t" << base << "\t" << selfP << "\t" << S.cones << "\t" << S.qtasks << "\t" << S.sols << "\t" << S.tested << "\t" << S.closFail
                     << "\t" << S.eq << "\t" << eqSeen.size() - eq0 << "\t" << S.below << "\t" << S.strict << "\t" << S.strictSched << "\t" << (won ? W.newCost : -1) << "\t" << fixed << setprecision(3) << dt << "\n" << flush;
        if (won) {
            cerr << "[XCONE WIN] " << P.id << " " << it.tag << " base " << base << " store " << storeLen << " -> " << W.newCost << " sched " << W.sched << " T=" << W.T << " mffc " << W.mffc << " pruned " << W.pruned << "\n";
            fout << "{\"id\":\"" << P.id << "\",\"tag\":\"" << it.tag << "\",\"store\":" << storeLen << ",\"base\":" << base << ",\"new\":" << W.newCost << ",\"sched\":" << (W.sched ? 1 : 0)
                 << ",\"T\":" << W.T << ",\"mffc\":" << W.mffc << ",\"set\":[";
            for (size_t k = 0; k < W.set.size(); k++) fout << (k ? "," : "") << W.set[k];
            fout << "],\"prog\":[";
            for (size_t k = 0; k < W.prog.size(); k++) { auto& q = W.prog[k]; fout << (k ? "," : "") << "[\"" << (char)q[0] << "\"," << q[1] << "," << q[2] << "," << q[3] << "]"; }
            fout << "]}\n" << flush;
        }
    }
    cerr << "[XCONE DONE] items=" << G.items << " bad=" << G.bad << " selfPruned=" << G.selfPruned << " cones=" << G.cones << " qtasks=" << G.qtasks << " sols=" << G.sols
         << " tested=" << G.tested << " closFail=" << G.closFail << " eqRewrites=" << G.eq << " eqIdentity=" << G.eqSame << " belowVariant=" << G.below << " strict=" << G.strict << " strictSched=" << G.strictSched
         << " elapsed=" << fixed << setprecision(2) << (nowSec() - t0) << "s cpu=" << cpuSec() << "s\n";
    return 0;
}
