# Summarise P1 runs: per run, unique lost-shorter-set events (P1EV), rescues, heavy time, gain; per class, rates per CPU-h.
# usage: python3 -I analyze.py RUN_DIR [TAG_PREFIX ...]      (reads RUN_DIR/<tag>_<k>.err written by chain.py)
# CPU budget per run: 180 s for tags s0sNNN_, 600 s otherwise (the budgets used in queue.sh / queue2.sh).
import sys, re, glob, os, csv, collections
D = sys.argv[1]; prefs = sys.argv[2:] or ['']
cls = {r['id']: ('%d-bit' % {'12': 40, '15': 50, '18': 60}.get(r['digits'], 0)) if r['family'] == 'independent' else r['family']
       for r in csv.DictReader(open('/home/user/classy/elf/research/round9/theory/puzzle_table.csv'))}
agg = collections.defaultdict(lambda: collections.Counter()); arms = collections.defaultdict(lambda: collections.Counter())
for f in sorted(glob.glob(os.path.join(D, '*.err'))):
    tag = os.path.basename(f)[:-4]
    if not any(tag.startswith(p) for p in prefs): continue
    s = open(f).read(); m = re.search(r' (scored_\d+) (\d+) -> (\d+)\n', s)
    if not m: print(tag, 'unfinished'); continue
    pid, n0, n1 = m.group(1), int(m.group(2)), int(m.group(3))
    ev = [l.split() for l in s.splitlines() if l.startswith('P1EV')]
    v = re.search(r'\| prop/s (\d+) .* swap/s (\d+) .* sched (\d+) fail (\d+) .* back (\d+) schedT (\S+)', s)
    rt = re.search(r'runT (\S+)', s); cpu = float(rt.group(1)) if rt else None
    if cpu is None: tl = [l for l in s.splitlines() if l.startswith('  t ')]; cpu = float(tl[-1].split()[1]) if tl else 0
    nres = sum(1 for e in ev if e[e.index('heavy') + 1] == 'OK'); hvt = sum(float(e[e.index('ht') + 1]) for e in ev if 'ht' in e)
    ovs = [int(e[e.index('ov') + 1]) for e in ev]; dlt = [int(e[e.index('best') + 1]) - int(e[e.index('c') + 1]) for e in ev]
    best = [l.split() for l in s.splitlines() if l.startswith('P1BEST')]
    tr = [int(l.split()[5]) - int(l.split()[7]) for l in s.splitlines() if l.startswith('  t ')][1:]   # cost - best at the trace points
    print('%-22s %s %-7s %d -> %d  trace cost-best min %s med %s  events %d rescued %d heavyT %.0f  ov %s  below-best %s  bests %s  prop/s %s swap/s %s sched/fail/back %s/%s/%s' % (
        tag, pid, cls.get(pid, '?'), n0, n1, min(tr) if tr else '-', sorted(tr)[len(tr) // 2] if tr else '-', len(ev), nres, hvt, ovs, dlt, ' '.join('%s@%s%s' % (b[2], b[4], '*' if b[5] == 'heavy' else '') for b in best),
        v.group(1) if v else '-', v.group(2) if v else '-', *(v.groups()[2:5] if v else '---')))
    lv = re.search(r'P1LIVE \S+ rEff (\d+) ovInit (\S+) ovEnd (\S+) checks (\d+) rejected (\d+) rb-undo (\d+) feas (\d+) liveT (\S+)', s)
    if lv: print('    live: rEff %s ovInit %s ovEnd %s checks %s rejected %s undo %s feas %s liveT %s' % lv.groups())
    arm = re.sub(r'_scored_\d+_\d+$', '', tag); g = arms[arm]; g['runs'] += 1; g['gain'] += n0 - n1; g['ev'] += len(ev); g['cpu_s'] += 180 if re.match(r's0s\d+_', tag) else 600
    a = agg[cls.get(pid, '?')]; a['runs'] += 1; a['ev'] += len(ev); a['res'] += nres; a['gain'] += n0 - n1; a['hvt'] += hvt; a['cpu_s'] += 180 if re.match(r's0s\d+_', tag) else 600
for c, a in sorted(agg.items()):
    h = a['cpu_s'] / 3600
    print('%-8s runs %d CPU-h %.2f  unique events %d (%.2f per CPU-h)  rescued %d (%.0f%%)  lost (not rescued) %d (%.2f per CPU-h)  gain %d  heavy time %.0f s (%.1f%%)' % (
        c, a['runs'], h, a['ev'], a['ev'] / h, a['res'], 100.0 * a['res'] / max(1, a['ev']), a['ev'] - a['res'], (a['ev'] - a['res']) / h, a['gain'], a['hvt'], 100 * a['hvt'] / a['cpu_s']))
for arm, g in sorted(arms.items()):
    print('arm %-14s runs %d CPU-min %.0f gain %d lost-set events %d' % (arm, g['runs'], g['cpu_s'] / 60, g['gain'], g['ev']))
