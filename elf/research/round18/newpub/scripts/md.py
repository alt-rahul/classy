import json,sys,re
d=json.load(open(sys.argv[1])); lim=int(sys.argv[2]); m=d.get('metadata',{})
print({k:m.get(k) for k in ['ref','enableGpu','enableInternet','datasetDataSources','kernelDataSources','currentVersionNumber','kernelType']})
src=d['blob']['source']
try:
    nb=json.loads(src)
except Exception:
    print('SCRIPT',len(src)); print(src[:lim*3]); sys.exit()
for i,c in enumerate(nb['cells']):
    s=''.join(c['source']) if isinstance(c['source'],list) else c['source']
    if c['cell_type']=='markdown':
        s=re.sub(r'<[^>]+>',' ',s); s=re.sub(r'[ \t]+',' ',s)
        print(f'\n## cell {i} md {len(s)}'); print(s[:lim])
    else:
        print(f'\n-- cell {i} code {len(s)} chars: ',s[:160].replace('\n',' | '))
