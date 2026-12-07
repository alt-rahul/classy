// gw_kern.cu - device kernels of the GPU walk (one chain per warp); compiled with NVRTC/nvcc to PTX/cubin.
#include "gw.h"
using namespace gw;
#ifndef WPB
#define WPB 4
#endif
#ifndef MINB
#define MINB 1
#endif
struct WarpMem { Scr s; u32 bloom[BLW]; u32 degw[NV / 2]; u16 sup[NV]; u8 flag[NV]; };

extern "C" __global__ void __launch_bounds__(WPB * 32, MINB) kRun(Chain* ch, int n, long long iters, long long durNs) {
    __shared__ WarpMem wm[WPB];
    int w = threadIdx.x >> 5; int c = blockIdx.x * WPB + w;
    if (c >= n) return;
    long long deadline = durNs > 0 ? Eng::nowNs() + durNs : 0;
    Eng E;
    WarpMem& m = wm[w];
#ifdef HOTGLOBAL
    E.attach(ch + c, &m.s, ch[c].bloom, ch[c].degw, ch[c].sup, ch[c].flag);
#else
    E.attach(ch + c, &m.s, m.bloom, m.degw, m.sup, m.flag);
#endif
    E.runSlice(iters, deadline);
    E.detach();
}

extern "C" __global__ void kInfo(long long* out) {
    out[0] = sizeof(Chain); out[1] = (long long)&((Chain*)0)->rep; out[2] = (long long)&((Chain*)0)->pk; out[3] = sizeof(Scr);
    out[4] = (long long)&((Chain*)0)->rbc; out[5] = sizeof(WarpMem); out[6] = WPB;
}
