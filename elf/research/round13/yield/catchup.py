# 28 Nov kernels: each kernel gain vs the public program length at the 7 Dec merge and today
import csv,json,pickle,glob,sys,collections
csv.field_size_limit(10**9)
snaps=pickle.load(open('research/round13/yield/hist.pkl','rb'))
S={h:s for h,t,s in snaps}
pre=S['1d32806']; post=S['c25dca7']; now=S['WORK']
pub=json.load(open('store/public_best.json'))
tot=collections.Counter(); rows=[]
for d in ('elf-c01_v6','elf-c02_v3','elf-t01_v1'):
    for r in csv.DictReader(open('store/kaggle_out/%s/improved.csv'%d)):
        k=r['id']; kl=int(r['len']); bl=int(r['base_len'])
        p7=post[k][0]; tag=post[k][1]
        rel='lead' if kl<p7 else ('tie' if kl==p7 else 'passed')
        if kl==p7 and not tag.startswith('kg'): rel='tie(pub tag)'
        tot[rel]+=1; tot['gain']+=bl-kl; tot['inst_ahead_of_pub_now']+=max(0,pub[k]['len']-min(kl,now[k][0])) if False else 0
        rows.append((d,k,bl,kl,p7,tag[:28],now[k][0]))
for r in rows: print(*r)
print(dict(tot))
print('public at/below our kernel length by 7 Dec on %d of %d puzzles; strictly below on %d; instructions by which public is below: %d'%(
  sum(1 for r in rows if r[4]<=r[3] and not r[5].startswith('kg')) , len(rows), sum(1 for r in rows if r[4]<r[3]), sum(max(0,r[3]-r[4]) for r in rows)))
