import json, sys, os
d = sys.argv[1]
try:
    j = json.load(open(os.path.join(d, 'pull.json')))
except Exception as e:
    print(d, 'bad json', e); sys.exit()
md = j.get('metadata', {}); src = j.get('blob', {}).get('source', '')
out = []
try:
    nb = json.loads(src)
    for c in nb.get('cells', []):
        s = c.get('source'); s = ''.join(s) if isinstance(s, list) else s
        out.append('#### [%s]\n%s\n' % (c.get('cell_type'), s))
    txt = '\n'.join(out)
except Exception:
    txt = src
open(os.path.join(d, 'nb.txt'), 'w').write(txt)
print(os.path.basename(d), '| lic', md.get('licenseName') or md.get('license'), '| ds', md.get('datasetDataSources'), '| ks', md.get('kernelDataSources'), '| chars', len(txt), '| accel', md.get('enableGpu'), md.get('machineShape'))
