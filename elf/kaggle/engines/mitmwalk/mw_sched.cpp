// mw_sched.cpp (kaggle/engines/mitmwalk): unchanged copy of research/round19/mitm/src/sched.cpp (ours), renamed (kaggle/engines/leverB has a sched.cpp).
// sched.cpp - fit a straight-line DAG into NREG registers (round 19 mitm; our own code, after research/round4/beyond/sched.cpp).
// stdin:  NREG NS N TL SEED
//         N lines "op a b": operand ids 0..NS-1 = start registers, NS+k = k-th node of the given (topological) order.
// stdout: "OK peak" then N lines "op r1 r2 d" (a program), or "FAIL best_excess".
// Order search: the given order first; if its peak exceeds NREG, simulated annealing with segment moves (a run of 1-14
// consecutive nodes moves as a block inside its dependency window), energy = 100 * excess over NREG + excess over NREG-2.
#include <bits/stdc++.h>
using namespace std;
static int NS, N, NREG; static vector<int> A, B; static vector<char> OP; static vector<vector<int>> users;
static double now() { return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }
static vector<int> lastv, die;
static long energy(const vector<int>& od, int* peak = nullptr) {
    fill(lastv.begin(), lastv.end(), -1);
    for (int i = 0; i < N; i++) { int v = od[i]; lastv[A[v]] = i; lastv[B[v]] = i; }
    fill(die.begin(), die.end(), 0);
    int live = 0;
    for (int s = 0; s < NS; s++) if (lastv[s] >= 0) { live++; die[lastv[s]]++; }
    for (int k = 0; k < N; k++) if (lastv[NS + k] >= 0) die[lastv[NS + k]]++;
    long e = 0; int pk = 0;
    for (int i = 0; i < N; i++) {
        live -= die[i]; int x = live + 1; pk = max(pk, x);
        if (x > NREG - 2) e += (x - NREG + 2) + (x > NREG ? 100L * (x - NREG) : 0);
        if (lastv[NS + od[i]] >= 0) live++;
    }
    if (peak) *peak = pk;
    return e;
}
static bool emit(const vector<int>& od) {
    vector<int> pos(N); for (int i = 0; i < N; i++) pos[od[i]] = i;
    fill(lastv.begin(), lastv.end(), -1);
    for (int i = 0; i < N; i++) { int v = od[i]; lastv[A[v]] = i; lastv[B[v]] = i; }
    vector<int> reg(NS + N, -1), occ(NREG, -1);
    for (int s = 0; s < NS; s++) if (lastv[s] >= 0) { reg[s] = s; occ[s] = s; }
    vector<array<int, 3>> out;
    for (int i = 0; i < N; i++) { int v = od[i], a = A[v], b = B[v]; int ra = reg[a], rb = reg[b]; if (ra < 0 || rb < 0) return false;
        if (lastv[a] == i) occ[ra] = -1; if (lastv[b] == i) occ[rb] = -1;
        int d = -1; for (int r = 0; r < NREG; r++) if (occ[r] < 0) { d = r; break; } if (d < 0) return false;
        reg[NS + v] = d; if (lastv[NS + v] > i) occ[d] = NS + v;
        out.push_back({ra, rb, d}); }
    int pk; energy(od, &pk); printf("OK %d\n", pk);
    for (int i = 0; i < N; i++) printf("%c %d %d %d\n", OP[od[i]], out[i][0], out[i][1], out[i][2]);
    return true;
}
int main() {
    double TL; unsigned seed;
    if (scanf("%d %d %d %lf %u", &NREG, &NS, &N, &TL, &seed) != 5) return 1;
    A.resize(N); B.resize(N); OP.resize(N); users.assign(N, {});
    for (int k = 0; k < N; k++) { char op[4]; if (scanf("%3s %d %d", op, &A[k], &B[k]) != 3) return 1; OP[k] = op[0]; }
    for (int k = 0; k < N; k++) { if (A[k] >= NS) users[A[k] - NS].push_back(k); if (B[k] >= NS && B[k] != A[k]) users[B[k] - NS].push_back(k); }
    lastv.assign(NS + N, -1); die.assign(N + 1, 0);
    vector<int> init(N); iota(init.begin(), init.end(), 0);
    long E0 = energy(init);
    if (E0 < 100) { if (emit(init)) return 0; }
    mt19937_64 rng(seed); double t00 = now(); long bestAll = LONG_MAX; vector<int> bestOd = init;
    static const double T0s[] = {30, 100, 10, 300, 50, 20};
    int restarts = 6;
    for (int rs = 0; rs < restarts && bestAll >= 100 && now() - t00 < TL; rs++) {
        vector<int> od = init, rest, od2(N), prs(N);
        long E = energy(od); long best = E; vector<int> bo = od;
        double T0 = T0s[rs % 6], tl = TL / restarts, t0 = now(); double Tm = T0; long it = 0;
        while (best >= 100) {
            if ((it++ & 127) == 0) { double el = now() - t0; if (el > tl) break; Tm = T0 * (1 - el / tl) + 0.3; }
            int L = (rng() % 10 < 3) ? 1 : 2 + rng() % 13; if (L > N) L = N;
            int i = rng() % (N - L + 1);
            rest.clear(); for (int k = 0; k < i; k++) rest.push_back(od[k]); for (int k = i + L; k < N; k++) rest.push_back(od[k]);
            fill(prs.begin(), prs.end(), -1); for (int k = 0; k < (int)rest.size(); k++) prs[rest[k]] = k;
            int lo = 0, hi = rest.size();
            for (int k = i; k < i + L; k++) { int v = od[k];
                if (A[v] >= NS && prs[A[v] - NS] >= 0) lo = max(lo, prs[A[v] - NS] + 1);
                if (B[v] >= NS && prs[B[v] - NS] >= 0) lo = max(lo, prs[B[v] - NS] + 1);
                for (int w : users[v]) if (prs[w] >= 0) hi = min(hi, prs[w]); }
            if (lo > hi || (lo == hi && lo == i)) continue;
            int j = lo + rng() % (hi - lo + 1); if (j == i) continue;
            int q = 0; for (int k = 0; k < j; k++) od2[q++] = rest[k]; for (int k = i; k < i + L; k++) od2[q++] = od[k]; for (int k = j; k < (int)rest.size(); k++) od2[q++] = rest[k];
            long E2 = energy(od2);
            if (E2 <= E || (double)(rng() % 1000000) / 1e6 < exp((double)(E - E2) / Tm)) { od.swap(od2); E = E2; if (E < best) { best = E; bo = od; } }
        }
        if (best < bestAll) { bestAll = best; bestOd = bo; }
    }
    if (bestAll < 100 && emit(bestOd)) return 0;
    printf("FAIL %ld\n", bestAll);
    return 0;
}
