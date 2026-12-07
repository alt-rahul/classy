# Is the 30 Nov dump Su-YongAn's release (suyongan/santa-2026-elf-calculator-125303-programs, Apache 2.0, published 30 Nov 01:58 UTC)?
import sys, pickle, zipfile, csv, io, statistics as st
sys.path.insert(0, '/home/user/classy/elf/research/round10/learn')
from lib import *
csv.field_size_limit(10 ** 8)
S = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rl/'
ev, hist = pickle.load(open(S + 'events.pkl', 'rb'))
H = pickle.load(open(S + 'hist.pkl', 'rb'))
z = zipfile.ZipFile(S + 'sy/d.zip')
SY = {r['id']: json.loads(r['program']) for r in csv.DictReader(io.StringIO(z.read('best_programs.csv').decode()))}
print('suyongan programs', len(SY), 'total', sum(len(v) for v in SY.values()))
dump = [e for e in ev if e['v'] == 436 and e['src'].startswith('alex')]
same = sum(1 for e in dump if SY.get(e['pid']) == e['prog']); sameset = sum(1 for e in dump if frozenset(vals(P[e['pid']], SY[e['pid']]) - set(P[e['pid']].sv)) == e['N'])
print('30 Nov dump events', len(dump), 'gain', sum(e['lo'] - e['ln'] for e in dump), ': identical program to the suyongan file', same, ', identical value set', sameset)
# all events: any identical to suyongan file
allsame = [e for e in ev if SY.get(e['pid']) == e['prog']]
print('all events identical to suyongan file:', len(allsame), 'gain', sum(e['lo'] - e['ln'] for e in allsame), 'credited:', collections.Counter(e['src'].split(' (')[0] for e in allsame).most_common(4))
# suyongan lead over the public frontier just before (last version before 30 Nov 01:58)
import calendar
tcut = calendar.timegm((2026, 11, 30, 1, 58, 0))
before = [h for h in H if h[1] < tcut][-1]; print('frontier version before release: v%d total %d' % (before[0], sum(len(p) for p in before[2].values())))
c = collections.defaultdict(lambda: [0, 0, 0, []])
for pid, pr in SY.items():
    if pid not in P or check(P[pid], pr): continue
    k = cls(pid); d = len(before[2][pid]) - len(pr); c[k][0] += 1
    if d > 0: c[k][1] += 1; c[k][2] += d; c[k][3].append(d)
for k, x in c.items(): print('  class %-5s puzzles %3d  suyongan shorter on %3d by %4d  (step hist %s)' % (k, x[0], x[1], x[2], sorted(collections.Counter(min(d, 6) for d in x[3]).items())))
# ex-dump accounting for random-like
SYset = {e['pid'] + str(e['v']) for e in allsame}
rest = [e for e in ev if e['pid'] + str(e['v']) not in SYset]
print('random-like events excluding the suyongan release:', len(rest), 'gain', sum(e['lo'] - e['ln'] for e in rest), 'step hist', sorted(collections.Counter(min(e['lo'] - e['ln'], 5) for e in rest).items()), 'median jac %.3f' % st.median(e['jac'] for e in rest))
import time
d = collections.Counter()
for e in rest: d[time.strftime('%m-%d', time.gmtime(e['t']))] += e['lo'] - e['ln']
print('  per day:', sorted(d.items()))
late = [e for e in rest if e['t'] > calendar.timegm((2026, 12, 1, 0, 0, 0))]
print('  1-7 Dec (6.46 days): events %d gain %d = %.1f per day; step1 share %.2f; median jac %.3f; credited %s' % (len(late), sum(e['lo'] - e['ln'] for e in late), sum(e['lo'] - e['ln'] for e in late) / 6.46, sum(1 for e in late if e['lo'] - e['ln'] == 1) / len(late), st.median(e['jac'] for e in late), collections.Counter(e['src'].split(' (')[0] for e in late).most_common(6)))
# follow-up: do puzzles hit by the release improve again sooner (fresh-program effect)?
dp = {e['pid'] for e in allsame}
again = sum(1 for e in late if e['pid'] in dp); print('  1-7 Dec events on puzzles the release had changed: %d of %d (release puzzles are %d of 459 random-like)' % (again, len(late), len(dp)))
