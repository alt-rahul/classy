#!/usr/bin/env python3
"""Tests for kaggle/runner.py SlowCool.done: no B phase when all seeds agree at the cut (skip_b_agree), the reheat
rule (reheat_lo -99), and the round-3 pass rules (seeds_first / gate_above / resume_above, per-seed starts). No engine
runs: run_A / run_B / run_R are replaced by stubs, so this tests the driver's state machine (next_job, done, worker,
write) on a real SlowCool built from real puzzles and start programs.
Usage: python3 research/round16/scimpl/test_skipb.py
"""
import collections, glob, importlib.util, json, os, shutil, sys, tempfile, threading, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
ELF = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
KDIR = os.path.join(ELF, 'kaggle')
spec = importlib.util.spec_from_file_location('runner_mod', os.path.join(KDIR, 'runner.py'))
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)
rm.log = lambda *a: None
FAILS = []
TMP = tempfile.mkdtemp(prefix='scimpl_sb_')


def check(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond:
        FAILS.append(msg)


def bare(seeds=8, keep=2, lo=-99, hi=3, skip=True, work=None, first=None, gate=None, resume=None):
    """A SlowCool with only what done() reads."""
    S = rm.SlowCool.__new__(rm.SlowCool)
    S.lock, S.running, S.seeds, S.keep, S.cut, S.work = threading.Lock(), 0, seeds, keep, 0.4, work or TMP
    S.bq, S.rq, S.rh_lo, S.rh_hi, S.skip_b, S.dirty = [], [], lo, hi, skip, False
    S.aq, S.seeds_first, S.gate_above, S.resume_above = [], first, gate, resume
    return S


def item(base, seeds=8, k='p'):
    return {'k': k, 'base': base, 'seeds': [100 + j for j in range(seeds)], 'a': {}, 'kept': [], 'b': {}, 'b_left': 0,
            'r': None, 'bestp': None, 'state': 'A', 'killed': 0, 'gate': None, 'a_started': seeds}


def feed(S, it, vals):
    for s, v in zip(it['seeds'], vals):
        S.running += 1
        if v is not None and (it['bestp'] is None or v < len(it['bestp'])):
            it['bestp'] = [['x', 0, 0, 0]] * v
        S.done('A', it, s, v, True)


def unit():
    S = bare(); it = item(120); feed(S, it, [120] * 8)
    check(it['state'] == 'done' and it['kept'] == [] and S.bq == [] and 't1' in it,
          'all 8 seeds at 120: pass done at the cut, nothing kept, no B job queued')
    check(len(S.rq) == 1 and S.rq[0][0] == 'R' and S.rq[0][2] == 100 + 7919 and it['r'] == 'queued',
          'reheat_lo -99: the agreed result (at the record) gets the one reheat, same seed rule as after B')
    S = bare(lo=1); it = item(120); feed(S, it, [120] * 8)
    check(it['state'] == 'done' and S.rq == [] and it['r'] is None, 'reheat_lo 1: a result at the record gets none')
    S = bare(lo=1); it = item(125); feed(S, it, [126] * 8)
    check(it['state'] == 'done' and len(S.rq) == 1, 'reheat_lo 1: a result 1 above the record (scored_0477) still does')
    S = bare(lo=1); it = item(140); feed(S, it, [120] * 8)
    check(S.rq == [], 'reheat_lo 1: a result 20 below the record gets none')
    S = bare(); it = item(140); feed(S, it, [120] * 8)
    check(len(S.rq) == 1, 'reheat_lo -99: a result 20 below the record gets one')
    work = os.path.join(TMP, 'w'); os.makedirs(work)
    S = bare(work=work); it = item(120)
    ckd = os.path.join(work, 'p', 'ck'); os.makedirs(ckd)
    for s in it['seeds']:
        open(os.path.join(ckd, 'p_%d.ck' % s), 'w').write('1 1 1 END')
    feed(S, it, [121, 120, 122, 120, 123, 121, 121, 124])
    check(it['state'] == 'B' and it['kept'] == [101, 103] and [j[2] for j in S.bq] == [101, 103] and S.rq == [],
          'seeds disagree: the best 2 kept and queued for B, as before')
    check(sorted(os.listdir(ckd)) == ['p_101.ck', 'p_103.ck'], 'checkpoints of the dropped seeds removed, kept ones stay')
    shutil.rmtree(work)
    S = bare(); it = item(120); feed(S, it, [120, 120, None, 120, 120, 120, 120, 120])
    check(it['state'] == 'B' and len(it['kept']) == 2, 'one seed without a result: not "all agree", B as before')
    S = bare(skip=False); it = item(120); feed(S, it, [120] * 8)
    check(it['state'] == 'B' and len(S.bq) == 2, 'skip_b_agree false: B as before')
    S = bare(seeds=2, keep=2); it = item(120, seeds=2); feed(S, it, [120, 120])
    check(it['state'] == 'B' and len(S.bq) == 2, 'seeds <= keep: never skipped (every seed is kept anyway)')
    S = bare(); it = item(120); feed(S, it, [120] * 7)
    check(it['state'] == 'A' and S.bq == [] and S.rq == [], 'nothing decided before the 8th seed is ranked')
    check(S.running == 0, 'running count balanced')


def rules():
    """seeds_first 4, gate_above 4, resume_above 2 (scplan NOTES 4 and 5.2)."""
    R = lambda **kw: bare(lo=1, hi=0, first=4, gate=4, resume=2, **kw)
    S = R(); it = item(120); feed(S, it, [125, 124, 127, 130])
    check(it['state'] == 'gated' and it['gate'] == {'seeds': 4, 'best': 124, 'above': 4, 'gated': True} and S.aq == []
          and S.bq == [] and 't1' in it, 'best of the first 4 at +4: gated, no more seeds, no B')
    S = R(); it = item(120); feed(S, it, [125, 123, 127, 130])
    check(it['state'] == 'A' and it['gate']['gated'] is False and [j[2] for j in S.aq] == [104, 105, 106, 107]
          and all(j[0] == 'A' and j[1] is it for j in S.aq), 'best at +3: not gated, seeds 5-8 queued in aq')
    feed2 = lambda S, it, vals: [S.done('A', it, s, v, True) for s, v in zip(it['seeds'][4:], vals) if not S.__setattr__(
        'running', S.running + 1)]
    feed2(S, it, [122, 121, 125, 130])
    check(it['state'] == 'B' and it['kept'] == [105, 104] and [j[2] for j in S.bq] == [105, 104],
          'second batch at +2 and +1: both resumed (within 2 of the record), best first')
    S = R(); it = item(120); feed(S, it, [123, 125, 126, 127]); feed2(S, it, [124, 123, 125, 129])
    check(it['state'] == 'done' and it['kept'] == [] and S.bq == [] and 't1' in it,
          'all 8 at +3 or more: nothing resumed, pass done (not failed, not partial)')
    S = R(); it = item(120); feed(S, it, [123, 125, 126, 127]); feed2(S, it, [122, 123, 125, 129])
    check(it['state'] == 'B' and it['kept'] == [104], 'one seed within 2: only that one resumed (at most keep 2)')
    S = R(); it = item(120); feed(S, it, [119, 118, 126, 127]); feed2(S, it, [117, 120, 125, 129])
    check(it['kept'] == [104, 101], 'below the record: the best 2 as before (keep 2 caps the count)')
    S = R(); it = item(120); feed(S, it, [None, None, None, None])
    check(it['state'] == 'A' and len(S.aq) == 4 and it['gate']['best'] is None, 'no result in the first 4: not gated')
    S = R(); it = item(120); feed(S, it, [121, 121, 121, 121]); feed2(S, it, [121, 121, 121, 121])
    check(it['state'] == 'done' and it['kept'] == [], 'all 8 agree at +1 (C2 rule): done at the cut')
    S = bare(lo=1, hi=0, gate=4); it = item(120); feed(S, it, [124, 125, 126, 127, 128, 129, 130, 131])
    check(it['state'] == 'gated' and S.aq == [] and S.bq == [], 'gate_above without seeds_first: gate on all 8')
    S = bare(lo=1, hi=0, resume=2); it = item(120); feed(S, it, [123, 122, 125, 126, 127, 128, 129, 130])
    check(it['state'] == 'B' and it['kept'] == [101], 'resume_above alone: only seeds within 2 resumed')
    check(S.running == 0, 'running count balanced')
    # stats lists
    S = R(); its = [item(120, k='g'), item(120, k='d'), item(120, k='b'), item(120, k='q')]
    feed(S, its[0], [125, 126, 127, 128]); feed(S, its[1], [123] * 4); feed2(S, its[1], [124, 125, 126, 127])
    feed(S, its[2], [121] * 4); feed2(S, its[2], [122, 123, 124, 125]); its[3]['state'] = 'queued'
    for it in its: it.update(start=[['x', 0, 0, 0]] * 130, src='')
    S.items, S.T, S.march, S.reheat_s = its, 1200, 'x', 0
    S.base = S.best = {it['k']: [['x', 0, 0, 0]] * 120 for it in its}
    S.credits, S.timeline, S.spent, S.runs, S.cur = {}, [], {}, [], 4
    S.st = {f: 0 for f in ('runs', 'cpu_s', 'gain', 'hits', 'lin_gain', 'lin_hits', 'invalid', 'walks')}
    S.ename, S.arm, S.workers, S.cfg, S.outdir = 'slowcool', 'slowcool@slowcool', 4, {}, tempfile.mkdtemp(dir=TMP)
    sc = S.write()['slowcool']
    check(sc['done'] == ['g', 'd'] and sc['gated'] == ['g'] and sc['partial'] == ['b'] and sc['not_started'] == ['q'],
          'stats.json: gated counts as done and is listed in gated; a puzzle in B is partial (%s)' % {
              x: sc[x] for x in ('done', 'gated', 'partial', 'not_started')})
    check(sc['puzzles']['g']['gate']['gated'] is True and sc['puzzles']['d']['gate']['gated'] is False
          and (sc['seeds_first'], sc['gate_above'], sc['resume_above']) == (4, 4, 2), 'stats.json: gate decision per puzzle')
    S = bare(); S.items, S.T, S.march, S.reheat_s = [], 0, 'x', 0
    S.base = S.best = {}; S.credits, S.timeline, S.spent, S.runs, S.cur = {}, [], {}, [], 0
    S.st = {f: 0 for f in ('runs', 'cpu_s', 'gain', 'hits', 'lin_gain', 'lin_hits', 'invalid', 'walks')}
    S.ename, S.arm, S.workers, S.cfg, S.outdir = 'slowcool', 'slowcool@slowcool', 4, {}, tempfile.mkdtemp(dir=TMP)
    sc = S.write()['slowcool']
    check('gated' not in sc and 'gate_above' not in sc, 'stats.json without the rules: no new keys')


def profiles_reheat_off():
    for fn in sorted(glob.glob(os.path.join(KDIR, 'slowcool', 'profile_*.json'))):
        for name, p in json.load(open(fn)).items():
            e = p['engines'][0]
            S = bare(lo=int(e['reheat_lo']), hi=int(e['reheat_hi'])); it = item(120); feed(S, it, [110] * 8)
            S2 = bare(lo=int(e['reheat_lo']), hi=int(e['reheat_hi'])); it2 = item(120); feed(S2, it2, [121] * 8)
            check(S.rq == [] and S2.rq == [], '%s: reheat off (reheat_lo %s, reheat_hi %s): no reheat below or above '
                                             'the record' % (name, e['reheat_lo'], e['reheat_hi']))


def round1():
    """Round 1 (5 kernels, 45 puzzles): which puzzles the rule would have finished at the cut."""
    fs = sorted(glob.glob(os.path.join(ELF, 'research', 'round16', 'sccap', 'data', 'kout', '*__stats.json')))
    hit, n, bgain = [], 0, 0
    for fn in fs:
        d = json.load(open(fn)).get('slowcool')
        if not isinstance(d, dict): continue
        for k, v in d['puzzles'].items():
            if len(v['a']) != 8: continue
            n += 1
            S = bare(lo=1); it = item(v['record'], k=k)
            it['seeds'] = sorted(int(s) for s in v['a'])
            feed(S, it, [v['a'][str(s)] for s in it['seeds']])
            if it['state'] == 'done':
                hit.append(k)
                bgain += min(v['a'].values()) - min(x for x in v['b'].values() if x is not None)
    print('  round 1: %d puzzles, finished at the cut: %s' % (n, ', '.join(hit)))
    check(n == 45 and sorted(hit) == sorted(['scored_0517', 'scored_0007', 'scored_0477', 'scored_0016', 'scored_0731',
                                             'scored_0791']), 'round 1: the 6 puzzles of NOTES C2 are the ones skipped')
    check(bgain == 0, 'round 1: their B runs gained nothing (sum of gains %d)' % bgain)


def machine():
    """The whole driver loop (worker threads, next_job, done, write) with stub engine runs."""
    P = {}
    import csv
    with open(os.path.join(ELF, 'data', 'puzzles.csv'), newline='', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            P[r['id']] = rm.Puz(r)
    q = {it['k']: it for it in json.load(open(os.path.join(KDIR, 'slowcool', 'queue.json')))['items']}
    ids = ['scored_0399', 'scored_0193', 'scored_0472', 'scored_0016']
    start = {k: q[k]['start'] for k in ids}   # kernel record = the start, as in sc.py localtest
    e = dict(json.load(open(os.path.join(KDIR, 'slowcool', 'profile_tasks_slowcool.json')))['tasks_slowcool']['engines'][0])
    e.update(reheat_lo=-99, reheat_hi=3)   # the profiles have reheat off; switched on here to test the reheat path
    tmp = tempfile.mkdtemp(prefix='scimpl_sm_')
    cfg = {'tasks': [{'k': k, 'start': q[k]['start'], 'start_src': q[k]['src']} for k in ids], 'budget_s': 3600,
           'workers': 3, 'seed': 1}
    S = rm.SlowCool(cfg, [os.path.join(ELF, 'data')], tmp, P, start, os.path.join(tmp, 'bin'), e, '/nonexistent')
    S.T = 50.0
    rec = {'A': [], 'B': [], 'R': []}
    # puzzles 0399 and 0016: all seeds agree; 0193 and 0472: seeds differ
    vals = {'scored_0399': [21] * 8, 'scored_0016': [120] * 8, 'scored_0193': [113, 114, 115, 115, 115, 116, 118, 119],
            'scored_0472': [22, 21, 22, 22, 23, 22, 22, 21]}

    def stub(kind):
        def run(self, it, seed, prog):
            time.sleep(0.02)
            with self.lock:
                rec[kind].append((it['k'], seed))
                L = vals[it['k']][it['seeds'].index(seed)] if kind == 'A' else min(vals[it['k']]) - (kind == 'B')
                if it['bestp'] is None or L < len(it['bestp']): it['bestp'] = [['x', 0, 0, 0]] * L
            return L, True
        return run
    for kind in 'ABR':
        setattr(S, 'run_' + kind, types.MethodType(stub(kind), S))
    th = [threading.Thread(target=S.worker, daemon=True) for _ in range(S.workers)]
    for t in th: t.start()
    for t in th: t.join(60)
    st = S.write(final=True)['slowcool']
    pz = st['puzzles']
    check(not any(t.is_alive() for t in th), 'worker threads end when the work is done')
    check(len(rec['A']) == 32, 'A runs: 8 per puzzle (%d)' % len(rec['A']))
    check(sorted({k for k, _ in rec['B']}) == ['scored_0193', 'scored_0472'] and len(rec['B']) == 4,
          'B runs only for the 2 puzzles whose seeds disagree (%s)' % rec['B'])
    check(st['done'] == ids and st['partial'] == [] and st['not_started'] == [], 'stats.json: all 4 passes done')
    check(pz['scored_0399']['kept'] == [] and pz['scored_0399']['b'] == {} and pz['scored_0399']['t1'] is not None,
          'stats.json for a skipped puzzle: kept [], b {}, t1 set')
    check(sorted(k for k, _ in rec['R']) == sorted(ids), 'reheat_lo -99: each of the 4 finished passes reheated once '
                                                         '(results below the kernel record)')
    shutil.rmtree(tmp, ignore_errors=True)


def machine_rules():
    """The driver loop with the round-3 profile tasks_slowcool_l12 (pass rules, fixed T) and per-seed starts."""
    import csv
    P = {}
    with open(os.path.join(ELF, 'data', 'puzzles.csv'), newline='', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            P[r['id']] = rm.Puz(r)
    q = {it['k']: it for it in json.load(open(os.path.join(KDIR, 'slowcool', 'queue.json')))['items']}
    st = json.load(open(os.path.join(ELF, 'store', 'best.json')))
    ids = ['scored_0399', 'scored_0193', 'scored_0472', 'scored_0016']
    start = {k: q[k]['start'] for k in ids}
    e = dict(json.load(open(os.path.join(KDIR, 'slowcool', 'profile_tasks_slowcool_l12.json')))['tasks_slowcool_l12']['engines'][0])
    check((e['seeds_first'], e['gate_above'], e['resume_above'], e['cool_s_min'], e['cool_s_max'], e['reheat_lo'],
           e['reheat_hi']) == (4, 4, 2, 3600, 3600, 1, 0), 'profile tasks_slowcool_l12: rules 4/4/2, T fixed at 3600, reheat off')
    bad = list(st['scored_0193']['prog']); bad = bad[:-1]   # a broken program (last instruction missing)
    tasks = [{'k': k, 'start': q[k]['start'], 'start_src': q[k]['src']} for k in ids]
    tasks[1]['starts'] = [q['scored_0193']['start'], st['scored_0193']['prog']]      # two valid starts
    tasks[2]['starts'] = [q['scored_0472']['start'], bad if P['scored_0472'].check(bad) else None]   # one invalid
    tmp = tempfile.mkdtemp(prefix='scimpl_sr_')
    cfg = {'tasks': tasks, 'budget_s': 7200, 'workers': 3, 'seed': 1}
    S = rm.SlowCool(cfg, [os.path.join(ELF, 'data')], tmp, P, start, os.path.join(tmp, 'bin'), e, '/nonexistent')
    S.T = 50.0
    check((S.seeds_first, S.gate_above, S.resume_above) == (4, 4, 2), 'SlowCool reads the rules from the engine object')
    it193 = [it for it in S.items if it['k'] == 'scored_0193'][0]; it472 = [it for it in S.items if it['k'] == 'scored_0472'][0]
    check(it193['starts'] is not None and len(it193['starts']) == 2 and it472['starts'] is None,
          'starts: two valid kept; one valid + one invalid -> single start')
    check([S.seed_start(it193, s)[0] for s in it193['seeds']] == [0, 0, 0, 0, 1, 1, 1, 1]
          and S.seed_start(it193, it193['seeds'][5])[1] is it193['starts'][1], 'seed j starts from starts[j * 2 // 8]')
    order, rec = [], {'A': [], 'B': [], 'R': []}
    # 0399: gated (+5 at best of 4); 0193: continues, 2 resumed; 0472: continues, none within 2; 0016: all agree
    rel = {'scored_0399': [5, 6, 7, 5], 'scored_0193': [3, 4, 5, 6, 1, 2, 4, 5], 'scored_0472': [3, 3, 4, 5, 3, 4, 6, 7],
           'scored_0016': [0] * 8}

    def stub(kind):
        def run(self, it, seed, prog):
            time.sleep(0.02)
            with self.lock:
                j = it['seeds'].index(seed)
                order.append((it['k'], kind, j, self.seed_start(it, seed)[0]))
                rec[kind].append((it['k'], seed))
                L = it['base'] + rel[it['k']][j] if kind == 'A' else it['base'] + min(rel[it['k']]) - 1
                if it['bestp'] is None or L < len(it['bestp']): it['bestp'] = [['x', 0, 0, 0]] * L
            return L, True
        return run
    for kind in 'ABR':
        setattr(S, 'run_' + kind, types.MethodType(stub(kind), S))
    th = [threading.Thread(target=S.worker, daemon=True) for _ in range(S.workers)]
    for t in th: t.start()
    for t in th: t.join(60)
    st2 = S.write(final=True)['slowcool']
    pz = st2['puzzles']
    check(not any(t.is_alive() for t in th), 'worker threads end')
    nA = collections.Counter(k for k, _ in rec['A'])
    check(nA == {'scored_0399': 4, 'scored_0193': 8, 'scored_0472': 8, 'scored_0016': 8}, 'A runs: 4 for the gated '
          'puzzle, 8 for the others (%s)' % dict(nA))
    check(sorted(k for k, _ in rec['B']) == ['scored_0193', 'scored_0193'] and rec['R'] == [],
          'B only for scored_0193 (2 seeds within 2 of the record); no reheat')
    check(st2['done'] == ids and st2['gated'] == ['scored_0399'] and st2['partial'] == [] and st2['not_started'] == [],
          'stats.json: all 4 done, scored_0399 gated (%s)' % {x: st2[x] for x in ('done', 'gated', 'partial')})
    check(pz['scored_0193']['starts'] == [len(q['scored_0193']['start']), len(st['scored_0193']['prog'])]
          and pz['scored_0193']['a_start'] == {str(s): (0 if i < 4 else 1) for i, s in enumerate(it193['seeds'])}
          and 'starts' not in pz['scored_0399'], 'stats.json: start lengths and the start index of every seed')
    # a second batch goes before the first batch of a later puzzle
    firstA = {}
    for i, (k, kind, j, si) in enumerate(order):
        if kind == 'A': firstA.setdefault((k, j >= 4), i)
    check(firstA[('scored_0193', True)] < firstA[('scored_0016', False)] or
          firstA[('scored_0193', True)] < firstA[('scored_0472', False)],
          'the second batch of scored_0193 starts before a later puzzle opens')
    # the opening guard: with a gate, a puzzle opens only if two batches to the cut and B fit
    S2 = rm.SlowCool(dict(cfg, tasks=tasks[:1]), [os.path.join(ELF, 'data')], tmp, P, start, os.path.join(tmp, 'bin2'), e, '/x')
    S2.T = 1000.0; fin = float(e.get('fin_est_s', 40))
    S2.hard = time.time() + (1 + S2.cut) * S2.T + 2 * fin + 50
    check(S2.next_job() is None, 'gate profile: no new puzzle when 1.4 T + 2 finishes + 60 s do not fit')
    S2 = rm.SlowCool(dict(cfg, tasks=tasks[:1]), [os.path.join(ELF, 'data')], tmp, P, start, os.path.join(tmp, 'bin2'), e, '/x')
    S2.T = 1000.0; S2.hard = time.time() + (1 + S2.cut) * S2.T + 2 * fin + 90
    j = S2.next_job()
    check(j is not None and j[0] == 'A', 'gate profile: a puzzle opens when they fit')
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    try:
        unit(); rules(); profiles_reheat_off(); round1(); machine(); machine_rules()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print('\n%d failed' % len(FAILS) if FAILS else '\nall passed')
    sys.exit(1 if FAILS else 0)
