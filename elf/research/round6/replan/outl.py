import sys, collections
from rp import *
st=load_store()
import numpy as np
rows=[]
for f in ['i40','i50','i60','m50','m60']:
    ids=open(os.path.join(ROOT,'research/round4/beyond/ids_%s.txt'%f)).read().strip().split(',')
    for i in ids:
        p=P[i]; T=[t for t in p.targets if t not in p.sv]
        bits=sum(t.bit_length() for t in T)
        rows.append((f,i,st[i]['len'],len(T),bits,max(p.sv),len(set(p.sv))))
for f in ['i40','i50','i60','m50','m60']:
    R=[r for r in rows if r[0]==f]
    X=np.array([[1,r[3],r[4]] for r in R],float); y=np.array([r[2] for r in R],float)
    c,res,_,_=np.linalg.lstsq(X,y,rcond=None); pred=X@c; d=y-pred
    o=np.argsort(-d)
    print(f,len(R),'coef',np.round(c,3),'resid sd %.2f'%d.std(),'top outliers',[(R[k][1],R[k][2],round(d[k],1)) for k in o[:6]])
