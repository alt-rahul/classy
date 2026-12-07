// Splice scheduler for the window driver: the engine's own 48-register scheduler (schedule() then the regcheck
// strongSchedule retry), used on a given value set. Includes the unmodified engine source (triwalk.cpp copy) with main renamed.
// Input (stdin), one or more jobs:  P-block of the FULL puzzle with 0 instructions, then a line  "S n v1 .. vn"  (computed values,
// in the preferred order: posv for the guided closure).  Output per job: "OK id n" + n instructions, or "FAIL id reason".
// Args: --seed s --tries T --iters I --strong N --reps R --prune 0/1
#define main tw_engine_main
#include "triwalk.cpp"
#undef main
int main(int argc, char** argv) {
    u64 seed = 1; int tries = 3, iters = 60000, reps = 3, prune = 1; ll strong = 1000000;
    for (int i = 1; i < argc; i++) { string a = argv[i];
        if (a == "--seed") seed = atoll(argv[++i]); else if (a == "--tries") tries = atoi(argv[++i]); else if (a == "--iters") iters = atoi(argv[++i]);
        else if (a == "--strong") strong = atoll(argv[++i]); else if (a == "--reps") reps = atoi(argv[++i]); else if (a == "--prune") prune = atoi(argv[++i]); }
    Puzzle p; u64 idx = 0;
    while (readPuzzle(cin, p)) {
        string tag; int n; cin >> tag >> n; vector<u64> S(n); for (auto& x : S) cin >> x;
        rng.s = (seed * 0x9E3779B97F4A7C15ULL) ^ (hash<string>{}(p.id) + idx++); if (!rng.s) rng.s = 1; for (int i = 0; i < 10; i++) rng.next();
        auto E = make_unique<Engine>(p); E->strongShare = 1e9; E->srng.s = rng.s ^ 0x9E3779B97F4A7C15ULL;
        bool ok = false; vector<array<int, 4>> out; string why = "sched";
        for (int r = 0; r < reps && !ok; r++) {
            E->loadSet(S);
            if (!E->closureOK(-1)) { why = "closure"; break; }
            if (prune) E->pruneAll(-1);
            if (E->schedule(out, tries, iters) || (strong > 0 && E->strongSchedule(out, strong))) ok = true;
        }
        if (ok) { cout << "OK " << p.id << " " << out.size() << "\n"; for (auto& x : out) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\n"; }
        else cout << "FAIL " << p.id << " " << why << "\n";
        cout.flush();
    }
}
