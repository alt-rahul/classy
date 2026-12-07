"""Correctness test of tw_rex (replica-exchange triwalk).

Runs the engine on research/round8/in_scored_{0001,0670,0879}.txt, parses stdout with the fleet's own parser
(kaggle/runner.py parse_elf / parse_blocks) and validates every returned program with src/common.py check().
Also: a padded input (3 junk instructions appended) must come back as a strictly shorter R block, and a run that
gets SIGTERM must still print its block and exit at once.

usage: python3 research/round9/rex/test_rex.py [--bin PATH] [--time SECS] [--seed N]
build: g++ -std=c++17 -O3 -march=native -o $BIN research/round9/rex/tw_rex.cpp
"""
import argparse, os, signal, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, 'src')); sys.path.insert(0, os.path.join(ROOT, 'kaggle'))
from common import load_puzzles, check  # noqa: E402
from runner import parse_elf, parse_blocks, enc_elf  # noqa: E402

DEF_BIN = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/rex/tw_rex'
IDS = ['scored_0001', 'scored_0670', 'scored_0879']
ARGS = ['--rb', '0.85', '--deep', '0.4']


def read_input(path):
    tok = open(path).read().split()
    assert tok[0] == 'P'
    pid, k = tok[1], int(tok[2]); i = 3 + k; m = int(tok[i]); i += 1 + m
    n = int(tok[i + 2]); i += 3
    prog = [[tok[i + 4 * q], int(tok[i + 4 * q + 1]), int(tok[i + 4 * q + 2]), int(tok[i + 4 * q + 3])] for q in range(n)]
    return pid, prog


def pad(p, prog, extra=3):
    """Append `extra` instructions that compute new, useless values (registers are all free at the end)."""
    reg = list(p.sv) + [None] * (p.nreg - len(p.sv)); seen = set(p.sv)
    for op, i, j, d in prog:
        a, b = reg[i], reg[j]
        reg[d] = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; seen.add(reg[d])
    out = [list(x) for x in prog]
    live = [r for r in range(p.nreg) if reg[r] is not None]
    for i in live:
        for j in live:
            v = reg[i] + reg[j]
            if len(out) - len(prog) < extra and v <= p.limit and v not in seen:
                d = next(r for r in range(p.nreg) if r not in (i, j))
                out.append(['+', i, j, d]); seen.add(v); reg[d] = v; live = [r for r in range(p.nreg) if reg[r] is not None]
    assert len(out) == len(prog) + extra and check(p, out) is None
    return out


def run(binp, inp, secs, seed, extra=(), term_after=None):
    cmd = ['nice', '-n', '10', binp, '--time', str(secs), '--seed', str(seed), '--verbose'] + ARGS + list(extra)
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if term_after is None:
        out, err = pr.communicate(inp, timeout=secs * 3 + 120)
    else:
        pr.stdin.write(inp); pr.stdin.close(); time.sleep(term_after); t = time.time(); pr.send_signal(signal.SIGTERM)
        out = pr.stdout.read(); err = pr.stderr.read(); pr.wait(timeout=60); err += '\n(exit %.1f s after SIGTERM)' % (time.time() - t)
    return out, err, pr.returncode


def validate(p, n0, out, want_r=False):
    variants = []; r = parse_elf(out, variants).get(p.id); blocks = parse_blocks(out, p.id); bad = []
    for prog in blocks:
        e = check(p, prog)
        if e: bad.append(e)
    if r is not None and len(r) >= n0: bad.append('R block not shorter (%d >= %d)' % (len(r), n0))
    for pid, prog in variants:
        if pid != p.id or len(prog) != n0: bad.append('V block of wrong id / length')
    if want_r and r is None: bad.append('expected an R block')
    if len(blocks) > 1: bad.append('more than one block')
    return bad, (len(r) if r else None), len(variants)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--bin', default=DEF_BIN); ap.add_argument('--time', type=float, default=15)
    ap.add_argument('--seed', type=int, default=1); a = ap.parse_args()
    P = {p.id: p for p in load_puzzles('scored')}; fails = 0
    for pid in IDS:
        path = os.path.join(ROOT, 'research', 'round8', 'in_%s.txt' % pid); pid2, prog = read_input(path); p = P[pid]
        assert pid2 == pid and check(p, prog) is None
        out, err, rc = run(a.bin, open(path).read(), a.time, a.seed)
        bad, nr, nv = validate(p, len(prog), out)
        print('%s plain  len %d  R %s  V %d  rc %d  %s' % (pid, len(prog), nr, nv, rc, 'OK' if not bad and rc == 0 else 'FAIL %s' % bad))
        print('   ', err.strip().split('\n')[-1][-260:])
        fails += bool(bad) or rc != 0
        padded = pad(p, prog)
        out, err, rc = run(a.bin, enc_elf(p, padded), min(a.time, 5), a.seed + 1)
        bad, nr, nv = validate(p, len(padded), out, want_r=True)
        print('%s padded len %d  R %s  V %d  rc %d  %s' % (pid, len(padded), nr, nv, rc, 'OK' if not bad and rc == 0 else 'FAIL %s' % bad))
        fails += bool(bad) or rc != 0
    pid = 'scored_0879'; path = os.path.join(ROOT, 'research', 'round8', 'in_%s.txt' % pid); _, prog = read_input(path)
    out, err, rc = run(a.bin, open(path).read(), 600, a.seed + 2, term_after=4)
    bad, nr, nv = validate(P[pid], len(prog), out)
    ok = not bad and (nr or nv)
    print('%s SIGTERM after 4 s of --time 600: R %s V %d rc %d %s | %s' % (pid, nr, nv, rc, 'OK' if ok else 'FAIL %s' % bad, err.strip().split('\n')[-1]))
    fails += not ok
    print('ALL OK' if not fails else '%d FAILURES' % fails)
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
