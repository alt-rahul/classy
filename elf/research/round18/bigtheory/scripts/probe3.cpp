// probe3 (ours): the exact fallback of gcg.cpp main on a value set: schedule(6, 250000) then schedule(30, 1000000); and Sched2 (place) 1 s / 5 s.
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
    auto P = loadPuzzles(argv[1]); ifstream f(argv[2]); gCpuClk = true; string id, tag; size_t n;
    while (f >> id >> tag >> n) { vector<u64> S(n); for (auto& v : S) f >> v;
        Walker* w = new Walker(P[id], 4242); if (!w->loadSet(S)) { delete w; continue; } vector<Ins> out;
        double t0 = clk(); bool a = w->schedule(out, 6, 250000); double ta = clk() - t0; t0 = clk(); bool b = a || w->schedule(out, 30, 1000000); double tb = clk() - t0;
        t0 = clk(); bool c1; { Sched2 z(*w); c1 = z.run(out, 1.0); } double tc = clk() - t0; t0 = clk(); bool c5 = c1; if (!c1) { Sched2 z(*w); c5 = z.run(out, 5.0); } double td = clk() - t0;
        printf("%s %s cost %d | fallback stage 1: %d (%.1fs) stage 2: %d (%.1fs) | Sched2 1s: %d (%.2fs) 5s: %d (%.1fs)\n", id.c_str(), tag.c_str(), w->cost(), (int)a, ta, (int)b, tb, (int)c1, tc, (int)c5, td); fflush(stdout); delete w; }
}
