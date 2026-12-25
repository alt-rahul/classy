import sys, zipfile, io, json, collections
sys.path.insert(0,'/tmp/claude-0/s/149967386956/scratchpad/pylib')
import pyarrow.parquet as pq, pandas as pd
R='/home/user/classy/elf/research/'
d=pq.read_table(R+'round18/newpub/x/lbhist/leaderboard_history.parquet').to_pandas()
d['t']=pd.to_datetime(d.snapshot_timestamp.str.replace(' UTC',''))
for z in sys.argv[1:]:
    f=zipfile.ZipFile(z); n=f.namelist()[0]
    e=pd.read_csv(io.BytesIO(f.read(n))); ts=n.split('publicleaderboard-')[1][:19]
    e['t']=pd.to_datetime(ts[:10]+' '+ts[11:].replace('-',':')); d=pd.concat([d,e],ignore_index=True)
d=d[d.TeamName!='sample_submission.csv']
snaps=sorted(d.t.unique()); last=snaps[-1]
L=d[d.t==last].sort_values('Score').reset_index(drop=True); L['rk']=range(1,len(L)+1)
top=L.head(40)
print('== members / submissions / last submission (last snapshot %s)'%last)
for _,r in top.iterrows():
    print(r.rk, r.TeamName, '|', r.TeamMemberUserNames, '|', r.SubmissionCount, '|', r.LastSubmissionDate, '|', r.Score)
n=top.head(25).TeamMemberUserNames.fillna('').map(lambda m: len(m.split(',')))
print('top25 team sizes', collections.Counter(n)); print('top25 subs: median', top.head(25).SubmissionCount.median(), 'under 20:', (top.head(25).SubmissionCount<20).sum())
# identical scores inside top 60
c=L.head(60).groupby('Score').TeamName.apply(list); print('ties top60:', {k:v for k,v in c.items() if len(v)>1})
# per-team history: first appearance, score at first appearance vs public, biggest single-snapshot drops
h=d[d.TeamId.isin(top.TeamId)].sort_values(['TeamId','t'])
print('\n== first appearance and largest drops between consecutive snapshots')
for _,r in top.iterrows():
    x=h[h.TeamId==r.TeamId][['t','Score','SubmissionCount']].drop_duplicates('t')
    x=x[x.Score<200000]
    if len(x)==0: continue
    dr=(x.Score.shift(1)-x.Score); gap=(x.t-x.t.shift(1)).dt.total_seconds()/3600
    big=sorted([(int(a),str(t)[5:16],round(g,1)) for a,t,g in zip(dr.fillna(0),x.t,gap.fillna(0)) if a>=150],reverse=True)[:6]
    # dense window 24 Nov-10 Dec: share of total drop that came in steps >=100 per 2h snapshot
    w=x[x.t<'2026-12-10 03:00']; dw=(w.Score.shift(1)-w.Score).fillna(0)
    tot=dw.sum(); j=dw[dw>=100].sum()
    days=w.t.dt.date.nunique(); act=(dw>0).sum()
    print(r.rk, str(r.TeamName)[:20], 'first', str(x.t.iloc[0])[5:16], int(x.Score.iloc[0]), '| dense: total', int(tot), 'in jumps>=100:', int(j), 'moving snaps', int(act), 'of', len(w), '| big', big)
