"""Run triwalk (goodpjw2008, Apache 2.0) on store programs; validate with common.check and offer improvements.
usage: python3 tw.py <ids file or 'all'> <secs> <workers> <tag> [maxjobs]
"""
import sys, os, json, random, subprocess, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../src'))
from common import load_puzzles, load_store, save_store, offer, check
import threading
CFG = ["--cap 1 --T 0.2 --rb 0.6 --deep 0.1", "--cap 1 --T 0.2 --rb 0.85 --deep 0.4", "--cap 2 --T 0.2 --rb 0.6 --deep 0.1",
       "--cap 2 --T 0.2 --rb 0.85 --deep 0.4", "--cap 3 --T 0.2 --rb 0.85 --deep 0.2", "--cap 2 --T 0.2 --rb 0.85 --deep 0"]
if os.environ.get('TWCFG'): CFG = [c for c in os.environ['TWCFG'].split(';') if c.strip()]
P = {p.id: p for p in load_puzzles('scored')}
lock = threading.Lock()
def enc(p, prog):
    s = ['P', p.id, str(len(p.sv))] + [str(x) for x in p.sv] + [str(len(p.targets))] + [str(x) for x in p.targets]
    s += [str(p.limit), str(p.nreg), str(len(prog))]
    return '\n'.join([' '.join(s)] + ['%s %d %d %d' % tuple(x) for x in prog]) + '\n'
def parse(text):
    res = []; L = text.split('\n'); k = 0
    while k < len(L):
        f = L[k].split()
        if f and f[0] in 'RV' and len(f) == 4:
            n = int(f[3]); prog = [[a, int(b), int(c), int(d)] for a, b, c, d in (L[k + 1 + t].split() for t in range(n))]
            res.append((f[0], prog)); k += n + 1
        else: k += 1
    return res
def main():
    ids = [l.strip() for l in open(sys.argv[1]) for l in l.split(',') if l.strip()] if sys.argv[1] != 'all' else list(P)
    secs = float(sys.argv[2]); nw = int(sys.argv[3]); tag = sys.argv[4]; mx = int(sys.argv[5]) if len(sys.argv) > 5 else 10**9
    st = load_store(); ids = [i for i in ids if st[i]['len'] >= 20]; random.shuffle(ids); ids = ids[:mx]
    log = open(os.path.join(HERE, f'tw_{tag}.log'), 'a'); stat = {'runs': 0, 'gain': 0, 'imp': 0}; t0 = time.time()
    def run(pid):
        st0 = load_store(); prog = st0[pid]['prog'] if 'prog' in st0[pid] else st0[pid]['program']
        cfg = random.choice(CFG)
        try: r = subprocess.run(['nice', os.path.join(HERE, os.environ.get('TWEXE','triwalk')), '--time', str(secs), '--seed', str(random.randrange(1, 10**9))] + cfg.split(),
                                input=enc(P[pid], prog), capture_output=True, text=True, timeout=secs * 4 + 60)
        except subprocess.TimeoutExpired: return
        best = None
        for kind, pr in parse(r.stdout):
            if len(pr) < len(prog) and check(P[pid], pr) is None and (best is None or len(pr) < len(best)): best = pr
        with lock:
            stat['runs'] += 1
            if best:
                s2 = load_store(); cur = s2[pid]['len']
                if len(best) < cur and offer(s2, P[pid], best, f'tw:{tag}'):
                    save_store(s2); stat['gain'] += cur - len(best); stat['imp'] += 1
            log.write(f"{time.time()-t0:.0f} {pid} {len(prog)} -> {len(best) if best else len(prog)} [{cfg}] gain_total {stat['gain']} runs {stat['runs']}\n"); log.flush()
    rounds = int(os.environ.get('TWROUNDS', '1'))
    for rd in range(rounds):
        random.shuffle(ids)
        with ThreadPoolExecutor(nw) as ex: list(ex.map(run, ids))
    print(f"{tag}: runs {stat['runs']} improved {stat['imp']} gain {stat['gain']} in {time.time()-t0:.0f}s", flush=True)
if __name__ == '__main__': main()
