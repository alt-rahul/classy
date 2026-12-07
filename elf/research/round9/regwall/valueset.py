"""Value-set utilities for the 48-register fit (regwall).

A value set for a puzzle = the start values plus the computed values of a program (each once).
For every computed value we enumerate ALL recipes a op b = v with a, b in the set (starts included),
which is what the scheduler may choose from.

Liveness model (matches src/validate.py): a target only has to be produced once, it need not stay
live; a value occupies a register from the step that makes it until its last read; a start value
from step 0 until its last read (unused starts are free); the step's result needs a register, which
may be one freed by an operand read for the last time at that step. So at step e:
    need(e) = #{values made before e (or starts) and read after e} + 1  <= nreg.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))


def prog_values(sv, prog, nreg=48):
    """Replay a register program, return the list of (value, op, a_value, b_value)."""
    reg = [None] * nreg
    for i, v in enumerate(sv):
        reg[i] = v
    out = []
    for op, i, j, d in prog:
        a, b = reg[i], reg[j]
        r = {'+': lambda: a + b, '-': lambda: a - b, '*': lambda: a * b, '/': lambda: a // b}[op]()
        out.append((r, op, a, b))
        reg[d] = r
    return out


def steps_to_valueset(sv, steps):
    """steps: list of (value, op, a, b) by value. Returns ordered list of distinct computed values
    (first occurrence order, starts and repeats dropped) and the original recipe per value."""
    S = set(sv)
    vals, rec = [], {}
    for v, op, a, b in steps:
        if v in S or v in rec:
            continue
        rec[v] = (op, a, b)
        vals.append(v)
    return vals, rec


def all_recipes(sv, vals, limit):
    """For each computed value v: list of (op, a, b) with a, b in starts+vals, a,b != v."""
    pool = list(dict.fromkeys(list(sv) + list(vals)))
    P = set(pool)
    out = {}
    for v in vals:
        rs = set()
        for b in pool:
            if b == v:
                continue
            # a + b = v
            a = v - b
            if a >= b and a in P and a != v:
                rs.add(('+', a, b) if a >= b else ('+', b, a))
            # a - b = v -> a = v + b
            a = v + b
            if a in P and a != v:
                rs.add(('-', a, b))
            # a * b = v
            if v % b == 0:
                a = v // b
                if a >= b and a in P and a != v:
                    rs.add(('*', a, b))
            # a / b = v -> a = v * b
            a = v * b
            if a <= limit and a in P and a != v:
                rs.add(('/', a, b))
        out[v] = sorted(rs, key=lambda r: (r[0], r[1], r[2]))
    return out


def peak(sv, order, recipe, targets=None):
    """order: list of computed values; recipe[v] = (op, a, b). Returns (peak need, first step at peak,
    number of steps at peak)."""
    pos = {v: i for i, v in enumerate(order)}
    last = {}
    for i, v in enumerate(order):
        _, a, b = recipe[v]
        last[a] = i
        last[b] = i
    alive = sum(1 for v in set(sv) if v in last)
    worst, at, cnt = 0, -1, 0
    for i, v in enumerate(order):
        _, a, b = recipe[v]
        for x in {a, b}:
            if last[x] == i:
                alive -= 1
        if alive + 1 > worst:
            worst, at, cnt = alive + 1, i, 1
        elif alive + 1 == worst:
            cnt += 1
        if last.get(v, -1) > i:
            alive += 1
    return worst, at, cnt


def to_program(sv, order, recipe, nreg=48):
    """Register allocation for a fixed order (linear scan, exact for this model). None if > nreg."""
    last = {}
    for i, v in enumerate(order):
        _, a, b = recipe[v]
        last[a] = i
        last[b] = i
    reg = {}
    free = []
    for i, v in enumerate(sv):
        if v in last and v not in reg:
            reg[v] = i
        else:
            free.append(i)
    free += list(range(nreg - 1, len(sv) - 1, -1))
    free = free[::-1]
    prog = []
    for i, v in enumerate(order):
        op, a, b = recipe[v]
        ra, rb = reg[a], reg[b]
        for x in {a, b}:
            if last[x] == i:
                free.append(reg.pop(x))
        if not free:
            return None
        d = free.pop()
        prog.append([op, ra, rb, d])
        if last.get(v, -1) > i:
            reg[v] = d
        else:
            free.append(d)
    return prog
