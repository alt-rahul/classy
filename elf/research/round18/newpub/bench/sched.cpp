// Fit a value set into 48 registers: anneal the evaluation order and the recipe of every value.
// argv: secs_per_set seed [registers]; stdin lines: id limit ns starts.. nt targets.. nv vals..
// output: "P id n peak secs | op a b d ..." when it fits, else "F id n bestpeak secs"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>
using namespace std;typedef unsigned long long u64;typedef unsigned __int128 u128;
static u64 X;static inline u64 rn(){X^=X<<13;X^=X>>7;X^=X<<17;return X*0x2545F4914F6CDD1DULL;}
static inline int ri(int n){return (int)(((u128)rn()*(unsigned)n)>>64);}static inline double ru(){return (rn()>>11)*0x1p-53;}
static double now(){return (double)clock()/CLOCKS_PER_SEC;}
struct Rec{char op;short a,b;};
int main(int c,char**v){double secs=atof(v[1]);X=atoll(v[2])*0x9E3779B97F4A7C15ULL|1;int REG=c>3?atoi(v[3]):48;string line;
 while(getline(cin,line)){istringstream in(line);string id;u64 L;int ns,nt,nv;if(!(in>>id>>L>>ns))continue;vector<u64> val;vector<u64> S(ns);for(auto&x:S)in>>x;in>>nt;vector<u64> G(nt);for(auto&x:G)in>>x;in>>nv;vector<u64> V(nv);for(auto&x:V)in>>x;int nk=0;if(!(in>>nk))nk=0; // the first nk values are listed in a known good order
  unordered_map<u64,int> ix;vector<int> reg0;for(int i=0;i<ns;i++)if(!ix.count(S[i])){ix[S[i]]=val.size();val.push_back(S[i]);reg0.push_back(i);}int s0=val.size();
  for(u64 x:V)if(!ix.count(x)){ix[x]=val.size();val.push_back(x);}int n=val.size(),m=n-s0;
  vector<vector<Rec>> R(n);auto put=[&](u64 z,char op,int a,int b){auto it=ix.find(z);if(it!=ix.end()&&it->second>=s0&&it->second!=a&&it->second!=b)R[it->second].push_back({op,(short)a,(short)b});};
  for(int i=0;i<n;i++)for(int j=i;j<n;j++){u64 a=val[i],b=val[j];if(a+b<=L)put(a+b,'+',i,j);if((u128)a*b<=L)put(a*b,'*',i,j);int p=i,q=j;if(a<b)swap(a,b),swap(p,q);if(a>b)put(a-b,'-',p,q);if(a%b==0)put(a/b,'/',p,q);}
  double t0=now();int bestpk=9999;bool ok=false;vector<int> ord(m),pos(n),rc(n),last(n),D(m+1);vector<int> bo,br;
  auto eval=[&](int&pk){ // demand at step t: values alive after it, plus its own result
    for(int i=0;i<n;i++)last[i]=-1;for(int t=0;t<m;t++){Rec&r=R[ord[t]][rc[ord[t]]];last[r.a]=t;last[r.b]=t;}
    static int df[4096];memset(df,0,sizeof(int)*(m+2));for(int i=0;i<s0;i++)if(last[i]>=0){df[0]++;df[last[i]]--;}
    for(int t=0;t<m;t++){int u=ord[t];df[t]++;df[max(last[u],t+1)]--;}
    long cost=0;int cur=0;pk=0;for(int t=0;t<m;t++){cur+=df[t];if(cur>pk)pk=cur;int o=cur-(REG-2);if(o>0)cost+=o*o;}return cost;};
  for(int rs=0;!ok&&(rs==0||now()-t0<secs);rs++){
    // start: depth-first flavoured closure, newest operands preferred
    vector<char> got(n,0);for(int i=0;i<s0;i++){got[i]=1;pos[i]=-1;}int k=0;bool bad=false;vector<double> pr(n);for(auto&x:pr)x=ru();bool hint=nk>0&&rs%3!=2;vector<double> hv(n,1e9);
    if(hint){double z=rs?ru()*6:0;for(int i=0;i<nk;i++)hv[ix[V[i]]]=i+z*ru();for(int g=0;g<6;g++)for(int u=s0;u<n;u++)if(hv[u]<1e9)for(Rec&r:R[u])for(int o:{(int)r.a,(int)r.b})if(o>=s0&&ix[val[o]]==o&&hv[o]>=1e8){double h=hv[u]-.5;if(hv[o]==1e9||-h<hv[o]-1e8)hv[o]=1e8-h;}
      for(auto&x:hv)if(x>=1e8-1e6&&x<1e9)x=1e8-x;}
    while(k<m){int bu=-1,bk=0;double bs=-1e9;for(int u=s0;u<n;u++)if(!got[u])for(int j=0;j<(int)R[u].size();j++){Rec&r=R[u][j];if(got[r.a]&&got[r.b]){double q=min(pos[r.a],pos[r.b])+0.5*max(pos[r.a],pos[r.b]),sc=hint?-hv[u]*1e4+q:q+8*pr[u];if(sc>bs){bs=sc;bu=u;bk=j;}}}
      if(bu<0){bad=true;break;}got[bu]=1;pos[bu]=k;ord[k++]=bu;rc[bu]=bk;}
    if(bad){bestpk=9998;break;}
    int pk;long cost=eval(pk);if(pk<bestpk){bestpk=pk;bo=ord;br=rc;}double ts=now(),dur=min(secs/3+.01,max(.02,t0+secs-ts)),T=12;vector<vector<int>> cons;
    for(long it=0;pk>REG;it++){if((it&255)==0){double f=(now()-ts)/dur;if(f>=1)break;T=(hint?6:20)*pow(hint?.06:.02,f);}
      int u=ord[ri(m)],pu=pos[u];
      if(ri(4)==0){ // swap two neighbouring blocks that do not depend on each other
        int la=1+ri(8),lb=1+ri(12);if(pu+la+lb>m)continue;bool dep=false;for(int t=pu+la;t<pu+la+lb&&!dep;t++){Rec&q=R[ord[t]][rc[ord[t]]];int a=pos[q.a],b=pos[q.b];dep=(a>=pu&&a<pu+la)||(b>=pu&&b<pu+la);}if(dep)continue;
        auto B=ord.begin()+pu;rotate(B,B+la,B+la+lb);int np;long nc=eval(np);if(nc<=cost||ru()<exp((cost-nc)/T)){cost=nc;pk=np;for(int t=pu;t<pu+la+lb;t++)pos[ord[t]]=t;}else rotate(B,B+lb,B+la+lb);
      }else if(ri(3)){ // move u inside its window
        Rec&r=R[u][rc[u]];int lo=max(pos[r.a],pos[r.b])+1,hi=pu;for(int t=pu+1;t<m;t++){Rec&q=R[ord[t]][rc[ord[t]]];if(q.a==u||q.b==u)break;hi=t;}
        if(hi<=lo)continue;int to=ri(4)?lo+ri(hi-lo+1):(ri(2)?lo:hi);if(to==pu)continue;
        if(to<pu)rotate(ord.begin()+to,ord.begin()+pu,ord.begin()+pu+1);else rotate(ord.begin()+pu,ord.begin()+pu+1,ord.begin()+to+1);
        int np;long nc=eval(np);if(nc<=cost||ru()<exp((cost-nc)/T)){cost=nc;pk=np;for(int t=min(to,pu);t<=max(to,pu);t++)pos[ord[t]]=t;}
        else{if(to<pu)rotate(ord.begin()+to,ord.begin()+to+1,ord.begin()+pu+1);else rotate(ord.begin()+pu,ord.begin()+to,ord.begin()+to+1);}
      }else{ // other recipe for u
        if(R[u].size()<2)continue;int j=ri(R[u].size()),o=rc[u];if(j==o)continue;Rec&r=R[u][j];if(pos[r.a]>=pu||pos[r.b]>=pu)continue;
        rc[u]=j;int np;long nc=eval(np);if(nc<=cost||ru()<exp((cost-nc)/T)){cost=nc;pk=np;}else rc[u]=o;}
      if(pk<bestpk){bestpk=pk;bo=ord;br=rc;}}
    if(bestpk<=REG)ok=true;}
  if(!ok){printf("F %s %d %d %.2f\n",id.c_str(),m,bestpk,now()-t0);fflush(stdout);continue;}
  ord=bo;rc=br;int pk;eval(pk);vector<int> reg(n,-1),fr;vector<char> used(REG,0);for(int i=0;i<s0;i++)if(last[i]>=0){reg[i]=reg0[i];used[reg0[i]]=1;}for(int i=REG-1;i>=0;i--)if(!used[i])fr.push_back(i);
  printf("P %s %d %d %.2f |",id.c_str(),m,pk,now()-t0);
  for(int t=0;t<m;t++){int u=ord[t];Rec r=R[u][rc[u]];int ra=reg[r.a],rb=reg[r.b];if(last[r.a]==t)fr.push_back(ra);if(r.b!=r.a&&last[r.b]==t)fr.push_back(rb);if(fr.empty()){printf(" BAD");break;}int d=fr.back();fr.pop_back();reg[u]=d;if(last[u]<=t)fr.push_back(d);printf(" %c %d %d %d",r.op,ra,rb,d);}
  printf("\n");fflush(stdout);}}