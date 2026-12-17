// reach: min number d<=4 of new instructions to derive tau from a pool (set level, values in [1,limit]).
// stdin: Q; then per query: limit k tau maxd, then k pool values.  stdout: one line per query: d (9 = not within maxd) and lookups.
#include <bits/stdc++.h>
using namespace std; typedef unsigned long long u64; typedef __uint128_t u128;
static u64 LIM; static vector<u64> pool; 
struct HS { vector<u64> t; u64 mask; vector<uint64_t> bm; vector<u64> keys; 
  void init(size_t n){ size_t c=1; while(c<n*3) c<<=1; t.assign(c,0); mask=c-1; if(bm.empty()) bm.assign(1<<20,0); else for(u64 x:keys){u64 hh=h(x); bm[(hh>>38)&((1<<20)-1)]=0;} keys.clear();} // 2^26-bit bitmap
  static inline u64 h(u64 x){ x^=x>>33; x*=0xff51afd7ed558ccdULL; x^=x>>33; x*=0xc4ceb9fe1a85ec53ULL; x^=x>>33; return x; }
  void ins(u64 x){ keys.push_back(x); u64 hh=h(x); bm[(hh>>38)&((1<<20)-1)] |= 1ULL<<((hh>>32)&63); u64 i=hh&mask; while(t[i]&&t[i]!=x) i=(i+1)&mask; t[i]=x; }
  inline bool has(u64 x) const { u64 hh=h(x); if(!(bm[(hh>>38)&((1<<20)-1)]>>((hh>>32)&63)&1)) return false; u64 i=hh&mask; while(t[i]){ if(t[i]==x) return true; i=(i+1)&mask;} return false; }
};
static HS P, S1; static vector<u64> S1v; static u64 nlook; static vector<array<u64,3>> path;
static inline int inv(u64 t, u64 a, u64* o){ int n=0;
  if(t>a) o[n++]=t-a; if(a>t) o[n++]=a-t; if(t+a<=LIM) o[n++]=t+a;
  if(a>1 && t%a==0) o[n++]=t/a; if(a>t && a%t==0) o[n++]=a/t; if(a>1 && (u128)t*a<=LIM) o[n++]=t*a; return n; }
static bool r1(u64 t){ u64 o[6]; for(u64 p:pool){ int n=inv(t,p,o); for(int i=0;i<n;i++){ nlook++; if(P.has(o[i])){ path.push_back({t,p,o[i]}); return true; } } } return false; }
static inline bool inS1(u64 x){ nlook++; return S1.has(x); }
static bool r2(u64 t){ u64 o[6]; for(u64 p:pool){ int n=inv(t,p,o); for(int i=0;i<n;i++) if(inS1(o[i])){ path.push_back({o[i],0,0}); path.push_back({t,p,o[i]}); return true; } }
  if(t%2==0 && inS1(t/2)){ path.push_back({t/2,0,0}); path.push_back({t,t/2,t/2}); return true; } u64 s=(u64)llround(sqrt((double)t)); if(s*s==t && inS1(s)){ path.push_back({s,0,0}); path.push_back({t,s,s}); return true; } return false; }
static bool r3(u64 t){ u64 o[6];
  for(u64 s:S1v){ int n=inv(t,s,o); for(int i=0;i<n;i++) if(inS1(o[i])){ path.push_back({s,0,0}); path.push_back({o[i],0,0}); path.push_back({t,s,o[i]}); return true; } }
  for(u64 p:pool){ int n=inv(t,p,o); for(int i=0;i<n;i++) if(r2(o[i])){ path.push_back({t,p,o[i]}); return true; } } return false; }
static bool r4(u64 t){ u64 o[6];
  for(u64 s:S1v){ int n=inv(t,s,o); for(int i=0;i<n;i++) if(r2(o[i])){ path.push_back({s,0,0}); path.push_back({t,s,o[i]}); return true; } }
  for(u64 p:pool){ int n=inv(t,p,o); for(int i=0;i<n;i++) if(r3(o[i])){ path.push_back({t,p,o[i]}); return true; } } return false; }
static bool r5(u64 t){ u64 o[6], o2[6];
  for(u64 s:S1v){ int n=inv(t,s,o); for(int i=0;i<n;i++) if(r3(o[i])) return true; }
  for(u64 s:S1v) for(u64 p:pool){ int m=inv(s,p,o2); /* x with s = x op p is not what we want; we want x = s op p */ (void)m;
      u64 xs[4]; int nx=0; if(s+p<=LIM) xs[nx++]=s+p; if(s>p) xs[nx++]=s-p; if(p>s) xs[nx++]=p-s; if(p>1&&s>1&&(u128)s*p<=LIM) xs[nx++]=s*p;
      for(int j=0;j<nx;j++){ int n=inv(t,xs[j],o); for(int i=0;i<n;i++) if(r2(o[i])) return true; } }
  for(u64 p:pool){ int n=inv(t,p,o); for(int i=0;i<n;i++) if(r4(o[i])) return true; } return false; }
int main(){ int Q; if(scanf("%d",&Q)!=1) return 1;
  while(Q--){ u64 tau; int k,maxd; scanf("%llu %d %llu %d",&LIM,&k,&tau,&maxd); pool.resize(k); for(auto&x:pool) scanf("%llu",&x);
    sort(pool.begin(),pool.end()); pool.erase(unique(pool.begin(),pool.end()),pool.end()); k=pool.size();
    P.init(k+8); for(u64 p:pool) P.ins(p);
    S1v.clear(); for(int i=0;i<k;i++) for(int j=0;j<=i;j++){ u64 a=pool[i],b=pool[j]; if(a+b<=LIM) S1v.push_back(a+b); if(a>b) S1v.push_back(a-b);
        if(b>1 && (u128)a*b<=LIM) S1v.push_back(a*b); if(b>1 && a>b && a%b==0) S1v.push_back(a/b); }
    sort(S1v.begin(),S1v.end()); S1v.erase(unique(S1v.begin(),S1v.end()),S1v.end());
    S1.init(S1v.size()+8); for(u64 s:S1v) S1.ins(s);
    nlook=0; int d=9; path.clear();
    if(P.has(tau)) d=0; else if(r1(tau)) d=1; else if(maxd>=2&&r2(tau)) d=2; else if(maxd>=3&&r3(tau)) d=3; else if(maxd>=4&&r4(tau)) d=4; else if(maxd>=5&&r5(tau)) d=5;
    printf("%d %d %zu %llu",d,k,S1v.size(),nlook); for(auto&e:path) printf(" %llu:%llu:%llu",e[0],e[1],e[2]); printf("\n"); fflush(stdout); }
}
