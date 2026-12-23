import json,sys
d=json.load(open(sys.argv[1]))
m=d.get('metadata',{}); print({k:m.get(k) for k in ['ref','title','licenseName','enableGpu','enableInternet','datasetDataSources','kernelDataSources','competitionDataSources','language','kernelType','currentVersionNumber','lastRunTime'] if k in m} or list(m))
src=d['blob']['source']
try:
    nb=json.loads(src)
    for i,c in enumerate(nb['cells']):
        s=''.join(c['source']) if isinstance(c['source'],list) else c['source']
        print('\n--- cell %d [%s] %d chars'%(i,c['cell_type'],len(s)))
        print(s[:int(sys.argv[2])])
except Exception as e:
    print('RAW',e); print(src[:int(sys.argv[2])*5])
