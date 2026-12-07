// ---------------------------------------------------------------- driver (ours, round 11 xcone)
// Same scan as the notebook's main() (MFFC of each target with >= min-mffc nodes, K = the rest, C_hot = D1(K) values in
// >= 2 triples, T = r0 +- A*(r1 +- B*C), prune, keep if shorter), but single-threaded and deterministic, on programs (P blocks)
// or on value-set variants (lines "id tag n v1 .. vn"), counting equal-length rewrites and logging every strict gain.
struct QTask { u64 A, Q, r0, P; int baseOps; };

struct Stats { long items = 0, bad = 0, selfPruned = 0, cones = 0, qtasks = 0, sols = 0, tested = 0, closFail = 0, eq = 0, eqSame = 0, strict = 0, strictSched = 0; };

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

static bool scanDag(const Puzzle& P, const SimpleDag& D, int baseCost, u64 baseHash, int cap, int minMffc, u64 seed, Stats& S,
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
            if (c < baseCost) {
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
    if (fst) fst << "id\ttag\tstore\tbase\tselfpruned\tcones\tqtasks\tsols\ttested\tclosfail\teq\teqdistinct\tstrict\tsched\tnew\tsec\n";
    Stats G; double t0 = nowSec(); unordered_map<string, unordered_set<u64>> eqByPuz;
    for (size_t ii = 0; ii < items.size(); ii++) {
        const Item& it = items[ii]; const Puzzle& P = puzs[it.pi]; int storeLen = (int)P.prog.size();
        double ti = nowSec(); Stats S; S.items = 1; Win W; bool won = false; int base = -1, selfP = 0;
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
            won = scanDag(P, D, base, setHash(baseSet), cap, minMffc, sd, S, W, eqSeen, tbl, sTries, sIters, hTries, hIters);
        }
        double dt = nowSec() - ti;
        G.items++; G.bad += S.bad; G.selfPruned += S.selfPruned; G.cones += S.cones; G.qtasks += S.qtasks; G.sols += S.sols; G.tested += S.tested;
        G.closFail += S.closFail; G.eq += S.eq; G.eqSame += S.eqSame; G.strict += S.strict; G.strictSched += S.strictSched;
        if (fst) fst << P.id << "\t" << it.tag << "\t" << storeLen << "\t" << base << "\t" << selfP << "\t" << S.cones << "\t" << S.qtasks << "\t" << S.sols << "\t" << S.tested << "\t" << S.closFail
                     << "\t" << S.eq << "\t" << eqSeen.size() - eq0 << "\t" << S.strict << "\t" << S.strictSched << "\t" << (won ? W.newCost : -1) << "\t" << fixed << setprecision(3) << dt << "\n" << flush;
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
         << " tested=" << G.tested << " closFail=" << G.closFail << " eqRewrites=" << G.eq << " eqIdentity=" << G.eqSame << " strict=" << G.strict << " strictSched=" << G.strictSched
         << " elapsed=" << fixed << setprecision(2) << (nowSec() - t0) << "s\n";
    return 0;
}
