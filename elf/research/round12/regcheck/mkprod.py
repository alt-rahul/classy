#!/usr/bin/env python3
"""Build the production variants prod/{triwalk,twspare,tw_rex_fast}.cpp from kaggle/engines/tri/ (read only) and the strong
scheduler block of tw_rc.cpp; the diffs against the originals are the deliverable."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TRI = os.path.join(HERE, '..', '..', '..', 'kaggle', 'engines', 'tri')
src = open(os.path.join(HERE, 'tw_rc.cpp')).read()
BLOCK = src[src.index('    // ---------------------------------------------------------------- regcheck: stronger scheduler'):src.index('    vector<u64> orderedSet() const {')]
HDR = '''// Modified by us (2026-12-07, round 12 regcheck): the 48-register checks no longer trust one short schedule() run. When the
// periodic check (programs with >= 150 values) or onState's schedule fails, a stronger scheduler (strongSchedule: order + derivation
// annealing with a smooth energy and moves focused on the fullest steps, own rng stream srng) gets --strong (default 100000) /
// --strongos (default 1000000) iterations before the walk rolls back or drops the state (its CPU is capped at --strongshare,
// default 0.25, of the run plus 1 s; tw_rex: of each replica's share). A shorter set that still does not fit is kept (--walls, default 8) and printed at the end as "W id cost n v1 .. vn" for an offline landing step. The equal-length end
// state (V block) gets the same retry (--strong iterations). While the cheap checks pass nothing changes (the walk's rng stream is
// untouched); --strong 0 --strongos 0 --walls 0 gives the previous behaviour.
'''
WALL = '''    // shorter sets that no scheduler fitted into the registers ("walls"), smallest cost first, printed at the end as W lines
    struct Wall { int c; u64 h; vector<u64> v; }; vector<Wall> walls; int wallMax = 8; ll strongChk = 100000, strongOs = 1000000;
    void addWall(int c) {
        vector<u64> v = (int)sc.seq.size() == nal - nStart ? orderedSet() : curSet(), k = v; sort(k.begin(), k.end());
        u64 h = 1469598103934665603ULL; for (u64 x : k) { h ^= x; h *= 1099511628211ULL; h ^= h >> 29; }
        for (auto& w : walls) if (w.h == h) return;
        walls.push_back({c, h, move(v)}); sort(walls.begin(), walls.end(), [](const Wall& a, const Wall& b) { return a.c < b.c; });
        if ((int)walls.size() > wallMax) walls.pop_back();
    }
'''
OLD_OS = '            if (schedule(out, 3, 60000)) { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; }'
NEW_OS = '            if (schedule(out, 3, 60000) || (strongOs > 0 && strongSchedule(out, strongOs))) { best = c; bestProg = out; bestSet = orderedSet(); stDown++; feasSet = bestSet; }'
OLD_CK = 'vector<array<int, 4>> o2; if (schedule(o2, 1, chkIters)) feasSet = orderedSet(); else { stBack++; loadSet(feasSet); } }'
NEW_CK = 'vector<array<int, 4>> o2; if (schedule(o2, 1, chkIters) || (strongChk > 0 && strongSchedule(o2, strongChk))) feasSet = orderedSet(); else { stBack++; loadSet(feasSet); } }'

def rep(s, old, new):
    assert s.count(old) == 1, (old[:80], s.count(old)); return s.replace(old, new)

def common(s, hdr_anchor):
    s = rep(s, hdr_anchor, HDR + hdr_anchor)
    s = rep(s, '    vector<u64> orderedSet() const {', BLOCK + '    vector<u64> orderedSet() const {')
    s = rep(s, '    void onState() {', WALL + '    void onState() {')
    s = rep(s, OLD_OS, NEW_OS)
    s = rep(s, OLD_CK, NEW_CK)
    return s

def single(name, hdr_anchor, opt_anchor):   # triwalk.cpp, twspare.cpp
    s = open(os.path.join(TRI, name)).read()
    s = common(s, hdr_anchor)
    s = rep(s, NEW_OS + '\n        }', NEW_OS + '\n            else if (wallMax > 0) addWall(c);\n        }')
    s = rep(s, 'if (E->cost() <= E->best && E->schedule(o, 2, 20000) && (int)o.size() <= E->best)', 'if (E->cost() <= E->best && (E->schedule(o, 2, 20000) || (E->strongChk > 0 && E->strongSchedule(o, E->strongChk))) && (int)o.size() <= E->best)')
    s = rep(s, '    double tper = 10, T = 0.25, reset = 5;', '    double tper = 10, T = 0.25, reset = 5; ll strongChk = 100000, strongOs = 1000000; int wallMax = 8; double strongShare = 0.25;')
    s = rep(s, opt_anchor, opt_anchor[:-1] + '\n        else if (a == "--strong") strongChk = atoll(argv[++i]); else if (a == "--strongos") strongOs = atoll(argv[++i]); else if (a == "--walls") wallMax = atoi(argv[++i]); else if (a == "--strongshare") strongShare = atof(argv[++i]); }')
    s = rep(s, 'E->bestProg = p.prog; E->bestSet = S;', 'E->bestProg = p.prog; E->bestSet = S;\n        E->strongShare = strongShare; E->strongChk = strongChk; E->strongOs = strongOs; E->wallMax = wallMax; E->srng.s = rng.s ^ 0x9E3779B97F4A7C15ULL;')
    s = rep(s, '<< " back " << E->stBack << " schedT " << fixed << setprecision(2) << E->schedTime << " ->";',
            '<< " back " << E->stBack << " schedT " << fixed << setprecision(2) << E->schedTime << " strong " << E->stStrong << "/" << E->stStrongOk << " strongT " << E->strongTime << " walls " << E->walls.size() << " ->";')
    end = '''            for (auto& x : E->endProg) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\\n";
            cout.flush();
        }'''
    s = rep(s, end, end + '''
        for (auto& w : E->walls) if (w.c < E->best) { cout << "W " << p.id << " " << w.c << " " << w.v.size(); for (u64 x : w.v) cout << " " << x; cout << "\\n"; }
        cout.flush();''')
    return s

def rex():
    s = open(os.path.join(TRI, 'tw_rex_fast.cpp')).read()
    s = common(s, '// triwalk: annealing over VALUE SETS instead of programs.')
    s = rep(s, NEW_OS + '\n            else if (stRecFail++ < dumpFail) {', NEW_OS + '\n            else if ((wallMax > 0 && (addWall(c), false)) || stRecFail++ < dumpFail) {')
    s = s.replace('if (e.cost() <= best && e.schedule(o, 2, 20000) && (int)o.size() <= best)', 'if (e.cost() <= best && (e.schedule(o, 2, 20000) || (e.strongChk > 0 && e.strongSchedule(o, e.strongChk))) && (int)o.size() <= best)')
    s = rep(s, '    int R = 6, chkCold = 2, dumpFail = 0, adapt = 1;', '    ll strongChk = 100000, strongOs = 1000000; int wallMax = 8; double strongShare = 0.25;\n    int R = 6, chkCold = 2, dumpFail = 0, adapt = 1;')
    s = rep(s, '        else if (a == "--pu0" || a == "--pu1"', '        else if (a == "--strong") strongChk = atoll(nx()); else if (a == "--strongos") strongOs = atoll(nx()); else if (a == "--walls") wallMax = atoi(nx()); else if (a == "--strongshare") strongShare = atof(nx());\n        else if (a == "--pu0" || a == "--pu1"')
    s = rep(s, 'e->pu0 = pmax; e->pu1 = pmin; e->dumpFail = dumpFail;', 'e->pu0 = pmax; e->pu1 = pmin; e->dumpFail = dumpFail;\n            e->strongShare = strongShare / R; e->strongChk = strongChk; e->strongOs = strongOs; e->wallMax = wallMax; e->srng.s = e->rng.s ^ 0x9E3779B97F4A7C15ULL;')
    s = rep(s, '<< " recfail " << sRF << " | pUp";', '<< " recfail " << sRF;\n            { ll a = 0, b = 0; double t = 0; for (auto& e : E) { a += e->stStrong; b += e->stStrongOk; t += e->strongTime; } cerr << " strong " << a << "/" << b << " strongT " << setprecision(2) << t; }\n            cerr << " | pUp";')
    end = '''            for (auto& x : endProg) cout << (char)x[0] << " " << x[1] << " " << x[2] << " " << x[3] << "\\n";
            cout.flush();
        }'''
    s = rep(s, end, end + '''
        {   // walls of all replicas below the final best, deduplicated, smallest cost first
            vector<Engine::Wall> W; for (auto& e : E) for (auto& w : e->walls) if (w.c < best) { bool dup = false; for (auto& q : W) if (q.h == w.h) dup = true; if (!dup) W.push_back(w); }
            sort(W.begin(), W.end(), [](const Engine::Wall& a, const Engine::Wall& b) { return a.c < b.c; }); if ((int)W.size() > wallMax) W.resize(wallMax);
            for (auto& w : W) { cout << "W " << p.id << " " << w.c << " " << w.v.size(); for (u64 x : w.v) cout << " " << x; cout << "\\n"; }
            cout.flush(); }''')
    return s

os.makedirs(os.path.join(HERE, 'prod'), exist_ok=True)
out = {'triwalk.cpp': single('triwalk.cpp', '// triwalk: annealing over VALUE SETS instead of programs.', 'else if (a == "--trace") trace = atoi(argv[++i]); }'),
       'twspare.cpp': single('twspare.cpp', '// triwalk: annealing over VALUE SETS instead of programs.', 'else if (a == "--shrink") shrinkEv = atof(argv[++i]); }'),
       'tw_rex_fast.cpp': rex()}
for k, v in out.items(): open(os.path.join(HERE, 'prod', k), 'w').write(v); print('wrote prod/' + k)
