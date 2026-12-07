# elf-g kernel: GPU walk experiments (private, no internet). Sources and inputs are embedded below (__FILES__, __PLAN__).
# Builds the device code with nvcc (fallback: NVRTC through ctypes -> PTX), the host driver with g++, runs the plan
# (one process per GPU), validates every returned program with the rules of src/validate.py, writes results.json.
import base64, ctypes, glob, json, os, shutil, subprocess, sys, threading, time, zlib
FILES = __FILES__
PLAN = __PLAN__
W = '/kaggle/working' if os.path.isdir('/kaggle/working') else os.path.abspath('kwork')
SRC, BLD, OUT = W + '/src', W + '/build', W + '/out'
T0 = time.time()
LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a); LOG.append('%7.1f %s' % (time.time() - T0, s)); print('%7.1f %s' % (time.time() - T0, s), flush=True)
for d in (SRC, BLD, OUT): os.makedirs(d, exist_ok=True)
for name, blob in FILES.items():
    open(os.path.join(SRC, name), 'wb').write(zlib.decompress(base64.b64decode(blob)))
def sh(cmd, **kw):
    try: r = subprocess.run(cmd, capture_output=True, text=True, **kw); return r.returncode, r.stdout, r.stderr
    except Exception as ex: return -1, '', repr(ex)
rc, o, e = sh(['nvidia-smi', '--query-gpu=index,name,compute_cap,memory.total,clocks.max.sm', '--format=csv,noheader'])
log('nvidia-smi', rc, o.strip(), e.strip()[:200])
gpus = [l.split(',') for l in o.strip().split('\n') if l.strip()] if rc == 0 else []
ccs = sorted({g[2].strip().replace('.', '') for g in gpus if len(g) > 2}) or ['60', '75']
NG = max(1, len(gpus))
log('cpus', os.cpu_count(), 'gpus', NG, 'cc', ccs)

def build(tag, defs):
    """device code for every detected compute capability -> list of module files"""
    mods = []
    nvcc = shutil.which('nvcc') or ('/usr/local/cuda/bin/nvcc' if os.path.exists('/usr/local/cuda/bin/nvcc') else None)
    for cc in ccs:
        f = '%s/gw_%s_sm_%s.cubin' % (BLD, tag, cc)
        if nvcc:
            rc, o, e = sh([nvcc, '-O3', '-std=c++14', '--use_fast_math', '-arch=sm_%s' % cc, '-cubin', '-Xptxas', '-v', '-o', f, SRC + '/gw_kern.cu', '-I' + SRC] + defs)
            log('nvcc', tag, cc, rc, '\n'.join(l for l in e.split('\n') if 'kRun' in l or 'registers' in l or 'spill' in l or 'error' in l)[:1500])
            if rc == 0: mods.append(f); continue
        ptx = nvrtc(cc, defs)
        if ptx:
            f = '%s/gw_%s_sm_%s.ptx' % (BLD, tag, cc); open(f, 'wb').write(ptx); mods.append(f)
    return mods

def nvrtc(cc, defs):
    libs = glob.glob('/usr/local/cuda*/lib64/libnvrtc.so*') + glob.glob('/usr/local/lib/python3*/*-packages/nvidia/cuda_nvrtc/lib/libnvrtc.so*') + glob.glob('/opt/conda/lib/python3*/site-packages/nvidia/cuda_nvrtc/lib/libnvrtc.so*') + glob.glob('/usr/lib/x86_64-linux-gnu/libnvrtc.so*')
    libs = [l for l in libs if 'builtins' not in l and 'alt' not in l]
    log('nvrtc libs', libs[:4])
    for lp in libs:
        try:
            lib = ctypes.CDLL(lp)
            src = open(SRC + '/gw_kern.cu').read().encode(); hdr = open(SRC + '/gw.h').read().encode()
            prog = ctypes.c_void_p(); names = (ctypes.c_char_p * 1)(b'gw.h'); bodies = (ctypes.c_char_p * 1)(hdr)
            assert lib.nvrtcCreateProgram(ctypes.byref(prog), src, b'gw_kern.cu', 1, bodies, names) == 0
            opts = [b'--gpu-architecture=compute_%s' % cc.encode(), b'-std=c++14', b'--use_fast_math'] + [d.encode() for d in defs]
            arr = (ctypes.c_char_p * len(opts))(*opts)
            r = lib.nvrtcCompileProgram(prog, len(opts), arr)
            n = ctypes.c_size_t(); lib.nvrtcGetProgramLogSize(prog, ctypes.byref(n)); lg = ctypes.create_string_buffer(n.value); lib.nvrtcGetProgramLog(prog, lg)
            log('nvrtc', cc, r, lg.value.decode(errors='replace')[:3000])
            if r != 0: continue
            lib.nvrtcGetPTXSize(prog, ctypes.byref(n)); ptx = ctypes.create_string_buffer(n.value); lib.nvrtcGetPTX(prog, ptx)
            return ptx.value + b'\0'
        except Exception as ex:
            log('nvrtc failed', lp, repr(ex)[:300])
    return None

rc, o, e = sh(['g++', '-O2', '-std=c++17', '-w', '-I' + SRC, '-o', BLD + '/gw_gpu', SRC + '/gw_gpu.cpp', '-ldl'])
log('g++ host', rc, e[-2000:])
MODS = {}

def referee(sv, targets, limit, prog, nreg=48):   # src/validate.py rules
    reg = [None] * nreg
    for i, v in enumerate(sv): reg[i] = v
    need = set(targets) - set(sv)
    for k, ins in enumerate(prog):
        op, i, j, d = ins
        if op not in '+-*/': return 'bad op'
        for x in (i, j, d):
            if not 0 <= x < nreg: return 'bad reg'
        a, b = reg[i], reg[j]
        if a is None or b is None: return 'undef'
        if op == '+': r = a + b
        elif op == '-':
            if a <= b: return 'neg'
            r = a - b
        elif op == '*': r = a * b
        else:
            if a % b: return 'inexact'
            r = a // b
        if r > limit or r < 1: return 'limit'
        reg[d] = r; need.discard(r)
    return 'missing %d' % len(need) if need else None

def parse_p(text):
    P = {}; lines = text.split('\n'); i = 0
    while i < len(lines):
        t = lines[i].split()
        if t and t[0] == 'P':
            pid = t[1]; k = int(t[2]); sv = [int(x) for x in t[3:3 + k]]; m = int(t[3 + k]); tg = [int(x) for x in t[4 + k:4 + k + m]]
            L, regs, n = int(t[4 + k + m]), int(t[5 + k + m]), int(t[6 + k + m]); P[pid] = (sv, tg, L, regs, n); i += 1 + n
        else: i += 1
    return P

def parse_r(text):
    out = {}; lines = text.split('\n'); i = 0
    while i < len(lines):
        t = lines[i].split()
        if t and t[0] == 'R':
            pid, n = t[1], int(t[3]); prog = [[x.split()[0], int(x.split()[1]), int(x.split()[2]), int(x.split()[3])] for x in lines[i + 1:i + 1 + n]]
            out.setdefault(pid, []).append(prog); i += 1 + n
        else: i += 1
    return out

RESULTS = {'log': LOG, 'exps': []}
FOUND = {}
def save():
    json.dump(RESULTS, open(OUT + '/results.json', 'w'))
    json.dump(FOUND, open(OUT + '/found.json', 'w'))

def run_batch(ex, jobs):
    """jobs: list of (gpu, variant index, extra args, input file); one process per GPU, all at once"""
    procs = []
    for g, vi, extra, inp in jobs:
        tag = ex.get('build', 'b0')
        mods = [] if ex.get('emu') else MODS[tag]
        secs = ex.get('secs', 60)
        if ex.get('until'): secs = max(10, min(secs, ex['until'] - (time.time() - T0)))
        args = [BLD + '/gw_gpu'] + sum([['--mod', m] for m in mods], []) + [str(x) for x in ex['args']] + [str(x) for x in extra] + ['--secs', '%.0f' % secs, '--seed', str(ex.get('seed', 1) * 100 + g * 10 + vi)]
        if ex.get('emu'): args += ['--emu', str(ex['emu'])]
        env = dict(os.environ, CUDA_VISIBLE_DEVICES=str(g))
        base = '%s/%s_v%d' % (OUT, ex['name'], vi)
        fo = open(base + '.out', 'w'); fe = open(base + '.err', 'w')
        log('run', ex['name'], 'gpu', g, 'variant', vi, ' '.join(args[1:]).replace(BLD + '/', ''), '<', os.path.basename(inp))
        procs.append((subprocess.Popen(args, stdin=open(inp), stdout=fo, stderr=fe, env=env), fo, fe, g, vi, inp, secs))
    for p, fo, fe, g, vi, inp, secs in procs:
        try: p.wait(timeout=secs + 180)
        except subprocess.TimeoutExpired: p.kill(); log('timeout', ex['name'], g)
        fo.close(); fe.close()
    return [(g, vi, inp) for p, fo, fe, g, vi, inp, secs in procs]

THR = {}   # build tag -> (best proposals/s, fill)
def run_exp(ex):
    if ex.get('build') == 'auto':
        if THR:
            t, (r, f) = max(THR.items(), key=lambda kv: kv[1][0]); ex = dict(ex, build=t, args=list(ex['args']) + ['--fill', str(f)]); log('auto build', t, 'fill', f, 'prop/s', r)
        else: ex = dict(ex, build=sorted(MODS)[0])
    tag = ex.get('build', 'b0')
    if not ex.get('emu') and not MODS.get(tag): log('no modules for', tag); return
    variants = ex.get('variants') or [{}]
    ngpu = 1 if ex.get('emu') else min(NG, ex.get('gpus', NG))
    if len(variants) == 1 and ngpu > 1: variants = variants * ngpu   # same variant on every GPU (different seeds)
    if ex.get('one_batch'): variants = variants[:ngpu]
    done = []
    for i0 in range(0, len(variants), ngpu):
        jobs = [(g, i0 + g, variants[i0 + g].get('args', []), SRC + '/' + variants[i0 + g].get('input', ex.get('input', 'ctl20.txt'))) for g in range(min(ngpu, len(variants) - i0))]
        done += run_batch(ex, jobs)
    res = {'name': ex['name'], 'args': ex['args'], 'build': tag, 'variants': variants, 'runs': []}
    for g, vi, inp in done:
        P = parse_p(open(inp).read())
        base = '%s/%s_v%d' % (OUT, ex['name'], vi)
        err = open(base + '.err').read().split('\n')
        r = {'variant': vi, 'gpu': g, 'input': os.path.basename(inp), 'info': [l for l in err if l.startswith(('GPU', 'chains', 'RUNLEN', 'CUDA', 'layout', 'module', 'no ', 'not ', 'missing'))][:10],
             'stat': [l for l in err if l.startswith('STAT')], 'events': [l for l in err if l.startswith('EVENT')], 'check': [l for l in err if l.startswith('CHECK')][-20:], 'valid': {}, 'final': {}}
        for l in err:
            if l.startswith('FINAL'):
                t = l.split(); r['final'][t[1]] = (int(t[2]), int(t[4]))
        R = parse_r(open(base + '.out').read())
        for pid, progs in R.items():
            sv, tg, L, regs, n = P[pid]
            for prog in progs:
                e = referee(sv, tg, L, prog, regs)
                ok = e is None and len(prog) < n
                r['valid'].setdefault(pid, []).append((len(prog), e))
                if ok and (pid not in FOUND or len(prog) < len(FOUND[pid])): FOUND[pid] = prog
        r['recovered'] = sum(a - b for a, b in r['final'].values())
        rates = [float(l.split('prop/s')[1].split()[0]) for l in r['stat'][1:]]
        if rates and ex.get('thr'):
            va = dict(zip(*[iter([str(x) for x in variants[vi].get('args', [])])] * 2)); fl = float(va.get('--fill', 1))
            r['rate'] = max(rates[-3:])
            if set(va) <= {'--fill'}: THR[tag] = max(THR.get(tag, (0, 1)), (r['rate'], fl))   # only same-algorithm variants pick the build
        res['runs'].append(r)
        log('RES', ex['name'], 'v%d' % vi, 'gpu', g, 'recovered', r['recovered'], 'events', len(r['events']), '|', (r['stat'] or ['-'])[-1][:260], '|', r['check'][-1:] if r['check'] else '', r['info'][:3])
    RESULTS['exps'].append(res); save()

CPUBASE = {}
CPUFOUND = {}
def cpu_baseline(spec):
    """stock triwalk, one process per worker (CPU-time clock), for the same-machine CPU reference; programs found by it
    are validated and recorded separately (cpu_found) so that GPU and CPU yields can be compared on the same inputs"""
    rc, o, e = sh(['g++', '-std=c++17', '-O3', '-march=native', '-o', BLD + '/triwalk', SRC + '/triwalk.cpp'])
    if rc: log('triwalk build failed', e[-500:]); return
    jobs = list(spec['runs'])
    if spec.get('all_of'):   # every puzzle of an input file, secs each
        for inp in spec['all_of']:
            jobs += [(inp, pid, spec['secs']) for pid in parse_p(open(SRC + '/' + inp).read())]
    lock = threading.Lock()
    def worker(wi):
        while True:
            with lock:
                if not jobs: return
                inp, pid, secs = jobs.pop(0)
            P = open(SRC + '/' + inp).read().split('\n'); blk = []
            for i, l in enumerate(P):
                t = l.split()
                if t and t[0] == 'P' and t[1] == pid: blk = P[i:i + 1 + int(t[-1])]; break
            rc, o, e = sh(['nice', '-n', '5', BLD + '/triwalk', '--cpu', '--time', str(secs), '--seed', str(spec.get('seed', 1)), '--verbose'] + spec.get('args', []), input='\n'.join(blk) + '\n', timeout=secs * 3 + 60)
            last = [l for l in e.split('\n') if 'prop/s' in l][-1:]
            with lock:
                CPUBASE[pid] = last[0] if last else e[-300:]
                PP = parse_p('\n'.join(blk) + '\n'); R = parse_r(o)
                for q, progs in R.items():
                    sv, tg, L, regs, n = PP[q]
                    for prog in progs:
                        if referee(sv, tg, L, prog, regs) is None and len(prog) < n:
                            CPUFOUND[q] = min(CPUFOUND.get(q, n), len(prog))
                RESULTS['cpu'] = CPUBASE; RESULTS['cpu_found'] = CPUFOUND; save()
            log('CPU', pid, CPUBASE[pid][-260:])
    th = [threading.Thread(target=worker, args=(w,)) for w in range(spec.get('workers', 1))]
    for t in th: t.start()
    for t in th: t.join()
    RESULTS['cpu'] = CPUBASE; save()

BUILDS = {}
for ex in PLAN:
    if ex.get('build') and not ex.get('emu') and ex.get('kind') != 'cpu': BUILDS[ex['build']] = ex.get('defs', [])
bt = [threading.Thread(target=lambda t=t, d=d: MODS.__setitem__(t, build(t, d))) for t, d in BUILDS.items()]
for t in bt: t.start()
for t in bt: t.join()
log('modules', MODS)
cth = None
for ex in PLAN:
    if time.time() - T0 > ex.get('skip_after', 1e9): log('skip', ex['name']); continue
    try:
        if ex.get('kind') == 'cpu' and BUILDS and not any(MODS.values()): log('no device modules: skip', ex['name']); continue
        if ex.get('kind') == 'cpu': cth = threading.Thread(target=cpu_baseline, args=(ex,)); cth.start(); continue
        run_exp(ex)
    except Exception as exn: log('exp failed', ex.get('name'), repr(exn)[:500])
if cth: cth.join()
log('done'); save()
