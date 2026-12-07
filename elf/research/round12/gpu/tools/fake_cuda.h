// fake_cuda.h - lets g++ syntax-check the CUDA (WW = 32) code path of gw.h / gw_kern.cu without a CUDA toolkit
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
struct FakeDim { unsigned x, y, z; };
extern FakeDim threadIdx, blockIdx, blockDim;
unsigned __ballot_sync(unsigned, int); int __any_sync(unsigned, int); int __popc(unsigned);
int __shfl_xor_sync(unsigned, int, int); int __shfl_up_sync(unsigned, int, int); int __shfl_sync(unsigned, int, int);
unsigned long long __umul64hi(unsigned long long, unsigned long long); int __ffsll(long long); int __ffs(int); int __clzll(long long);
int atomicAdd(int*, int); unsigned atomicAdd(unsigned*, unsigned); unsigned atomicOr(unsigned*, unsigned); unsigned atomicAnd(unsigned*, unsigned);
unsigned long long atomicCAS(unsigned long long*, unsigned long long, unsigned long long); int atomicExch(int*, int);
unsigned long long __ldcg(const unsigned long long*); unsigned __ldcg(const unsigned*); int __ldcg(const int*);
void __syncwarp();
