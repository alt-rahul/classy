# anat.py - store anatomy by class and size band; information density; what a leader's lead implies
import csv, json, math, collections, sys
E='/home/user/classy/elf/'
st=json.load(open(E+'store/best.json'))
P={r['id']:r for r in csv.DictReader(open(E+'data/puzzles.csv'))}
rows=[]
for k,v in st.items():
    p=P[k]; t=json.loads(p['targets']); s=json.loads(p['starting_values']); lim=int(p['value_limit'])
    n=v['len']; ipt=n/len(t)
    bits=sum(math.log2(x) for x in t)
    rows.append(dict(id=k,n=n,nt=len(t),ipt=ipt,bits=bits,bpi=bits/n,limbits=math.log2(lim)))
json.dump(rows,open(E+'research/round19/leaders/data/anat_rows.json','w'))
def band(n): return '<=100' if n<=100 else '101-150' if n<=150 else '151-200' if n<=200 else '201+'
def cls(r): return '6+' if r['ipt']>=6 else '5-6' if r['ipt']>=5 else '3.9-5' if r['ipt']>=3.9 else '<3.9'
T=sum(r['n'] for r in rows); print('total',T)
for name,f in (('ipt class',cls),('size band',lambda r:band(r['n']))):
    a=collections.defaultdict(lambda:[0,0,0.0])
    for r in rows:
        x=a[f(r)]; x[0]+=1; x[1]+=r['n']; x[2]+=r['bits']
    print('--',name,': puzzles, instructions, share, target bits per instruction')
    for k in sorted(a): print(k,a[k][0],a[k][1],'%.1f%%'%(100*a[k][1]/T),'%.2f'%(a[k][2]/a[k][1]))
a=collections.defaultdict(lambda:[0,0])
for r in rows:
    x=a[(cls(r),band(r['n']))]; x[0]+=1; x[1]+=r['n']
print('-- cross (class, band): puzzles, instructions')
for k in sorted(a): print(k,a[k])
