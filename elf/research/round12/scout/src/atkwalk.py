#!/usr/bin/env python3
"""Plateau walk driver around Atakan Aldemir's multiplier-frontier optimizer (bin/frontier, Apache 2.0; see SOURCES.md).
Engine protocol as kaggle/runner.py kind 'elf': stdin P block, args --time T --seed S [--cpu] [--bin PATH] [--ev].
Repeats frontier on the current program with goodpjw2008's three schedule21 profiles and fresh salts until T CPU-s
(own + children) are used; strict gains become the new best, equal-length distinct results become the walk state
(back to the best with p=0.25). Prints 'R id n_old n_new' + program when strictly shorter; else a V block if one exists.
Every frontier result is replayed with src/validate.run at the puzzle's register count before it is used."""
import os, random, subprocess, sys
ROOT = '/home/user/classy/elf'
sys.path.insert(0, ROOT + '/src')
from validate import run as vrun
HERE = os.path.dirname(os.path.abspath(__file__))
PROFILES = ["8 4200 9 10 9 {salt} 1500", "14 8000 12 13 9 {salt} 3000", "8 4200 9 10 13 {salt} 1500"]


def cpu():
    t = os.times(); return t.user + t.system + t.children_user + t.children_system


def main():
    a = sys.argv[1:]; T = 60.0; seed = 1; ev = '--ev' in a; exe = os.path.join(HERE, '..', 'bin', 'frontier')
    for i, x in enumerate(a):
        if x == '--time': T = float(a[i + 1])
        if x == '--seed': seed = int(a[i + 1])
        if x == '--bin': exe = a[i + 1]
    L = sys.stdin.read().split('\n'); t = L[0].split()
    pid = t[1]; k = int(t[2]); sv = list(map(int, t[3:3 + k])); m = int(t[3 + k]); tg = list(map(int, t[4 + k:4 + k + m]))
    lim = int(t[4 + k + m]); R = int(t[5 + k + m]); n0 = int(t[6 + k + m])
    prog = [[o, int(x), int(y), int(d)] for o, x, y, d in (L[1 + j].split() for j in range(n0))]
    rng = random.Random(seed * 1000003 + sum(ord(c) * 31 ** i for i, c in enumerate(pid)) % 100003)
    tgu = sorted(set(tg))
    best = prog; cur = prog; var = None; runs = gains = moves = bad = 0; t0 = cpu(); st = [0] * 6
    while cpu() - t0 < T:
        prof = PROFILES[runs % 3].format(salt=rng.randrange(1, 2 ** 31))
        inp = '%s %d %d %d %d\n%s\n%s\n%s\n' % (pid, lim, k, len(tgu), len(cur), ' '.join(map(str, sv)), ' '.join(map(str, tgu)),
                                              '\n'.join('%s %d %d %d' % tuple(s) for s in cur))
        r = subprocess.run([exe] + prof.split(), input=inp, capture_output=True, text=True)
        runs += 1
        ls = r.stdout.split('\n')
        if r.returncode or not ls[0].strip():
            bad += 1; continue
        h = ls[0].split(); n = int(h[1])
        for j, x in enumerate(h[2:8]): st[j] += int(x)
        out = [[o, int(x), int(y), int(d)] for o, x, y, d in (ls[1 + j].split() for j in range(n))]
        if vrun(sv, tg, lim, out, R):
            bad += 1; continue
        if len(out) < len(best):
            best = out; cur = out; gains += 1
            if ev: print('E %.1f %d' % (cpu() - t0, len(out)), file=sys.stderr, flush=True)
        elif len(out) == len(cur) and out != cur:
            cur = out; moves += 1
            if len(out) == len(best) and out != best: var = out
        if rng.random() < 0.25: cur = best
    print('%s %d -> %d runs %d gains %d moves %d bad %d cpu %.1f | frontier expanded/improved/equal/multi/peak/fused %s' % (
        pid, n0, len(best), runs, gains, moves, bad, cpu() - t0, '/'.join(map(str, st))),
          file=sys.stderr)
    if len(best) < n0:
        print('R %s %d %d' % (pid, n0, len(best)))
        for s in best: print('%s %d %d %d' % tuple(s))
    elif var is not None:
        print('V %s %d %d' % (pid, n0, len(var)))
        for s in var: print('%s %d %d %d' % tuple(s))


main()
