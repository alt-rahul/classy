// Microbenchmark of the S1(K) build (bloom bits + insertion-ordered distinct list + membership table) on K sets dumped
// from real runs (k_*.bin: int nk, u64 L, u64 X, nk u64). Reference = the engine's code; variants must give the same bloom
// bits, the same s1 list and the same membership. usage: s1bench file.bin [reps]
#include <bits/stdc++.h>
#include <x86intrin.h>
using namespace std;
typedef unsigned long long u64; typedef uint32_t u32;
static inline u64 hsh(u64 v) { return v * 0x9E3779B97F4A7C15ULL; }
struct Dv { u64 inv, lim; u64 kmask; int k; };
static inline Dv mkDv(u64 d) { Dv r; r.k = __builtin_ctzll(d); u64 o = d >> r.k, x = o; for (int i = 0; i < 5; i++) x *= 2 - o * x; r.inv = x; r.lim = ~0ULL / o; r.kmask = (1ULL << r.k) - 1; return r; }
static inline bool dvd(u64 n, const Dv& v, u64& q) { if (n & v.kmask) return false; u64 t = (n >> v.k) * v.inv; if (t > v.lim) return false; q = t; return true; }
static inline bool mulLE(u64 x, u64 a, u64 L) { return (unsigned __int128)x * a <= L; }
static const int MV = 512, BB = 21;

struct Ref {
    vector<u64> bits_; vector<uint8_t> bitsBlk; vector<u64> s1; static const int SB = 18, SBX = 19; static const size_t S1CAP = (1u << SB) * 3 / 4; int sb = 12; vector<u64> s1k; vector<uint8_t> s1Blk;
    u64 kv[MV]; Dv kd[MV]; int nk; u64 L; static const int PFD = 16; u64 rowV[4 * MV], rowH[4 * MV];
    Ref() { bits_.assign((1ULL << BB) >> 6, 0); bitsBlk.assign((1ULL << BB) >> 12, 0); s1k.assign(1 << SBX, 0); s1Blk.assign((1 << SBX) >> 6, 0); }
    inline bool bit(u64 v) const { u64 h = hsh(v) >> (64 - BB); return bits_[h >> 6] >> (h & 63) & 1; }
    inline bool s1hasH(u64 v, u64 h) const { size_t m = ((size_t)1 << sb) - 1, i = h >> (64 - sb); while (s1k[i]) { if (s1k[i] == v) return true; i = (i + 1) & m; } return false; }
    inline void s1ins(u64 v, u64 h) { size_t m = ((size_t)1 << sb) - 1, i = h >> (64 - sb); while (s1k[i]) i = (i + 1) & m; s1k[i] = v; s1Blk[i >> 6] = 1; }
    void s1clear() { for (size_t b = 0, nb = ((size_t)1 << sb) >> 6; b < nb; b++) if (s1Blk[b]) { s1Blk[b] = 0; memset(&s1k[b << 6], 0, 64 * sizeof(u64)); } }
    inline bool s1putH(u64 v, u64 h) { size_t m = ((size_t)1 << sb) - 1, i = h >> (64 - sb); while (s1k[i]) { if (s1k[i] == v) return false; i = (i + 1) & m; } if (s1.size() > S1CAP) return false;
        if ((s1.size() + 1) * 8 > ((size_t)5 << sb) && sb < SBX) { s1clear(); sb++; for (u64 x : s1) s1ins(x, hsh(x)); s1ins(v, h); return true; }
        s1k[i] = v; s1Blk[i >> 6] = 1; return true; }
    inline bool inS1K(u64 w) const { u64 h = hsh(w), hb = h >> (64 - BB); return (bits_[hb >> 6] >> (hb & 63) & 1) && s1hasH(w, h); }
    void build() {
        for (size_t b = 0; b < bitsBlk.size(); b++) if (bitsBlk[b]) { bitsBlk[b] = 0; memset(&bits_[b << 6], 0, 64 * sizeof(u64)); }
        s1clear(); s1.clear(); { int b = 12; while (b < SBX && ((size_t)1 << b) < (size_t)nk * (nk + 1) * 2) b++; sb = b; }
        auto put = [&](u64 r, u64 h) { u64 hb = h >> (64 - BB); bits_[hb >> 6] |= 1ULL << (hb & 63); bitsBlk[hb >> 12] = 1; if (s1putH(r, h)) s1.push_back(r); };
        for (int i = 0; i < nk; i++) { u64 y = kv[i]; const Dv& dy = kd[i]; int nr = 0;
            for (int j = 0; j <= i; j++) { u64 z = kv[j];
                if (z <= L - y) rowV[nr++] = y + z; if (z > 1 && y > 1 && mulLE(z, y, L)) rowV[nr++] = y * z;
                if (y > z) { rowV[nr++] = y - z; if (z > 1) { u64 q; if (dvd(y, kd[j], q)) rowV[nr++] = q; } } else if (z > y) { rowV[nr++] = z - y; if (y > 1) { u64 q; if (dvd(z, dy, q)) rowV[nr++] = q; } } }
            for (int k = 0; k < nr; k++) rowH[k] = hsh(rowV[k]);
            for (int k = 0; k < nr; k++) { if (k + PFD < nr) { u64 h = rowH[k + PFD]; __builtin_prefetch(&bits_[h >> (64 - BB + 6)], 1); __builtin_prefetch(&s1k[h >> (64 - sb)], 1); }
                put(rowV[k], rowH[k]); } }
    }
};

// variant: branch-free rows, 8-slot buckets (one cache line), raw s1 buffer, bloom and table puts prefetched
static int MODE = 0;
static int PD = 16;
struct New {
    int pfd = 16;
    u64* G = (u64*)aligned_alloc(64, 8 * (2 * MV * (MV + 1) + 64)); u64* GH = (u64*)aligned_alloc(64, 8 * (2 * MV * (MV + 1) + 64)); size_t ng = 0;
    vector<u64> bits_; vector<uint8_t> bitsBlk; static const int SBX = 19; static const size_t S1CAP = (1u << 18) * 3 / 4;
    int sb = 12; u64* tab = nullptr; vector<uint8_t> tBlk; u64* s1 = nullptr; size_t ns1 = 0;
    u64 kv[MV]; Dv kd[MV]; u64 kl[MV]; int nk; u64 L; static const int PFD = 16; u64 rowV[4 * MV + 8], rowH[4 * MV + 8];
    New() { bits_.assign((1ULL << BB) >> 6, 0); bitsBlk.assign((1ULL << BB) >> 12, 0); tab = (u64*)aligned_alloc(64, sizeof(u64) << SBX); memset(tab, 0, sizeof(u64) << SBX); tBlk.assign((1 << SBX) >> 6, 0);
        s1 = (u64*)aligned_alloc(64, sizeof(u64) * (2 * MV * (MV + 1) + 64)); }
    inline bool bit(u64 v) const { u64 h = hsh(v) >> (64 - BB); return bits_[h >> 6] >> (h & 63) & 1; }
    // bucket b = 8 slots tab[8b..8b+7]; 2^(sb-3) buckets; probe buckets b, b+1, ...
    inline unsigned eqMask(const u64* p, u64 v) const {
#if defined(__AVX512F__)
        __m512i k = _mm512_load_si512((const void*)p); return _mm512_cmpeq_epu64_mask(k, _mm512_set1_epi64(v));
#elif defined(__AVX2__)
        __m256i vv = _mm256_set1_epi64x(v); __m256i a = _mm256_load_si256((const __m256i*)p), b = _mm256_load_si256((const __m256i*)(p + 4));
        return (unsigned)_mm256_movemask_pd(_mm256_castsi256_pd(_mm256_cmpeq_epi64(a, vv))) | (unsigned)_mm256_movemask_pd(_mm256_castsi256_pd(_mm256_cmpeq_epi64(b, vv))) << 4;
#else
        unsigned m = 0; for (int i = 0; i < 8; i++) m |= (unsigned)(p[i] == v) << i; return m;
#endif
    }
    inline bool hasH(u64 v, u64 h) const { size_t mb = ((size_t)1 << (sb - 3)) - 1, b = h >> (64 - sb + 3);
        for (;;) { const u64* p = tab + (b << 3); if (eqMask(p, v)) return true; if (eqMask(p, 0)) return false; b = (b + 1) & mb; } }
    inline bool ins(u64 v, u64 h) {   // true if new
        size_t mb = ((size_t)1 << (sb - 3)) - 1, b = h >> (64 - sb + 3);
        for (;;) { u64* p = tab + (b << 3); if (eqMask(p, v)) return false; unsigned e = eqMask(p, 0);
            if (e) { p[__builtin_ctz(e)] = v; tBlk[b >> 3] = 1; return true; } b = (b + 1) & mb; } }
    inline void insNew(u64 v, u64 h) { size_t mb = ((size_t)1 << (sb - 3)) - 1, b = h >> (64 - sb + 3);
        for (;;) { u64* p = tab + (b << 3); unsigned e = eqMask(p, 0); if (e) { p[__builtin_ctz(e)] = v; tBlk[b >> 3] = 1; return; } b = (b + 1) & mb; } }
    void tclear() { for (size_t b = 0, nb = ((size_t)1 << sb) >> 6; b < nb; b++) if (tBlk[b]) { tBlk[b] = 0; memset(tab + (b << 6), 0, 64 * sizeof(u64)); } }
    inline bool inS1K(u64 w) const { u64 h = hsh(w), hb = h >> (64 - BB); return (bits_[hb >> 6] >> (hb & 63) & 1) && (MODE == 4 ? hasHH(h) : MODE == 5 ? hasC(w, h) : hasH(w, h)); }
    // MODE 5: bucket fill counts (no table clearing; a value whose bloom bit was clear is new, so it is appended unread)
    uint8_t* cnt = (uint8_t*)calloc(1 << (SBX - 3), 1);
    inline bool hasC(u64 v, u64 h) const { size_t mb = ((size_t)1 << (sb - 3)) - 1, b = h >> (64 - sb + 3);
        for (;;) { unsigned c = cnt[b]; if (eqMask(tab + (b << 3), v) & ((1u << c) - 1)) return true; if (c < 8) return false; b = (b + 1) & mb; } }
    inline void appC(u64 v, u64 h) { size_t mb = ((size_t)1 << (sb - 3)) - 1, b = h >> (64 - sb + 3); while (cnt[b] == 8) b = (b + 1) & mb; tab[(b << 3) + cnt[b]++] = v; }
    inline bool putC(u64 v, u64 h) { size_t mb = ((size_t)1 << (sb - 3)) - 1, b = h >> (64 - sb + 3);
        for (;;) { unsigned c = cnt[b]; if (eqMask(tab + (b << 3), v) & ((1u << c) - 1)) return false; if (c < 8) { tab[(b << 3) + c] = v; cnt[b] = c + 1; return true; } b = (b + 1) & mb; } }
    void build5() {
        for (size_t b = 0; b < bitsBlk.size(); b++) if (bitsBlk[b]) { bitsBlk[b] = 0; memset(&bits_[b << 6], 0, 64 * sizeof(u64)); }
        ns1 = 0; { int b = 12; while (b < SBX && ((size_t)1 << b) < (size_t)nk * (nk + 1) * 2) b++; sb = b; } memset(cnt, 0, (size_t)1 << (sb - 3));
        for (int j = 0; j < nk; j++) kl[j] = L / kv[j];
        size_t growAt = ((size_t)5 << sb) / 8;
        for (int i = 0; i < nk; i++) { u64 y = kv[i]; int nr = 0; const u64 Ly = L - y; const bool y1 = y > 1;
            for (int j = 0; j <= i; j++) { u64 z = kv[j];
                rowV[nr] = y + z; nr += z <= Ly;
                rowV[nr] = y * z; nr += (z > 1) & y1 & (y <= kl[j]);
                bool gt = y > z; u64 big = gt ? y : z, sm = gt ? z : y; const Dv& d = gt ? kd[j] : kd[i];
                rowV[nr] = big - sm; nr += y != z;
                u64 t = (big >> d.k) * d.inv; rowV[nr] = t; nr += (y != z) & (sm > 1) & ((big & d.kmask) == 0) & (t <= d.lim); }
            for (int k = 0; k < nr; k++) rowH[k] = hsh(rowV[k]);
            for (int k = 0; k < nr; k++) { if (k + pfd < nr) { u64 h = rowH[k + pfd]; __builtin_prefetch(&bits_[h >> (64 - BB + 6)], 1); __builtin_prefetch(tab + ((h >> (64 - sb + 3)) << 3), 1); }
                u64 v = rowV[k], h = rowH[k], hb = h >> (64 - BB); u64 wd = bits_[hb >> 6], m = 1ULL << (hb & 63); bits_[hb >> 6] = wd | m; bitsBlk[hb >> 12] = 1;
                if (ns1 > S1CAP) { continue; }
                if (!(wd & m)) appC(v, h); else if (!putC(v, h)) continue;
                s1[ns1++] = v;
                if (ns1 > growAt && sb < SBX) { sb++; memset(cnt, 0, (size_t)1 << (sb - 3)); growAt = ((size_t)5 << sb) / 8; for (size_t q = 0; q < ns1; q++) appC(s1[q], hsh(s1[q])); } } }
    }
    u32* PI = (u32*)aligned_alloc(64, 4 * (2 * MV * (MV + 1) + 64)); u64* PHs = (u64*)aligned_alloc(64, 8 * (2 * MV * (MV + 1) + 64)); u64 fb[(2 * MV * (MV + 1) + 64) / 64 + 1];
    inline bool hasHH(u64 h) const { size_t mb = ((size_t)1 << (sb - 3)) - 1, b = h >> (64 - sb + 3);
        for (;;) { const u64* p = tab + (b << 3); if (eqMask(p, h)) return true; if (eqMask(p, 0)) return false; b = (b + 1) & mb; } }
    void buildPart() {
        for (size_t k = 0; k < ng; k++) GH[k] = hsh(G[k]);
        { int b = 12; while (b < SBX && ((size_t)1 << b) < 2 * ng) b++; sb = b; }
        const int PB = 6, NP = 1 << PB; u32 cnt[NP + 1] = {0};
        for (size_t k = 0; k < ng; k++) cnt[GH[k] >> (64 - PB)]++;
        u32 off[NP]; { u32 s = 0; for (int p = 0; p < NP; p++) { off[p] = s; s += cnt[p]; cnt[p] = off[p]; } cnt[NP] = s; }
        for (size_t k = 0; k < ng; k++) { u64 h = GH[k]; u32 p = h >> (64 - PB); u32 o = off[p]++; PHs[o] = h; PI[o] = k; }
        memset(fb, 0, ((ng >> 6) + 1) * 8);
        size_t mb = ((size_t)1 << (sb - 3)) - 1;
        for (int p = 0; p < NP; p++) for (u32 o = cnt[p], e = cnt[p + 1]; o < e; o++) { u64 h = PHs[o], hb = h >> (64 - BB);
            bits_[hb >> 6] |= 1ULL << (hb & 63); bitsBlk[hb >> 12] = 1;
            size_t b = h >> (64 - sb + 3);
            for (;;) { u64* q = tab + (b << 3); if (eqMask(q, h)) break; unsigned em = eqMask(q, 0); if (em) { q[__builtin_ctz(em)] = h; tBlk[b >> 3] = 1; u32 k = PI[o]; fb[k >> 6] |= 1ULL << (k & 63); break; } b = (b + 1) & mb; } }
        ns1 = 0; for (size_t k = 0; k < ng; k++) { s1[ns1] = G[k]; ns1 += fb[k >> 6] >> (k & 63) & 1; }
        ng = 0;
    }
    void build() {
        if (MODE == 5) { build5(); return; }
        for (size_t b = 0; b < bitsBlk.size(); b++) if (bitsBlk[b]) { bitsBlk[b] = 0; memset(&bits_[b << 6], 0, 64 * sizeof(u64)); }
        tclear(); ns1 = 0; { int b = 12; while (b < SBX && ((size_t)1 << b) < (size_t)nk * (nk + 1) * 2) b++; sb = b; }
        for (int j = 0; j < nk; j++) kl[j] = L / kv[j];
        size_t growAt = ((size_t)5 << sb) / 8;
        for (int i = 0; i < nk; i++) { u64 y = kv[i]; int nr = 0; const u64 Ly = L - y; const bool y1 = y > 1;
            for (int j = 0; j <= i; j++) { u64 z = kv[j];
                rowV[nr] = y + z; nr += z <= Ly;
                rowV[nr] = y * z; nr += (z > 1) & y1 & (y <= kl[j]);
                bool gt = y > z; u64 big = gt ? y : z, sm = gt ? z : y; const Dv& d = gt ? kd[j] : kd[i];
                rowV[nr] = big - sm; nr += y != z;
                u64 t = (big >> d.k) * d.inv; rowV[nr] = t; nr += (y != z) & (sm > 1) & ((big & d.kmask) == 0) & (t <= d.lim); }
            if (MODE == 1) { ns1 += nr; continue; }
            if (MODE >= 3) { memcpy(G + ng, rowV, nr * 8); ng += nr; continue; }
            for (int k = 0; k < nr; k++) rowH[k] = hsh(rowV[k]);
            if (MODE == 2) { for (int k = 0; k < nr; k++) { if (k + PFD < nr) { u64 h = rowH[k + PFD]; __builtin_prefetch(&bits_[h >> (64 - BB + 6)], 1); } u64 h = rowH[k], hb = h >> (64 - BB); bits_[hb >> 6] |= 1ULL << (hb & 63); bitsBlk[hb >> 12] = 1; } continue; }
            for (int k = 0; k < nr; k++) { if (k + pfd < nr) { u64 h = rowH[k + pfd]; __builtin_prefetch(&bits_[h >> (64 - BB + 6)], 1); __builtin_prefetch(tab + ((h >> (64 - sb + 3)) << 3), 1); }
                u64 v = rowV[k], h = rowH[k], hb = h >> (64 - BB); bits_[hb >> 6] |= 1ULL << (hb & 63); bitsBlk[hb >> 12] = 1;
                if (ns1 > S1CAP) { continue; }
                if (ins(v, h)) { s1[ns1++] = v;
                    if (ns1 > growAt && sb < SBX) { tclear(); sb++; growAt = ((size_t)5 << sb) / 8; for (size_t q = 0; q < ns1; q++) insNew(s1[q], hsh(s1[q])); } } } }
        if (MODE == 4) { buildPart(); return; }
        if (MODE == 3) {
            for (size_t k = 0; k < ng; k++) GH[k] = hsh(G[k]);
            for (size_t k = 0; k < ng; k++) { if (k + PD < ng) { u64 h = GH[k + PD]; __builtin_prefetch(&bits_[h >> (64 - BB + 6)], 1); __builtin_prefetch(tab + ((h >> (64 - sb + 3)) << 3), 1); }
                u64 v = G[k], h = GH[k], hb = h >> (64 - BB); bits_[hb >> 6] |= 1ULL << (hb & 63); bitsBlk[hb >> 12] = 1;
                if (ns1 > S1CAP) { continue; }
                if (ins(v, h)) { s1[ns1++] = v;
                    if (ns1 > growAt && sb < SBX) { tclear(); sb++; growAt = ((size_t)5 << sb) / 8; for (size_t q = 0; q < ns1; q++) insNew(s1[q], hsh(s1[q])); } } }
            ng = 0;
        }
    }
};

int main(int argc, char** argv) {
    FILE* f = fopen(argv[1], "rb"); int reps = argc > 2 ? atoi(argv[2]) : 5;
    struct KS { int nk; u64 L, X; vector<u64> kv; }; vector<KS> ks;
    for (;;) { KS k; if (fread(&k.nk, 4, 1, f) != 1) break; fread(&k.L, 8, 1, f); fread(&k.X, 8, 1, f); k.kv.resize(k.nk); fread(k.kv.data(), 8, k.nk, f); ks.push_back(k); }
    MODE = argc > 3 ? atoi(argv[3]) : 0; PD = argc > 4 ? atoi(argv[4]) : 16; static Ref R; static New N; double tr = 1e30, tn = 1e30; size_t puts = 0;
    // correctness on every set
    for (auto& k : ks) {
        R.nk = N.nk = k.nk; R.L = N.L = k.L; for (int i = 0; i < k.nk; i++) { R.kv[i] = N.kv[i] = k.kv[i]; R.kd[i] = N.kd[i] = mkDv(k.kv[i]); }
        R.build(); N.build(); if (MODE && MODE != 3 && MODE != 5) { puts += R.s1.size(); continue; }
        if (R.bits_ != N.bits_) { printf("BLOOM DIFF\n"); return 1; }
        if (R.s1.size() != N.ns1 || memcmp(R.s1.data(), N.s1, N.ns1 * 8)) { printf("S1 DIFF %zu %zu\n", R.s1.size(), N.ns1); return 1; }
        for (u64 v : R.s1) if (!N.inS1K(v)) { printf("MEMBER DIFF\n"); return 1; }
        for (int t = 0; t < 20000; t++) { u64 w = R.s1[t % R.s1.size()] + 1 + t % 7; if (R.inS1K(w) != N.inS1K(w)) { printf("MEMBER DIFF2\n"); return 1; } }
        puts += R.s1.size();
    }
    for (int r = 0; r < reps; r++) {
        u64 t0 = __rdtsc(); for (auto& k : ks) { R.nk = k.nk; R.L = k.L; for (int i = 0; i < k.nk; i++) { R.kv[i] = k.kv[i]; R.kd[i] = mkDv(k.kv[i]); } R.build(); } u64 t1 = __rdtsc();
        for (auto& k : ks) { N.nk = k.nk; N.L = k.L; for (int i = 0; i < k.nk; i++) { N.kv[i] = k.kv[i]; N.kd[i] = mkDv(k.kv[i]); } N.build(); } u64 t2 = __rdtsc();
        tr = min(tr, (double)(t1 - t0)); tn = min(tn, (double)(t2 - t1));
    }
    printf("%s sets %zu distinct/set %.0f  ref %.1f cyc/val  new %.1f cyc/val  x%.2f\n", argv[1], ks.size(), (double)puts / ks.size(), tr / puts, tn / puts, tr / tn);
}
