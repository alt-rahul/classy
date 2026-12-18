"""All distinct programs per puzzle over the git history of store/best.json (as sc.py history()), plus the teammate
branch store given as argv[2]. Writes argv[1] (full, large: keep outside git) and data/hist_summary.json (lengths only).
python3 research/round16/scplan/scripts/hist.py OUT.json [EXTRA_STORE.json]"""
import json, os, subprocess, sys, hashlib
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
ph = lambda prog: hashlib.sha1(json.dumps(prog, separators=(',', ':')).encode()).hexdigest()[:12]
revs = subprocess.run(['git', '-C', ROOT, 'log', '--format=%H %ct', '--', 'store/best.json'], capture_output=True, text=True, check=True).stdout.split('\n')
seen = {}
for r in reversed([r.split() for r in revs if r.strip()]):
    txt = subprocess.run(['git', '-C', ROOT, 'show', '%s:./store/best.json' % r[0]], capture_output=True, text=True).stdout
    try: d = json.loads(txt)
    except ValueError: continue
    for k, v in d.items():
        prog = v.get('prog') if isinstance(v, dict) else None
        if isinstance(prog, list):
            seen.setdefault(k, {}).setdefault(ph(prog), [len(prog), int(r[1]), r[0][:7], v.get('tag', ''), prog])
if len(sys.argv) > 2:
    for k, v in json.load(open(sys.argv[2])).items():
        seen.setdefault(k, {}).setdefault(ph(v['prog']), [v['len'], 2 ** 31, 'teammate', v.get('tag', ''), v['prog']])
json.dump(seen, open(sys.argv[1], 'w'), separators=(',', ':'))
json.dump({k: sorted([c[:4] for c in v.values()]) for k, v in seen.items()}, open(os.path.join(H, '../data/hist_summary.json'), 'w'), separators=(',', ':'))
print(len(revs), 'revs', sum(len(v) for v in seen.values()), 'programs')
