"""Deep-lineage pilot: build a program from scratch (cons7, no frontier values), then polish it with triwalk for a
long time in chunks, logging length vs time. Question: does a fresh lineage reach (or beat) the public frontier on
mixed / multiplicative / independent puzzles with hours of polish?
usage: python3 deep.py <pid> <total_secs> <chunk_secs> [seed]"""
import sys, os, time, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../round6/replan'))
import rp
CFG = ["--cap 1 --T 0.2 --rb 0.6 --deep 0.1", "--cap 1 --T 0.2 --rb 0.85 --deep 0.4", "--cap 2 --T 0.2 --rb 0.6 --deep 0.1",
       "--cap 2 --T 0.2 --rb 0.85 --deep 0.4", "--cap 3 --T 0.2 --rb 0.85 --deep 0.2", "--cap 2 --T 0.2 --rb 0.85 --deep 0"]
pid, total, chunk = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
p = rp.P[pid]; _, flen = rp.frontier(pid)
log = open(os.path.join(HERE, 'deep_%s_s%d.log' % (pid, seed)), 'a')
def say(s):
    log.write('%s %s\n' % (time.strftime('%H:%M:%S'), s)); log.flush()
t0 = time.time()
prog, err, dt = rp.cons(p, [], binary='cons7', seed=seed, tl=1800)
if prog is None: say('cons failed ' + str(err)[-300:]); sys.exit(1)
say('frontier %d  cons7 %d (+%.1f%%) in %.0fs' % (flen, len(prog), 100.0 * (len(prog) - flen) / flen, dt))
best = prog; k = 0
while time.time() - t0 < total:
    cfg = CFG[k % len(CFG)]; k += 1
    nb = rp.polish(p, best, secs=chunk, seed=seed * 1000 + k, cfg=cfg)
    if len(nb) < len(best): best = nb
    say('t=%5.0fs chunk %d len %d (+%.1f%%)' % (time.time() - t0, k, len(best), 100.0 * (len(best) - flen) / flen))
    if len(best) <= flen: rp.lineage(pid, best, 'r7-deep')
    if len(best) < flen and rp.maybe_store(pid, best, 'r7-deep'): say('STORED %d' % len(best))
rp.lineage(pid, best, 'r7-deep-final')
say('done %d vs frontier %d' % (len(best), flen))
