// debug: compare the D list / countK-based S1(K) membership with a brute-force closure and S1(K)
#define GW_DEBUG_RB
#include "gw_cpu.cpp"
namespace gw {
long long dbgN = 0, dbgCand = 0, dbgBad = 0, dbgS1 = 0, dbgCk = 0;
void dbgRB(Eng& E, int x, int nD) {
    Chain* C = E.C; dbgN++;
    // brute force K: closure from free values over triples, excluding x and gone
    std::vector<char> vis(NV, 0); std::vector<int> q;
    for (int i = 0; i < E.nal; i++) { int s = C->al[i]; if (E.isFree(s) && s != x && !E.isGone(s)) { vis[s] = 1; q.push_back(s); } }
    bool ch = true;
    while (ch) { ch = false;
        for (int t = 0; t < E.nT; t++) { u32 tv = C->tr[t]; int a = tv & 255, b = (tv >> 8) & 255, c = (tv >> 16) & 255;
            auto ok = [&](int y) { return y != x && !E.isGone(y); };
            if (a != b) { if (!vis[c] && ok(c) && vis[a] && vis[b]) { vis[c] = 1; ch = true; } if (!vis[a] && ok(a) && vis[b] && vis[c]) { vis[a] = 1; ch = true; } if (!vis[b] && ok(b) && vis[a] && vis[c]) { vis[b] = 1; ch = true; } }
            else if (!vis[c] && ok(c) && vis[a]) { vis[c] = 1; ch = true; } } }
    int nDb = 0; for (int i = 0; i < E.nal; i++) { int s = C->al[i]; bool inD = E.LV(s) == 255; if (inD != !vis[s]) { fprintf(stderr, "D mismatch slot %d val %llu inD %d vis %d\n", s, C->val[s], inD, vis[s]); abort(); } nDb += !vis[s]; }
    if (nDb != nD) { fprintf(stderr, "nD mismatch\n"); abort(); }
    std::vector<u64> K; for (int i = 0; i < E.nal; i++) if (vis[C->al[i]]) K.push_back(C->av[i]);
    std::unordered_set<u64> S1;
    for (size_t i = 0; i < K.size(); i++) for (size_t j = 0; j <= i; j++) { u64 y = K[i], z = K[j];
        if (z <= C->L - y) S1.insert(y + z); if (z > 1 && y > 1 && (unsigned __int128)y * z <= C->L) S1.insert(y * z);
        if (y > z) { S1.insert(y - z); if (z > 1 && y % z == 0) S1.insert(y / z); } else if (z > y) { S1.insert(z - y); if (y > 1 && z % y == 0) S1.insert(z / y); } }
    dbgS1 += S1.size();
    u64 X = C->val[x];
    for (u64 a : K) { u64 cd[5]; int ix = C->apos[x]; int ia = C->apos[E.look(a)];
        int n = Eng::invC(X, C->ainv[ix], C->alim[ix], a, C->ainv[ia], C->alim[ia], C->L, cd);
        for (int k = 0; k < n; k++) { u64 w = cd[k]; if (w == X) continue; int s = E.look(w); if (s >= 0 && !E.isGone(s)) continue;
            dbgCand++; bool bf = S1.count(w) > 0; int ck = E.countK(w, 0, nD); bool mine = ck >= 1;
            if (bf) dbgCk++;
            if (bf != mine) { dbgBad++; if (dbgBad < 10) fprintf(stderr, "countK mismatch w %llu bf %d countK %d pairCount %d\n", w, bf, ck, E.pairCount(w)); } } }
    if (dbgN % 200 == 0) fprintf(stderr, "dbg calls %lld cand %lld inS1 %lld bad %lld avgS1 %lld\n", dbgN, dbgCand, dbgCk, dbgBad, dbgS1 / dbgN);
}
}
