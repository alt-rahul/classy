s = open('tw_learn.cpp').read()
def rep(a, b, cnt=1):
    global s
    assert s.count(a) == cnt, (a[:60], s.count(a)); s = s.replace(a, b)
rep('int main(int argc, char** argv) {', '''#include "model.inc"
int main(int argc, char** argv) {
    string featPath, trajPath; ll tgap = 2000; double biasP = 0, biasC = 1;''')
rep('''else if (a == "--trace") trace = atoi(argv[++i]); }''', '''else if (a == "--trace") trace = atoi(argv[++i]);
        else if (a == "--feat") featPath = argv[++i]; else if (a == "--traj") trajPath = argv[++i]; else if (a == "--tgap") tgap = atoll(argv[++i]); else if (a == "--bias") biasP = atof(argv[++i]); else if (a == "--biasc") biasC = atof(argv[++i]); }
    if (!featPath.empty()) {   // feature mode: records "Q id k starts m targets L regs nS S... nN N..." -> binary rows
        FILE* fo = fopen(featPath.c_str(), "wb"); string tag; int idx = 0;
        while (cin >> tag && tag == "Q") { Puzzle p; int k, m, nS, nN; cin >> p.id >> k; p.start.resize(k); for (auto& x : p.start) cin >> x; cin >> m; p.targets.resize(m); for (auto& x : p.targets) cin >> x;
            cin >> p.L >> p.regs >> nS; vector<u64> S(nS); for (auto& x : S) cin >> x; cin >> nN; unordered_set<u64> N; for (int i = 0; i < nN; i++) { u64 x; cin >> x; N.insert(x); }
            rng.s = seed * 0x9E3779B97F4A7C15ULL + idx; for (int i = 0; i < 10; i++) rng.next();
            auto E = make_unique<Engine>(p); E->loadSet(S); E->initFeat();
            if (!E->closureOK(-1)) { cerr << p.id << " closure-fail " << idx << "\\n"; idx++; continue; }
            E->featDump(fo, N, idx); idx++; }
        fclose(fo); cerr << "states " << idx << "\\n"; return 0; }
    FILE* trajF = trajPath.empty() ? nullptr : fopen(trajPath.c_str(), "a");''')
rep('''E->bestSet = S;
''', '''E->bestSet = S; E->trajF = trajF; E->tgap = tgap; E->seedTag = seed; E->biasP = biasP; E->biasC = biasC; E->initFeat();
''')
rep('''<< " schedT " << fixed << setprecision(2) << E->schedTime << " ->";''', '''<< " schedT " << fixed << setprecision(2) << E->schedTime << " bias " << E->stBias << "/" << E->stRej << " ->";''')
open('tw_learn.cpp', 'w').write(s)
