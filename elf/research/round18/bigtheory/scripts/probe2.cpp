// probe2 (ours): for value sets that fail at 48 registers: (1) Sched2 with a long budget, (2) the engine's Repair walk,
// (3) dump of the best 48-attempt schedule for the rematerialisation post-pass (scripts/remat.py).
// usage: probe2 puzzles.csv sets.txt secsLong secsRepair dump.txt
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
int main(int argc, char** argv) {
    auto P = loadPuzzles(argv[1]); ifstream f(argv[2]); double sL = atof(argv[3]), sRep = atof(argv[4]); FILE* fd = fopen(argv[5], "w"); gCpuClk = true;
    string id, tag; size_t n;
    while (f >> id >> tag >> n) { vector<u64> S(n); for (auto& v : S) f >> v;
        Walker* w = new Walker(P[id], 777);
        if (!w->loadSet(S)) { printf("%s %s bad\n", id.c_str(), tag.c_str()); delete w; continue; }
        int c = w->cost(); vector<Ins> out; int pk = 0; double t1 = clk(); bool ok;
        { Sched2 z(*w); ok = z.run(out, sL); z.restoreBest(); for (int i = 0; i < z.n; i++) pk = max(pk, z.c[i] + 1); if (ok) pk = 48; int nov = 0; for (int i = 0; i < z.n; i++) nov += z.c[i] + 1 > 48;
          printf("%s %s cost %d | sched2 %.0fs: ok %d peak %d overflow steps %d tries %d (%.1fs)", id.c_str(), tag.c_str(), c, sL, (int)ok, pk, nov, z.nTry, clk() - t1);
          // dump: all options of every value, and the best order with chosen derivation
          auto& E = w->sc; fprintf(fd, "S %s %s %d %d %d\n", id.c_str(), tag.c_str(), E.N, E.k, z.n);
          for (int i = 0; i < E.N; i++) { fprintf(fd, "v %d %llu %zu", i, (unsigned long long)E.v[i], E.opts[i].size()); for (auto& d : E.opts[i]) fprintf(fd, " %d %d", d.p, d.q); fprintf(fd, "\n"); }
          fprintf(fd, "o"); for (int i = 0; i < z.n; i++) fprintf(fd, " %d %d", z.seq[i], z.ch[z.seq[i]]); fprintf(fd, "\n"); fflush(fd); }
        if (!ok && sRep > 0) { Repair r(*w); double t2 = clk(); bool fit = r.run(out, sRep); printf(" | repair %.0fs: fit %d len %d steps %lld acc %lld e0 %.1f eBest %.1f (%.1fs)", sRep, (int)fit, fit ? (int)out.size() : 0, r.steps, r.acc, r.e0, r.eBest, clk() - t2); }
        printf("\n"); fflush(stdout); delete w; }
}
