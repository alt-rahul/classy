import sys,io,json
sys.path.insert(0,'/tmp/claude-0/s/149967386956/scratchpad/pylib')
import pyarrow.parquet as pq, pandas as pd
d=pq.read_table('/home/user/classy/elf/research/round19/leaders/dl/borui_lb/f.bin').to_pandas()
d['t']=pd.to_datetime(d.snapshot_utc.str.replace('Z','')); d=d.sort_values('t')
cols=['top1_score','top3_score','top5_score','top10_score','gold_cutoff_score','top50_score','top100_score','silver_cutoff_score','public_baseline_best_score']
print('rows per day:',d.t.dt.strftime('%m-%d').value_counts().sort_index().to_dict())
day=d.groupby(d.t.dt.strftime('%m-%d')).last()
print('day | #1 | #3 | #5 | #10 | gold | #50 | #100 | silver | public || lead: gold  #10  #1 | daily drop gold / public')
pg=pp=None; rows=[]
for k,r in day.iterrows():
    v=[int(r[c]) for c in cols]
    print(k,*v,'||',v[8]-v[4],v[8]-v[3],v[8]-v[0],'|',(pg-v[4]) if pg else '',(pp-v[8]) if pp else '')
    rows.append([k]+v); pg=v[4]; pp=v[8]
json.dump(rows,open('/home/user/classy/elf/research/round19/leaders/data/lines_daily.json','w'))
# step structure of the gold line and #10, #1: share of the fall that came in single-snapshot drops >= 50
for c in ['top1_score','top5_score','top10_score','gold_cutoff_score','top50_score','top100_score']:
    x=d[c].values; dr=[(x[i-1]-x[i],str(d.t.iloc[i])[5:16],round((d.t.iloc[i]-d.t.iloc[i-1]).total_seconds()/3600,1)) for i in range(1,len(x))]
    tot=sum(a for a,_,_ in dr); big=[z for z in dr if z[0]>=50]
    print(c,'total fall',int(tot),'in',len(dr),'steps; steps>=50:',len(big),'sum',int(sum(a for a,_,_ in big)),'| moving steps',sum(1 for a,_,_ in dr if a>0))
    print('   largest:',sorted(big,reverse=True)[:12])
