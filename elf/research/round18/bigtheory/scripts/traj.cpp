// traj (ours): cool one puzzle from its record with the unchanged slowcool engine (Apache 2.0, included as is) in NS slices and
// measure, after each slice, the register need of the pruned state. usage: traj puzzles.csv jobs.txt T NS probeSecs
#define main gcg_main
#include "gcg.cpp"
#undef main
static int needR(GC* q, double secs, int& pk) { vector<Ins> out; pk = 0; for (int R = 48; R <= 70; R++) { Sched2 z(*q); z.R = R; bool ok = z.run(out, secs);
        if (R == 48) { if (ok) pk = 48; else { z.restoreBest(); for (int i = 0; i < z.n; i++) pk = max(pk, z.c[i] + 1); } } if (ok) return R; } return 99; }
int main(int argc, char** argv) {
    auto P = loadPuzzles(argv[1]); double T = atof(argv[3]); int NS = atoi(argv[4]); double ps = atof(argv[5]); gCpuClk = true;
    vector<Job> jobs; { ifstream f(argv[2]); string tag; while (f >> tag) { if (tag != "J") break; Job j; int n; f >> j.id >> j.secs >> j.seed >> n; j.prog.resize(n); for (auto& x : j.prog) { string op; f >> op >> x.a >> x.b >> x.d; x.op = op[0]; } jobs.push_back(j); } }
    Cfg C; C.name = "nm"; for (auto kv : vector<pair<string, double>>{{"deep", 1}, {"h", 1}, {"M", 200}, {"shi", 1}, {"slo", 0.01}, {"shr", 0.03}}) C.kv[kv.first] = kv.second;
    for (auto& J : jobs) { const Puzzle& p = P[J.id];
        GC* w = new GC(p, J.seed * 7919 + 13); w->rbShare = 0.5; w->reuseRm = false; w->split2P = 0.25; w->multiP = 0.3; w->gcm = true; w->evMode = 1; w->keepBest = true; w->setCfg(C); w->jobSeed = J.seed;
        vector<u64> R(48, 0), S; for (size_t i = 0; i < p.start.size(); i++) R[i] = p.start[i];
        for (auto& I : J.prog) { u64 x = R[I.a], y = R[I.b]; R[I.d] = I.op == '+' ? x + y : I.op == '-' ? x - y : I.op == '*' ? x * y : x / y; S.push_back(R[I.d]); }
        if (!w->loadSet(S)) { printf("bad %s\n", J.id.c_str()); continue; }
        w->best = w->cost(); w->cap = 3; w->rbUpP = 0.1; w->bestSet = w->curSetOrdered(); w->startLen = w->best; int rec = w->best;
        GC* q = new GC(p, J.seed * 31 + 5);
        for (int i = 0; i < NS; i++) { double hi = w->shi * pow(w->slo / w->shi, (double)i / NS), lo = w->shi * pow(w->slo / w->shi, (double)(i + 1) / NS);
            w->coolLoop(clk(), T / NS, hi, lo);
            q->loadSet(w->curSetOrdered()); q->pruneAll(-1); int c = q->cost(); vector<Ins> out; bool weak = q->schedule(out, 6, 250000); int pk; int nr = needR(q, ps, pk);
            printf("T %s rec %d fr %.2f s %.3f live %d pruned %d d %+d weak %d needR %d peak48 %d unfit %lld rawMin %d shrBest %d\n", J.id.c_str(), rec, (i + 1.0) / NS, lo, w->cost(), c, c - rec, (int)weak, nr, pk, w->nUnfit, w->rawMin < (1 << 30) ? w->rawMin : 0, w->shrBest < (1 << 30) ? w->shrBest : 0); fflush(stdout);
            if (c < rec + 15) { auto Sx = q->curSetOrdered(); printf("V %s c%d_r%d %zu", J.id.c_str(), c, nr, Sx.size()); for (u64 v : Sx) printf(" %llu", (unsigned long long)v); printf("\n"); } }
        delete q; delete w; }
}
