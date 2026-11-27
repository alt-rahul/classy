"""Fresh-build sweep: cons7 from scratch + one triwalk polish of S seconds per puzzle, over the puzzles whose frontier
program has the largest residual (weak public frontier). Logs the gap to the frontier; stores wins, keeps ties as lineages.
usage: python3 sweep.py <ids file> <secs> <out log>"""
import sys, os, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../round6/replan'))
import rp
ids = [l.split()[0] for l in open(sys.argv[1]) if l.strip()]
secs = int(sys.argv[2]); log = open(sys.argv[3], 'a')
for pid in ids:
    p = rp.P[pid]; _, flen = rp.frontier(pid); t0 = time.time()
    prog, err, dt = rp.cons(p, [], binary='cons7', seed=1, tl=900)
    if prog is None: log.write('%s cons failed\n' % pid); log.flush(); continue
    c0 = len(prog)
    best = rp.polish(p, prog, secs=secs, seed=7, cfg='--cap 2 --T 0.2 --rb 0.85 --deep 0.4')
    if len(best) <= flen: rp.lineage(pid, best, 'r7-sweep')
    tag = ''
    if len(best) < flen and rp.maybe_store(pid, best, 'r7-sweep'): tag = ' STORED'
    log.write('%s frontier %d cons %d polished %d gap %+.1f%% (%.0fs)%s\n' % (pid, flen, c0, len(best), 100.0 * (len(best) - flen) / flen, time.time() - t0, tag)); log.flush()
