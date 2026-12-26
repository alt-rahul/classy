"""Assemble the benchmark starts (round 19 vsapack): old records with a known shorter program + today's records."""
import json, subprocess, sys
R = '/home/user/classy/elf'; sys.path.insert(0, R + '/src')
from common import load_puzzles, check
P = {p.id: p for p in load_puzzles()}
ev = [json.loads(l) for l in open(R + '/research/round19/moves/runs/events.jsonl')]
C = json.load(open(R + '/research/round19/moves/data/controls.json'))['controls']
st = json.load(open(R + '/store/best.json'))
old217 = json.loads(subprocess.run(['git', 'show', 'cdf632f:./store/best.json'], cwd=R, capture_output=True, text=True).stdout)['scored_0217']
starts = []
def add(name, pid, prog, target, cls, src):
    e = check(P[pid], prog); assert e is None, (pid, e)
    starts.append(dict(name=name, pid=pid, n0=len(prog), target=target, cls=cls, src=src, prog=prog, record_today=st[pid]['len']))
add('c0217_206', 'scored_0217', old217['prog'], 205, '200+', 'store cdf632f (23 Dec 16:18); public 205 on 24 Dec 05:18; round 18 K3 start')
def ctl(pid): return [c for c in C if c['cls'] == 'A' and c['puzzle'] == pid][0]
for pid in ['scored_0661', 'scored_0594', 'scored_0725', 'scored_0257']:
    c = ctl(pid); band = '200+' if c['old_len'] >= 200 else '150-199'
    add('c%s_%d' % (pid[-4:], c['old_len']), pid, c['old_prog'], c['new_len'], band,
        'controls.json class A %s, store event %s %s' % (c['cid'], c['event']['commit'], c['event']['date'][:16]))
for pid, date, olen in [('scored_0036', '2026-12-22T16', 215), ('scored_0508', '2026-12-23T16', 176), ('scored_0965', '2026-12-23T15', 176)]:
    e = [e for e in ev if e['pid'] == pid and e['date'].startswith(date) and e['old']['len'] == olen][0]
    band = '200+' if olen >= 200 else '150-199'
    add('c%s_%d' % (pid[-4:], olen), pid, e['old']['prog'], e['new']['len'], band, 'moves events.jsonl: store event %s %s, %d -> %d' % (e['commit'], e['date'][:16], olen, e['new']['len']))
for pid in ['scored_0634', 'scored_0508', 'scored_0217']:
    add('t%s_%d' % (pid[-4:], st[pid]['len']), pid, st[pid]['prog'], st[pid]['len'] - 1, 'today', 'store/best.json 25 Dec 22:19 (%s)' % st[pid]['tag'])
for s in starts: print(s['name'], s['n0'], '->', s['target'], s['cls'], 'today', s['record_today'], '|', s['src'])
json.dump(starts, open(R + '/research/round19/vsapack/data/starts.json', 'w'))
