"""Check a `sc.py localtest` run of profile tasks_slowcool_rep16 (kaggle/build/slowcool_local/TAG/):

  python3 research/round16/r7twin/scripts/smokecheck.py kaggle/build/slowcool_local/TAG [..]

Per puzzle: the engine seeds of the A phase (all distinct?), how many came from each start, the gate, the kept seeds,
the B results; then every program the engine wrote (bin/sc/<puzzle>/*.out) and every improved.csv row replayed with
src/common.py check."""
import csv, glob, importlib.util, json, os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common   # noqa: E402
csv.field_size_limit(10 ** 9)
spec = importlib.util.spec_from_file_location('rm', os.path.join(ROOT, 'kaggle/runner.py'))
rm = importlib.util.module_from_spec(spec); spec.loader.exec_module(rm)
P = {p.id: p for p in common.load_puzzles()}
for d in sys.argv[1:]:
    st = json.load(open(os.path.join(d, 'out', 'stats.json'))); sc = st['slowcool']
    cfg = json.load(open(os.path.join(d, 'cfg.json'))); e = cfg['engines'][0]
    print('== %s: T %s s, seeds %s, keep %s, gate after %s at +%s, resume +%s; final %s; done %s gated %s partial %s' % (
        os.path.basename(d), sc['T'], sc['seeds'], sc['keep'], sc.get('seeds_first'), sc.get('gate_above'),
        sc.get('resume_above'), st.get('final'), sc['done'], sc.get('gated'), sc['partial']))
    for k, v in sc['puzzles'].items():
        A = [r for r in sc['runs'] if r[0] == k and r[1] == 'A']
        seeds = [r[2] for r in A]
        per = {}
        for s, i in v.get('a_start', {}).items(): per[i] = per.get(i, 0) + 1
        print('  %s record %s start %s starts %s: A runs %d, distinct seeds %d (%s..%s), why %s' % (
            k, v['record'], v['start'], v.get('starts'), len(A), len(set(seeds)), min(seeds), max(seeds),
            sorted({r[6] for r in A})))
        print('    per start index %s; gate %s; at cut %s; kept %s; B %s; best %s; state %s' % (
            per, v.get('gate'), sorted(x for x in v['a'].values() if x is not None), v['kept'], v['b'], v['best'], v['state']))
        if v.get('a_start'):
            order = sorted(v['a_start'], key=int)
            print('    seed -> start: %s' % ' '.join('%s:%s' % (int(s) - int(order[0]), v['a_start'][s]) for s in order))
    n = bad = 0
    for f in sorted(glob.glob(os.path.join(d, 'bin', 'sc', '*', '*.out'))):
        k = os.path.basename(os.path.dirname(f))
        if k not in P: continue
        for q in rm.sc_parse(f, k):
            n += 1; err = common.check(P[k], q)
            if err: bad += 1; print('    INVALID %s %s: %s' % (k, os.path.basename(f), err))
    rows = list(csv.DictReader(open(os.path.join(d, 'out', 'improved.csv'), newline='', encoding='utf-8')))
    rbad = sum(1 for r in rows if common.check(P[r['id']], json.loads(r['program'])) is not None)
    print('  engine programs replayed: %d, invalid %d; improved.csv rows %d, invalid %d; runner invalid count %s' % (
        n, bad, len(rows), rbad, st['arms'].get('slowcool@slowcool', {}).get('invalid')))
