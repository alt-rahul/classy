# lead_anat.py - where do privately-ahead teams hold their lead? published lengths vs our store at the same time
import json,zipfile,csv,io,collections
E='/home/user/classy/elf/'; D=E+'research/round19/leaders/'
P={r['id']:r for r in csv.DictReader(open(E+'data/puzzles.csv'))}
def band(n): return '<=100' if n<=100 else '101-150' if n<=150 else '151-200' if n<=200 else '201+'
def cls(n,nt): x=n/nt; return '6+' if x>=6 else '5-6' if x>=5 else '3.9-5' if x>=3.9 else '<3.9'
out={}
for who,c in (('pawekonrad','9be82df'),('yashashmathur01','15f8303'),('liuzewen123','c18b3a4')):
    st=json.load(open(D+'runs/store_%s.json'%c))
    f=zipfile.ZipFile(E+'research/round17/forensics/dl/len_%s/ds.zip'%who)
    L={r['id']:int(r['length']) for r in csv.DictReader(io.StringIO(f.read(f.namelist()[0]).decode()))}
    tot=sum(L.values()); stt=sum(v['len'] for v in st.values())
    A=collections.defaultdict(lambda:[0,0,0]); B=collections.defaultdict(lambda:[0,0,0]); lead=0; beh=0; steps=collections.Counter()
    for k,v in st.items():
        nt=len(json.loads(P[k]['targets'])); n=v['len']; g=n-L[k]
        a=A[cls(n,nt)]; b=B[band(n)]
        a[2]+=n; b[2]+=n
        if g>0: lead+=g; a[0]+=1; a[1]+=g; b[0]+=1; b[1]+=g; steps[min(g,5)]+=1
        elif g<0: beh-=g
    print('==',who,'file total',tot,'| store',c,stt,'| their lead (sum of positive gaps)',lead,'| behind',beh)
    print('  class: puzzles ahead, instructions ahead, % of class instructions')
    for k in sorted(A): print('   ',k,A[k][0],A[k][1],'%.2f%%'%(100*A[k][1]/A[k][2]))
    for k in sorted(B): print('   ',k,B[k][0],B[k][1],'%.2f%%'%(100*B[k][1]/B[k][2]))
    print('  step sizes',dict(steps))
    out[who]={'lead':lead,'class':dict(A),'band':dict(B)}
json.dump(out,open(D+'data/lead_anat.json','w'))
