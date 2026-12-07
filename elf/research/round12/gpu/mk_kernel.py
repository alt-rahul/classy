# mk_kernel.py - assemble an elf-g kernel script from kernel_tmpl.py: embeds the sources and inputs (base64 zlib)
# and one experiment plan. Usage: python3 mk_kernel.py PLAN OUTFILE   (PLAN: g01, ..., or 'local' = host-emulation test)
import base64, json, os, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__))
TRI = os.path.normpath(os.path.join(HERE, '../../../kaggle/engines/tri/triwalk.cpp'))
SRCS = {'gw.h': HERE + '/gw.h', 'gwhost.h': HERE + '/gwhost.h', 'gw_kern.cu': HERE + '/gw_kern.cu', 'gw_gpu.cpp': HERE + '/gw_gpu.cpp', 'triwalk.cpp': TRI}
INPUTS = ['ctl20.txt', 'front24a.txt', 'front24b.txt', 'front48c.txt']
STOCK = ['--rb', '0.85', '--deep', '0.4', '--pu0', '0.02', '--pu1', '0.0005']   # production tw_live arguments

def first_id(f):
    for l in open(HERE + '/inputs/' + f):
        if l.startswith('P '): return l.split()[1]

PLANS = {
    # session 1 (<= 30 min): correctness on device, throughput of two builds, control yield, frontier yield
    'g01': [
        {'kind': 'cpu', 'name': 'cpu', 'runs': [('ctl20.txt', 'scored_0071', 45), ('front24a.txt', first_id('front24a.txt'), 45)], 'args': STOCK},
        {'name': 'check', 'build': 'b0', 'defs': ['-DWPB=4', '-DMINB=4'], 'input': 'ctl20.txt', 'args': ['--chains', '160', '--check', '48', '--slice', '2'], 'secs': 25, 'gpus': 1},
        {'name': 'thr0', 'build': 'b0', 'defs': ['-DWPB=4', '-DMINB=4'], 'input': 'ctl20.txt', 'args': ['--chains', '0', '--slice', '2'], 'secs': 30, 'thr': 1,
         'variants': [{'args': ['--fill', '1']}, {'args': ['--fill', '0.5']}, {'args': ['--fill', '1', '--deep', '0']}, {'args': ['--fill', '1', '--rbe', '0']}]},
        {'name': 'thr1', 'build': 'b1', 'defs': ['-DHOTGLOBAL', '-DWPB=8', '-DMINB=3'], 'input': 'ctl20.txt', 'args': ['--chains', '0', '--slice', '2', '--check', '16'], 'secs': 30, 'thr': 1,
         'variants': [{'args': ['--fill', '1']}, {'args': ['--fill', '0.5']}]},
        {'name': 'thr2', 'build': 'b2', 'defs': ['-DWPB=4'], 'input': 'ctl20.txt', 'args': ['--chains', '0', '--slice', '2'], 'secs': 30, 'thr': 1, 'gpus': 1},
        {'name': 'ctl', 'build': 'auto', 'input': 'ctl20.txt', 'args': ['--chains', '0', '--slice', '3'], 'secs': 240, 'skip_after': 900, 'one_batch': 1,
         'variants': [{'args': ['--runsecs', '60']}, {'args': ['--runsecs', '200']}]},
        {'name': 'front', 'build': 'auto', 'args': ['--chains', '0', '--slice', '5', '--runsecs', '150'], 'secs': 600, 'until': 1560, 'skip_after': 1300, 'one_batch': 1,
         'variants': [{'input': 'front24a.txt'}, {'input': 'front24b.txt'}]},
    ],
    # session 2 (<= 75 min): frontier yield, GPU vs stock triwalk on 2 CPU cores of the same session, same 48 puzzles
    # (set the build / defs to the winner of g01's throughput scan before pushing)
    'g02': [
        {'kind': 'cpu', 'name': 'cpu', 'runs': [], 'all_of': ['front24a.txt', 'front24b.txt'], 'secs': 150, 'workers': 2, 'args': STOCK},
        {'name': 'check', 'build': 'b0', 'defs': ['-DWPB=4', '-DMINB=4'], 'input': 'front24a.txt', 'args': ['--chains', '128', '--check', '32', '--slice', '2'], 'secs': 20, 'gpus': 1},
        {'name': 'front', 'build': 'b0', 'args': ['--chains', '0', '--slice', '5', '--runsecs', '150'], 'secs': 3600, 'until': 4200, 'one_batch': 1,
         'variants': [{'input': 'front24a.txt'}, {'input': 'front24b.txt'}]},
    ],
    # local test of the whole kernel script (no GPU): host emulation of the chains
    'local': [
        {'kind': 'cpu', 'name': 'cpu', 'runs': [('pad.txt', 'scored_0071', 3)], 'all_of': ['pad.txt'], 'secs': 2, 'workers': 2, 'args': STOCK},
        {'name': 'emu', 'emu': 300, 'build': 'b0', 'input': 'pad.txt', 'args': ['--chains', '4', '--slice', '1', '--check', '4', '--runsecs', '1'], 'secs': 3},
        {'name': 'emu2', 'emu': 200, 'build': 'b0', 'args': ['--chains', '3', '--slice', '1'], 'secs': 3, 'variants': [{'input': 'pad.txt'}, {'input': 'ctl20.txt'}]},
    ],
}

def main():
    plan, out = sys.argv[1], sys.argv[2]
    files = {}
    for name, path in SRCS.items():
        files[name] = base64.b64encode(zlib.compress(open(path, 'rb').read(), 9)).decode()
    for f in INPUTS:
        files[f] = base64.b64encode(zlib.compress(open(HERE + '/inputs/' + f, 'rb').read(), 9)).decode()
    extra = sys.argv[3:]   # extra input files (local tests)
    for path in extra:
        files[os.path.basename(path)] = base64.b64encode(zlib.compress(open(path, 'rb').read(), 9)).decode()
    tmpl = open(HERE + '/kernel_tmpl.py').read()
    text = tmpl.replace('FILES = __FILES__', 'FILES = ' + json.dumps(files), 1).replace('PLAN = __PLAN__', 'PLAN = ' + json.dumps(PLANS[plan]), 1)
    open(out, 'w').write(text)
    print('wrote', out, len(text) // 1024, 'KB')

if __name__ == '__main__':
    main()
