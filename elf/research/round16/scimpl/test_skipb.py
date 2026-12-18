#!/usr/bin/env python3
"""Tests for kaggle/runner.py SlowCool.done: no B phase when all seeds agree at the cut (skip_b_agree), and the reheat
rule (reheat_lo -99). No engine runs: run_A / run_B / run_R are replaced by stubs, so this tests the driver's state
machine (next_job, done, worker, write) on a real SlowCool built from real puzzles and start programs.
Usage: python3 research/round16/scimpl/test_skipb.py
"""
import glob, importlib.util, json, os, shutil, sys, tempfile, threading, time, types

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


def bare(seeds=8, keep=2, lo=-99, hi=3, skip=True, work=None):
    """A SlowCool with only what done() reads."""
    S = rm.SlowCool.__new__(rm.SlowCool)
    S.lock, S.running, S.seeds, S.keep, S.cut, S.work = threading.Lock(), 0, seeds, keep, 0.4, work or TMP
    S.bq, S.rq, S.rh_lo, S.rh_hi, S.skip_b, S.dirty = [], [], lo, hi, skip, False
    return S


def item(base, seeds=8, k='p'):
    return {'k': k, 'base': base, 'seeds': [100 + j for j in range(seeds)], 'a': {}, 'kept': [], 'b': {}, 'b_left': 0,
            'r': None, 'bestp': None, 'state': 'A', 'killed': 0}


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


if __name__ == '__main__':
    try:
        unit(); profiles_reheat_off(); round1(); machine()
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    print('\n%d failed' % len(FAILS) if FAILS else '\nall passed')
    sys.exit(1 if FAILS else 0)
