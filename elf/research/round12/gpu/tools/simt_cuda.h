// simt_cuda.h - a functional SIMT emulation of the CUDA warp intrinsics used by gw.h, for testing the WW = 32 code
// path on a CPU: each lane is a std::thread with its own registers (its own Eng object), shared memory is shared,
// and every warp collective (ballot / any / shfl / syncwarp) is a barrier across the 32 lane threads, so divergent
// collective sequences deadlock (caught by a watchdog) and multi-lane ranking / compaction logic runs for real.
// Memory ordering is stronger than on a GPU (barriers are full fences). Include before gw.h; compile with -pthread.
#pragma once
#define __CUDACC__ 1
#define FAKECUDA 1
#define __host__
#define __device__
#define __global__
#define __shared__
#define __forceinline__ inline
#define __launch_bounds__(...)
#include <stddef.h>
#include <math.h>
#include <atomic>
#include <sched.h>
#include <chrono>
#include <cstdio>
#include <cstdlib>
struct FakeDim { unsigned x, y, z; };
extern thread_local FakeDim threadIdx;
namespace simt {
struct Warp {   // reusable spinning barrier (sched_yield) + exchange slots for 32 lane threads
    std::atomic<int> arrived{0}; std::atomic<unsigned long long> gen{0};
    unsigned long long slot[32]; unsigned long long calls = 0;
    unsigned long long lcnt[32]; void* lsite[32];   // per lane: collectives passed, last call site (debug builds)
    void barrier(void* site = 0) {
        { int l = threadIdx.x & 31; lcnt[l]++; lsite[l] = site; }
        unsigned long long g = gen.load(std::memory_order_acquire);
        if (arrived.fetch_add(1, std::memory_order_acq_rel) + 1 == 32) { arrived.store(0, std::memory_order_relaxed); calls++; gen.fetch_add(1, std::memory_order_acq_rel); return; }
        auto t0 = std::chrono::steady_clock::now(); long spins = 0;
        while (gen.load(std::memory_order_acquire) == g) {
            sched_yield();
            if (++spins % 100000 == 0 && std::chrono::steady_clock::now() - t0 > std::chrono::seconds(60)) {
                static std::atomic<int> once{0};
                if (once.fetch_add(1) == 0) { fprintf(stderr, "SIMT STALL > 60 s at a collective; lane: count site\n");
                    for (int i = 0; i < 32; i++) fprintf(stderr, "  %d: %llu %p\n", i, lcnt[i], lsite[i]);
                    fflush(stderr); }
                t0 = std::chrono::steady_clock::now();
                if (once.load() > 64 * 10) { fprintf(stderr, "SIMT DEADLOCK\n"); std::_Exit(3); }
            }
        }
    }
    unsigned long long exch(int lane, unsigned long long v, int src, void* site) { slot[lane] = v; barrier(site); unsigned long long r = slot[src]; barrier(site); return r; }
};
extern thread_local Warp* W;
}
#define SITE __builtin_return_address(0)
__attribute__((noinline)) inline unsigned __ballot_sync(unsigned, int p) {
    int l = threadIdx.x & 31; simt::W->slot[l] = p ? 1 : 0; simt::W->barrier(SITE);
    unsigned m = 0; for (int i = 0; i < 32; i++) if (simt::W->slot[i]) m |= 1u << i; simt::W->barrier(SITE); return m; }
inline int __any_sync(unsigned mask, int p) { return __ballot_sync(mask, p) != 0; }
inline int __popc(unsigned x) { return __builtin_popcount(x); }
__attribute__((noinline)) inline int __shfl_xor_sync(unsigned, int v, int o) { int l = threadIdx.x & 31; return (int)simt::W->exch(l, (unsigned)v, l ^ o, SITE); }
__attribute__((noinline)) inline int __shfl_up_sync(unsigned, int v, int o) { int l = threadIdx.x & 31; int r = (int)simt::W->exch(l, (unsigned)v, l >= o ? l - o : l, SITE); return l >= o ? r : v; }
__attribute__((noinline)) inline int __shfl_sync(unsigned, int v, int src) { int l = threadIdx.x & 31; return (int)simt::W->exch(l, (unsigned)v, src & 31, SITE); }
__attribute__((noinline)) inline void __syncwarp() { simt::W->barrier(SITE); }
inline unsigned long long __umul64hi(unsigned long long a, unsigned long long b) { return (unsigned long long)(((unsigned __int128)a * b) >> 64); }
inline int __ffsll(long long x) { return __builtin_ffsll(x); }
inline int __ffs(int x) { return __builtin_ffs(x); }
inline int __clzll(long long x) { return x ? __builtin_clzll((unsigned long long)x) : 64; }
inline int atomicAdd(int* p, int v) { return __atomic_fetch_add(p, v, __ATOMIC_SEQ_CST); }
inline unsigned atomicAdd(unsigned* p, unsigned v) { return __atomic_fetch_add(p, v, __ATOMIC_SEQ_CST); }
inline unsigned atomicOr(unsigned* p, unsigned v) { return __atomic_fetch_or(p, v, __ATOMIC_SEQ_CST); }
inline unsigned atomicAnd(unsigned* p, unsigned v) { return __atomic_fetch_and(p, v, __ATOMIC_SEQ_CST); }
inline unsigned long long atomicCAS(unsigned long long* p, unsigned long long c, unsigned long long v) { __atomic_compare_exchange_n(p, &c, v, false, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST); return c; }
inline int atomicExch(int* p, int v) { return __atomic_exchange_n(p, v, __ATOMIC_SEQ_CST); }
inline unsigned long long __ldcg(const unsigned long long* p) { return __atomic_load_n(p, __ATOMIC_SEQ_CST); }
inline unsigned __ldcg(const unsigned* p) { return __atomic_load_n(p, __ATOMIC_SEQ_CST); }
inline int __ldcg(const int* p) { return __atomic_load_n(p, __ATOMIC_SEQ_CST); }
