// d2oracle.hpp - CPU port of the depth-2 rebuild oracle of nagendraadisesha's "GPU D2 Lateral Rebuild" notebook
// (gpu_d2_triwalk.cu, Apache-2.0; we re-implemented the search on the CPU, same hit kinds and the same reconstruction).
// K = values derivable without X and the removed values Rm. S1 = {a op b : a, b in K} \ K. D2 = {u op k : u in S1, k in K}.
// M = K u S1 u D2 (the notebook keeps M in a 512 MB GPU Bloom filter; here a sorted array, a small blocked Bloom filter and
// an exact binary search, so there are no false positives). Hit kinds, exactly as the GPU kernels:
//   0  X = A*B +- R     A, B in K u S1 (A near X/B, +-3 positions), R in M
//   1  X = d1 +- d2     d1 in D2, d2 in M                                     (5 ops)
//   2  X = d1 * d2      d1 in D2, d2 in M                                     (5 ops)
//   3  X = d1*k +- R    d1 in D2, k in K next to X/d1, R in M                 (6 ops, only when lim >= 5)
//   4  G = d1 +- d2     G = |k - X| for the 12 smallest gaps among the 16 K values around X; d1 in D2, d2 in M (6 ops, lim >= 5)
// The GPU stops collecting after 4096 hits in kernel order; we keep a uniform reservoir sample of `cap` hits instead.
#pragma once
static inline u64 mix64(u64 x) { x ^= x >> 30; x *= 0xbf58476d1ce4e5b9ULL; x ^= x >> 27; x *= 0x94d049bb133111ebULL; return x ^ (x >> 31); }
struct FlatSet64 {
    vector<u64> tab; u64 mask = 0;
    void init(size_t want) { size_t sz = 256; while (sz < want * 2 + 64) sz <<= 1; tab.assign(sz, 0ULL); mask = sz - 1; }
    inline bool insert(u64 k) { if (!k) return false; size_t p = mix64(k) & mask; while (true) { u64 c = tab[p]; if (!c) { tab[p] = k; return true; } if (c == k) return false; p = (p + 1) & mask; } }
    inline bool has(u64 k) const { if (!k) return false; size_t p = mix64(k) & mask; while (true) { u64 c = tab[p]; if (!c) return false; if (c == k) return true; p = (p + 1) & mask; } }
};
struct D2Hit { int kind, sidx; u64 a, b, r; };
struct D2Oracle {
    u64 L = 0; vector<u64> K, s1, all, Dv, Du, Mu; FlatSet64 kset, s1set;
    vector<u64> bl; int blBits = 0; vector<size_t> bcnt, bpos; ll rawD2 = 0;
    double tBuild = 0, tProbe = 0, tB[6] = {0, 0, 0, 0, 0, 0}; ll nBuild = 0;
    static inline u64 bmask(u64 h) { return (1ULL << (h & 63)) | (1ULL << ((h >> 6) & 63)) | (1ULL << ((h >> 12) & 63)); }
    inline bool inK(u64 v) const { return kset.has(v); }
    inline bool inAll(u64 v) const { return kset.has(v) || s1set.has(v); }
    inline bool inM(u64 v) const {
        u64 h = mix64(v); u64 m = bmask(h); if ((bl[h >> (64 - blBits)] & m) != m) return false;
        return binary_search(Mu.begin(), Mu.end(), v);
    }
    void build(const vector<u64>& Kin, u64 lim) {
        double t0 = now(); nBuild++;
        L = lim; K = Kin; sort(K.begin(), K.end()); K.erase(unique(K.begin(), K.end()), K.end());
        kset.init(K.size() + 16); for (u64 v : K) kset.insert(v);
        size_t est = K.size() * K.size() * 2 + 128; s1set.init(est); s1.clear(); s1.reserve(est);
        auto push = [&](u64 v) { if (v < 1ULL || v > L || kset.has(v)) return; if (s1set.insert(v)) s1.push_back(v); };
        if (!K.empty()) push(1ULL);
        for (size_t i = 0; i < K.size(); i++) {
            u64 a = K[i], la = (a > 1ULL) ? (L / a) : 0ULL;
            for (size_t j = i; j < K.size(); j++) {
                u64 b = K[j];
                if (b <= L - a) push(a + b);
                if (b > a) { push(b - a); if (a > 1ULL && (b % a) == 0ULL) push(b / a); }
                if (a > 1ULL && b > 1ULL && b <= la) push(a * b);
            }
        }
        sort(s1.begin(), s1.end()); double tt1 = now(); tB[0] += tt1 - t0;
        all.clear(); all.reserve(K.size() + s1.size()); merge(K.begin(), K.end(), s1.begin(), s1.end(), back_inserter(all));
        // D2 = S1 op K, as k_d2_bloom
        // D2 = S1 op K, as k_d2_bloom; sorted without materialising the raw list: count per value-range bucket (floating-point-like
        // key: exponent and 6 mantissa bits, monotone in v), enumerate again into the buckets, sort + dedup each bucket in cache
        auto enumD2 = [&](auto&& emit) { for (u64 u : s1) for (u64 k : K) {
            if (k <= L - u) emit(u + k);
            if (u > k) { emit(u - k); if (k > 1ULL && (u % k) == 0ULL) emit(u / k); }
            else if (k > u) { emit(k - u); if (u > 1ULL && (k % u) == 0ULL) emit(k / u); }
            if (u > 1ULL && k > 1ULL && k <= L / u) emit(u * k); } };
        auto bkey = [](u64 v) -> uint32_t { if (v < 64) return (uint32_t)v; int m = 63 - __builtin_clzll(v); return 64 + (uint32_t)(m - 6) * 64 + (uint32_t)((v >> (m - 6)) & 63); };
        const int NBK = 64 + 58 * 64; bcnt.assign(NBK + 1, 0);
        enumD2([&](u64 v) { bcnt[bkey(v) + 1]++; });
        for (int i = 0; i < NBK; i++) bcnt[i + 1] += bcnt[i];
        size_t nraw = bcnt[NBK]; if (Dv.size() < nraw) Dv.resize(nraw);
        bpos.assign(bcnt.begin(), bcnt.end() - 1);
        double tt2 = now(); tB[1] += tt2 - tt1;
        enumD2([&](u64 v) { Dv[bpos[bkey(v)]++] = v; });
        Du.resize(nraw); size_t nu = 0;
        for (int b = 0; b < NBK; b++) { size_t lo = bcnt[b], hi = bcnt[b + 1]; if (lo == hi) continue;
            sort(Dv.begin() + lo, Dv.begin() + hi); u64 last = 0; for (size_t i = lo; i < hi; i++) if (Dv[i] != last) { last = Dv[i]; Du[nu++] = last; } }
        Du.resize(nu); rawD2 += nraw;
        double tt3 = now(); tB[2] += tt3 - tt2;
        Mu.clear(); Mu.reserve(Du.size() + all.size()); merge(Du.begin(), Du.end(), all.begin(), all.end(), back_inserter(Mu)); Mu.erase(unique(Mu.begin(), Mu.end()), Mu.end());
        double tt4 = now(); tB[3] += tt4 - tt3; blBits = 10; while (((size_t)1 << blBits) * 4 < Mu.size()) blBits++;   // ~16 bits per key, 3 bits per key in one word
        bl.assign((size_t)1 << blBits, 0); for (u64 v : Mu) { u64 h = mix64(v); bl[h >> (64 - blBits)] |= bmask(h); }
        tB[4] += now() - tt4; tBuild += now() - t0;
    }
    u64 findD2(u64 X) const {   // some u in S1 with X = u op k, k in K (the notebook's S1Index::findD2, same order)
        if (X < 1ULL || X > L) return 0ULL;
        for (u64 k : K) {
            if (X > k && s1set.has(X - k)) return X - k;
            if (k > X && s1set.has(k - X)) return k - X;
            if (X <= L - k && s1set.has(X + k)) return X + k;
            if (k > 1ULL) {
                if ((X % k) == 0ULL && s1set.has(X / k)) return X / k;
                if (k > X && (k % X) == 0ULL && s1set.has(k / X)) return k / X;
                if (X <= L / k && s1set.has(X * k)) return X * k;
            }
        }
        return 0ULL;
    }
    // all hits for X; reservoir sample of at most cap in `hits`; returns the number found (per kind in nk[5])
    ll query(u64 X, const vector<u64>& shifts, bool do6op, size_t cap, Rng& R, vector<D2Hit>& hits, ll* nk = nullptr) {
        double t0 = now(); hits.clear(); ll tot = 0; ll kc[5] = {0, 0, 0, 0, 0};
        auto push = [&](int kind, int sidx, u64 a, u64 b, u64 r) { tot++; kc[kind]++; D2Hit h{kind, sidx, a, b, r};
            if (hits.size() < cap) hits.push_back(h); else { u64 j = R(tot); if (j < cap) hits[j] = h; } };
        size_t nA = all.size(), nD = Du.size(), nM = Mu.size();
        // kind 0: A*B +- R
        for (size_t bi = 0; bi < nA; bi++) { u64 B = all[bi]; if (B < 2ULL || B > X) continue;
            size_t c = lower_bound(all.begin(), all.end(), X / B) - all.begin();
            for (int d = -3; d <= 3; d++) { ll ix = (ll)c + d; if (ix < 0 || ix >= (ll)nA) continue;
                u64 A = all[ix]; if (A < 2ULL || A > L / B) continue; u64 P = A * B;
                if (P == X) { push(0, 0, A, B, 0ULL); continue; }
                u64 Rr = P > X ? P - X : X - P; if (Rr != X && inM(Rr)) push(0, 0, A, B, Rr); } }
        // kinds 1 and 4: G = d1 + d2 (d1 <= d2) and G = d1 - d2, two monotone pointers into Mu
        int nG = do6op ? (int)min(shifts.size(), (size_t)16) : 0;
        for (int gi = -1; gi < nG; gi++) { u64 G = gi < 0 ? X : shifts[gi]; int kind = gi < 0 ? 1 : 4, sidx = gi < 0 ? 0 : gi;
            if (nD == 0) break;
            // sums: d1 ascending with 2*d1 <= G, d2 = G - d1 descending
            { size_t j = upper_bound(Mu.begin(), Mu.end(), G - min(Du[0], G)) - Mu.begin();
              for (size_t i = 0; i < nD; i++) { u64 d1 = Du[i]; if (d1 > G - d1 || d1 >= G) break; u64 d2 = G - d1;
                  while (j > 0 && Mu[j - 1] > d2) j--; if (j > 0 && Mu[j - 1] == d2) push(kind, sidx, d1, d2, 0ULL); } }
            // differences: d1 > G ascending, d2 = d1 - G ascending
            { size_t i0 = upper_bound(Du.begin(), Du.end(), G) - Du.begin(); if (i0 < nD) {
                size_t j = lower_bound(Mu.begin(), Mu.end(), Du[i0] - G) - Mu.begin();
                for (size_t i = i0; i < nD; i++) { u64 d2 = Du[i] - G; while (j < nM && Mu[j] < d2) j++; if (j == nM) break; if (Mu[j] == d2) push(kind, sidx, Du[i], d2, 1ULL); } } }
        }
        // kind 2: d1 * d2 = X, d1 <= d2
        for (size_t i = 0; i < nD; i++) { u64 d1 = Du[i]; if (d1 < 2ULL) continue; if (d1 > X / d1) break;
            if (X % d1 == 0ULL) { u64 d2 = X / d1; if (d2 >= d1 && inM(d2)) push(2, 0, d1, d2, 0ULL); } }
        // kind 3: d1 * k +- R, k in K next to X / d1 (lower_bound - 1 and lower_bound, as the GPU kernel)
        if (do6op && !K.empty()) { size_t nK = K.size(), lo = nK;
            for (size_t i = 0; i < nD; i++) { u64 d1 = Du[i]; if (d1 < 2ULL) continue; if (d1 > X) break;
                u64 q = X / d1; while (lo > 0 && K[lo - 1] >= q) lo--;   // q descends as d1 ascends
                for (int d = -1; d <= 0; d++) { ll ix = (ll)lo + d; if (ix < 0 || ix >= (ll)nK) continue;
                    u64 kv = K[ix]; if (kv < 2ULL || kv > L / d1) continue; u64 P = d1 * kv;
                    if (P == X) { push(3, 0, d1, kv, 0ULL); continue; }
                    u64 Rr = P > X ? P - X : X - P; if (Rr != X && inM(Rr)) push(3, 0, d1, kv, Rr); } } }
        if (nk) for (int i = 0; i < 5; i++) nk[i] += kc[i];
        tProbe += now() - t0; return tot;
    }
    // shifts as the notebook: |k - X| for the 16 K values around X's position, g >= 2, g < X, the 12 smallest
    void shiftsFor(u64 X, vector<u64>& sh) const {
        sh.clear(); auto it = lower_bound(K.begin(), K.end(), X); vector<pair<u64, u64>> nearK;
        for (int d = -8; d <= 7; d++) { ll ix = (ll)(it - K.begin()) + d;
            if (ix >= 0 && ix < (ll)K.size() && K[ix] != X) { u64 g = K[ix] > X ? K[ix] - X : X - K[ix]; if (g >= 2ULL && g < X) nearK.push_back({g, K[ix]}); } }
        sort(nearK.begin(), nearK.end()); for (size_t i = 0; i < nearK.size() && sh.size() < 12; i++) sh.push_back(nearK[i].first);
    }
    // the notebook's reconstruction of one hit into the list of values it needs (before cleaning); false if not reconstructible
    bool expand(const D2Hit& h, const vector<u64>& shifts, vector<u64>& nv) const {
        nv.clear();
        if (h.kind == 0) { u64 A = h.a, B = h.b, Rr = h.r, P = A * B;
            if (Rr == 0ULL) { nv = {A, B}; return true; }
            if (inAll(Rr)) { nv = {A, B, Rr, P}; return true; }
            u64 u = findD2(Rr); if (!u) return false; nv = {A, B, u, Rr, P}; return true; }
        if (h.kind == 1 || h.kind == 2 || h.kind == 4) { u64 d1 = h.a, d2 = h.b;
            u64 u1 = inAll(d1) ? 0ULL : findD2(d1); if (!inAll(d1) && !u1) return false;
            u64 u2 = inAll(d2) ? 0ULL : findD2(d2); if (!inAll(d2) && !u2) return false;
            if (u1) nv.push_back(u1); nv.push_back(d1); if (u2) nv.push_back(u2); nv.push_back(d2);
            if (h.kind == 4) nv.push_back(shifts[h.sidx]);
            return true; }
        { u64 d1 = h.a, kv = h.b, Rr = h.r;   // kind 3
          u64 u1 = inAll(d1) ? 0ULL : findD2(d1); if (!inAll(d1) && !u1) return false; u64 P = d1 * kv;
          if (Rr == 0ULL) { if (u1) nv.push_back(u1); nv.push_back(d1); return true; }
          u64 u2 = inAll(Rr) ? 0ULL : findD2(Rr); if (!inAll(Rr) && !u2) return false;
          if (u1) nv.push_back(u1); nv.push_back(d1); if (u2) nv.push_back(u2); nv.push_back(Rr); nv.push_back(P); return true; }
    }
};
