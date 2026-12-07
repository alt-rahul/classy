// beam48.cpp - beam search over evaluation orders (fixed recipes) for the 48-register fit (regwall).
// Own code. State = set of computed nodes; the live set after a prefix depends only on that set,
// so states with the same set are merged (keeping the lower peak so far).
//
// stdin: same format as fit48.cpp (k m nreg; per node: is_target R cur + R recipes; an order line,
//        which is ignored here); only the 'cur' recipe of each node is used.
// argv: width seed [noise] [cap]
//   cap: states whose step would need more than cap registers are dropped (default 999 = off)
// stdout: "peak" then the order as node indices, one per line ("node op a b" like fit48).
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <random>
#include <unordered_map>
#include <vector>
using namespace std;

struct Rec { char op; int a, b; };
static int k, m, N, NREG;
static vector<Rec> rec;
static vector<vector<int>> readers;   // distinct reader nodes
static vector<int> nread;             // number of distinct readers

int main(int argc, char** argv) {
    int W = argc > 1 ? atoi(argv[1]) : 1000;
    uint64_t seed = argc > 2 ? strtoull(argv[2], 0, 10) : 1;
    double noise = argc > 3 ? atof(argv[3]) : 0.0;
    int cap = argc > 4 ? atoi(argv[4]) : 999;
    mt19937_64 rng(seed * 7919 + 1);
    if (!(cin >> k >> m >> NREG)) return 1;
    N = k + m;
    rec.resize(N);
    vector<vector<Rec>> alts(N);
    vector<int> is_t(N, 0);
    for (int i = k; i < N; i++) {
        int R, cur; cin >> is_t[i] >> R >> cur;
        alts[i].resize(R);
        for (int r = 0; r < R; r++) cin >> alts[i][r].op >> alts[i][r].a >> alts[i][r].b;
        rec[i] = alts[i][cur];
    }
    readers.assign(N, {});
    for (int i = k; i < N; i++) {
        readers[rec[i].a].push_back(i);
        if (rec[i].b != rec[i].a) readers[rec[i].b].push_back(i);
    }
    nread.assign(N, 0);
    for (int i = 0; i < N; i++) nread[i] = (int)readers[i].size();
    int WD = (N + 63) / 64;
    vector<uint64_t> zob(N);
    for (int i = 0; i < N; i++) zob[i] = rng();

    struct St { int live, peak; uint64_t h; int idx; };  // idx into storage
    // storage: bitset + rem counts
    vector<uint64_t> bitsA((size_t)W * WD), bitsB;
    vector<uint8_t> remA((size_t)W * N), remB;
    vector<St> cur, nxt;
    // per depth back pointers
    vector<vector<pair<int, int>>> back(m);   // (parent state idx, node)
    // initial state
    {
        St s; s.live = 0; s.peak = 0; s.h = 0; s.idx = 0;
        for (int w = 0; w < WD; w++) bitsA[w] = 0;
        for (int i = 0; i < k; i++) bitsA[i / 64] |= 1ULL << (i % 64);
        for (int i = 0; i < N; i++) remA[i] = (uint8_t)min(nread[i], 255);
        for (int i = 0; i < k; i++) if (nread[i] > 0) s.live++;
        cur.push_back(s);
    }
    struct Ch { int peak, live; double key; uint64_t h; int parent, node; };
    vector<Ch> ch;
    for (int d = 0; d < m; d++) {
        ch.clear();
        for (int si = 0; si < (int)cur.size(); si++) {
            const St& s = cur[si];
            const uint64_t* B = &bitsA[(size_t)s.idx * WD];
            const uint8_t* rem = &remA[(size_t)s.idx * N];
            for (int v = k; v < N; v++) {
                if (B[v / 64] >> (v % 64) & 1) continue;
                int a = rec[v].a, b = rec[v].b;
                if (!(B[a / 64] >> (a % 64) & 1) || !(B[b / 64] >> (b % 64) & 1)) continue;
                int dying = (rem[a] == 1) + (b != a && rem[b] == 1);
                int need = s.live - dying + 1;
                if (need > cap) continue;
                int live2 = s.live - dying + (nread[v] > 0 ? 1 : 0);
                Ch c;
                c.peak = max(s.peak, need);
                c.live = live2;
                c.key = live2 + (noise > 0 ? noise * ((rng() >> 11) * (1.0 / 9007199254740992.0)) : 0.0);
                c.h = s.h ^ zob[v];
                c.parent = si; c.node = v;
                ch.push_back(c);
            }
        }
        if (ch.empty()) { printf("FAIL %d\n", d); return 3; }
        // dedup by hash: keep the best (peak, key)
        sort(ch.begin(), ch.end(), [](const Ch& x, const Ch& y) {
            if (x.h != y.h) return x.h < y.h;
            if (x.peak != y.peak) return x.peak < y.peak;
            return x.key < y.key;
        });
        size_t u = 0;
        for (size_t i = 0; i < ch.size(); i++) if (i == 0 || ch[i].h != ch[i - 1].h) ch[u++] = ch[i];
        ch.resize(u);
        size_t keep = min((size_t)W, ch.size());
        nth_element(ch.begin(), ch.begin() + (keep - 1), ch.end(), [](const Ch& x, const Ch& y) {
            if (x.peak != y.peak) return x.peak < y.peak;
            return x.key < y.key;
        });
        ch.resize(keep);
        // materialise
        bitsB.assign(keep * WD, 0);
        remB.assign(keep * N, 0);
        nxt.clear();
        back[d].resize(keep);
        for (size_t i = 0; i < keep; i++) {
            const Ch& c = ch[i];
            const St& p = cur[c.parent];
            memcpy(&bitsB[i * WD], &bitsA[(size_t)p.idx * WD], WD * 8);
            memcpy(&remB[i * N], &remA[(size_t)p.idx * N], N);
            uint64_t* B = &bitsB[i * WD];
            uint8_t* rem = &remB[i * N];
            int v = c.node;
            B[v / 64] |= 1ULL << (v % 64);
            rem[rec[v].a]--;
            if (rec[v].b != rec[v].a) rem[rec[v].b]--;
            St s; s.live = c.live; s.peak = c.peak; s.h = c.h; s.idx = (int)i;
            nxt.push_back(s);
            back[d][i] = {c.parent, v};
        }
        swap(cur, nxt); swap(bitsA, bitsB); swap(remA, remB);
        // the state index of cur[i] is i; parents of the next layer refer to positions in cur
    }
    // best final
    int bi = 0;
    for (int i = 1; i < (int)cur.size(); i++) if (cur[i].peak < cur[bi].peak) bi = i;
    vector<int> order(m);
    int si = bi;
    for (int d = m - 1; d >= 0; d--) { order[d] = back[d][si].second; si = back[d][si].first; }
    printf("%d\n", cur[bi].peak);
    for (int v : order) printf("%d %c %d %d\n", v, rec[v].op, rec[v].a, rec[v].b);
    return 0;
}
