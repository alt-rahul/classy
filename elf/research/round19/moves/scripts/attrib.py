"""Attribute each improvement event to an origin using the sources.csv snapshots of
ishankarnick/santa-2026-frontier-programs (Apache 2.0) that the hourly pass left in the scratchpad.
Read as data only."""
import csv, glob, os, json, collections
SC='/tmp/claude-0/s/149967386956/scratchpad'
files=sorted(glob.glob(SC+'/tmp.*/sources.csv'), key=os.path.getmtime)
m={}  # (pid,len) -> (source, mtime of first snapshot)
for f in files:
    t=os.path.getmtime(f)
    try:
        for r in csv.DictReader(open(f, encoding='utf-8', errors='replace')):
            k=(r['id'], int(r['instructions']))
            if k not in m: m[k]=(r['source'], t)
    except Exception as e:
        print('skip', f, e)
print(len(files), 'snapshots', len(m), 'pairs', os.path.getmtime(files[0]), os.path.getmtime(files[-1]))
OUT='/home/user/classy/elf/research/round19/moves/runs/attrib.json'
json.dump({'%s|%d'%k: v[0] for k,v in m.items()}, open(OUT,'w'))
