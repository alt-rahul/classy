#!/usr/bin/env python3
"""run_colab.py - self-contained test of the GPU walk (gw) on any NVIDIA GPU with nvcc + g++ (Colab A100/L4/T4,
Kaggle, a workstation). One command, e.g. in a Colab cell:   !cd gpu_colab && python3 run_colab.py
Steps: detect the GPU -> nvcc for its sm_XX -> host driver (g++) -> (1) device invariant check -> (2) throughput
benchmark -> (3) yield on the 20 Nov control (12 puzzles) -> stock triwalk on one CPU core of this machine for the
proposal rate -> validate every returned program with the project's checker (validate.py = src/validate.py) ->
one summary table. Needs only the files of this folder. Options: --yield-secs S (default 300), --quick (short runs),
--arch sm_XX (override), --wpb N, --defs "-DHOTGLOBAL ...". Results also go to work/summary.json.
"""
import argparse, json, os, re, shutil, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import validate   # copy of the project's src/validate.py (exact rules of the competition checker)

# reference numbers on the 20 Nov control (from research/round12/gpu/NOTES.md; 60 CPU-s per puzzle on one core)
STOCK = {'seed1': {'0071': 5, '0101': 7, '0385': 4, '0467': 4, '0686': 3, '0749': 3, '0778': 13, '0785': 6, '0831': 3, '0833': 8, '0895': 7, '0940': 13},
         'seed2': {'0071': 7, '0101': 1, '0385': 4, '0467': 5, '0686': 2, '0749': 4, '0778': 7, '0785': 7, '0831': 2, '0833': 6, '0895': 4, '0940': 11}}
STOCK_CPU_S = 12 * 60          # CPU seconds behind one stock seed (12 puzzles x 60 s)
STOCK_MEAN = (76 + 70 + 60) / 3.0   # stock seed 1 (two runs) and seed 2

def sh(cmd, **kw):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, **kw); return r.returncode, r.stdout, r.stderr
    except Exception as ex:
        return -1, '', repr(ex)

def parse_p(text):
    P = {}; lines = text.split('\n'); i = 0
    while i < len(lines):
        t = lines[i].split()
        if t and t[0] == 'P':
            pid = t[1]; k = int(t[2]); sv = [int(x) for x in t[3:3 + k]]; m = int(t[3 + k]); tg = [int(x) for x in t[4 + k:4 + k + m]]
            L, regs, n = int(t[4 + k + m]), int(t[5 + k + m]), int(t[6 + k + m]); P[pid] = (sv, tg, L, regs, n); i += 1 + n
        else:
            i += 1
    return P

def parse_r(text):
    out = {}; lines = text.split('\n'); i = 0
    while i < len(lines):
        t = lines[i].split()
        if t and t[0] == 'R':
            pid, n = t[1], int(t[3])
            prog = [[x.split()[0], int(x.split()[1]), int(x.split()[2]), int(x.split()[3])] for x in lines[i + 1:i + 1 + n]]
            out.setdefault(pid, []).append(prog); i += 1 + n
        else:
            i += 1
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--yield-secs', type=float, default=300); ap.add_argument('--quick', action='store_true')
    ap.add_argument('--arch', default=''); ap.add_argument('--wpb', type=int, default=4); ap.add_argument('--minb', type=int, default=4)
    ap.add_argument('--defs', default=''); ap.add_argument('--runsecs', type=float, default=60); ap.add_argument('--input', default='ctl20.txt')
    ap.add_argument('--emu', type=int, default=0, help='no GPU: run the chains on the host (tests this script only)')
    a = ap.parse_args()
    W = os.path.join(HERE, 'work'); os.makedirs(W, exist_ok=True)
    t0 = time.time(); log = lambda *x: print('%6.0fs' % (time.time() - t0), *x, flush=True)
    # 0. GPU
    rc, o, e = sh(['nvidia-smi', '--query-gpu=name,compute_cap,memory.total', '--format=csv,noheader'])
    if a.emu: gname, cc, mem = 'host emulation', '0.0', '-'
    elif rc: sys.exit('nvidia-smi failed: ' + e)
    else: gname, cc, mem = [x.strip() for x in o.strip().split('\n')[0].split(',')]
    arch = a.arch or 'sm_' + cc.replace('.', '')
    log('GPU', gname, 'cc', cc, mem, '->', arch)
    # 1. build
    nvcc = shutil.which('nvcc') or ('/usr/local/cuda/bin/nvcc' if os.path.exists('/usr/local/cuda/bin/nvcc') else None)
    mod = os.path.join(W, 'gw_%s_w%d.cubin' % (arch, a.wpb))
    if a.emu: pass
    elif not nvcc: sys.exit('nvcc not found (install the CUDA toolkit)')
    else:
     cmd = [nvcc, '-O3', '-std=c++14', '--use_fast_math', '-arch=' + arch, '-cubin', '-Xptxas', '-v', '-DWPB=%d' % a.wpb, '-DMINB=%d' % a.minb] + a.defs.split() + ['-I' + HERE, '-o', mod, os.path.join(HERE, 'gw_kern.cu')]
     rc, o, e = sh(cmd); log('nvcc', rc, ' '.join(l.strip() for l in e.split('\n') if 'registers' in l or 'spill' in l or 'error' in l)[:600])
     if rc: sys.exit('nvcc failed:\n' + e[-3000:])
    host = os.path.join(W, 'gw_gpu')
    rc, o, e = sh(['g++', '-O2', '-std=c++17', '-w', '-I' + HERE, '-o', host, os.path.join(HERE, 'gw_gpu.cpp'), '-ldl'])
    if rc: sys.exit('host build failed:\n' + e[-3000:])
    inp = os.path.join(HERE, a.input); P = parse_p(open(inp).read())
    # CPU reference on this machine: stock triwalk, one core, CPU-time clock (runs during the GPU steps)
    cpu = {}
    def cpu_ref():
        rc, o, e = sh(['g++', '-std=c++17', '-O3', '-march=native', '-o', os.path.join(W, 'triwalk'), os.path.join(HERE, 'triwalk.cpp')])
        if rc: cpu['err'] = e[-300:]; return
        txt = open(inp).read().split('\n'); rates = []
        for pid in list(P)[:2]:
            for i, l in enumerate(txt):
                t = l.split()
                if t and t[0] == 'P' and t[1] == pid: blk = txt[i:i + 1 + int(t[-1])]; break
            secs = 10 if a.quick else 30
            rc, o, e = sh([os.path.join(W, 'triwalk'), '--cpu', '--time', str(secs), '--seed', '1', '--verbose', '--rb', '0.85', '--deep', '0.4', '--pu0', '0.02', '--pu1', '0.0005'], input='\n'.join(blk) + '\n')
            m = re.search(r'prop/s (\d+)', e)
            if m: rates.append(int(m.group(1)))
        cpu['prop_s'] = sum(rates) / len(rates) if rates else None
    th = threading.Thread(target=cpu_ref); th.start()

    def run(name, args, secs):
        out, err = os.path.join(W, name + '.out'), os.path.join(W, name + '.err')
        full = [host, '--mod', mod, '--wpb', str(a.wpb), '--secs', str(secs)] + [str(x) for x in args] + (['--emu', str(a.emu)] if a.emu else [])
        log('run', name, ' '.join(full[1:]).replace(W + '/', ''))
        with open(inp) as fi, open(out, 'w') as fo, open(err, 'w') as fe:
            p = subprocess.Popen(full, stdin=fi, stdout=fo, stderr=fe)
            try: p.wait(timeout=secs + 300)
            except subprocess.TimeoutExpired: p.kill(); log('TIMEOUT', name)
        E = open(err).read().split('\n')
        for l in E:
            if l.startswith(('GPU', 'chains', 'RUNLEN', 'CUDA', 'layout', 'no ', 'not ', 'missing', 'CHECK')): log('  ', l[:300])
        stat = [l for l in E if l.startswith('STAT')]
        rates = [float(l.split('prop/s')[1].split()[0]) for l in stat[1:]]
        final = {l.split()[1]: (int(l.split()[2]), int(l.split()[4])) for l in E if l.startswith('FINAL')}
        events = [l for l in E if l.startswith('EVENT')]
        chk = [l for l in E if l.startswith('CHECK') and 'chains,' in l]
        info = [l for l in E if l.startswith('GPU')]
        chains = [l for l in E if l.startswith('chains')]
        # every returned program through the project's checker
        R = parse_r(open(out).read()); valid = 0; invalid = 0; best = {}
        for pid, progs in R.items():
            sv, tg, L, regs, n = P[pid]
            for prog in progs:
                bad = validate.run(sv, tg, L, prog, regs)
                if bad is None and len(prog) < n:
                    valid += 1; best[pid] = min(best.get(pid, n), len(prog))
                else:
                    invalid += 1; log('  INVALID', pid, len(prog), bad)
        return {'rate': max(rates[-3:]) if rates else 0, 'final': final, 'events': events, 'check': chk[-1] if chk else '', 'valid': valid,
                'invalid': invalid, 'best': best, 'info': info[0] if info else '', 'chains': chains[0] if chains else '', 'stat': stat[-1] if stat else ''}

    q = a.quick
    r1 = run('check', ['--chains', 64 if q else 128, '--check', 32 if q else 64, '--slice', 2], 15 if q else 30)
    r2 = run('bench', ['--chains', 0, '--slice', 2], 20 if q else 60)
    r3 = run('yield', ['--chains', 0, '--slice', 3, '--runsecs', a.runsecs], 60 if q else a.yield_secs)
    th.join()
    # yield over time (validated events)
    rec = sum(P[k][4] - v for k, v in r3['best'].items())
    # time at which the GPU reached the stock mean yield of 12 CPU-min (cumulative over puzzles of best-so-far gains)
    gain = {}; t_eq = None
    for l in sorted(r3['events'], key=lambda l: float(l.split()[l.split().index('t') + 1])):
        t = l.split(); pid = t[1]; gain[pid] = int(t[2]) - int(t[4])
        if t_eq is None and sum(gain.values()) >= STOCK_MEAN: t_eq = float(t[t.index('t') + 1])
    cpu_rate = cpu.get('prop_s')
    per = {k[-4:]: P[k][4] - r3['final'].get(k, (0, P[k][4]))[1] for k in P}
    wins = sum(1 for k, v in per.items() if k in STOCK['seed1'] and v > max(STOCK['seed1'][k], STOCK['seed2'][k]))
    rows = [
        ('GPU', '%s (%s, %s)' % (gname, arch, mem)),
        ('kernel', r2['info'][r2['info'].find('regs'):][:120] if r2['info'] else '-'),
        ('chains (resident warps)', r2['chains'][:60]),
        ('device invariant check', r1['check'] or 'n/a'),
        ('proposals/s (GPU, bench)', '%.0f' % r2['rate']),
        ('proposals/s (stock triwalk, 1 CPU core here)', '%.0f' % cpu_rate if cpu_rate else 'n/a (%s)' % cpu.get('err', '')[:60]),
        ('GPU / CPU-core proposal ratio', '%.1fx' % (r2['rate'] / cpu_rate) if cpu_rate else 'n/a'),
        ('control yield in %.0f GPU-s (validated)' % (60 if q else a.yield_secs), '%d instructions (%d programs ok, %d invalid)' % (rec, r3['valid'], r3['invalid'])),
        ('stock: 12 CPU-min (60 s x 12 puzzles)', '%.1f instructions (76 / 70 / 60)' % STOCK_MEAN),
        ('GPU time to reach the stock 12 CPU-min yield', ('%.0f s -> %.1fx a CPU core' % (t_eq, STOCK_CPU_S / t_eq)) if t_eq else 'not reached'),
        ('puzzles where GPU beat both stock seeds', '%d of %d' % (wins, len(per))),
        ('per puzzle (GPU gain)', ' '.join('%s:%d' % kv for kv in sorted(per.items()))),
    ]
    w = max(len(k) for k, _ in rows)
    print('\n' + '=' * (w + 60))
    for k, v in rows: print(k.ljust(w), '|', v)
    print('=' * (w + 60))
    json.dump({'rows': rows, 'check': r1, 'bench': r2, 'yield': r3, 'cpu': cpu}, open(os.path.join(W, 'summary.json'), 'w'), indent=1, default=str)
    log('done; programs (strictly shorter, validated) are in work/yield.out as R blocks; summary in work/summary.json')

if __name__ == '__main__':
    main()
