// Scheduler diagnostics on fixed value sets (bigreg, round 18). Built against a copy of fleongg's slowcool engine.
// usage: schedtest PUZZLES ID FILE SECS SEED [REPS]
// FILE: blocks "S n v1 .. vn" (value set, order = position hint) or "P n" + n lines "op a b d" (a program).
// For every block: old scheduler (Engine::schedule 6 x 250000), Sched2 (place) for SECS, and for programs the peak
// of the program's own order with its own derivations (warm). Prints success, time, best phi and best peak live.
#include "walk.h"
#include "repair.h"
static map<string, Puzzle> loadPuzzles(const string& path) {
    ifstream f(path); string line; map<string, Puzzle> out; getline(f, line);
    while (getline(f, line)) { if (line.empty()) continue;
        size_t c1 = line.find(','); string id = line.substr(0, c1);
        size_t a1 = line.find('[', c1), b1 = line.find(']', a1), a2 = line.find('[', b1), b2 = line.find(']', a2);
        Puzzle p; p.id = id; p.start = parseList(line.substr(a1, b1 - a1 + 1)); p.targets = parseList(line.substr(a2, b2 - a2 + 1));
        size_t c3 = line.find(',', b2), c4 = line.find(',', c3 + 1); p.L = stoull(line.substr(c3 + 1, c4 - c3 - 1)); out[id] = p; }
    return out;
}
struct W : Walker { W(const Puzzle& p, u64 s) : Walker(p, s) {} };
static int peakOf(Sched2& z) { z.full(); int pk = 0; for (int i = 0; i < z.n; i++) pk = max(pk, z.c[i] + 1); return pk; }
int main(int argc, char** argv) {
    auto P = loadPuzzles(argv[1]); string id = argv[2]; ifstream f(argv[3]); double secs = atof(argv[4]); u64 seed = atoll(argv[5]); int reps = argc > 6 ? atoi(argv[6]) : 1;
    const Puzzle& p = P[id]; string tag; int blk = 0;
    while (f >> tag) {
        vector<u64> S; vector<Ins> prog; int n; f >> n;
        if (tag == "S") { S.resize(n); for (auto& v : S) f >> v; }
        else { prog.resize(n); for (auto& x : prog) { string op; f >> op >> x.a >> x.b >> x.d; x.op = op[0]; }
            vector<u64> R(48, 0); for (size_t i = 0; i < p.start.size(); i++) R[i] = p.start[i];
            for (auto& I : prog) { u64 x = R[I.a], y = R[I.b]; R[I.d] = I.op == '+' ? x + y : I.op == '-' ? x - y : I.op == '*' ? x * y : x / y; S.push_back(R[I.d]); } }
        for (int r = 0; r < reps; r++) {
            W* w = new W(p, seed * 7919 + 13 + r * 101); if (!w->loadSet(S)) { printf("blk %d bad set\n", blk); delete w; continue; }
            int cost = w->cost();
            // warm: the program's own order and derivations
            int warmPk = -1;
            if (!prog.empty() && r == 0) {
                Sched2 z(*w); z.initDer(true); auto& SC = w->sc; vector<int> loc(MV, -1); for (int i = 0; i < SC.N; i++) loc[SC.slotOf[i]] = i;
                vector<u64> R(48, 0); for (size_t i = 0; i < p.start.size(); i++) R[i] = p.start[i]; vector<char> seen(SC.N, 0); z.seq.clear(); bool okw = true;
                for (auto& I : prog) { u64 x = R[I.a], y = R[I.b], v = I.op == '+' ? x + y : I.op == '-' ? x - y : I.op == '*' ? x * y : x / y; R[I.d] = v;
                    int s = w->look(v); if (s < 0) { okw = false; break; } int lv = loc[s]; if (lv < SC.k || seen[lv]) continue; seen[lv] = 1;
                    int lx = loc[w->look(x)], ly = loc[w->look(y)]; int pick = -1; auto& O = SC.opts[lv];
                    for (int j = 0; j < (int)O.size(); j++) { auto& d = O[j]; if ((d.p == lx && d.q == ly) || (d.p == ly && d.q == lx && (d.op == '+' || d.op == '*'))) { pick = j; break; } }
                    if (pick < 0) { okw = false; break; } z.ch[lv] = pick; z.seq.push_back(lv); }
                if (okw && (int)z.seq.size() == z.n) { z.pos.assign(z.N, -1); for (int i = 0; i < z.n; i++) z.pos[z.seq[i]] = i; warmPk = peakOf(z); } else warmPk = -2;
            }
            double t0 = nowSec(); vector<Ins> out; bool okOld = w->schedule(out, 6, 250000); double tOld = nowSec() - t0;
            t0 = nowSec(); Sched2 z(*w); vector<Ins> o2; bool ok2 = z.run(o2, secs); double t2 = nowSec() - t0; int pk = -1; double bc = z.bCur;
            int rm = -1, rlen = -1; double tr = 0;
            if (!ok2) { z.restoreBest(); pk = peakOf(z); double q = nowSec(); vector<Ins> o3; if (z.remat(o3, 20)) { rm = z.rematM; rlen = (int)o3.size(); if (validateProg(p, o3) != rlen) rlen = -9; } tr = nowSec() - q; } else pk = peakOf(z);
            printf("blk %d rep %d %s n %d cost %d warmPeak %d | old %d %.2fs | s2 %d %.2fs tries %d bestPhi %.2f peak %d | remat m %d len %d %.3fs\n", blk, r, tag.c_str(), n, cost, warmPk, (int)okOld, tOld, (int)ok2, t2, z.nTry, bc, pk, rm, rlen, tr);
            fflush(stdout); delete w;
        }
        blk++;
    }
}
