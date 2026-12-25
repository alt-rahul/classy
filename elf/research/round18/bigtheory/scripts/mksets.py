import json,csv,sys,random
csv.field_size_limit(10**9)
ROOT='/home/user/classy/elf/'
P={r['id']:json.loads(r['starting_values']) for r in csv.DictReader(open(ROOT+'data/puzzles.csv'))}
B=json.load(open(ROOT+'store/best.json'))
random.seed(5)
def vals(k):
    reg=dict(enumerate(P[k])); out=[]
    for op,a,b,d in B[k]['prog']:
        x,y=reg[a],reg[b]; v=x+y if op=='+' else x-y if op=='-' else x*y if op=='*' else x//y; reg[d]=v; out.append(v)
    return out
ks=sorted(B,key=lambda k:B[k]['len'])
pick=[]
for lo,hi,n in [(110,150,4),(150,175,5),(175,200,6),(200,225,int(sys.argv[1])),(225,250,int(sys.argv[2])),(250,400,int(sys.argv[3]))]:
    c=[k for k in ks if lo<=B[k]['len']<hi]; random.shuffle(c); pick+=sorted(c[:n])
for k in pick:
    v=vals(k); print(k,'rec%d'%len(v),len(v),*v)
