// probe (ours): register need of value sets under the slowcool schedulers. Includes the Apache 2.0 engine headers unchanged.
// usage: probe puzzles.csv sets.txt secs48 secsR   ; sets.txt lines: id tag n v1..vn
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
    auto P = loadPuzzles(argv[1]); ifstream f(argv[2]); double s48 = atof(argv[3]), sR = atof(argv[4]); gCpuClk = true;
    string id, tag; size_t n;
    while (f >> id >> tag >> n) { vector<u64> S(n); for (auto& v : S) f >> v;
        Walker* w = new Walker(P[id], 12345);
        if (!w->loadSet(S)) { printf("%s %s bad\n", id.c_str(), tag.c_str()); delete w; continue; }
        int c = w->cost(); vector<Ins> out;
        double t0 = clk(); bool weak = w->schedule(out, 6, 250000); double tw = clk() - t0;
        // option statistics
        w->schedBuild(); double no = 0; int one1 = 0; for (int i = w->sc.k; i < w->sc.N; i++) { no += w->sc.opts[i].size(); one1 += w->sc.opts[i].size() == 1; }
        int needR = -1; double tt = 0, b48 = 0; int tries = 0; int pk48 = 0;
        for (int R = 48; R <= 64 && needR < 0; R++) { Sched2 z(*w); z.R = R; double t1 = clk(); bool ok = z.run(out, R == 48 ? s48 : sR); tt = clk() - t1;
            if (R == 48) { b48 = z.bCur; tries = z.nTry; z.restoreBest(); for (int i = 0; i < z.n; i++) pk48 = max(pk48, z.c[i] + 1); if (ok) pk48 = 48; }
            if (ok) needR = R; }
        printf("%s %s cost %d opts/val %.2f single %d weak %d (%.1fs) | sched2 R48 %d bestE %.2f peak %d tries %d | needR %d (%.2fs)\n", id.c_str(), tag.c_str(), c, no / max(1, w->sc.N - w->sc.k), one1, (int)weak, tw, needR == 48, b48, pk48, tries, needR, tt);
        fflush(stdout); delete w; }
}
