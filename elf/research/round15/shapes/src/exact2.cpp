// Exact minimum straight-line program for small instances (set level, registers ignored).
// stdin: limit n0 s1..sn0 u t1..tu Lmin Lmax tlimit_sec [nocanon]
// IDDFS over L. A state is a set of values. Targets that are one op from the set are added at once (exact dominance).
// Helpers (non-target values) are enumerated in full for all but the last one; the last helper is found backward
// from the unmet targets. Canonical order: a helper whose operands both existed before the previous helper was added
// must be larger than that helper.
#include <bits/stdc++.h>
using namespace std;
typedef unsigned long long u64; typedef __int128 u128;
static u64 LIM; static int NT;
static const int HS = 4096;
struct Set { u64 k[HS]; int n = 0; u64 v[1024]; 
  Set() { memset(k, 0, sizeof k); }
  inline bool has(u64 x) const { unsigned h = (x * 0x9E3779B97F4A7C15ULL) >> 52; while (k[h]) { if (k[h] == x) return true; h = (h + 1) & (HS - 1); } return false; }
  inline void push(u64 x) { unsigned h = (x * 0x9E3779B97F4A7C15ULL) >> 52; while (k[h]) h = (h + 1) & (HS - 1); k[h] = x; v[n++] = x; }
  inline void pop() { u64 x = v[--n]; unsigned h = (x * 0x9E3779B97F4A7C15ULL) >> 52; unsigned last = h; while (k[h]) { if (k[h] == x) last = h; h = (h + 1) & (HS - 1); } k[last] = 0; } // LIFO: the last inserted copy is the furthest
};
static Set S; static vector<u64> TG; static vector<char> met; static int unmet;
struct Der { u64 v; char op; u64 a, b; }; static vector<Der> der;
static unsigned long long nodes = 0; static double tlim; static clock_t t0; static bool timedout = false; static bool canon = true;
// is x one op from the set? fills derivation
static inline bool reach1(u64 x, Der& d) {
  for (int i = 0; i < S.n; i++) { u64 a = S.v[i];
    if (x > a && S.has(x - a)) { d = {x, '+', a, x - a}; return true; }
    if (a > x && S.has(a - x)) { d = {x, '-', a, a - x}; return true; }
    if (x + a <= LIM && S.has(x + a)) { d = {x, '-', x + a, a}; return true; }
    if (a > 1 && x % a == 0 && S.has(x / a)) { d = {x, '*', a, x / a}; return true; }
    if ((u128)x * a <= LIM && S.has(x * a)) { d = {x, '/', x * a, a}; return true; }
    if (x > 1 && a % x == 0 && S.has(a / x)) { d = {x, '/', a, a / x}; return true; }
  }
  return false;
}
static int closure() { int added = 0; bool ch = true; while (ch && unmet) { ch = false; for (int t = 0; t < NT; t++) if (!met[t]) { Der d; if (reach1(TG[t], d)) { S.push(TG[t]); der.push_back(d); met[t] = 1; unmet--; added++; ch = true; } } } return added; }
static void undo(int added) { for (int i = 0; i < added; i++) { u64 x = S.v[S.n - 1]; S.pop(); der.pop_back(); for (int t = 0; t < NT; t++) if (TG[t] == x) { met[t] = 0; unmet++; } } }
static bool isT(u64 x) { for (int t = 0; t < NT; t++) if (TG[t] == x) return true; return false; }
static bool dfs(int r, int prevIdx) {
  // precondition: closure applied
  if (unmet == 0) return true;
  int s = r - unmet; if (s <= 0) return false;
  if ((++nodes & 0xFFF) == 0 && (double)(clock() - t0) / CLOCKS_PER_SEC > tlim) { timedout = true; return false; }
  if (timedout) return false;
  if (s == 1) {
    static thread_local vector<u64> candv; candv.clear(); candv.resize(8 * NT * (S.n + 2) + 16); u64* cand = candv.data(); int nc = 0;
    for (int t = 0; t < NT; t++) if (!met[t]) { u64 x = TG[t];
      if (x % 2 == 0) cand[nc++] = x / 2; { u64 q = (u64)llround(sqrt((double)x)); for (u64 z = q > 1 ? q - 1 : 1; z <= q + 1; z++) if (z * z == x) cand[nc++] = z; }
      for (int i = 0; i < S.n; i++) { u64 a = S.v[i];
        if (x > a) cand[nc++] = x - a; if (a > x) cand[nc++] = a - x; if (x + a <= LIM) cand[nc++] = x + a;
        if (a > 1 && x % a == 0) cand[nc++] = x / a; if ((u128)x * a <= LIM) cand[nc++] = x * a; if (x > 1 && a % x == 0) cand[nc++] = a / x; } }
    sort(cand, cand + nc); nc = unique(cand, cand + nc) - cand;
    for (int c = 0; c < nc; c++) { u64 h = cand[c]; if (h < 1 || h > LIM || S.has(h)) continue; Der d; if (!reach1(h, d)) continue;
      S.push(h); der.push_back(d); int ad = closure(); if (unmet == 0) return true; undo(ad); S.pop(); der.pop_back(); }
    return false;
  }
  vector<pair<u64, Der>> cand; cand.reserve(4 * S.n * S.n);
  u64 prevV = prevIdx >= 0 ? S.v[prevIdx] : 0;
  for (int i = 0; i < S.n; i++) for (int j = i; j < S.n; j++) { u64 a = S.v[i], b = S.v[j]; if (a < b) swap(a, b);
    bool indep = canon && prevIdx >= 0 && j < prevIdx;   // i <= j
    u64 v; 
    #define ADD(val, o, A, B) { v = (val); if (v >= 1 && v <= LIM && !(indep && v < prevV) && !S.has(v)) cand.push_back({v, Der{v, o, A, B}}); }
    if (a + b <= LIM) ADD(a + b, '+', a, b)
    if (a > b) ADD(a - b, '-', a, b)
    if ((u128)a * b <= LIM && b > 1) ADD(a * b, '*', a, b)
    if (b > 1 && a % b == 0 && a > b) ADD(a / b, '/', a, b)
  }
  sort(cand.begin(), cand.end(), [](const pair<u64, Der>& x, const pair<u64, Der>& y) { return x.first < y.first; });
  u64 lastv = 0;
  for (auto& c : cand) { if (c.first == lastv) continue; lastv = c.first;
    int idx = S.n; S.push(c.first); der.push_back(c.second); int ad = closure();
    if (dfs(r - 1 - ad, idx)) return true;
    undo(ad); S.pop(); der.pop_back(); if (timedout) return false; }
  return false;
}
int main(int argc, char** argv) {
  int n0; scanf("%llu %d", &LIM, &n0); vector<u64> st(n0); for (auto& x : st) scanf("%llu", &x);
  scanf("%d", &NT); TG.resize(NT); for (auto& x : TG) scanf("%llu", &x);
  int Lmin, Lmax; scanf("%d %d %lf", &Lmin, &Lmax, &tlim); if (argc > 1) canon = false;
  set<u64> ss(st.begin(), st.end()); vector<u64> tg2; for (u64 t : TG) if (!ss.count(t)) tg2.push_back(t); sort(tg2.begin(), tg2.end()); tg2.erase(unique(tg2.begin(), tg2.end()), tg2.end()); TG = tg2; NT = TG.size();
  t0 = clock();
  for (int L = max(Lmin, NT); L <= Lmax; L++) {
    S = Set(); for (u64 x : ss) S.push(x); met.assign(NT, 0); unmet = NT; der.clear(); nodes = 0;
    int ad = closure(); bool ok = dfs(L - ad, -1);
    double el = (double)(clock() - t0) / CLOCKS_PER_SEC;
    if (timedout) { printf("TIMEOUT L=%d nodes=%llu t=%.1f (L>=%d proven)\n", L, nodes, el, L); return 0; }
    fprintf(stderr, "L=%d %s nodes=%llu t=%.1f\n", L, ok ? "SAT" : "unsat", nodes, el);
    if (ok) { printf("OPT %d nodes=%llu t=%.1f\n", (int)der.size(), nodes, el); for (auto& d : der) printf("%llu %c %llu %llu\n", d.v, d.op, d.a, d.b); return 0; }
  }
  printf("NONE up to %d\n", Lmax); return 0;
}
