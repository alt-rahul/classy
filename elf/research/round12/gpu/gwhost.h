// gwhost.h - host-side helpers shared by the CPU reference (gw_cpu.cpp) and the GPU driver (gw_gpu.cu):
// puzzle -> chain setup, scheduling a reported value set into a 48-register program with triwalk's Engine
// (include triwalk.cpp with main renamed before this file), and an exhaustive invariant checker for debugging.
#pragma once
#include "gw.h"

namespace gwh {
using namespace gw;

// values of a program in order (excluding starts), as triwalk's main computes them; false if invalid
static bool programValues(const Puzzle& p, std::vector<u64>& S) {
    std::vector<u64> regs(p.regs, 0); for (size_t i = 0; i < p.start.size(); i++) regs[i] = p.start[i];
    std::set<u64> seen(p.start.begin(), p.start.end()); S.clear();
    for (auto& x : p.prog) { u64 a = regs[x[1]], b = regs[x[2]], r = x[0] == '+' ? a + b : x[0] == '-' ? a - b : x[0] == '*' ? a * b : (b ? a / b : 0);
        regs[x[3]] = r; if (!r) return false; if (seen.insert(r).second) S.push_back(r); }
    for (u64 t : p.targets) if (!seen.count(t)) return false;
    return true;
}
static int pbitsFor(int n) { int b = 14; while ((1ULL << b) < (u64)n * n * 5) b++; return b > 20 ? 20 : b; }

struct ChainParams { i64 runLen = 5000000; float pu0 = 0.02f, pu1 = 0.0005f; int critFull = 64; int pbits = 0; int rbEvery = 16, cap = 2, offCap = 400, g2 = 1; float deep = 0.4f; int dscan = 16384; };

// fills the puzzle and parameter part of a chain; the walk itself is initialised by Eng::loadInit on the device/host
static bool setupChain(Chain& C, const Puzzle& p, const ChainParams& cp, u64 seed) {
    std::vector<u64> S; if (!programValues(p, S)) return false;
    if (S.size() + p.start.size() > NV - 40 || p.start.size() > 8) return false;
    memset(&C, 0, sizeof(Chain));
    C.L = p.L; C.nStartV = p.start.size(); for (size_t i = 0; i < p.start.size(); i++) C.startV[i] = p.start[i];
    C.nTgt = p.targets.size(); for (size_t i = 0; i < p.targets.size(); i++) C.tgtV[i] = p.targets[i];
    C.ninit = S.size(); for (size_t i = 0; i < S.size(); i++) C.initV[i] = S[i];
    C.progLen = p.prog.size(); C.best = p.prog.size();
    C.runLen = cp.runLen; C.pu0 = cp.pu0; C.pu1 = cp.pu1; C.critFull = cp.critFull; C.rbEvery = cp.rbEvery; C.cap = cp.cap; C.offCap = cp.offCap; C.g2 = cp.g2;
    C.pbits = cp.pbits ? cp.pbits : pbitsFor(S.size() + p.start.size() + 16);
    C.clcap = 1 << (C.pbits - 2); C.pthr = (int)(0.6 * (1u << C.pbits));
    C.deepP = cp.deep; C.dscan = cp.dscan; C.svcap = C.pthr + 4096;   // sv / sv2 buffers: svcap values each (set by the caller)
    C.runProp = cp.runLen;   // the first iteration loads the initial set
    u64 s = seed * 0x9E3779B97F4A7C15ULL + 0x632BE59BD9B4E019ULL; for (int i = 0; i < 20; i++) { s ^= s << 13; s ^= s >> 7; s ^= s << 17; }
    C.rng = s ? s : 1;
    C.ep = 1; C.one = NONE;
    return true;
}

// a reported set -> program; posv: old values keep their program order, new ones go between their operands and first user
static bool schedSet(const Puzzle& p, const std::vector<u64>& set, std::vector<std::array<int, 4>>& out, u64 seed, int tries = 3, int iters = 60000) {
    std::vector<u64> S0; programValues(p, S0);
    std::unordered_map<u64, int> idx; for (size_t i = 0; i < S0.size(); i++) idx[S0[i]] = i;
    std::vector<u64> S = set;
    std::stable_sort(S.begin(), S.end(), [&](u64 a, u64 b) { auto ia = idx.find(a), ib = idx.find(b); return (ia == idx.end() ? 1e9 : ia->second) < (ib == idx.end() ? 1e9 : ib->second); });
    auto E = std::make_unique<Engine>(p);
    rng.s = seed ? seed : 1;
    E->loadSet(S);
    if (!E->closureOK(-1)) return false;
    // new values: place after their support partners, before the first later user
    { std::vector<int> nw; for (int i = 0; i < E->nal; i++) { int x = E->al[i]; if (!E->isS[x] && !idx.count(E->val[x])) nw.push_back(x); }
      for (int x : nw) E->posv[x] = 1e8;
      for (int pass = 0; pass < (int)nw.size() + 1; pass++) { bool ch = false;
        for (int x : nw) { int t = E->sup[x]; if (t < 0) continue; double pm = -1;
            for (int y : {E->ta[t], E->tb[t], E->tc[t]}) if (y != x) pm = std::max(pm, E->posv[y]);
            if (pm >= 1e8) continue;
            double um = 1e18; for (int t2 : E->inc[x]) for (int y : {E->ta[t2], E->tb[t2], E->tc[t2]}) if (y != x && E->posv[y] > pm && E->posv[y] < 1e8) um = std::min(um, E->posv[y]);
            double np = um < 1e17 ? (pm + um) / 2 : pm + 0.5; if (np != E->posv[x]) { E->posv[x] = np; ch = true; } }
        if (!ch) break; } }
    if (E->schedule(out, tries, iters)) return true;
    return E->schedule(out, 8, 200000);
}

// referee with the rules of src/validate.py
static bool referee(const Puzzle& p, const std::vector<std::array<int, 4>>& prog) {
    std::vector<u64> reg(p.regs, 0); std::vector<bool> def(p.regs, false);
    for (size_t i = 0; i < p.start.size(); i++) { reg[i] = p.start[i]; def[i] = true; }
    std::set<u64> need(p.targets.begin(), p.targets.end()); for (u64 s : p.start) need.erase(s);
    for (auto& x : prog) {
        int op = x[0], i = x[1], j = x[2], d = x[3];
        if (i < 0 || j < 0 || d < 0 || i >= p.regs || j >= p.regs || d >= p.regs || !def[i] || !def[j]) return false;
        u64 a = reg[i], b = reg[j], r;
        if (op == '+') { if (a > p.L || b > p.L - a) return false; r = a + b; }
        else if (op == '-') { if (a <= b) return false; r = a - b; }
        else if (op == '*') { if (b && a > p.L / b) return false; r = a * b; }
        else if (op == '/') { if (!b || a % b) return false; r = a / b; }
        else return false;
        if (r < 1 || r > p.L) return false;
        reg[d] = r; def[d] = true; need.erase(r);
    }
    return need.empty();
}

// ------------------------------------------------------------------ exhaustive invariant check (host, after detach)
static std::string checkChain(const Chain& C) {
    char buf[256];
#define FAIL(...) do { snprintf(buf, sizeof buf, __VA_ARGS__); return std::string(buf); } while (0)
    int nal = C.nal; std::vector<int> isAl(NV, 0);
    for (int i = 0; i < nal; i++) { int x = C.al[i]; if (x >= NONE) FAIL("bad slot"); if (!(C.flag[x] & F_ALIVE)) FAIL("dense not alive %d", x);
        if (C.apos[x] != i) FAIL("apos"); if (C.av[i] != C.val[x]) FAIL("av"); u64 inv, lim; Eng::mkDv(C.av[i], inv, lim); if (inv != C.ainv[i] || lim != C.alim[i]) FAIL("dv"); isAl[x]++; }
    for (int x = 0; x < NV; x++) if (((C.flag[x] & F_ALIVE) != 0) != (isAl[x] == 1)) FAIL("alive flag %d", x);
    if (C.nfree + nal != NV - 1) FAIL("nfree %d nal %d", C.nfree, nal);
    { std::vector<int> f(NV, 0); for (int i = 0; i < C.nfree; i++) { int x = C.freeS[i]; if (isAl[x] || f[x]++) FAIL("free stack"); } }
    // hash
    { int nk = 0; for (int i = 0; i < HV; i++) if (C.hk[i]) { nk++; int x = C.hs[i]; if (!isAl[x] || C.val[x] != C.hk[i]) FAIL("hash entry"); } if (nk != nal) FAIL("hash count");
      std::vector<int> bc(BLW * 32, 0); for (int i = 0; i < nal; i++) bc[(Eng::hsh(C.av[i]) >> 40) & 4095]++;
      for (int b = 0; b < BLW * 32; b++) { if (bc[b] != C.bcnt[b]) FAIL("bcnt"); if (((C.bloom[b >> 5] >> (b & 31)) & 1) != (bc[b] > 0)) FAIL("bloom"); } }
    std::unordered_map<u64, int> slot; for (int i = 0; i < nal; i++) slot[C.av[i]] = C.al[i];
    // triples: all a+b=c (a<=b) and a*b=c (1<a<=b) among V
    std::set<std::array<int, 4>> want, have;
    for (int i = 0; i < nal; i++) for (int j = i; j < nal; j++) { u64 a = C.av[i], b = C.av[j]; if (a > b) std::swap(a, b);
        int sa = slot[a], sb = slot[b];
        if (a <= C.L - b) { auto it = slot.find(a + b); if (it != slot.end()) want.insert({sa, sb, it->second, 0}); }
        if (a > 1 && (unsigned __int128)a * b <= C.L) { auto it = slot.find(a * b); if (it != slot.end()) want.insert({sa, sb, it->second, 1}); } }
    for (int t = 0; t < C.nT; t++) { u32 tv = C.tr[t]; int a = tv & 255, b = (tv >> 8) & 255, c = (tv >> 16) & 255, ty = tv >> 24;
        if (!isAl[a] || !isAl[b] || !isAl[c]) FAIL("dead triple member");
        u64 va = C.val[a], vb = C.val[b], vc = C.val[c];
        if (ty == 0 ? va + vb != vc : va * vb != vc) FAIL("bad triple %llu %llu %llu %d", va, vb, vc, ty);
        if (va > vb) std::swap(a, b);
        if (!have.insert({a, b, c, ty}).second) FAIL("dup triple"); }
    if (want != have) FAIL("triple set differs: want %zu have %zu", want.size(), have.size());
    // deg
    { std::vector<int> dg(NV, 0); for (auto& t : have) { if (t[0] != t[1]) { dg[t[0]]++; dg[t[1]]++; } dg[t[2]]++; }
      for (int i = 0; i < nal; i++) { int x = C.al[i]; int d = (C.degw[x >> 1] >> ((x & 1) << 4)) & 0xffff; if (d != dg[x]) FAIL("deg %d: %d vs %d", x, d, dg[x]); } }
    // supports: valid derivation, acyclic
    auto derives = [&](int x, int p, int q) {   // x = p op q, or x = p inv q, with the triple rules (factors > 1)
        unsigned __int128 v = C.val[x], a = C.val[p], b = C.val[q];
        if (a + b == v || (a > b && a - b == v) || (b > a && b - a == v)) return true;
        if (a > 1 && b > 1 && a * b == v) return true;
        if (b > 1 && v > 1 && v * b == a) return true;
        if (a > 1 && v > 1 && v * a == b) return true;
        return false; };
    std::vector<int> st(NV, 0);
    std::function<bool(int)> dfs = [&](int x) -> bool { if (st[x] == 2) return true; if (st[x] == 1) return false; st[x] = 1;
        if (!(C.flag[x] & (F_START | F_ONE))) { int p = C.sup[x] & 255, q = C.sup[x] >> 8; if (!dfs(p) || !dfs(q)) return false; } st[x] = 2; return true; };
    for (int i = 0; i < nal; i++) { int x = C.al[i]; if (C.flag[x] & (F_START | F_ONE)) continue;
        if (C.sup[x] == 0xFFFF) FAIL("no support %d", x);
        int p = C.sup[x] & 255, q = C.sup[x] >> 8; if (!isAl[p] || !isAl[q]) FAIL("dead support partner");
        if (!derives(x, p, q)) FAIL("support does not derive %llu from %llu %llu", C.val[x], C.val[p], C.val[q]);
        if (!dfs(x)) FAIL("support cycle"); }
    for (int k = 0; k < C.nTgt; k++) if (!slot.count(C.tgtV[k])) FAIL("target missing");
    // pair table
    { std::unordered_map<u64, int> cnt; auto f = [&](u64 v) { cnt[v]++; };
      for (int i = 0; i < nal; i++) { u64 w = C.av[i];
          for (int j = 0; j <= i; j++) { u64 y = C.av[j];
              if (y <= C.L - w) f(w + y);
              if ((unsigned __int128)y * w <= C.L) f(w * y);
              if (w > y) { f(w - y); if (w % y == 0) f(w / y); } else if (y > w) { f(y - w); if (y % w == 0) f(y / w); } }
          if (!(w & 1)) f(w >> 1); u64 r = Eng::isqrt(w); if (r * r == w && r > 1) f(r); }
      u32 PT = 1u << C.pbits; std::unordered_set<u64> inl;
      for (int k = 0; k < std::min(C.ncl, C.clcap); k++) inl.insert(C.cl[k]);
      size_t used = 0;
      for (u32 i = 0; i < PT; i++) if (C.pk[i]) { used++; u64 v = C.pk[i]; int c = C.pc[i] & CNTM; auto it = cnt.find(v); int w = it == cnt.end() ? 0 : it->second;
          if (c != w) FAIL("pair count %llu: %d vs %d", v, c, w);
          if (c >= 2 && !(C.pc[i] & INL)) FAIL("count>=2 not in list");
          if ((C.pc[i] & INL) && !inl.count(v)) FAIL("INL but not in list"); }
      if ((int)used != C.used) FAIL("used %d vs %zu", C.used, used);
      for (auto& kv : cnt) { u32 i = (u32)(Eng::hsh(kv.first) >> (64 - C.pbits)); while (C.pk[i] && C.pk[i] != kv.first) i = (i + 1) & (PT - 1); if (C.pk[i] != kv.first) FAIL("missing pair key"); } }
    if (C.err) FAIL("err %d", C.err);
    return "";
#undef FAIL
}
}  // namespace gwh
