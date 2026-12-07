"""Dump a Kaggle kernels/pull JSON (untrusted): metadata, then cells. Usage: python3 -I nbdump.py k.json [outdir]
With outdir: writes cell%02d.<md|py> files (text only, nothing executed) plus meta.json."""
import json, os, re, sys
p = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else None
d = json.load(open(p))
md = d.get('metadata', {})
src = d.get('blob', {}).get('source', '')
meta = {k: md.get(k) for k in ('ref', 'title', 'lastRunTime', 'currentVersionNumber', 'datasetDataSources',
                               'kernelDataSources', 'enableGpu', 'enableInternet', 'machineShape', 'language', 'kernelType')}
print('META', json.dumps(meta))
try:
    nb = json.loads(src)
    cells = nb.get('cells', [])
except Exception:
    cells = [{'cell_type': 'code', 'source': src}]
if out:
    os.makedirs(out, exist_ok=True)
    json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)
for i, c in enumerate(cells):
    s = c.get('source', '')
    s = ''.join(s) if isinstance(s, list) else s
    kind = 'md' if c.get('cell_type') == 'markdown' else 'py'
    s2 = re.sub(r'data:image[^"\')]{200,}', '<img>', s)
    print(f'--- cell {i} {kind} {len(s)} chars: {s2[:150]!r}')
    if out:
        open(os.path.join(out, f'cell{i:02d}.{kind}.txt'), 'w').write(s)
