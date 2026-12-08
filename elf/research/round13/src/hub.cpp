// hub.cpp (round 13) - exact "deep hub" exchange scan on one program (value set + derivations).
// A candidate move = a NEW value h (the hub), derived from the kept pool with d new values (d <= maxd, chains and
// one tree join), plus chains of j-1 new values (j <= 2) from h to 1 or 2 existing values ("roots") that get a
// new derivation.  adds = d + sum(j-1); removed = X(roots) = values that die when the roots no longer need their
// old derivations.  Win if adds < removed.  Registers are ignored (checked later by land.py / validate.py).
// Input (stdin): LIM / ns s1..sns / n lines "v op a b" (program order, operands by value) / nt t1..tnt
// Own code. Build: g++ -O2 -march=native -std=c++17 -o ../bin/hub hub.cpp
#include <bits/stdc++.h>
#include <sys/resource.h>
using namespace std;
typedef unsigned long long u64; typedef __uint128_t u128;
const int MAXN = 512; typedef bitset<MAXN> BS;
static double cpu(){ rusage r; getrusage(RUSAGE_SELF,&r); return r.ru_utime.tv_sec + r.ru_utime.tv_usec*1e-6; }
int ns, M; u64 LIM; vector<u64> val; vector<int> pa, pb; vector<char> opc, isT; BS desc[MAXN];
struct H { vector<u64> k; vector<uint32_t> v; u64 mask; size_t n=0;
  void init(int lg){ k.assign(1ull<<lg,0); v.assign(1ull<<lg,0); mask=(1ull<<lg)-1; n=0; }
  static inline u64 h(u64 x){ x*=0x9E3779B97F4A7C15ull; return x^(x>>31); }
  bool ins(u64 key, uint32_t x){ u64 i=h(key)&mask; while(k[i]){ if(k[i]==key) return false; i=(i+1)&mask; } k[i]=key; v[i]=x; n++; return true; }
  inline int find(u64 key) const { u64 i=h(key)&mask; while(k[i]){ if(k[i]==key) return (int)i; i=(i+1)&mask; } return -1; }
};
static const char OPC[4]={'+','-','*','/'};
struct Ctx { vector<int> pool; H P, F1; vector<pair<u64,uint32_t>> list; vector<array<uint32_t,4>> dl; }; // dl[k] = {count, d0, d1, d2}
static const BS* BAD=nullptr; // values not usable as operands (exact mode)
static inline bool okPay(uint32_t pay){ return !BAD || (!(*BAD)[pay&511] && !(*BAD)[(pay>>9)&511]); }
void buildCtx(Ctx& c){
  int n=c.pool.size(); c.P.init(11); for(int i: c.pool) c.P.ins(val[i], i);
  int lg=12; while((1ull<<lg) < (u64)n*n*3) lg++; c.F1.init(lg); c.list.clear();
  c.dl.clear(); auto add=[&](u64 x,int a,int b,int op){ if(x<1||x>LIM) return; if(c.P.find(x)>=0) return; uint32_t pay=a|(b<<9)|(op<<18); int k=c.F1.find(x);
    if(k<0){ c.F1.ins(x,(uint32_t)c.dl.size()); c.list.push_back({x,(uint32_t)c.dl.size()}); c.dl.push_back({1,pay,0,0}); } else { auto& d=c.dl[c.F1.v[k]]; if(d[0]<3){ d[++d[0]]=pay; } } };
  for(int ii=0;ii<n;ii++) for(int jj=ii;jj<n;jj++){ int i=c.pool[ii], j=c.pool[jj]; u64 a=val[i], b=val[j];
    if(a<=LIM-b) add(a+b,i,j,0);
    if(a>b) add(a-b,i,j,1); else if(b>a) add(b-a,j,i,1);
    if(a>1&&b>1&&(u128)a*b<=LIM) add(a*b,i,j,2);
    if(b>1&&a>b&&a%b==0) add(a/b,i,j,3); if(a>1&&b>a&&b%a==0) add(b/a,j,i,3);
  }
}
static inline u64 isq(u64 v){ u64 s=(u64)sqrtl((long double)v); while(s*s>v) s--; while((s+1)*(s+1)<=v) s++; return s; }
// all x with v = form(x, pool value q)
template<class F> inline void back1(u64 v, const vector<int>& pool, F&& cb){
  for(int p: pool){ if(BAD && (*BAD)[p]) continue; u64 q=val[p];
    if(v>q) cb(v-q,0,p);
    if(q<=LIM-v) cb(v+q,1,p);
    if(q>v) cb(q-v,2,p);
    if(q>1){ if(v%q==0) cb(v/q,3,p); if((u128)v*q<=LIM) cb(v*q,4,p); }
    if(v>1 && q%v==0 && q/v>1) cb(q/v,5,p);
  }
  if(!(v&1)) cb(v/2,6,-1);
  u64 s=isq(v); if(s>1 && s*s==v) cb(s,7,-1);
}
string stepStr(u64 v,int form,u64 x,int p){ u64 q = p>=0? val[p]:0; char b[200];
  switch(form){ case 0: sprintf(b,"%llu + %llu %llu",v,x,q); break; case 1: sprintf(b,"%llu - %llu %llu",v,x,q); break;
    case 2: sprintf(b,"%llu - %llu %llu",v,q,x); break; case 3: sprintf(b,"%llu * %llu %llu",v,x,q); break;
    case 4: sprintf(b,"%llu / %llu %llu",v,x,q); break; case 5: sprintf(b,"%llu / %llu %llu",v,q,x); break;
    case 6: sprintf(b,"%llu + %llu %llu",v,x,x); break; default: sprintf(b,"%llu * %llu %llu",v,x,x); }
  return b; }
string f1Str(u64 v, uint32_t pay){ char b[200]; sprintf(b,"%llu %c %llu %llu",v,OPC[(pay>>18)&3],val[pay&511],val[(pay>>9)&511]); return b; }
// tree partner forms: h = f(x,y)
static inline int partners(u64 h,u64 x,u64* y){ int n=0;
  if(h>x) y[n++]=h-x; else y[n++]=0;            // h = x + y
  if(x>h) y[n++]=x-h; else y[n++]=0;            // h = x - y
  if(x<=LIM-h) y[n++]=h+x; else y[n++]=0;       // h = y - x
  if(x>1&&h%x==0) y[n++]=h/x; else y[n++]=0;    // h = x * y
  if(h>1&&x%h==0&&x/h>1) y[n++]=x/h; else y[n++]=0; // h = x / y
  if(x>1&&(u128)h*x<=LIM) y[n++]=h*x; else y[n++]=0; // h = y / x
  return n; }
string treeStr(u64 h,int f,u64 x,u64 y){ char b[200]; const char* fm[6]={"%llu + %llu %llu","%llu - %llu %llu","%llu - %llu %llu","%llu * %llu %llu","%llu / %llu %llu","%llu / %llu %llu"};
  if(f==2||f==5) sprintf(b,fm[f],h,y,x); else sprintf(b,fm[f],h,x,y); return b; }
long long cntD[6];
static inline bool inP(const Ctx& c,u64 x){ int k=c.P.find(x); return k>=0 && !(BAD && (*BAD)[c.P.v[k]]); }
// returns a usable derivation payload of x in F1, or 0xffffffff
static inline uint32_t inF1(const Ctx& c,u64 x){ int k=c.F1.find(x); if(k<0) return 0xffffffffu; const auto& d=c.dl[c.F1.v[k]]; for(uint32_t i=1;i<=d[0];i++) if(okPay(d[i])) return d[i]; return 0xffffffffu; }
static inline uint32_t okList(const Ctx& c,uint32_t di){ const auto& d=c.dl[di]; for(uint32_t i=1;i<=d[0];i++) if(okPay(d[i])) return d[i]; return 0xffffffffu; }
// minimal number of new values to derive h (h not in pool), up to D (<=4). out gets "v op a b" lines.
int dcost(u64 h,int D,const Ctx& c,vector<string>* out){
  const uint32_t NO=0xffffffffu;
  if(D<1) return 99; uint32_t py=inF1(c,h); cntD[1]++;
  if(py!=NO){ if(out) out->push_back(f1Str(h,py)); return 1; }
  if(D<2) return 99; cntD[2]++;
  { int res=99; u64 bx=0; int bf=0,bp=0; uint32_t bpy=0;
    back1(h,c.pool,[&](u64 x,int f,int p){ if(res<99) return; uint32_t k=inF1(c,x); if(k!=NO){ res=2; bx=x; bf=f; bp=p; bpy=k; } });
    if(res==2){ if(out){ out->push_back(f1Str(bx,bpy)); out->push_back(stepStr(h,bf,bx,bp)); } return 2; } }
  if(D<3) return 99; cntD[3]++;
  { bool ok=false; u64 x1=0,x2=0; int f1=0,p1=0,f2=0,p2=0; uint32_t bpy=0;
    back1(h,c.pool,[&](u64 x,int f,int p){ if(ok||inP(c,x)) return;
      back1(x,c.pool,[&](u64 y,int g,int q){ if(ok) return; uint32_t k=inF1(c,y); if(k!=NO){ ok=true; x1=x; f1=f; p1=p; x2=y; f2=g; p2=q; bpy=k; } }); });
    if(ok){ if(out){ out->push_back(f1Str(x2,bpy)); out->push_back(stepStr(x1,f2,x2,p2)); out->push_back(stepStr(h,f1,x1,p1)); } return 3; }
    u64 y[6]; for(auto& e: c.list){ uint32_t pe=okList(c,e.second); if(pe==NO) continue; partners(h,e.first,y); for(int f=0;f<6;f++) if(y[f] && y[f]!=e.first){ uint32_t k=inF1(c,y[f]); if(k!=NO){
        if(out){ out->push_back(f1Str(e.first,pe)); out->push_back(f1Str(y[f],k)); out->push_back(treeStr(h,f,e.first,y[f])); } return 3; } } } }
  if(D<4) return 99; cntD[4]++;
  { u64 y[6]; for(auto& e: c.list){ uint32_t pe=okList(c,e.second); if(pe==NO) continue; partners(h,e.first,y); for(int f=0;f<6;f++) if(y[f] && !inP(c,y[f]) && y[f]!=e.first){
        bool ok=false; u64 z=0; int g=0,q=0; uint32_t bpy=0;
        back1(y[f],c.pool,[&](u64 w,int gg,int qq){ if(ok) return; uint32_t k=inF1(c,w); if(k!=NO && w!=e.first){ ok=true; z=w; g=gg; q=qq; bpy=k; } });
        if(ok){ if(out){ out->push_back(f1Str(e.first,pe)); out->push_back(f1Str(z,bpy)); out->push_back(stepStr(y[f],g,z,q)); out->push_back(treeStr(h,f,e.first,y[f])); } return 4; } } }
    int res=99; vector<string> best;
    back1(h,c.pool,[&](u64 x,int f,int p){ if(res<99||inP(c,x)) return; vector<string> o; long long s1=cntD[1],s2=cntD[2],s3=cntD[3];
      int d=dcost(x,3,c,out?&o:nullptr); cntD[1]=s1; cntD[2]=s2; cntD[3]=s3;
      if(d<=3){ res=4; if(out){ best=o; best.push_back(stepStr(h,f,x,p)); } } });
    if(res==4){ if(out) for(auto&s: best) out->push_back(s); return 4; } }
  return 99;
}
// liveness: X(R) = computed values not reachable from targets when roots' parents are not followed
BS liveOf(const BS& R){ BS seen; static int st[MAXN]; int sp=0;
  for(int i=ns;i<M;i++) if(isT[i]){ seen[i]=1; st[sp++]=i; }
  while(sp){ int v=st[--sp]; if(R[v]||v<ns) continue; int a=pa[v],b=pb[v]; if(!seen[a]){seen[a]=1; st[sp++]=a;} if(!seen[b]){seen[b]=1; st[sp++]=b;} }
  return seen; }
int Xcount(const BS& R, BS* Xs=nullptr){ BS s=liveOf(R); int c=0; for(int i=ns;i<M;i++) if(!s[i]){ c++; if(Xs) (*Xs)[i]=1; } return c; }
struct E { u64 h; u64 code; };
static inline u64 mk(int r,int j,int f1,int p1,int f2,int p2){ return (u64)r | ((u64)j<<9) | ((u64)f1<<11) | ((u64)(p1&1023)<<14) | ((u64)f2<<24) | ((u64)(p2&1023)<<27); }
static inline int cR(u64 c){ return c&511; } static inline int cJ(u64 c){ return (c>>9)&3; }
static inline int cF1(u64 c){ return (c>>11)&7; } static inline int cP1(u64 c){ int p=(c>>14)&1023; return p==1023?-1:p; }
static inline int cF2(u64 c){ return (c>>24)&7; } static inline int cP2(u64 c){ int p=(c>>27)&1023; return p==1023?-1:p; }
static inline u64 fwd(u64 x,int f,int p){ u64 q=p>=0?val[p]:0; switch(f){ case 0: return x+q; case 1: return x-q; case 2: return q-x; case 3: return x*q; case 4: return x/q; case 5: return q/x; case 6: return x+x; default: return x*x; } }
int main(int argc,char**argv){
  int maxd=3, K=8, lat=0, sd=2; long latcap=400; double tmax=600; long cap4=50; string tag="?";
  for(int i=1;i<argc;i++){ string a=argv[i]; if(a=="--maxd") maxd=atoi(argv[++i]); else if(a=="--K") K=atoi(argv[++i]); else if(a=="--time") tmax=atof(argv[++i]);
    else if(a=="--cap4") cap4=atol(argv[++i]); else if(a=="--tag") tag=argv[++i]; else if(a=="--lat") lat=atoi(argv[++i]); else if(a=="--sd") sd=atoi(argv[++i]); else if(a=="--latcap") latcap=atol(argv[++i]); }
  int n,nt; scanf("%llu",&LIM); scanf("%d",&ns); val.resize(ns); for(auto&x: val) scanf("%llu",&x);
  unordered_map<u64,int> idx; for(int i=0;i<ns;i++) idx[val[i]]=i;
  scanf("%d",&n); M=ns+n; if(M>=MAXN-1){ printf("TOOBIG\n"); return 0; }
  val.resize(M); pa.assign(M,-1); pb.assign(M,-1); opc.assign(M,0); isT.assign(M,0);
  for(int i=ns;i<M;i++){ u64 v,a,b; char op[4]; scanf("%llu %s %llu %llu",&v,op,&a,&b); val[i]=v; opc[i]=op[0]; pa[i]=idx.at(a); pb[i]=idx.at(b); idx[v]=i; }
  scanf("%d",&nt); for(int i=0;i<nt;i++){ u64 t; scanf("%llu",&t); if(idx.count(t)) isT[idx[t]]=1; }
  for(int i=M-1;i>=0;i--){ desc[i][i]=1; } for(int i=M-1;i>=ns;i--){ desc[pa[i]]|=desc[i]; desc[pb[i]]|=desc[i]; }
  // full-pool context (optimistic screening)
  Ctx full; for(int i=0;i<M;i++) full.pool.push_back(i); buildCtx(full);
  vector<int> Xs(M,0); vector<vector<unsigned char>> Xp(M, vector<unsigned char>(M,0));
  for(int i=ns;i<M;i++){ BS R; R[i]=1; Xs[i]=Xcount(R); }
  for(int i=ns;i<M;i++) for(int j=i+1;j<M;j++){ BS R; R[i]=1; R[j]=1; int x=Xcount(R); Xp[i][j]=Xp[j][i]=min(x,255); }
  unordered_map<u64,pair<signed char,signed char>> memo; // h -> (explored depth, cost)
  long long n4=0, n4x=0, skipped4=0, nlat=0;
  auto dmemo=[&](u64 h,int D)->int{ D=min(D,maxd); auto it=memo.find(h); if(it!=memo.end()){ if(it->second.second<99) return it->second.second; if(it->second.first>=D) return 99; }
    if(D>=4){ if(n4>=cap4){ skipped4++; D=3; if(it!=memo.end()&&it->second.first>=3) return 99; } else n4++; }
    int d=dcost(h,D,full,nullptr); memo[h]={(signed char)D,(signed char)d}; return d; };
  long long E_tot=0, groups=0, gateS=0, gateP=0, optS=0, optP=0, winS=0, winP=0, verif=0, verif2=0, latS=0, latP=0, rejOp=0; int bestGain=0;
  set<string> seen; bool timeout=false;
  auto verify=[&](vector<u64> codes,u64 h)->int{ // exact check with the restricted pool; returns gain (removed - adds) or -99
    BS R; for(u64 c: codes) R[cR(c)]=1; BS Xset; int X=Xcount(R,&Xset); BS bad=Xset; for(u64 c: codes) bad|=desc[cR(c)];
    int base=0; for(u64 c: codes){ base+=cJ(c)-1; int p=cP1(c); if(p>=0&&bad[p]){ rejOp++; return -99; } if(cJ(c)==2){ p=cP2(c); if(p>=0&&bad[p]){ rejOp++; return -99; } } }
    int dmax=X-base-1+lat; if(dmax<1) return -99; verif++;
    int D=min(dmax,maxd); if(D>=4){ if(n4x>=cap4){ D=3; skipped4++; } else n4x++; } if(D>=3) verif2++;
    BAD=&bad; vector<string> out; int d=dcost(h,D,full,&out); BAD=nullptr; if(d>dmax) return -99;
    for(u64 cd: codes){ int r=cR(cd); if(cJ(cd)==1) out.push_back(stepStr(val[r],cF1(cd),h,cP1(cd)));
      else { u64 x=fwd(h,cF2(cd),cP2(cd)); out.push_back(stepStr(x,cF2(cd),h,cP2(cd))); out.push_back(stepStr(val[r],cF1(cd),x,cP1(cd))); } }
    int gain=X-base-d; string s; for(auto&o: out) s+=o+";";
    if(gain<=0 && lat && nlat<latcap && seen.insert(s).second){ nlat++; printf("LAT %s gain %d roots %zu X %d adds %d hub %llu d %d | %s\n",tag.c_str(),gain,codes.size(),X,base+d,h,d,s.c_str()); }
    if(gain>0 && seen.insert(s).second) printf("WIN %s gain %d roots %zu X %d adds %d hub %llu d %d | %s\n",tag.c_str(),gain,codes.size(),X,base+d,h,d,s.c_str());
    bestGain=max(bestGain,gain); return gain; };
  vector<E> ent; vector<vector<int>> poolR(M); vector<array<int,3>> gm; vector<BS> badR(M); long long nS3=0;
  for(int r=ns;r<M;r++){ BS R; R[r]=1; BS Xset; Xcount(R,&Xset); badR[r]=Xset|desc[r]; }
  for(int r=ns;r<M;r++) for(int i=0;i<M;i++) if(!desc[r][i]) poolR[r].push_back(i);
  for(int pass=0; pass<K && !timeout; pass++){
    ent.clear();
    for(int r=ns;r<M;r++){ u64 v=val[r]; const auto& pl=poolR[r];
      back1(v,pl,[&](u64 x,int f,int p){ if(full.P.find(x)>=0) return;
        if((int)(H::h(x)>>40)%K==pass) ent.push_back({x,mk(r,1,f,p,0,0)});
        if(Xs[r]>=3 || true) back1(x,pl,[&](u64 y,int g,int q){ if(y==v||full.P.find(y)>=0) return; if((int)(H::h(y)>>40)%K==pass) ent.push_back({y,mk(r,2,f,p,g,q)}); }); }); }
    E_tot+=ent.size();
    sort(ent.begin(),ent.end(),[](const E&a,const E&b){ return a.h<b.h; });
    size_t s=0; while(s<ent.size()){ size_t e=s; while(e<ent.size()&&ent[e].h==ent[s].h) e++; groups++; u64 h=ent[s].h;
      if((groups&255)==0 && cpu()>tmax){ timeout=true; break; }
      gm.clear();
      auto droot=[&](int r,int D)->int{ D=min(D,2); for(auto& g: gm) if(g[0]==r){ if(g[2]<99) return g[2]; if(g[1]>=D) return 99; BAD=&badR[r]; int d=dcost(h,D,full,nullptr); BAD=nullptr; g[1]=D; g[2]=d; return d; }
        BAD=&badR[r]; int d=dcost(h,D,full,nullptr); BAD=nullptr; gm.push_back({r,D,d}); return d; };
      // singles (exact: bad set of a single root is badR)
      for(size_t i=s;i<e;i++){ u64 c=ent[i].code; int r=cR(c), j=cJ(c); int dmax=min(Xs[r]-j,sd); if(dmax<1) continue;
        gateS++; if(dmemo(h,dmax)>dmax) continue; int d;
        if(dmax<=2) d=droot(r,dmax); else { if(droot(r,2)<=2) d=droot(r,2); else { BAD=&badR[r]; nS3++; d=dcost(h,dmax,full,nullptr); BAD=nullptr; } }
        if(d<=dmax){ optS++; if(verify({c},h)>0) winS++; } }
      // pairs (cap group size)
      size_t e2=min(e,s+48);
      for(size_t i=s;i<e2;i++) for(size_t k=i+1;k<e2;k++){ u64 c1=ent[i].code,c2=ent[k].code; int r1=cR(c1), r2=cR(c2); if(r1==r2) continue;
        int base=cJ(c1)+cJ(c2)-2; int dmax=(int)Xp[r1][r2]-base-1+lat; if(dmax<1) continue;
        gateP++; if(dmemo(h,dmax)>dmax) continue;
        if(dmax<=2 && max(droot(r1,dmax),droot(r2,dmax))>dmax) continue;
        optP++; int g=verify({c1,c2},h); if(g>0) winP++; else if(g==0) latP++; }
      s=e; }
  }
  printf("STAT %s n %d E %lld groups %lld gateS %lld gateP %lld optS %lld optP %lld verif %lld verif2 %lld rejOp %lld winS %lld winP %lld latS %lld latP %lld d1 %lld d2 %lld d3 %lld d4 %lld skip4 %lld best %d timeout %d cpu %.1f\n",
    tag.c_str(),n,E_tot,groups,gateS,gateP,optS,optP,verif,verif2,rejOp,winS,winP,latS,latP,cntD[1],cntD[2],cntD[3],cntD[4],skipped4,bestGain,(int)timeout,cpu());
  return 0;
}
