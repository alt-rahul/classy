s = open('tw_learn.cpp').read()
def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:60], s.count(a)); s = s.replace(a, b)
rep('// triwalk: annealing over VALUE SETS', '// Modified by us (2026-12-07, research/round12/learn): copy of research/round10/learn/tw_inst.cpp plus candidate features (--feat), trajectory dumps (--traj) and a learned biased proposal (--bias); without those flags the search is the same.\n// triwalk: annealing over VALUE SETS')
# feature code + U computation as methods
rep('''    double pu0 = 0, pu1 = 0; int cycles = 1, trace = 0, chkEvery = 0, chkIters = 4000; ll stBack = 0;''',
'''    double pu0 = 0, pu1 = 0; int cycles = 1, trace = 0, chkEvery = 0, chkIters = 4000; ll stBack = 0;
    // ---------------------------------------------------------------- learned proposal (round 12)
    static const int NF = 27; int fmark[MV] = {}, fep = 0; vector<u64> tsort; int blT = 0;
    FILE* trajF = nullptr; ll tgap = 2000, lastTraj = 0; u64 seedTag = 0;
    double biasP = 0, biasC = 1; ll stRej = 0, stBias = 0; Rng rng2{0x1234567887654321ULL};
    void calcU() {   // values that w helps: the partners in their current support may become unnecessary (uses rel[] of enumerate(w))
        lst.clear(); U.clear(); ep++;
        auto gain = [&](int x) { if (fre(x) || mark[x] == ep) return; mark[x] = ep;
            int t = sup[x]; for (int p : {ta[t], tb[t], tc[t]}) if (p != x && removable(p) && mark2[p] != ep) { mark2[p] = ep; lst.push_back(p); } };
        for (int i = 0; i < nrel; i++) { auto& r = rel[i]; if (r.k < 4) { gain(r.y); gain(r.z); } else gain(r.z); }
        // hard filter: p may still be the only way to somebody that w does not help
        for (int p : lst) { int c = crit[p]; if (c) for (int t : inc[p]) { for (int x : {ta[t], tb[t], tc[t]}) if (x != p && !fre(x) && deg[x] == 1 && mark[x] == ep && derives(t, x) && mark3[x] != p) { mark3[x] = p; c--; } } for (int t : inc[p]) for (int x : {ta[t], tb[t], tc[t]}) mark3[x] = -1; if (c <= 0) U.push_back(p); }
    }
    static inline int bl(u64 v) { return 64 - __builtin_clzll(v | 1); }
    void initFeat() { tsort = P.targets; sort(tsort.begin(), tsort.end()); blT = bl(tsort.back()); }
    void feats(u64 w, float* f) {   // after enumerate(w) and calcU()
        int k[6] = {0, 0, 0, 0, 0, 0}, nT = 0, nTd = 0, nD1 = 0, mxK = 0, sK = 0, mnD = 99, nSt = 0, nM = 0, mxB = 0, mnB = 99, nT1 = 0, sI = 0; fep++;
        int b = bl(w);
        for (int i = 0; i < nrel; i++) { auto& r = rel[i]; k[r.k]++; bool anyT = false, anyS = false;
            for (int x : {r.y, r.z}) { if (x < 0) continue; if (isT[x]) anyT = true; if (fre(x)) anyS = true;
                if (fmark[x] == fep) continue; fmark[x] = fep; nM++;
                if (isT[x]) { nTd++; if (deg[x] == 1) nT1++; }
                if (!fre(x)) { if (deg[x] == 1) nD1++; mnD = min(mnD, deg[x]); }
                mxK = max(mxK, kc[x]); sK += kc[x]; sI += inc[x].size(); int bx = bl(val[x]); mxB = max(mxB, bx); mnB = min(mnB, bx); }
            nT += anyT; nSt += anyS; }
        auto it = lower_bound(tsort.begin(), tsort.end(), w); u64 dn = ~0ULL; if (it != tsort.end()) dn = *it - w; if (it != tsort.begin()) dn = min(dn, w - *(it - 1));
        int nDiv = 0; if (w >= 3) for (u64 t : tsort) if (t % w == 0) nDiv++;
        f[0] = b; f[1] = b - blT; f[2] = nrel; f[3] = k[0]; f[4] = k[1]; f[5] = k[2]; f[6] = k[3]; f[7] = k[4] + k[5];
        f[8] = nT; f[9] = nTd; f[10] = nD1; f[11] = lst.size(); f[12] = U.size(); f[13] = mxK; f[14] = nM ? (float)sK / nM : 0; f[15] = mnD == 99 ? 0 : mnD;
        f[16] = min(16, (int)__builtin_ctzll(w)); f[17] = bl(dn) - b; f[18] = nDiv; f[19] = nSt; f[20] = nM; f[21] = cost(); f[22] = pt.cand.size();
        f[23] = mxB - b; f[24] = mnB - b; f[25] = nT1; f[26] = nM ? (float)sI / nM : 0;
    }
    void featDump(FILE* out, const unordered_set<u64>& N, int idx) {   // one row per proposable candidate: idx, label, remOK, features
        vector<u64> cands = pt.cand; float row[3 + NF];
        for (u64 w : cands) { if (w == 1 || look(w) >= 0) continue;
            enumerate(w); bool der = false; for (int i = 0; i < nrel; i++) if (rel[i].k < 4) { der = true; break; }
            if (!der || nrel < 2) continue; if (nal >= MV - 2 || nTri + nrel > MT - 8) continue;
            calcU(); feats(w, row + 3); int ok = 0;
            if (!U.empty()) { zeroed.clear(); int s = addLight(w); int sp = -1, nd = 0; for (int t : inc[s]) if (derives(t, s) && rng(++nd) == 0) sp = t; setSup(s, sp);
                for (int x : U) if (crit[x] == 0 && tryRemove(x)) { ok = 1; break; }
                delLight(s); zeroed.clear(); }
            row[0] = idx; row[1] = N.count(w); row[2] = ok; fwrite(row, sizeof(float), 3 + NF, out); }
    }
    void writeTraj(char tag) { fprintf(trajF, "%c %s %llu %lld %d %d", tag, P.id.c_str(), (unsigned long long)seedTag, nAcc, cost(), best); for (int i = 0; i < nal; i++) if (!isS[al[i]]) fprintf(trajF, " %llu", (unsigned long long)av[i]); fprintf(trajF, "\\n"); }
    double score(const float* f);''')
rep('''            { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; }''',
    '''            { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; if (trajF) { writeTraj('B'); lastTraj = nAcc; } }''')
old = s[s.index('            // values that w helps: the partners in their current support may become unnecessary\n'):s.index('            bool upOK = pu0 > 0')]
s = s.replace(old, '''            calcU();
            if (biasP > 0 && rng2.u() < biasP) { float f[NF]; feats(w, f); stBias++; if (rng2.u() >= score(f) * biasC) { stRej++; continue; } }
''')
rep('''            if (pt.cand.empty()) { break; }''', '''            if (pt.cand.empty()) { break; }
            if (trajF && nAcc - lastTraj >= tgap) { writeTraj('S'); lastTraj = nAcc; }''')
open('tw_learn.cpp', 'w').write(s)
