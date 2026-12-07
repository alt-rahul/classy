// Sort benchmark for the deep step: the values <= X of S1(K) from dumped K sets (k_*.bin). usage: sortbench file.bin [reps]
#include <bits/stdc++.h>
#include <x86intrin.h>
using namespace std;
typedef unsigned long long u64; typedef uint32_t u32;

static void radix11(u64* v, size_t n) {
    if (n < 64) { sort(v, v + n); return; }
    static vector<u64> tmp; if (tmp.size() < n) tmp.resize(n); u64 orv = 0; for (size_t i = 0; i < n; i++) orv |= v[i];
    int bits = 64 - __builtin_clzll(orv | 1); u64* src = v; u64* dst = tmp.data(); int passes = 0;
    for (int sh = 0; sh < bits; sh += 11) { uint32_t cnt[2048] = {0};
        for (size_t i = 0; i < n; i++) cnt[(src[i] >> sh) & 2047]++;
        uint32_t sum = 0; for (int d = 0; d < 2048; d++) { uint32_t c = cnt[d]; cnt[d] = sum; sum += c; }
        for (size_t i = 0; i < n; i++) dst[cnt[(src[i] >> sh) & 2047]++] = src[i];
        swap(src, dst); passes++; }
    if (passes & 1) memcpy(v, tmp.data(), n * sizeof(u64));
}
// LSD radix with digit width W, all histograms in one pass, passes with a constant digit skipped
template <int W> static void radixW(u64* v, size_t n) {
    if (n < 64) { sort(v, v + n); return; }
    const int NB = 1 << W; static vector<u64> tmp; if (tmp.size() < n) tmp.resize(n); u64 orv = 0; for (size_t i = 0; i < n; i++) orv |= v[i];
    int bits = 64 - __builtin_clzll(orv | 1); int np = (bits + W - 1) / W;
    static u32 cnt[8][1 << W]; memset(cnt, 0, sizeof(u32) * np * NB);
    for (size_t i = 0; i < n; i++) { u64 x = v[i]; for (int p = 0; p < np; p++) cnt[p][(x >> (p * W)) & (NB - 1)]++; }
    u64* src = v; u64* dst = tmp.data(); int passes = 0;
    for (int p = 0; p < np; p++) { u32* c = cnt[p]; bool skip = false; for (int d = 0; d < NB; d++) if (c[d] == n) { skip = true; break; } if (skip) continue;
        u32 sum = 0; for (int d = 0; d < NB; d++) { u32 t = c[d]; c[d] = sum; sum += t; }
        int sh = p * W; for (size_t i = 0; i < n; i++) { u64 x = src[i]; dst[c[(x >> sh) & (NB - 1)]++] = x; }
        swap(src, dst); passes++; }
    if (passes & 1) memcpy(v, tmp.data(), n * sizeof(u64));
}
// log-scale buckets: key = bit length (6 bits) and the next B bits under the leading one; then insertion sort per bucket
template <int B> static void logBucket(u64* v, size_t n) {
    if (n < 64) { sort(v, v + n); return; }
    const int NBK = 64 << B; static vector<u64> tmp; if (tmp.size() < n) tmp.resize(n); static u32 cnt[(64 << B) + 1];
    memset(cnt, 0, sizeof(cnt));
    auto key = [](u64 x) -> u32 { int bl = 64 - __builtin_clzll(x | 1); u32 sub = bl > B ? (u32)(x >> (bl - 1 - B)) & ((1u << B) - 1) : (u32)(x << (B + 1 - bl)) & ((1u << B) - 1); return (u32)bl << B | sub; };
    for (size_t i = 0; i < n; i++) cnt[key(v[i])]++;
    u32 s = 0; for (int d = 0; d < NBK; d++) { u32 t = cnt[d]; cnt[d] = s; s += t; } cnt[NBK] = s;
    static vector<u32> st; st.assign(cnt, cnt + NBK + 1);
    for (size_t i = 0; i < n; i++) { u64 x = v[i]; tmp[cnt[key(x)]++] = x; }
    for (int d = 0; d < NBK; d++) { u32 a = st[d], e = st[d + 1]; if (e - a > 1) { if (e - a <= 24) { for (u32 i = a + 1; i < e; i++) { u64 x = tmp[i]; u32 j = i; while (j > a && tmp[j - 1] > x) { tmp[j] = tmp[j - 1]; j--; } tmp[j] = x; } } else sort(tmp.begin() + a, tmp.begin() + e); } }
    memcpy(v, tmp.data(), n * sizeof(u64));
}

// radix8 with 4 interleaved histogram copies (breaks the increment dependency chains of skewed digits)
static void radix8s(u64* v, size_t n) {
    if (n < 64) { sort(v, v + n); return; }
    static vector<u64> tmp; if (tmp.size() < n) tmp.resize(n); u64 orv = 0; for (size_t i = 0; i < n; i++) orv |= v[i];
    int np = (64 - __builtin_clzll(orv | 1) + 7) / 8; static u32 cnt[4][8][256]; memset(cnt, 0, sizeof(cnt));
    size_t i = 0;
    for (; i + 4 <= n; i += 4) { u64 a = v[i], b = v[i + 1], c = v[i + 2], d = v[i + 3];
        for (int p = 0; p < np; p++) { int sh = 8 * p; cnt[0][p][(a >> sh) & 255]++; cnt[1][p][(b >> sh) & 255]++; cnt[2][p][(c >> sh) & 255]++; cnt[3][p][(d >> sh) & 255]++; } }
    for (; i < n; i++) { u64 a = v[i]; for (int p = 0; p < np; p++) cnt[0][p][(a >> (8 * p)) & 255]++; }
    u64* src = v; u64* dst = tmp.data(); int passes = 0;
    for (int p = 0; p < np; p++) { u32 c[256]; bool one = false; for (int d = 0; d < 256; d++) { c[d] = cnt[0][p][d] + cnt[1][p][d] + cnt[2][p][d] + cnt[3][p][d]; if (c[d] == n) one = true; } if (one) continue;
        u32 sum = 0; for (int d = 0; d < 256; d++) { u32 t = c[d]; c[d] = sum; sum += t; }
        int sh = 8 * p; for (size_t k = 0; k < n; k++) { u64 x = src[k]; dst[c[(x >> sh) & 255]++] = x; }
        swap(src, dst); passes++; }
    if (passes & 1) memcpy(v, tmp.data(), n * sizeof(u64));
}
// MSD on the top 8 bits under the bit length of the max, then radix8s / insertion sort inside each bucket
static void msd8(u64* v, size_t n) {
    if (n < 64) { sort(v, v + n); return; }
    static vector<u64> tmp; if (tmp.size() < n) tmp.resize(n); u64 orv = 0; for (size_t i = 0; i < n; i++) orv |= v[i];
    int bl = 64 - __builtin_clzll(orv | 1); int sh = bl > 11 ? bl - 11 : 0; u32 c[2049] = {0};
    for (size_t i = 0; i < n; i++) c[v[i] >> sh]++;
    u32 s = 0; for (int d = 0; d < 2048; d++) { u32 t = c[d]; c[d] = s; s += t; } c[2048] = s; u32 st[2049]; memcpy(st, c, sizeof(st));
    for (size_t i = 0; i < n; i++) { u64 x = v[i]; tmp[c[x >> sh]++] = x; }
    memcpy(v, tmp.data(), n * 8);
    for (int d = 0; d < 2048; d++) { u32 a = st[d], e = st[d + 1]; if (e - a < 2) continue; if (e - a <= 32) { for (u32 i = a + 1; i < e; i++) { u64 x = v[i]; u32 j = i; while (j > a && v[j - 1] > x) { v[j] = v[j - 1]; j--; } v[j] = x; } } else radix8s(v + a, e - a); }
}
int main(int argc, char** argv) {
    FILE* f = fopen(argv[1], "rb"); int reps = argc > 2 ? atoi(argv[2]) : 5;
    vector<vector<u64>> sets; size_t tot = 0, totall = 0;
    for (;;) { int nk; u64 L, X; if (fread(&nk, 4, 1, f) != 1) break; if (fread(&L, 8, 1, f) != 1 || fread(&X, 8, 1, f) != 1) break; vector<u64> kv(nk); if (fread(kv.data(), 8, nk, f) != (size_t)nk) break;
        unordered_set<u64> seen; vector<u64> lo; size_t all = 0;
        for (int i = 0; i < nk; i++) for (int j = 0; j <= i; j++) { u64 y = kv[i], z = kv[j]; u64 c[4]; int m = 0;
            if (z <= L - y) c[m++] = y + z; if (z > 1 && y > 1 && (unsigned __int128)z * y <= L) c[m++] = y * z;
            if (y > z) { c[m++] = y - z; if (z > 1 && y % z == 0) c[m++] = y / z; } else if (z > y) { c[m++] = z - y; if (y > 1 && z % y == 0) c[m++] = z / y; }
            for (int k = 0; k < m; k++) if (seen.insert(c[k]).second) { all++; if (c[k] <= X) lo.push_back(c[k]); } }
        for (u64 v : kv) if (!seen.count(v)) { all++; if (v <= X) lo.push_back(v); }
        tot += lo.size(); totall += all; sets.push_back(lo); }
    printf("%s: %zu sets, avg lo %.0f of %.0f\n", argv[1], sets.size(), (double)tot / sets.size(), (double)totall / sets.size());
    vector<u64> w;
    auto bench = [&](const char* nm, void (*fn)(u64*, size_t)) { double best = 1e30;
        for (int r = 0; r < reps; r++) { u64 t = 0; for (auto& s : sets) { w = s; u64 t0 = __rdtsc(); fn(w.data(), w.size()); t += __rdtsc() - t0;
                if (r == 0) { vector<u64> c = s; sort(c.begin(), c.end()); if (c != w) { printf("%s WRONG\n", nm); exit(1); } } } best = min(best, (double)t); }
        printf("  %-10s %.1f cyc/elem\n", nm, best / tot); };
    bench("radix11", radix11); bench("radix8", radixW<8>); bench("radix8s", radix8s); bench("msd8", msd8); bench("radix11b", radixW<11>); bench("radix8", radixW<8>); bench("radix8s", radix8s); bench("msd8", msd8);
}
