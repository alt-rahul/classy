// vsa: value-set annealer (own engine, C++ successor of elfsearch/search.py).
// State = set V of computed values. Triples a+b=c, a*b=c inside V; any two members give the third.
// N[v] = values without which v cannot be derived (greatest fixpoint over bitsets) -> exact set of droppable values.
// Moves: add a value with >=2 relations to V at rate s, drop a droppable value at rate 1 each, reroute one value via 2 new ones.
// stdin: id limit nstart starts.. ntarget targets.. nvals vals(in order)  | argv: secs seed shi slo rbfrac best
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <ctime>
#include <vector>
#include <algorithm>
#include <string>
using namespace std;
typedef uint64_t u64; typedef unsigned __int128 u128;
static double now(){static const bool det=getenv("VSA_DET")!=0;if(det){static double c=0;return c+=2e-4;}timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return t.tv_sec+1e-9*t.tv_nsec;}
struct Rng{u64 s;u64 n(){s^=s<<13;s^=s>>7;s^=s<<17;return s;}uint32_t operator()(uint32_t k){return (uint32_t)(((u128)n()*k)>>64);}double u(){return (n()>>11)*0x1p-53;}}rng;
#ifndef WW
#define WW 5
#endif
static const int W=WW,MV=W*64;
struct BS{u64 w[W];};
static u64 L;
static inline u64 hh(u64 v){return v*0x9E3779B97F4A7C15ULL;}
struct Pairs{ // value -> number of pair relations with V; only live keys are stored
  struct E{u64 k;int c,p;};int bits=15;vector<E> t;vector<u64> cand;size_t used=0;
  void init(){t.assign(1u<<bits,E{0,0,-1});cand.clear();used=0;}
  inline size_t find(u64 v)const{size_t i=hh(v)>>(64-bits),m=(1u<<bits)-1;while(t[i].k&&t[i].k!=v)i=(i+1)&m;return i;}
  inline int count(u64 v)const{return t[find(v)].c;}
  void inc(u64 v){E&e=t[find(v)];if(!e.k){e.k=v;used++;}if(++e.c==2){e.p=cand.size();cand.push_back(v);}}
  void dec(u64 v){size_t i=find(v);E&e=t[i];if(--e.c==1){int p=e.p;u64 l=cand.back();cand.pop_back();if(l!=v){cand[p]=l;t[find(l)].p=p;}e.p=-1;}
    else if(e.c==0){used--;size_t m=(1u<<bits)-1,j=i;for(;;){j=(j+1)&m;if(!t[j].k)break;size_t h=hh(t[j].k)>>(64-bits);if(((j-h)&m)>=((j-i)&m)){t[i]=t[j];i=j;}}t[i]=E{0,0,-1};}}
  void grow(){vector<E> o;o.swap(t);bits++;t.assign(1u<<bits,E{0,0,-1});for(auto&e:o)if(e.k)t[find(e.k)]=e;}
}pt;
struct Tri{short a,b,c;bool alive;int pa,pb,pc;}; // a op b = c
static vector<Tri> T;static vector<int> freeT;static vector<int> inc_[MV];
static u64 val[MV];static bool alive_[MV],isS[MV],isT[MV];static vector<int> freeS;static int act[MV],apos[MV],na=0;static int oneS=-1,nst=0;
static u64 vk[4096];static short vv[4096];
static inline int look(u64 v){size_t i=hh(v)>>52;while(vk[i]){if(vk[i]==v)return vv[i];i=(i+1)&4095;}return -1;}
static void vput(u64 v,int s){size_t i=hh(v)>>52;while(vk[i])i=(i+1)&4095;vk[i]=v;vv[i]=s;}
static void vdel(u64 v){size_t i=hh(v)>>52;while(vk[i]!=v)i=(i+1)&4095;size_t j=i;for(;;){j=(j+1)&4095;if(!vk[j])break;size_t h=hh(vk[j])>>52;if(((j-h)&4095)>=((j-i)&4095)){vk[i]=vk[j];vv[i]=vv[j];i=j;}}vk[i]=0;}
template<class F>static inline void rels(u64 w,u64 y,F f){ // all z with a relation {w,y,z}
  if(w+y<=L)f(w+y); if(w>y)f(w-y); else if(y>w)f(y-w);
  if(w>1&&y>1){u128 p=(u128)w*y;if(p<=L)f((u64)p); if(w>y){if(w%y==0)f(w/y);}else if(y>w){if(y%w==0)f(y/w);}}
}
static double vd[MV],vi[MV]; // each stored value as a double, and its reciprocal
static inline u64 dv(u64 w,double wd,u64 y,double iy){double q=wd*iy;if(__builtin_expect(q<1125899906842624.0,1)){u64 k=(u64)(int64_t)(q+0.5);return k*y==w?k:0;}return w%y?0:w/y;}
template<class F>static inline void relv(u64 w,double wd,double wi,int s,F f){ // rels(w,val[s]) without 64-bit division; w<=2^62
  u64 y=val[s];if(w+y<=L)f(w+y);if(w>y)f(w-y);else if(y>w)f(y-w);
  if(w>1&&y>1){if(wd*vd[s]<1.0e19){u64 p=w*y;if((double)L*1.0000001>=wd*vd[s]&&p<=L)f(p);}if(w>y){u64 k=dv(w,wd,y,vi[s]);if(k)f(k);}else if(y>w){u64 k=dv(y,vd[s],w,wi);if(k)f(k);}}}
static void addTri(int a,int b,int c){int t;if(freeT.empty()){t=T.size();T.push_back({});}else{t=freeT.back();freeT.pop_back();}
  Tri&r=T[t];r.a=a;r.b=b;r.c=c;r.alive=true;r.pa=inc_[a].size();inc_[a].push_back(t);if(b!=a){r.pb=inc_[b].size();inc_[b].push_back(t);}else r.pb=-1;r.pc=inc_[c].size();inc_[c].push_back(t);}
static inline void unl(int v,int p,int t){int l=inc_[v].back();inc_[v][p]=l;inc_[v].pop_back();if(l!=t){Tri&q=T[l];if(q.a==v)q.pa=p;else if(q.b==v)q.pb=p;else q.pc=p;}}
static void delTri(int t){Tri r=T[t];unl(r.a,r.pa,t);if(r.b!=r.a)unl(r.b,T[t].pb,t);unl(r.c,T[t].pc,t);T[t].alive=false;freeT.push_back(t);}
static bool tab[MV];static vector<pair<int,long>> pend;static long evc=0;static int AGE=0;static bool noTab=false;
static void flush1(int s){tab[s]=true;u64 w=val[s];const double wd=vd[s],wi=vi[s];for(int i=0;i<na;i++)if(tab[act[i]])relv(w,wd,wi,act[i],[&](u64 z){pt.inc(z);});if(pt.used*2>pt.t.size())pt.grow();}
static void flushOld(long upto){size_t j=0;for(size_t i=0;i<pend.size();i++){if(pend[i].second<=upto)flush1(pend[i].first);else pend[j++]=pend[i];}pend.resize(j);}
static int addV(u64 w,bool st=false,bool tg=false){
  if(look(w)>=0){fprintf(stderr,"DUP\n");abort();}
  int s=freeS.back();freeS.pop_back();val[s]=w;const double wd=vd[s]=(double)(int64_t)w;vi[s]=1.0/wd;alive_[s]=true;isS[s]=st;isT[s]=tg;apos[s]=na;act[na++]=s;vput(w,s);if(st)nst++;if(w==1)oneS=s;
  for(int i=0;i<na;i++){int q=act[i];u64 y=val[q];int c;
    if(w+y<=L&&(c=look(w+y))>=0)addTri(s,q,c);
    if(w>y&&y>=w-y&&(c=look(w-y))>=0)addTri(q,c,s);
    if(w>1&&y>1){u128 p=(u128)w*y;if(p<=L&&(c=look((u64)p))>=0)addTri(s,q,c);
      if(w>y){u64 z=dv(w,wd,y,vi[q]);if(z&&y>=z&&(c=look(z))>=0)addTri(q,c,s);}}}
  tab[s]=false;if(!noTab)pend.push_back({s,evc});return s;}
static void remV(int s){u64 w=val[s];while(!inc_[s].empty())delTri(inc_[s].back());
  if(!noTab){if(tab[s]){const double wd=vd[s],wi=vi[s];for(int i=0;i<na;i++)if(tab[act[i]])relv(w,wd,wi,act[i],[&](u64 z){pt.dec(z);});}
    else for(size_t i=pend.size();i-->0;)if(pend[i].first==s){pend.erase(pend.begin()+i);break;}
    tab[s]=false;}
  int p=apos[s];na--;if(p!=na){act[p]=act[na];apos[act[p]]=p;}if(isS[s])nst--;if(oneS==s)oneS=-1;alive_[s]=false;vdel(w);freeS.push_back(s);}
static int ord[MV],no;static bool got[MV];static BS N[MV];
static int closure(int pseudo=-1){ // order of derivation; returns number derived
  memset(got,0,sizeof got);no=0;auto g=[&](int s){got[s]=true;ord[no++]=s;};
  for(int i=0;i<na;i++)if(isS[act[i]]||act[i]==pseudo||act[i]==oneS)g(act[i]);
  for(int h=0;h<no;h++){int v=ord[h];for(int t:inc_[v]){const Tri&r=T[t];bool A=got[r.a],B=got[r.b],C=got[r.c];
    if(!C){if(A&&B)g(r.c);}else if(r.a!=r.b){if(A&&!B)g(r.b);else if(B&&!A)g(r.a);}}}
  return no;}
static vector<int> R;
static void removable(int pseudo=-1){ // fills R with droppable non-target values
  closure(pseudo);BS full;memset(&full,255,sizeof full);BS z;memset(&z,0,sizeof z);
  for(int i=0;i<no;i++){int v=ord[i];N[v]=(isS[v]||v==pseudo)?z:full;if(v==oneS&&!isS[v]&&v!=pseudo){N[v]=z;N[v].w[v>>6]|=1ull<<(v&63);}}
  bool ch=true;while(ch){ch=false;for(int i=0;i<no;i++){int v=ord[i];if(isS[v]||v==pseudo||v==oneS)continue;BS acc=N[v];BS old=acc;
    for(int t:inc_[v]){const Tri&r=T[t];int p,q;if(r.c==v){p=r.a;q=r.b;}else if(r.a==r.b)continue;else if(r.a==v){p=r.c;q=r.b;}else{p=r.c;q=r.a;}
      for(int k=0;k<W;k++)acc.w[k]&=N[p].w[k]|N[q].w[k];}
    acc.w[v>>6]|=1ull<<(v&63);for(int k=0;k<W;k++)if(acc.w[k]!=old.w[k]){ch=true;break;}N[v]=acc;}}
  BS u=z;for(int i=0;i<no;i++){int v=ord[i];u64 sv=1ull<<(v&63);BS x=N[v];x.w[v>>6]&=~sv;for(int k=0;k<W;k++)u.w[k]|=x.w[k];}
  R.clear();for(int i=0;i<no;i++){int v=ord[i];if(isS[v]||isT[v]||v==pseudo)continue;if(!(u.w[v>>6]>>(v&63)&1))R.push_back(v);}}
struct VT{int a,b,c;};static VT vt[4*MV];static BS NWs;
static bool useless(u64 w){ // true iff adding w leaves every other value's necessary set (and so the droppable set) unchanged
  if(w==1)return false;int nt=0;BS nw;memset(&nw,255,sizeof nw);bool der=false;auto cut=[&](int p,int q){der=true;for(int k=0;k<W;k++)nw.w[k]&=N[p].w[k]|N[q].w[k];};
  for(int i=0;i<na;i++){int q=act[i],c;u64 y=val[q];
    if(w+y<=L&&(c=look(w+y))>=0){vt[nt++]={-1,q,c};cut(q,c);}
    if(w>y&&y>=w-y&&(c=look(w-y))>=0){vt[nt++]={q,c,-1};cut(q,c);}
    if(w>1&&y>1){u128 p=(u128)w*y;if(p<=L&&(c=look((u64)p))>=0){vt[nt++]={-1,q,c};cut(q,c);}
      if(w>y&&w%y==0){u64 z=w/y;if(y>=z&&(c=look(z))>=0){vt[nt++]={q,c,-1};cut(q,c);}}}}
  int c;static BS zz;if(2*w<=L&&(c=look(2*w))>=0)vt[nt++]={-1,-1,c};if(w>1&&(u128)w*w<=L&&(c=look(w*w))>=0)vt[nt++]={-1,-1,c};
  if(!der)return false;
  auto same=[&](int v,int o){if(isS[v]||v==oneS)return true;const u64*n=N[v].w;for(int k=0;k<W;k++){u64 x=n[k]&~(nw.w[k]|(o>=0?N[o].w[k]:0));if(k==(v>>6))x&=~(1ull<<(v&63));if(x)return false;}return true;};
  for(int i=0;i<nt;i++){auto&t=vt[i];if(t.a<0){if(!same(t.c,t.b))return false;if(t.b>=0&&!same(t.b,t.c))return false;}
    else if(t.a!=t.b){if(!same(t.a,t.b)||!same(t.b,t.a))return false;}}
  return true;}
static BS bufA[MV],bufB[MV];static BS*N0=bufA,*NV=bufB;static vector<int> R0,RV;static int lastS=-1; // snapshot valid while the newest value is still the last change
struct V3{int a,b,c;};static V3 vx[4*MV];static int nvx;
static void collectR(int s){ // R from N, s = virtual slot or -1
  BS u;memset(&u,0,sizeof u);auto go=[&](int v){u64 sv=1ull<<(v&63);for(int k=0;k<W;k++)u.w[k]|=k==(v>>6)?N[v].w[k]&~sv:N[v].w[k];};
  for(int i=0;i<na;i++)go(act[i]);if(s>=0&&!alive_[s])go(s);
  R.clear();for(int i=0;i<na;i++){int v=act[i];if(!isS[v]&&!isT[v]&&!(u.w[v>>6]>>(v&63)&1))R.push_back(v);}
  if(s>=0&&!alive_[s])R.push_back(s);}
static int virtualAdd(u64 w){ // updates N,R as if w was added; returns its slot. Undo with N0,R0
  int s=freeS.back();memcpy(NV,N,sizeof N);RV=R;nvx=0;bool one=w==1;const double wd=(double)(int64_t)w;
  for(int i=0;i<na;i++){int q=act[i],c;u64 y=val[q];
    if(w+y<=L&&(c=look(w+y))>=0)vx[nvx++]={s,q,c};
    if(w>y&&y>=w-y&&(c=look(w-y))>=0)vx[nvx++]={q,c,s};
    if(w>1&&y>1){u128 p=(u128)w*y;if(p<=L&&(c=look((u64)p))>=0)vx[nvx++]={s,q,c};
      if(w>y&&y>=w/4294967296.0){u64 z=dv(w,wd,y,vi[q]);if(z&&y>=z&&(c=look(z))>=0)vx[nvx++]={q,c,s};}}}
  int c;if(2*w<=L&&(c=look(2*w))>=0)vx[nvx++]={s,s,c};if(w>1&&(u128)w*w<=L&&(c=look(w*w))>=0)vx[nvx++]={s,s,c};
  memset(&N[s],one?0:255,sizeof(BS));N[s].w[s>>6]|=1ull<<(s&63);
  static int q[1<<16];int qh=0,qt=0;static bool inq[MV];
  auto cut=[&](int m,int p,int o){if(isS[m]&&m!=s)return;if(m==oneS||(m==s&&one))return;BS&n=N[m];u64 ch=0;for(int k=0;k<W;k++){u64 x=N[p].w[k]|N[o].w[k];if(k==(m>>6))x|=1ull<<(m&63);u64 y=n.w[k]&x;ch|=y^n.w[k];n.w[k]=y;}
    if(ch&&!inq[m]){inq[m]=true;q[qt++&65535]=m;}};
  auto tri=[&](int a,int b,int c){cut(c,a,b);if(a!=b){cut(a,c,b);cut(b,c,a);}};
  for(int i=0;i<nvx;i++)if(vx[i].c==s)cut(s,vx[i].a,vx[i].b);
  for(int i=0;i<nvx;i++)if(vx[i].c!=s&&vx[i].a!=vx[i].b)cut(s,vx[i].b,vx[i].c);
  inq[s]=true;q[qt++]=s;
  while(qh!=qt){int v=q[qh++&65535];inq[v]=false;if(v!=s)for(int t:inc_[v])tri(T[t].a,T[t].b,T[t].c);
    for(int i=0;i<nvx;i++){V3&x=vx[i];if(v==s||x.a==v||x.b==v||x.c==v)tri(x.a,x.b,x.c);}}
  alive_[s]=false;isS[s]=isT[s]=false;collectR(s);return s;}
static inline void undoVirtual(){memcpy(N,NV,sizeof N);R=RV;}
static string id;static int best;static int emitted=0;static long nskip=0,nadd=0,nrem=0,nrb=0,nrbk=0,nrbh=0,nrba=0;
static double curS=0,curF=0;static int refc=0,ecnt=0;static double lastE=0;
static void check(){int c=na-nst;if(c>best||c>=refc)return;if(c==best){if(ecnt>=25||now()-lastE<0.3)return;}else ecnt=0;best=c;ecnt++;lastE=now();
  printf("W %s %d at s %.2f frac %.3f\n",id.c_str(),c,curS,curF);closure();printf("V %s %d",id.c_str(),c);for(int i=0;i<no;i++)if(!isS[ord[i]])printf(" %llu",(unsigned long long)val[ord[i]]);printf("\n");fflush(stdout);}
static int sBest=1<<30;static vector<u64> sVals; // shortest shrunk set of the second half of the run (stage result for population runs)
static int bBest=1<<30,bCnt=0;static vector<u64> bVals; // shortest shrunk set of the whole run, one of the equally short ones at random
static long nshr=0;static double trS=0;static long trN=0;static int trM=1<<30;static int shrMin=1<<30;
static void shrink(){ // drop everything droppable on the current state in random order, record, then restore exactly
  static BS NS[MV];static bool tb[MV];memcpy(tb,tab,sizeof tab);noTab=true;memcpy(NS,N,sizeof N);vector<int> RS=R;vector<u64> gone;nshr++;
  while(!R.empty()){int u=R[rng(R.size())];gone.push_back(val[u]);remV(u);removable();}
  shrMin=min(shrMin,na-nst);if(na-nst<=bBest){if(na-nst<bBest)bCnt=0;bBest=na-nst;if(rng(++bCnt)==0){bVals.clear();for(int i=0;i<na;i++)if(!isS[act[i]])bVals.push_back(val[act[i]]);}}trS+=na-nst;trN++;trM=min(trM,na-nst);if(curF>=.5&&na-nst<sBest){sBest=na-nst;sVals.clear();for(int i=0;i<na;i++)if(!isS[act[i]])sVals.push_back(val[act[i]]);}check();
  for(size_t i=gone.size();i-->0;)addV(gone[i]);memcpy(N,NS,sizeof N);R=RS;memcpy(tab,tb,sizeof tab);noTab=false;} // slots are reused last-in first-out, so N and R stay valid
struct Hit{u64 v[7];int n;};static long hk[8];
// ---- near-miss products: x = P +- r with P = A*B, A and B pair results (or P = w op v), r small and cheap to build.
// The idea of searching products of two pair results by closeness follows fleongg's published notes; this code is our own.
static vector<u64> SL;static vector<u64> BF(1<<14);static int slAge=1<<30,NM=300;static long nnm=0;static double mulT=1; // SL = sorted pair results (may be a few moves old), BF = bit filter of SL
static vector<u64> SLh;static vector<int> SLb; // hash of SL, and first index of every bucket (exponent + 8 mantissa bits)
static inline int bkey(u64 v){double d=(double)(int64_t)v;u64 b;memcpy(&b,&d,8);return (int)((b>>44)-(1023ull<<8));}
static inline size_t slb(u64 v){if(!v)return 0;int k=bkey(v);size_t i=SLb[k],e=SLb[k+1];while(e-i>16){size_t m=(i+e)/2;if(SL[m]<v)i=m+1;else e=m;}while(i<e&&SL[i]<v)i++;return i;} // first index with SL >= v
static inline u64 bh(u64 h){const u64 w=BF[h>>50];return w>>(h>>44&63)&w>>(h>>38&63)&1;} // two bits of one word: few false alarms, one memory access
static inline bool bf(u64 v){return bh(hh(v));}
static void buildSL(){static vector<u64> raw;static vector<int> pos;raw.clear();for(auto&e:pt.t)if(e.k)raw.push_back(e.k);const size_t n=raw.size(),B=(64<<8)+2;SLb.assign(B,0);
  for(u64 v:raw)SLb[bkey(v)+1]++;for(size_t i=1;i<B;i++)SLb[i]+=SLb[i-1];pos.assign(SLb.begin(),SLb.end());SL.resize(n);for(u64 v:raw)SL[pos[bkey(v)]++]=v;
  for(size_t q=0;q+1<B;q++){int l=SLb[q],h=SLb[q+1];if(h-l<2)continue;if(h-l>24){sort(SL.begin()+l,SL.begin()+h);continue;}for(int i=l+1;i<h;i++){u64 x=SL[i];int j=i;while(j>l&&SL[j-1]>x){SL[j]=SL[j-1];j--;}SL[j]=x;}}
  SLh.resize(n);fill(BF.begin(),BF.end(),0);for(size_t i=0;i<n;i++){u64 h=SLh[i]=hh(SL[i]);BF[h>>50]|=1ull<<(h>>44&63)|1ull<<(h>>38&63);}slAge=0;}
static int kn;static u64 kv[MV+8],kh[MV+8];static double kd[MV+8],ki[MV+8]; // current values sorted, with hash, double and reciprocal
static void loadK(){static pair<u64,int> o[MV];for(int i=0;i<na;i++)o[i]={val[act[i]],act[i]};sort(o,o+na);kn=na;for(int i=0;i<na;i++){int s=o[i].second;kv[i]=val[s];kh[i]=hh(val[s]);kd[i]=vd[s];ki[i]=vi[s];}for(int i=na;i<na+8;i++){kv[i]=~0ull;kh[i]=0;kd[i]=0;ki[i]=0;}}
static inline bool inP(u64 v){return v&&v<=L&&bf(v)&&pt.count(v)>0;}
static u64 viaTwo(u64 r,u64 x){ // a pair result w with r = w op v for some v in V (loadK must be current)
  const double rd=(double)(int64_t)r,ri=1.0/rd;const u64 hr=hh(r),Lr=L/r;const int bl=(kn+3)/4,o=rng(bl);u64 g=0;auto t=[&](u64 w){if(!g&&w&&w<=L&&w!=r&&w!=x&&inP(w))g=w;};
  for(int q=0;q<bl;q++){const int i=(q+o<bl?q+o:q+o-bl)*4;int m=0;for(int l=0;l<4;l++){const u64 h=kh[i+l],v=kv[i+l];m|=(int)(bh(hr+h)|bh(v>r?h-hr:hr-h))<<l;}
    while(m){int j=i+__builtin_ctz(m);m&=m-1;if(j>=kn)break;u64 v=kv[j];t(r+v);t(v>r?v-r:r-v);}
    for(int l=0;l<4;l++){const u64 v=kv[i+l];if(v<=Lr&&v>1&&r>1&&bh(hr*v))t(r*v);const double z=v<r?rd*ki[i+l]:kd[i+l]*ri;if(fabs(z-(double)(int64_t)(z+0.5))<=z*1e-15&&i+l<kn&&v>1&&r>1&&v!=r){u64 k=v<r?dv(r,rd,v,ki[i+l]):dv(v,kd[i+l],r,ri);if(k&&bf(k))t(k);}}
    if(g)return g;}
  return 0;}
struct NC{u64 r,p,a,b;};
static int O_R1=getenv("VSA_R1")?atoi(getenv("VSA_R1")):1,O_H=getenv("VSA_H")?atoi(getenv("VSA_H")):50,O_MIN=getenv("VSA_MIN")?atoi(getenv("VSA_MIN")):1,O_Y=getenv("VSA_Y")?atoi(getenv("VSA_Y")):100;
static void viaMid(u64 x,int k,vector<Hit>&out){ // x = y op v, or x = y*w +- v, where the new middle value y = P +- r lies next to a pair result P
  size_t ns=SL.size();static vector<pair<u64,u64>> ys;ys.clear();for(int i=0;i<na;i++){u64 v=val[act[i]];rels(x,v,[&](u64 y){if(y!=x&&y>1)ys.push_back({y,0});});
    if(k>=4)for(int g=0;g<2;g++){u64 z=g?(x<=L-v?x+v:0):(x>v?x-v:v-x);if(z<4||z==x||look(z)>=0)continue;const double zd=(double)(int64_t)z;for(int j=0;j<na;j++){u64 w=val[act[j]],y;if(w>1&&w<z&&(y=dv(z,zd,w,vi[act[j]]))){if(y>1&&y!=x)ys.push_back({y,z});}}}}
  static vector<NC> far;far.clear();static vector<u64> fz;for(auto&q:ys){u64 y=q.first,z=q.second;if(look(y)>=0)continue;int c0=1+(z!=0);size_t j=slb(y);
    auto one=[&](u64 P){if(P==y||P==x||!P)return;u64 r=P>y?P-y:y-P;bool pk=look(P)>=0,rk=look(r)>=0;if(r==x)return;
      if(rk||bf(r)){if(!pk&&!inP(P))return;if(!rk&&!inP(r))return;Hit h{{},0};if(!pk)h.v[h.n++]=P;if(!rk&&r!=P)h.v[h.n++]=r;h.v[h.n++]=y;if(z)h.v[h.n++]=z;if(h.n<=k)out.push_back(h);}
      else if(c0+!pk+2<=k)far.push_back({r,P,y,z});};
    if(j<ns)one(SL[j]);if(j+1<ns)one(SL[j+1]);if(j>0)one(SL[j-1]);if(j>1)one(SL[j-2]);}
  if(far.size()>(size_t)NM/2){nth_element(far.begin(),far.begin()+NM/2,far.end(),[](const NC&p,const NC&q){return p.r<q.r;});far.resize(NM/2);}
  for(auto&c:far){bool pk=look(c.p)>=0;if(!pk&&!inP(c.p))continue;u64 w=viaTwo(c.r,x);if(!w)continue;Hit h{{},0};if(!pk)h.v[h.n++]=c.p;if(look(w)<0&&w!=c.p)h.v[h.n++]=w;h.v[h.n++]=c.r;h.v[h.n++]=c.a;if(c.b)h.v[h.n++]=c.b;if(h.n<=k)out.push_back(h);}}
static void nearMiss(u64 x,int k,vector<Hit>&out){ // rebuilds of x with at most k new values
  if(slAge++>=16)buildSL();size_t ns=SL.size();if(ns<64)return;nnm++;static vector<NC> nc;
  auto finish=[&](const NC&z){Hit h{{},0};auto put=[&](u64 v){if(look(v)>=0)return;for(int i=0;i<h.n;i++)if(h.v[i]==v)return;h.v[h.n++]=v;};
    if(z.a){if(look(z.a)<0&&!inP(z.a))return;put(z.a);}if(z.b){if(look(z.b)<0&&!inP(z.b))return;put(z.b);}if(z.r==0){if(h.n<=k)out.push_back(h);return;}
    put(z.p);if(h.n>k)return;if(look(z.r)>=0||z.r==z.a||z.r==z.b){out.push_back(h);return;}
    if(h.n+1>k)return;if(inP(z.r)){put(z.r);out.push_back(h);return;}
    bool f=false;for(u64 o:{z.a,z.b})if(o)rels(z.r,o,[&](u64 w){if(w!=x&&(look(w)>=0||w==z.a||w==z.b))f=true;});if(f){put(z.r);out.push_back(h);return;}
    if(h.n+2>k)return;u64 w=viaTwo(z.r,x);if(w){put(w);put(z.r);if(h.n<=k)out.push_back(h);}};
  auto run=[&](size_t M){if(nc.size()>M){nth_element(nc.begin(),nc.begin()+M,nc.end(),[](const NC&p,const NC&q){return p.r<q.r;});nc.resize(M);}for(auto&z:nc)finish(z);nc.clear();};
  auto add=[&](u64 p,u64 a,u64 b){if(p&&p<=L&&p!=x)nc.push_back({p>x?p-x:x-p,p,a,b});};auto lb=[&](u64 v){return slb(v);};
  nc.clear();if(k>=2){size_t j=lb(x);int g=0;for(size_t q=j;q<ns&&q<j+64&&g<16;q++)if(SL[q]!=x&&inP(SL[q])){nc.push_back({SL[q]-x,SL[q],SL[q],0});g++;}g=0;for(size_t q=j,t=0;q-->0&&t<64&&g<16;t++)if(inP(SL[q])){nc.push_back({x-SL[q],SL[q],SL[q],0});g++;}run(40);}
  if(k>=2){for(int i=0;i<na;i++){u64 v=val[act[i]];
      auto two=[&](u64 c,int m,auto f){size_t j=lb(c);int g=0;for(size_t q=j;q<ns&&q<j+8&&g<m;q++)if(SL[q]!=x&&inP(SL[q])){f(SL[q]);g++;}g=0;for(size_t q=j,t=0;q-->0&&t<8&&g<m;t++)if(SL[q]!=x&&inP(SL[q])){f(SL[q]);g++;}};
      if(x>v)two(x-v,1,[&](u64 w){add(w+v,w,0);});two(x+v,1,[&](u64 w){if(w>v)add(w-v,w,0);});if(v>1&&x/v>=2)two(x/v,2,[&](u64 w){if(w<=L/v)add(w*v,w,0);});}
    run(NM);}
  if(k>=3){size_t lo=lb(2),e=min(lb((u64)sqrt((double)x)+2),ns);if(lo<e){double thr=mulT*NM*(double)x/(double(e-lo)*ns/8.);u64 T=thr>4e18?(u64)4e18:(u64)thr+1;size_t j=min(lb(x/SL[lo]+1),ns-1);static vector<NC> sm;sm.clear();
      for(size_t i=lo;i<e;i++){u64 a=SL[i],q=x/a;while(j>0&&SL[j]>q)j--;auto one=[&](u64 b){if(b<2||a==x||b==x)return;u64 p=a*b,r=p>x?p-x:x-p;if(r<T)nc.push_back({r,p,a,b});else if(k>=4&&O_R1&&bf(r))sm.push_back({r,p,a,b});};
        if(SL[j]<=q)one(SL[j]);if(j+1<ns&&SL[j+1]<=L/a)one(SL[j+1]);}
      if(nc.size()<(size_t)NM)mulT=min(1e9,mulT*1.15);else if(nc.size()>(size_t)NM*6)mulT*=.85;run(NM);for(auto&z:sm)if(inP(z.r))finish(z);}}
  if(k>=3&&O_H&&(int)rng(100)<O_H)viaMid(x,k,out);}
static void twoStep(u64 x,const vector<u64>&Y,vector<Hit>&hits,size_t lim){ // x = y op v, y = z op v' with z a pair result; the hash is linear, so sums need no multiplication
  size_t yo=rng(Y.size()),yn=Y.size()*O_Y/100;auto hit=[&](u64 z,u64 y){if(z!=x&&inP(z)&&hits.size()<lim)hits.push_back(Hit{{z,y},2});};
  for(size_t r=0;r<yn&&hits.size()<lim;r++){u64 y=Y[r+yo<Y.size()?r+yo:r+yo-Y.size()];if(look(y)>=0||y==x)continue;const u64 hy=hh(y);const double yd=(double)(int64_t)y;
    int e=lower_bound(kv,kv+kn,y)-kv; // values below y
    for(int i=0;i<kn;i+=4){u64 b=bh(hy+kh[i])|bh(hy+kh[i+1])<<1|bh(hy+kh[i+2])<<2|bh(hy+kh[i+3])<<3;while(b){int j=i+__builtin_ctzll(b);b&=b-1;if(j<kn&&y+kv[j]<=L)hit(y+kv[j],y);}}
    int i=0;for(;i+4<=e;i+=4){u64 b=bh(hy-kh[i])|bh(hy-kh[i+1])<<1|bh(hy-kh[i+2])<<2|bh(hy-kh[i+3])<<3;while(b){int j=i+__builtin_ctzll(b);b&=b-1;hit(y-kv[j],y);}}
    for(;i<e;i++)if(bh(hy-kh[i]))hit(y-kv[i],y);for(;i<kn;i++)if(kv[i]>y&&bh(kh[i]-hy))hit(kv[i]-y,y);
    if(y<2)continue;for(int q=0;q<kn&&kv[q]<=L/y;q++)if(kv[q]>1&&bh(hy*kv[q]))hit(y*kv[q],y);
    for(int q=0;q<e;q+=4){int m=0;for(int l=0;l<4;l++){double t=yd*ki[q+l];m|=(fabs(t-(double)(int64_t)(t+0.5))<=t*1e-15)<<l;}while(m){int j=q+__builtin_ctz(m);m&=m-1;if(j>=e||kv[j]<2)continue;u64 k=dv(y,yd,kv[j],ki[j]);if(k&&bf(k))hit(k,y);}}
    for(int q=kn-1;q>=0&&kv[q]>=2*y;q--){u64 k=dv(kv[q],kd[q],y,1.0/yd);if(k&&bf(k))hit(k,y);}}}
// ---- remainder search (our own): x = y*d +- e. For a multiplier d the remainder x mod d says which correction e makes the division exact, so every pair (d,e) is found
// without trying all corrections. d and e are stored values or pair results; y must then be a stored value, a pair result, or one step away from a pair result.
struct Nd{u64 v[6];int n;u64 y;};static vector<Nd> ndV,ndP,ndR;static u64 VF[64];
static int O_MS=getenv("VSA_MS")?atoi(getenv("VSA_MS")):50,O_MR=getenv("VSA_MR")?atoi(getenv("VSA_MR")):8,O_MW=getenv("VSA_MW")?atoi(getenv("VSA_MW")):60,O_MP=getenv("VSA_MP")?atoi(getenv("VSA_MP")):1500;
static double O_YC=getenv("VSA_YC")?atof(getenv("VSA_YC")):1e9,O_YF=getenv("VSA_YF")?atof(getenv("VSA_YF")):.1; // a small y is much more likely to be one step from a pair result, so larger ones are tested less often
static inline bool vf(u64 v){u64 h=hh(v)>>52;return VF[h>>6]>>(h&63)&1;}
static void divV(u64 x,const Nd&pre,vector<Nd>&out){ // all y with x = y*d, y*d+e, y*d-e or e-y*d for stored d and e
  auto put=[&](u64 y1,u64 y){if(y<2||y1>L)return;Nd z=pre;if(y1!=x)z.v[z.n++]=y1;z.v[z.n++]=y;z.y=y;out.push_back(z);};
  for(int i=0;i<kn;i++){const u64 d=kv[i];if(d<2)continue;const u64 q=x/d,rho=x-q*d,rc=rho?d-rho:0;if(!q&&i+1<kn&&kv[kn-1]<=x)break;
    if(!rho)put(x,q);else{if(vf(rho)&&look(rho)>=0&&rho<x)put(x-rho,q);if(vf(rc)&&look(rc)>=0)put(x+rc,q+1);}
    for(int j=i;j<kn;j++){const u64 e=kv[j];u64 r=e-(u64)(kd[j]*ki[i])*d;if(r>=d){r+=d;if(r>=d)r=e%d;}
      if(r==rho){if(e<x)put(x-e,(x-e)/d);else if(e>x)put(e-x,(e-x)/d);}
      if(r==rc)put(x+e,(x+e)/d);}}}
static void remSearch(u64 x,int k,vector<Hit>&out){ // rebuilds of x with at most k new values; loadK and SL must be current
  memset(VF,0,sizeof VF);for(int i=0;i<kn;i++){u64 h=hh(kv[i])>>52;VF[h>>6]|=1ull<<(h&63);}
  auto emit=[&](const Nd&z,u64 w){Hit h{{},0};for(int i=0;i<z.n;i++)h.v[h.n++]=z.v[i];if(w)h.v[h.n++]=w;out.push_back(h);};
  auto term=[&](const Nd&z){if(z.y==x)return;if(look(z.y)>=0||inP(z.y)){emit(z,0);return;}if(z.n<k&&(z.y<O_YC||rng.u()<max(O_YF,O_YC/(double)(int64_t)z.y))){u64 w=viaTwo(z.y,x);if(w)emit(z,w);}};
  Nd e0{{},0,x};ndV.clear();divV(x,e0,ndV);for(auto&z:ndV)if(z.n<=k)term(z);
  auto adds=[&](const Nd&z,int st){ // y = y' +- v, then y' one step away from a pair result
    if(z.n+2>k)return;for(int i=rng(st);i<kn;i+=st){const u64 v=kv[i];for(int g=0;g<2;g++){u64 y=g?(z.y<=L-v?z.y+v:0):(z.y>v?z.y-v:v-z.y);if(!y||y==x)continue;Nd q=z;q.v[q.n++]=y;q.y=y;term(q);}}};
  if(k>=3&&!ndV.empty()){static vector<Nd> pool;pool.clear();for(auto&z:ndV)if(z.n<k&&z.y>3)pool.push_back(z); // the same step once more: every exact divisor, and some of the smaller y
    if(k>=4)for(int t=0;t<3;t++){u64 v=kv[rng(kn)],y=rng(2)?(x<=L-v?x+v:0):(x>v?x-v:v-x);if(y<4||y==x)continue;Nd z{{y},1,y};ndR.clear();divV(y,z,ndR);for(auto&q:ndR)if(q.n<=k){term(q);if(q.n<k&&q.y>3)pool.push_back(q);}}
    sort(pool.begin(),pool.end(),[](const Nd&a,const Nd&b){return a.n!=b.n?a.n<b.n:a.y<b.y;});size_t one=0;while(one<pool.size()&&pool[one].n==1)one++;
    for(int t=0;t<O_MR&&!pool.empty();t++){double u=rng.u();const Nd z=one&&(k==3||rng(3)==0)?pool[rng(one)]:pool[(size_t)(u*u*pool.size())];if(z.n+1>k)continue;ndR.clear();divV(z.y,z,ndR);for(auto&q:ndR)if(q.n<=k)term(q);if(t%2==0)adds(z,z.n==1?1:4);
      if(k>=5&&!ndR.empty()&&t<4){const Nd w=ndR[rng(ndR.size())];if(w.n+1<=k&&w.y>3){static vector<Nd> nd3;nd3.clear();divV(w.y,w,nd3);for(auto&q:nd3)if(q.n<=k)term(q);}}}}
  const size_t m=SL.size();if(!m)return;
  if(k>=3){ndP.clear();ndR.clear();const double xd=(double)(int64_t)x;for(size_t i=slb(2);i<m;i++){const u64 d=SL[i];if(d>x)break;u64 q=(u64)(xd/(double)(int64_t)d),r=x-q*d;if(r>=d){if((int64_t)r<0&&r+d<d){r+=d;q--;}else{q=x/d;r=x-q*d;}}
      const u64 c=d-r;if(!r){if(q>1)ndP.push_back({{d,q},2,q});continue;}
      if(vf(r)&&look(r)>=0&&q>1)ndP.push_back({{d,x-r,q},3,q});if(vf(c)&&look(c)>=0&&x+c<=L)ndP.push_back({{d,x+c,q+1},3,q+1});
      if(k>=4){if(q>1&&bf(r)&&(k>4||bf(q)))ndR.push_back({{d,r,x-r,q},4,q});if(bf(c)&&x+c<=L&&(k>4||bf(q+1)))ndR.push_back({{d,c,x+c,q+1},4,q+1});}}
    for(auto&z:ndP)if(z.n<=k&&inP(z.v[0]))term(z);
    size_t lim=min(ndR.size(),(size_t)O_MP);for(size_t i=0;i<lim;i++){swap(ndR[i],ndR[i+rng(ndR.size()-i)]);const Nd&z=ndR[i];if((k>4||inP(z.y))&&inP(z.v[1])&&inP(z.v[0]))term(z);}
    for(int t=0;t<2;t++){double u=rng.u();const u64 e=kv[(int)((1-u*u)*kn)<kn?(int)((1-u*u)*kn):kn-1],y1=rng(3)?(x>e?x-e:e-x):(x<=L-e?x+e:0);if(y1<4||y1==x)continue;const double yd=(double)(int64_t)y1; // one larger correction e with every d
      for(size_t i=slb(2);i<m;i++){const u64 d=SL[i];if(d>y1/2)break;const double q=yd/(double)(int64_t)d;if(fabs(q-(double)(int64_t)(q+0.5))<=q*1e-15&&y1%d==0&&inP(d)){Nd z{{d,y1,y1/d},3,y1/d};if(look(d)<0)term(z);}}}
    if(k>=4)for(int t=0;t<2;t++){const int i=rng(kn);const u64 d=kv[i];if(d<50)continue;const u64 rx=x%d;int c=0; // one stored multiplier d with every pair result as correction
      for(size_t g=0;g<m&&c<400;g++){const u64 e=SL[g];u64 r=e-(u64)((double)(int64_t)e*ki[i])*d;if(r>=d){r+=d;if(r>=d)r=e%d;}if(r==rx&&e!=x){const u64 y1=e<x?x-e:e-x;if(y1/d>1){c++;if(inP(e))term(Nd{{e,y1,y1/d},3,y1/d});}}if(r+rx==d&&x+e<=L){c++;if(inP(e))term(Nd{{e,x+e,(x+e)/d},3,(x+e)/d});}}}
    // wide windows: x = w*v +- r and x = w +- v +- r with w and r pair results
    for(int i=0;i<kn&&O_MW;i++){const u64 v=kv[i];auto win=[&](u64 c,int op){if(c<1||c>L)return;size_t j=slb(c);long a=(long)j-(long)O_MW,b=(long)j+O_MW;a=max(a,0l);b=min(b,(long)m);
        for(long g=a;g<b;g++){const u64 w=SL[g];u64 D;if(op==0){if(w>L/v)break;D=w*v;}else if(op==1){D=w+v;if(D>L)break;}else{if(w<=v)continue;D=w-v;}if(D==x)continue;const u64 r=D>x?D-x:x-D;if(bf(r)&&inP(r)&&inP(w)&&r!=x&&w!=x&&D!=x)out.push_back(Hit{{w,D,r},3});}};
      if(v>1&&x/v>=1)win(x/v,0);if(rng(4)==0){if(x>v)win(x-v,1);win(x+v,2);}}}}
static double SLK=getenv("VSA_SLK")?atof(getenv("VSA_SLK")):0;static long dK[16],dH[16][8],dT[8],dF[8],dRB[16];
static void reroute(){ // rebuild one value from the others with at most min(k,4) new values, k = values that only served it
  nrb++;int nec=na-nst-(int)R.size();int X=-1;static int BIGP=getenv("VSA_BIG")?atoi(getenv("VSA_BIG")):50;static int MAXD=getenv("VSA_MAXD")?atoi(getenv("VSA_MAXD")):25;
  if((int)rng(100)<BIGP){BS o1,o2,tm;memset(&o1,0,sizeof o1);memset(&o2,0,sizeof o2);memset(&tm,0,sizeof tm);static int tl[MV];static double w[MV];int nt=0;double tot=0;static double TW=getenv("VSA_TW")?atof(getenv("VSA_TW")):0;static double K5=getenv("VSA_K5")?atof(getenv("VSA_K5")):best>=118?2.:1.; // chains of 5+ steps picked twice as often on programs of 118+: -0.7 points on 150-200, -0.3 on 119-144, but +0.5 on 97-115 (23 Dec) // TW>0: a target is chosen by its odds of getting shorter, which rise with the length of its private chain and fall with its size
    for(int i=0;i<na;i++)if(isT[act[i]]&&!isS[act[i]]){int v=act[i];tl[nt++]=v;tm.w[v>>6]|=1ull<<(v&63);}
    for(int i=0;i<nt;i++){const u64*n=N[tl[i]].w;bool self=false;for(int k=0;k<W;k++){o2.w[k]|=o1.w[k]&n[k];o1.w[k]|=n[k];}}
    for(int i=0;i<nt;i++){int c=0;for(int k=0;k<W;k++)c+=__builtin_popcountll(N[tl[i]].w[k]&o1.w[k]&~o2.w[k]&~tm.w[k]);w[i]=c<3?0:TW>0?exp2(TW*(9*c-(64-__builtin_clzll(val[tl[i]])))):c*c*(c>=5?K5:1.);tot+=w[i];}
    if(tot>0){double r=rng.u()*tot;for(int i=0;i<nt;i++){r-=w[i];if(r<0){X=tl[i];break;}}}}
  if(X<0)for(int k=0;k<20;k++){int v=act[rng(na)];if(isS[v]||v==oneS)continue;int d=0;for(int i=0;i<na;i++)if(act[i]!=v&&(N[act[i]].w[v>>6]>>(v&63)&1))d++;if(d<=MAXD){X=v;break;}}
  if(X<0)return;flushOld(1l<<60);u64 x=val[X];vector<pair<u64,bool>> rm,dep;
  auto back=[&](){for(auto&d:dep){int q=look(d.first);if(q<0)addV(d.first,false,d.second);else isT[q]=isT[q]||d.second;}};
  static bool spare[MV];for(int i=0;i<na;i++)spare[act[i]]=false;for(int u:R)spare[u]=true; // spare values stay: only the private chain of X is dropped
  for(;;){removable(X);static vector<int> C;C.clear();for(int u:R)if(!spare[u])C.push_back(u);if(C.empty())break;int u=C[rng(C.size())];rm.push_back({val[u],isT[u]});remV(u);if(rm.size()>16)break;}

  int k=rm.size();dK[min(k,15)]++;static int K1=getenv("VSA_K1")?atoi(getenv("VSA_K1")):20;if(k==1&&(int)rng(100)>=K1){addV(rm[0].first,false,rm[0].second);removable();return;}bool tX=isT[X];static vector<Hit> hits;hits.clear();
  static int CAP=getenv("VSA_CAP")?atoi(getenv("VSA_CAP")):0,CP=getenv("VSA_CP")?atoi(getenv("VSA_CP")):4;static int CD=getenv("VSA_CD")?atoi(getenv("VSA_CD")):0;static double UP=getenv("VSA_UP")?atof(getenv("VSA_UP")):.3;static int CY=getenv("VSA_CY")?atoi(getenv("VSA_CY")):1;static double PW=getenv("VSA_PW")?atof(getenv("VSA_PW")):2;double fc=curF/.8*CY;fc-=(int)fc;double cf=curF>=.8?0:max(0.,1-fc);bool slack=na>MV-28?false:UP>0?cf>0&&rng.u()<UP*pow(cf,PW):CAP?curF<.88&&nec+1<=shrMin+(CD?CAP*cf:CAP)&&(int)rng(CP)==0:rng.u()<SLK*min(1.0,curS);int k0=k;if(slack)k++;
  if(k>=1){remV(X);if(closure()!=na){for(int i=0;i<na;i++)if(!got[act[i]])dep.push_back({val[act[i]],isT[act[i]]});for(auto&d:dep)remV(look(d.first));} // everything that now needs X steps aside
    if(k>=1)loadK();auto in=[&](u64 v){return NM?inP(v):v&&v<=L&&pt.count(v)>0;};if(slAge>=16)buildSL();else if(!NM)slAge++;
    auto scan=[&](u64 z,Hit pre,size_t lim,bool cov=false){ // z = B op C with B,C pair results
      const size_t m=SL.size();if(!m)return;const u64 hz=hh(z);const double zd=(double)(int64_t)z;auto put=[&](u64 B,u64 C){if(B==z||B==x||C==x||C==z||!in(B)||!in(C)||hits.size()>=lim)return;Hit h=pre;h.v[h.n++]=B;h.v[h.n++]=C;hits.push_back(h);};
      const size_t e=slb(z);size_t st=rng(m);auto sums=[&](size_t a,size_t b){for(size_t i=a;i<b&&hits.size()<lim;i++){if(i<e){if(SL[i]*2>=z&&bh(hz-SLh[i])&&z>SL[i])put(SL[i],z-SL[i]);}else if(bh(SLh[i]-hz)&&SL[i]>z)put(SL[i],SL[i]-z);}};sums(st,m);sums(0,st);
      if(z>1){for(size_t i=slb(2);i<m&&SL[i]<=L/z&&hits.size()<lim;i++)if(bh(hz*SL[i]))put(SL[i]*z,SL[i]);
        if(!cov)for(size_t i=slb(2),q=slb((u64)sqrt(zd)+2);i<q&&hits.size()<lim;i++){double t=zd/(double)(int64_t)SL[i];if(fabs(t-(double)(int64_t)(t+0.5))<=t*1e-15&&z%SL[i]==0)put(SL[i],z/SL[i]);}}};
    auto near=[&](u64 z,Hit pre,int take,size_t lim){ // z = p +- r, r small, r = a op C: 3 new values
      static vector<pair<u64,u64>> nb;nb.clear();u64 cut=~0ull;
      for(auto&e:pt.t)if(e.k&&e.k!=x&&e.k!=z){u64 r=e.k>z?e.k-z:z-e.k;if(r<cut){nb.push_back({r,e.k});if((int)nb.size()>=take*4){nth_element(nb.begin(),nb.begin()+take,nb.end());nb.resize(take);cut=0;for(auto&q:nb)cut=max(cut,q.first);}}}
      for(size_t i=nb.size();i>1;i--)swap(nb[i-1],nb[rng(i)]);
      for(auto&q:nb){if(hits.size()>=lim)break;u64 r=q.first;if(look(r)>=0){Hit h=pre;h.v[h.n++]=q.second;hits.push_back(h);continue;}
        for(int i=0;i<na;i++)rels(r,val[act[i]],[&](u64 c){if(c!=x&&in(c)&&hits.size()<lim){Hit h=pre;h.v[h.n++]=q.second;h.v[h.n++]=r;if(look(c)<0)h.v[h.n++]=c;hits.push_back(h);}});}};
    static vector<u64> Y;Y.clear();for(int i=0;i<na;i++)rels(x,val[act[i]],[&](u64 z){if(z!=x)Y.push_back(z);});
    for(int r=0;r<4;r++){for(int t=0;t<50;t++){u64 z=Y[rng(Y.size())];if(in(z)&&look(z)<0){hits.push_back(Hit{{z},1});break;}}}
    if(k>=2){if(!NM||k==2||rng(3)==0)scan(x,Hit{{},0},hits.size()+12,k>=3);size_t lim=hits.size()+12;
      static int TS=getenv("VSA_TS")?atoi(getenv("VSA_TS")):100;if(k<3||TS>=100||(int)rng(100)<TS)twoStep(x,Y,hits,lim);} // TS<100: for long chains only in some of the calls
    if(NM&&k>=2){static vector<Hit> nh;nh.clear();nearMiss(x,min(k,6),nh);for(size_t i=nh.size();i>1;i--)swap(nh[i-1],nh[rng(i)]);for(auto&h:nh)dH[min(k,15)][min(h.n,7)]++;for(size_t i=0;i<nh.size()&&(O_MIN||i<24);i++)hits.push_back(nh[i]);}
    if(NM&&k>=3&&(int)rng(100)<O_MS){static vector<Hit> mh;mh.clear();remSearch(x,min(k,6),mh);hits.insert(hits.end(),mh.begin(),mh.end());}
    if(k>=3&&!NM)near(x,Hit{{},0},100,hits.size()+12);
    if(k>=3&&rng(NM?6:2)==0){u64 y=Y[rng(Y.size())];if(look(y)<0)scan(y,Hit{{y},1},hits.size()+6);}
    if(k>=4&&!NM){u64 y=~0ull;for(int t=0;t<3;t++)y=min(y,Y[rng(Y.size())]);if(look(y)<0)near(y,Hit{{y},1},50,hits.size()+8);}
    if(!hits.empty())nrbh++;
    if(O_MIN)for(auto&h:hits){int m=0;for(int q=0;q<h.n;q++){bool dup=look(h.v[q])>=0;for(int z=0;z<m;z++)dup|=h.v[z]==h.v[q];if(!dup)h.v[m++]=h.v[q];}h.n=m;int old=0;for(int q=0;q<m;q++)for(auto&r:rm)if(r.first==h.v[q]){old++;break;}if(old==m&&m>=k0)h.n=99;} // 99 = the chain that was just dropped
    for(size_t i=hits.size();i>1;i--)swap(hits[i-1],hits[rng(i)]);if(O_MIN||rng(2))stable_sort(hits.begin(),hits.end(),[](const Hit&a,const Hit&b){return a.n<b.n;});
    for(size_t j=0;j<hits.size()&&j<10;j++){Hit&H=hits[j];if(H.n>k)continue;static double PN=getenv("VSA_PN")?atof(getenv("VSA_PN")):1;if(H.n==k0&&PN<1&&rng.u()>=PN)break;bool self=false;for(int q=0;q<H.n;q++)self|=H.v[q]==x||H.v[q]>L||!H.v[q];if(self)continue;dT[min(H.n,7)]++;int a[7],m=0;for(int q=0;q<H.n;q++)if(look(H.v[q])<0)a[m++]=addV(H.v[q]);int sx=addV(x,false,tX);
      if(closure()==na){nrba++;hk[min(m,7)]++;dRB[min(k0,15)]+=k0-m;back();removable();check();return;}
      dF[min(H.n,7)]++;remV(sx);for(int q=0;q<m;q++)remV(a[q]);}
    addV(x,false,tX);back();}
  for(auto&r:rm)addV(r.first,false,r.second);removable();}
// ---- cluster move: remove one shared value v that two or three targets need, with everything that only served them, then rebuild those targets without v.
static void pairScan(u64 z,u64 x,Hit pre,vector<Hit>&hits,size_t lim,bool cov){ // z = B op C with B,C pair results
  const size_t m=SL.size();if(!m)return;const u64 hz=hh(z);const double zd=(double)(int64_t)z;auto put=[&](u64 B,u64 C){if(B==z||B==x||C==x||C==z||!inP(B)||!inP(C)||hits.size()>=lim)return;Hit h=pre;h.v[h.n++]=B;h.v[h.n++]=C;hits.push_back(h);};
  const size_t e=slb(z);size_t st=rng(m);auto sums=[&](size_t a,size_t b){for(size_t i=a;i<b&&hits.size()<lim;i++){if(i<e){if(SL[i]*2>=z&&bh(hz-SLh[i])&&z>SL[i])put(SL[i],z-SL[i]);}else if(bh(SLh[i]-hz)&&SL[i]>z)put(SL[i],SL[i]-z);}};sums(st,m);sums(0,st);
  if(z>1){for(size_t i=slb(2);i<m&&SL[i]<=L/z&&hits.size()<lim;i++)if(bh(hz*SL[i]))put(SL[i]*z,SL[i]);
    if(!cov)for(size_t i=slb(2),q=slb((u64)sqrt(zd)+2);i<q&&hits.size()<lim;i++){double t=zd/(double)(int64_t)SL[i];if(fabs(t-(double)(int64_t)(t+0.5))<=t*1e-15&&z%SL[i]==0)put(SL[i],z/SL[i]);}}}
static void plans(u64 x,int k,u64 ban,vector<Hit>&hits){ // plans for x with at most k new values, none of them ban; shortest first, random among equals
  hits.clear();if(k<1)return;loadK();static vector<u64> Y;Y.clear();for(int i=0;i<na;i++)rels(x,val[act[i]],[&](u64 z){if(z!=x&&z!=ban)Y.push_back(z);});
  for(u64 z:Y)if(inP(z)&&look(z)<0&&hits.size()<12)hits.push_back(Hit{{z},1});
  if(hits.empty()&&k>=2){if(k==2||rng(3)==0)pairScan(x,x,Hit{{},0},hits,12,k>=3);if(!Y.empty())twoStep(x,Y,hits,hits.size()+12);nearMiss(x,min(k,6),hits);}
  size_t o=0;for(auto&h:hits){int m=0;bool bad=false;for(int q=0;q<h.n;q++){u64 w=h.v[q];if(w==ban||w==x||!w||w>L){bad=true;break;}bool dup=look(w)>=0;for(int z=0;z<m;z++)dup|=h.v[z]==w;if(!dup)h.v[m++]=w;}h.n=m;if(!bad&&m<=k)hits[o++]=h;}hits.resize(o);
  for(size_t i=hits.size();i>1;i--)swap(hits[i-1],hits[rng(i)]);stable_sort(hits.begin(),hits.end(),[](const Hit&a,const Hit&b){return a.n<b.n;});}
static long cl[8],clK[16],clA[16],clS[16];static double clT=0;static vector<u64> need,added;static int clTry=getenv("VSA_CT")?atoi(getenv("VSA_CT")):3;
static bool solve(int lev,int bud,u64 ban,int&left){
  size_t mark=added.size();auto undo=[&](size_t m){while(added.size()>m){remV(look(added.back()));added.pop_back();}};
  auto isN=[&](u64 w){for(u64 z:need)if(z==w)return true;return false;};
  if(lev)flushOld(1l<<60);for(bool ch=true;ch;){ch=false;for(u64 z:need)if(look(z)<0&&pt.count(z)>0){addV(z,false,true);added.push_back(z);flushOld(1l<<60);ch=true;}}
  u64 x=0;for(u64 z:need)if(look(z)<0){x=z;break;}
  if(!x){if(closure()==na){left=bud;return true;}undo(mark);return false;}
  buildSL();vector<Hit> hits;plans(x,bud,ban,hits);size_t base=added.size();
  int tries=lev?1:clTry;for(size_t j=0;j<hits.size()&&(int)j<tries;j++){Hit&h=hits[j];int c=0;for(int q=0;q<h.n;q++){bool t=isN(h.v[q]);addV(h.v[q],false,t);added.push_back(h.v[q]);c+=!t;}addV(x,false,true);added.push_back(x);
    if(closure()==na&&solve(lev+1,bud-c,ban,left))return true;undo(base);}
  undo(mark);return false;}
static void recluster(){
  cl[0]++;static int tl[MV];int nt=0,v=-1;static bool spare[MV];for(int i=0;i<na;i++){spare[act[i]]=false;if(isT[act[i]]&&!isS[act[i]])tl[nt++]=act[i];}for(int u:R)spare[u]=true;
  for(int t=0;t<40;t++){int u=act[rng(na)];if(isS[u]||isT[u]||u==oneS||spare[u])continue;int d=0;for(int i=0;i<nt;i++)d+=N[tl[i]].w[u>>6]>>(u&63)&1;if(d<2||d>3)continue;v=u;break;}
  if(v<0)return;cl[1]++;flushOld(1l<<60);u64 ban=val[v];static vector<pair<u64,bool>> rm;rm.clear();need.clear();added.clear();int K=1;rm.push_back({ban,false});remV(v);
  if(closure()!=na){static vector<int> D;D.clear();for(int i=0;i<na;i++)if(!got[act[i]])D.push_back(act[i]);for(int u:D){rm.push_back({val[u],isT[u]});if(isT[u])need.push_back(val[u]);else K+=!spare[u];remV(u);}}
  for(;;){removable();static vector<int> C;C.clear();for(int u:R)if(!spare[u])C.push_back(u);if(C.empty()||rm.size()>40)break;int u=C[rng(C.size())];rm.push_back({val[u],false});remV(u);K++;}
  bool ok=false;int left=0;if(K>=2&&K<=10&&need.size()<=4){cl[2]++;clK[K]++;for(size_t i=need.size();i>1;i--)swap(need[i-1],need[rng(i)]);ok=solve(0,K,ban,left);}
  if(ok){clA[K]++;clS[K]+=left;removable();check();return;}
  for(size_t i=rm.size();i-->0;)if(look(rm[i].first)<0)addV(rm[i].first,false,rm[i].second);removable();}
static void purge(){while(!R.empty()){int u=R[rng(R.size())];remV(u);removable();}lastS=-1;if(na-nst<=bBest){if(na-nst<bBest)bCnt=0;bBest=na-nst;shrMin=min(shrMin,bBest);if(rng(++bCnt)==0){bVals.clear();for(int i=0;i<na;i++)if(!isS[act[i]])bVals.push_back(val[act[i]]);}}check();} // drop every spare value, so that a rebuild cannot use one unnoticed
static long nload=0;static void loadBest(){ // return to the shortest set seen
  if(bVals.empty())return;flushOld(1l<<60);static vector<int> z;z.clear();static vector<u64> tg;tg.clear();for(int i=0;i<na;i++)if(!isS[act[i]]){z.push_back(act[i]);if(isT[act[i]])tg.push_back(val[act[i]]);}
  for(int u:z)remV(u);for(u64 v:bVals)addV(v,false,find(tg.begin(),tg.end(),v)!=tg.end());if(closure()!=na)abort();flushOld(1l<<60);removable();lastS=-1;nload++;}
static void selftest(){ // compares fast structures with brute force
  removable();vector<u64> r0;for(int u:R)r0.push_back(val[u]);sort(r0.begin(),r0.end());vector<u64> bf;vector<int> a(act,act+na);
  for(int u:a){if(isS[u]||isT[u])continue;u64 w=val[u];remV(u);if(closure()==na)bf.push_back(w);addV(w);}
  sort(bf.begin(),bf.end());removable();int bad=r0!=bf,un=0,ub=0;
  vector<u64> c(pt.cand);for(int q=0;q<300&&!c.empty();q++){u64 w=c[rng(c.size())];if(w>L||look(w)>=0)continue;removable();vector<u64> x;for(int u:R)x.push_back(val[u]);bool ul=useless(w);int s=addV(w);removable();vector<u64> y;for(int u:R)if(u!=s)y.push_back(val[u]);sort(x.begin(),x.end());sort(y.begin(),y.end());if(ul){un++;if(x!=y)ub++;}remV(s);removable();}
  int cnt=0;for(int i=0;i<na;i++)for(int j=i;j<na;j++)rels(val[act[i]],val[act[j]],[&](u64){cnt++;});long t2=0;for(auto&e:pt.t)t2+=e.c;
  printf("TEST removable %s | useless %d wrong %d | pairs %d %ld\n",bad?"BAD":"ok",un,ub,cnt,t2);}
int main(int c,char**v){double secs=atof(v[1]);rng.s=hh(atoll(v[2])+1)|1;for(int i=0;i<9;i++)rng.n();double hi=atof(v[3]),lo=atof(v[4]),rb=atof(v[5]);best=refc=atoi(v[6]);if(c>7)AGE=atoi(v[7]);if(getenv("VSA_NM"))NM=atoi(getenv("VSA_NM"));
  char buf[64];int n;unsigned long long x;if(scanf("%63s %llu %d",buf,&x,&n)!=3)return 1;id=buf;L=x;vector<u64>S,G,V;for(;n--;){scanf("%llu",&x);S.push_back(x);}scanf("%d",&n);for(;n--;){scanf("%llu",&x);G.push_back(x);}scanf("%d",&n);for(;n--;){scanf("%llu",&x);V.push_back(x);}
  vector<u64> PL;double px=c>8?atof(v[8]):0;if(px>0&&scanf("%d",&n)==1)for(;n--;){scanf("%llu",&x);if(x&&x<=L)PL.push_back(x);}long nx=0; // values of other good programs, offered with probability px
  for(int i=MV-1;i>=0;i--)freeS.push_back(i);pt.init();
  for(u64 s:S)if(look(s)<0)addV(s,true);for(u64 q:V)if(look(q)<0)addV(q,false,find(G.begin(),G.end(),q)!=G.end());
  if(closure()!=na){printf("BAD %s\n",id.c_str());return 1;}int start=na-nst;flushOld(1l<<60);removable();check();
  if(getenv("VSA_TEST")){for(int i=0;i<12;i++){u64 w=pt.cand[rng(pt.cand.size())];if(w<=L&&look(w)<0)addV(w);}selftest();return 0;}double t0=now(),s=hi,flatS=getenv("VSA_FLAT")?1:0,trb=0,tl=t0;long ev=0,nt=0,bad1=0,bad2=0;bool trc=getenv("VSA_TR")!=0;int trk=0;bool tst=getenv("VSA_INC")!=0;
  flushOld(1l<<60);for(;;ev++){evc=ev;if(!pend.empty()&&pend[0].second<=ev-AGE)flushOld(ev-AGE);if((s<2||trc)&&R.size()&&((ev&511)==0||(na-nst-(int)R.size()<best&&(ev&15)==0))){shrink();lastS=-1;}if((ev&63)==0){double t=now();double f=(t-t0)/secs;if(f>=1)break;curS=s;curF=f;{static int RL=getenv("VSA_RL")?atoi(getenv("VSA_RL")):1,CYC=getenv("VSA_CY")?atoi(getenv("VSA_CY")):1;static int seg=0;int g=f>=.8?CYC:(int)(f/.8*CYC);if(RL&&g>seg){seg=g;loadBest();}}if(trc&&f*20>=trk+1){printf("TR s %.3f n %d R %zu shr %.1f min %d\n",s,na-nst,R.size(),trS/max(1l,trN),trM);trS=trN=0;trM=1<<30;trk++;}s=flatS>0?hi*pow(lo/hi,f):f<.9?hi*pow(lo/hi,f/.9):lo*pow(.03/lo,(f-.9)*10);tl=t;
      while(rb>0&&trb<rb*(now()-t0)){double a=now();static int CLP=getenv("VSA_CL")?atoi(getenv("VSA_CL")):0;static int PG=getenv("VSA_PG")?atoi(getenv("VSA_PG")):1;if(PG&&f>=.8)purge();for(int q=0;q<4;q++){if(CLP&&(int)rng(100)<CLP){double t1=now();recluster();clT+=now()-t1;}else reroute();flushOld(1l<<60);lastS=-1;}{static const bool det=getenv("VSA_DET")!=0;trb+=det?1e-3:now()-a;}}}
    if(rng.u()*(s+R.size())<s){if(na>=MV-16||pt.cand.empty())goto rem;u64 w;if(!PL.empty()&&rng.u()<px){w=PL[rng(PL.size())];if(look(w)>=0||pt.count(w)<1)continue;nx++;}else w=pt.cand[rng(pt.cand.size())];if(w>L||look(w)>=0)continue;
      int q=virtualAdd(w);bool same=R.size()<=RV.size()+1; // nothing but w became droppable: the next event undoes it with prob 1/(s+|R|)
      if(same)for(int u:R)if(u!=q&&find(RV.begin(),RV.end(),u)==RV.end()){same=false;break;}
      if(same&&rng.u()*(s+R.size())<1){nskip++;undoVirtual();continue;}
      if(addV(w)!=q)abort();lastS=q;swap(N0,NV);R0.swap(RV);nadd++;
      if(tst&&++nt%50==0){vector<int> r=R;static BS M[MV];memcpy(M,N,sizeof N);removable();sort(r.begin(),r.end());vector<int> r2=R;sort(r2.begin(),r2.end());if(r!=r2)bad1++;for(int i=0;i<na;i++)if(memcmp(&M[act[i]],&N[act[i]],sizeof(BS)))bad2++;}}
    else{rem:if(R.empty())continue;int u=R[rng(R.size())];remV(u);nrem++;if(u==lastS){memcpy(N,N0,sizeof N);R=R0;}else removable();lastS=-1;check();}}
  if(tst){flushOld(1l<<60);Pairs q=pt;q.init();while(q.t.size()<pt.t.size())q.grow();for(int i=0;i<na;i++)for(int j=i;j<na;j++)rels(val[act[i]],val[act[j]],[&](u64 z){q.inc(z);});long bad=q.used!=pt.used||q.cand.size()!=pt.cand.size();for(auto&e:q.t)if(e.k&&pt.count(e.k)!=e.c)bad++;printf("TABLE bad %ld ",bad);}if(tst)printf("INC tests %ld badR %ld badN %ld\n",nt/50,bad1,bad2);
  while(!R.empty()){remV(R[rng(R.size())]);removable();check();}
  if(getenv("VSA_STAGE")&&!sVals.empty()){printf("S %s %d",id.c_str(),sBest);for(u64 x:sVals)printf(" %llu",(unsigned long long)x);printf("\n");}
  if(getenv("VSA_DG")){printf("DC cluster calls %ld found %ld tried %ld secs %.1f |",cl[0],cl[1],cl[2],clT);for(int i=2;i<11;i++)printf(" %d:%ld/%ld/%ld",i,clK[i],clA[i],clS[i]);printf("\n");printf("DG k calls");for(int i=0;i<16;i++)printf(" %d:%ld",i,dK[i]);printf("\nDG near-miss hits by k (n=2..6)");for(int i=2;i<14;i++)printf(" %d:%ld/%ld/%ld/%ld/%ld",i,dH[i][2],dH[i][3],dH[i][4],dH[i][5],dH[i][6]);printf("\nDG tried/failed by n");for(int i=1;i<7;i++)printf(" %d:%ld/%ld",i,dT[i],dF[i]);printf("\nDG saved by k");for(int i=0;i<16;i++)printf(" %d:%ld",i,dRB[i]);printf("\n");}
  if(getenv("VSA_DG"))printf("DL loads %ld best %d\n",nload,bBest);printf("E %s start %d end %d best %d | shr %ld min %d ev %ld skip %ld add %ld rem %ld rb %ld hit %ld acc %ld cand %zu m %ld/%ld/%ld/%ld/%ld/%ld px %ld nm %ld\n",id.c_str(),start,na-nst,best,nshr,shrMin,ev,nskip,nadd,nrem,nrb,nrbh,nrba,pt.cand.size(),hk[1],hk[2],hk[3],hk[4],hk[5],hk[6],nx,nnm);}