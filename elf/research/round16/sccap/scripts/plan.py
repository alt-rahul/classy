# plan.py - makespan planner copied from kaggle/runner.py sc_plan (unchanged logic) to size sessions.
# Usage: plan.py WORKERS AVAIL_S [seeds keep cut]  -> for a range of T: puzzles that fit, CPU use.
import sys

def sc_plan(n, T, w, seeds, keep, cut, fin, rep):
    ca = -(-cut * T // 60) * 60 + 2
    a, b = ca + fin, max(T - ca, 0.0) + rep
    t, run, bq, cur, started, done = 0.0, [], [], 0, [0] * n, [0] * n
    while True:
        while len(run) < w:
            if bq:
                run.append((t + b, 1, bq.pop(0)))
            elif cur < n:
                started[cur] += 1; run.append((t + a, 0, cur))
                if started[cur] == seeds: cur += 1
            else:
                break
        if not run:
            return t
        run.sort(); t, kind, k = run.pop(0)
        if kind == 0:
            done[k] += 1
            if done[k] == seeds: bq += [k] * keep

if __name__ == '__main__':
    w, avail = int(sys.argv[1]), float(sys.argv[2])
    seeds, keep, cut = (int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else (8, 2, 0.4)
    print('workers %d, avail %.0f s, seeds %d keep %d cut %.2f' % (w, avail, seeds, keep, cut))
    for T in (1200, 1500, 1800, 2100, 2400, 2700, 3000, 3300, 3600, 3750):
        n = 0
        while sc_plan(n + 1, T, w, seeds, keep, cut, 40, 60) <= avail: n += 1
        if n == 0: print('  T %4d: nothing fits' % T); continue
        ms = sc_plan(n, T, w, seeds, keep, cut, 40, 60)
        cpu = n * (seeds * cut * T + keep * (1 - cut) * T)
        print('  T %4d: %3d puzzles, makespan %5.0f s, cooling CPU %6.1f h = %4.1f%% of workers x avail, puzzle-T product %d' % (
            T, n, ms, cpu / 3600, 100 * cpu / (w * avail), n * T))
