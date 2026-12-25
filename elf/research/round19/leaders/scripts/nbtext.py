import json,sys
j=json.load(open(sys.argv[1])); md=j.get('metadata',{}); print('META', {k:md.get(k) for k in ('ref','title','lastRunTime','currentVersionNumber','licenseName','totalVotes','datasetDataSources','enableGpu')})
src=j.get('blob',{}).get('source','')
try: nb=json.loads(src); cells=nb['cells']
except Exception: print(src[:int(sys.argv[2]) if len(sys.argv)>2 else 5000]); sys.exit()
lim=int(sys.argv[2]) if len(sys.argv)>2 else 3000
for i,c in enumerate(cells):
    s=''.join(c['source']) if isinstance(c['source'],list) else c['source']
    if c['cell_type']=='markdown': print('--- md',i); print(s[:lim])
    else: print('--- code',i,len(s),'chars'); print(s[:300])
