# traj.py - gold-zone trajectories from mahdiseddigh's leaderboard history (CC0) + a later leaderboard csv
import sys, zipfile, io, csv, json, bisect, datetime as dt
sys.path.insert(0,'/tmp/claude-0/s/149967386956/scratchpad/pylib')
import pyarrow.parquet as pq, pandas as pd
R='/home/user/classy/elf/research/'
d=pq.read_table(R+'round18/newpub/x/lbhist/leaderboard_history.parquet').to_pandas()
d['t']=pd.to_datetime(d.snapshot_timestamp.str.replace(' UTC',''))
extra=sys.argv[1:]  # zip paths of later leaderboards
for z in extra:
    f=zipfile.ZipFile(z); n=f.namelist()[0]
    e=pd.read_csv(io.BytesIO(f.read(n)))
    ts=n.split('publicleaderboard-')[1][:19]
    ts=ts[:10]+' '+ts[11:].replace('-',':')
    e['t']=pd.to_datetime(ts); d=pd.concat([d,e],ignore_index=True)
d=d[d.TeamName!='sample_submission.csv']
# public frontier (goodpjw public_history_ts.csv, Apache 2.0, KST)
f=zipfile.ZipFile(R+'round18/newpub/dl/ds_gp/ds.zip')
pf=pd.read_csv(io.BytesIO(f.read('public_history_ts.csv')))
pf['t']=pd.to_datetime(pf.time_kst)-pd.Timedelta(hours=9)
pt=list(pf.t); pv=list(pf.total)
def pub(t):
    i=bisect.bisect_right(pt,t)-1
    return pv[max(i,0)] if i>=0 else None
snaps=sorted(d.t.unique())
last=snaps[-1]
L=d[d.t==last].sort_values('Score').reset_index(drop=True)
L['rk']=range(1,len(L)+1)
top=L.head(40)
# daily grid: last snapshot of each day
days={}
for s in snaps: days[str(s)[:10]]=s
grid=[days[k] for k in sorted(days)]
piv=d[d.t.isin(grid)].pivot_table(index='TeamId',columns='t',values='Score',aggfunc='min')
out={'grid':[str(g) for g in grid],'public':[pub(g) for g in grid],'teams':[]}
print('snapshots',len(snaps),'last',last,'teams',len(L))
print('public at grid:',dict(zip([str(g)[5:10] for g in grid],out['public'])))
hdr=['rk','team','n','subs']+[str(g)[5:10] for g in grid]
print(' | '.join(hdr))
for _,r in top.iterrows():
    m=r.TeamMemberUserNames; n=len(str(m).split(',')) if isinstance(m,str) else 0
    row=[piv.loc[r.TeamId].get(g) if r.TeamId in piv.index else None for g in grid]
    out['teams'].append({'rk':int(r.rk),'team':r.TeamName,'members':m,'n':n,'subs':int(r.SubmissionCount),'last':r.LastSubmissionDate,'scores':[None if pd.isna(x) else int(x) for x in row]})
    print(' | '.join([str(r.rk),str(r.TeamName)[:18],str(n),str(r.SubmissionCount)]+['' if pd.isna(x) else str(int(x)) for x in row]))
# lines by snapshot
print('\nlines: date, #1, rank10, rank25, public, lead25, lead10, lead1, teams')
lines=[]
for g in grid:
    s=sorted(d[d.t==g].Score)
    p=pub(g)
    if len(s)<30: continue
    lines.append([str(g),s[0],s[9],s[24],p,len(s)])
    print(str(g)[:16],s[0],s[9],s[24],p,(p-s[24]) if p else None,(p-s[9]) if p else None,(p-s[0]) if p else None,len(s))
out['lines']=lines
json.dump(out,open(R+'round19/leaders/data/traj.json','w'),indent=0)
