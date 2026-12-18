#!/usr/bin/env python3
"""Tests for `sc.py round3` beyond test_queues.py section 6: round-2 passes that meet the L1 rule (from a fake kernel
output), the second start (the pass's result if it gained, else another lineage), the 24 h record rule of L2, and
--tpu-l5. Against our store/best.json and its git history; every file goes to a temporary directory.
Usage: python3 research/round16/scimpl/test_round3.py
"""
import json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ELF = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
KDIR = os.path.join(ELF, 'kaggle')
sys.path.insert(0, os.path.join(ELF, 'src'))
sys.path.insert(0, os.path.join(KDIR, 'slowcool'))
import common  # noqa: E402
import sc  # noqa: E402
FAILS = []


def check(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond:
        FAILS.append(msg)


def build(tmp, name, *extra):
    out = os.path.join(tmp, name)
    r = subprocess.run(['nice', '-n', '10', sys.executable, os.path.join(KDIR, 'slowcool', 'sc.py'), 'round3', '--out', out]
                       + list(extra), capture_output=True, text=True)
    check(r.returncode == 0, 'sc.py round3 %s ran %s' % (' '.join(extra)[-80:], r.stderr[-300:]))
    return {f: json.load(open(os.path.join(out, 'queue_r3_%s.json' % f))) for f in ('L12', 'L3', 'L3ctl', 'tpu')}, r.stdout


def main():
    tmp = tempfile.mkdtemp(prefix='scimpl_r3_')
    try:
        run(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print('\n%d failed' % len(FAILS) if FAILS else '\nall passed')
    sys.exit(1 if FAILS else 0)


def run(tmp):
    st = json.load(open(os.path.join(ELF, 'store', 'best.json')))
    P = {p.id: p for p in common.load_puzzles()}
    q = json.load(open(os.path.join(KDIR, 'slowcool', 'queue.json')))['items']
    kout = os.path.join(ELF, 'research', 'round16', 'sccap', 'data', 'kout')
    # a fake round-2 kernel on queue positions 45-47: X no gain (+1, spread 3), Y spread 1, Z gained (record_before
    # one above the current record, best = the current record)
    X, Y, Z = q[45], q[46], q[47]
    pz = lambda it, rec, a, best: {'state': 'done', 'record': rec, 'start': it['start_len'], 'src': it['src'],
                                   'a': {str(100 + j): v for j, v in enumerate(a)}, 'kept': [], 'b': {}, 'reheat': None,
                                   'best': best}
    rx, ry, rz = st[X['k']]['len'], st[Y['k']]['len'], st[Z['k']]['len']
    d = os.path.join(tmp, 'kout_r2', 'elf-c01_v15'); os.makedirs(d)
    json.dump({'tag': 'r2fake', 'slowcool': {
        'done': [X['k'], Y['k'], Z['k']], 'partial': [], 'not_started': [],
        'puzzles': {X['k']: pz(X, rx, [rx + 1, rx + 2, rx + 4] + [rx + 3] * 5, rx + 1),
                    Y['k']: pz(Y, ry, [ry + 1, ry + 2] * 4, ry + 1),
                    Z['k']: pz(Z, rz + 1, [rz, rz + 2, rz + 3] + [rz + 3] * 5, rz)}}}, open(os.path.join(d, 'stats.json'), 'w'))
    Q, out = build(tmp, 'a', '--outputs', '%s,%s' % (kout, os.path.join(tmp, 'kout_r*')))
    print('  ' + out.replace('\n', '\n  ').rstrip())
    L12 = {it['k']: it for it in Q['L12']['items']}
    check(X['k'] in L12 and Z['k'] in L12 and Y['k'] not in L12, 'round-2 L1 rule: X (+1, spread 3) and Z (gain) '
                                                                  'queued, Y (spread 1) not')
    check([it['k'] for it in Q['L12']['items']][19:21] == [X['k'], Z['k']], 'round-2 qualifiers after the round-1 L1, '
                                                                            'before L2')
    x, z = L12[X['k']], L12[Z['k']]
    check(x['start'] == X['start'] and x['starts'][0] == X['start'] and len(x['starts'][1]) != X['start_len']
          and len(x['starts'][1]) > rx and common.check(P[X['k']], x['starts'][1]) is None,
          'X: start 1 = its round-2 start, start 2 another valid program above the record (%d)' % len(x['starts'][1]))
    check(z['starts'][0] == Z['start'] and len(z['starts'][1]) == rz, 'Z: start 2 = the pass result (length %d)' % rz)
    check(x['max_passes'] == 2 and z['max_passes'] == 2 and Q['L12']['outputs']['kernels'] == 6,
          'max_passes 2 (one harvested pass); 6 kernel outputs read (5 of round 1, 1 fake)')
    check(len(Q['L12']['items']) == 28 and sum(1 for it in Q['L12']['items'] if it['group'] == 'L2') == 7,
          'L1 21, L2 fills up to 28')
    # the 24 h rule of L2: --now one hour after the record of the first L2 puzzle appeared in the history
    Q0, _ = build(tmp, 'b', '--outputs', kout)
    l2 = [it['k'] for it in Q0['L12']['items'] if it['group'] == 'L2']
    seen, _ = sc.history()
    k = l2[0]; t0 = min(c[1] for c in seen[k].values() if c[0] <= st[k]['len'])
    Q1, out1 = build(tmp, 'c', '--outputs', kout, '--now', str(t0 + 3600))
    l2b = [it['k'] for it in Q1['L12']['items'] if it['group'] == 'L2']
    check(k not in l2b and any(s[0] == k and 'from 1.0 h ago' in s[2] for s in Q1['L12']['skipped']),
          'L2: %s skipped when its record is 1 h old (%s)' % (k, [s for s in Q1['L12']['skipped'] if s[0] == k]))
    # --tpu-l5 appends L5 to the TPU file
    Q2, _ = build(tmp, 'd', '--outputs', kout, '--tpu-l5')
    g = [it['group'] for it in Q2['tpu']['items']]
    check(len(Q0['tpu']['items']) == 50 and g.count('L5') > 0 and g[:50] == [it['group'] for it in Q0['tpu']['items']],
          '--tpu-l5: the TPU file is the 50 L3 rest + L3b, then %d L5' % g.count('L5'))
    # empty outputs: L1 still gets max_passes 2 (round 1 is known from round1_rows.json)
    os.makedirs(os.path.join(tmp, 'none'))
    Q3, _ = build(tmp, 'e', '--outputs', os.path.join(tmp, 'none'))
    check(all(it['max_passes'] == 2 for it in Q3['L12']['items'] if it['group'] == 'L1'),
          'without kernel outputs the round-1 L1 puzzles still get max_passes 2')


if __name__ == '__main__':
    main()
