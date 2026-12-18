#!/usr/bin/env python3
"""The runner's smoke test for one slowcool binary: an 8 s self-checked cooling (GC_CHECK=1) of a small queue puzzle;
exit 0 when the engine exits 0, ends with 'miss 0' and every program it prints is valid. Usage: smoke.py EXE"""
import csv, json, os, re, subprocess, sys, tempfile, shutil, importlib.util

ELF = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
spec = importlib.util.spec_from_file_location('runner_mod', os.path.join(ELF, 'kaggle', 'runner.py'))
rm = importlib.util.module_from_spec(spec); spec.loader.exec_module(rm)
exe, k = sys.argv[1], 'scored_0399'
src = os.path.join(ELF, 'kaggle', 'engines', 'slowcool')
q = {it['k']: it for it in json.load(open(os.path.join(ELF, 'kaggle', 'slowcool', 'queue.json')))['items']}
with open(os.path.join(ELF, 'data', 'puzzles.csv'), newline='', encoding='utf-8-sig') as f:
    P = {r['id']: rm.Puz(r) for r in csv.DictReader(f)}
d = tempfile.mkdtemp(prefix='scimpl_smoke_')
try:
    with open(os.path.join(d, 'best.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'program']); w.writerow([k, json.dumps(q[k]['start'])])
    jf = rm.sc_job_file(os.path.join(d, 'j.txt'), k, 8, 7, q[k]['start'])
    out = os.path.join(d, 'out.txt')
    cmd = [exe, '--puzzles', os.path.join(ELF, 'data', 'puzzles.csv'), '--best', os.path.join(d, 'best.csv'), '--jobs', jf,
           '--threads', '1', '--secs', '8', '--cyc', '8', '--rb', '0.5', '--cfg', os.path.join(src, 'anneal.cfg'),
           '--out', out, '--repair', '5']
    r = subprocess.run(['nice', '-n', '10'] + cmd, cwd=d, capture_output=True, text=True, timeout=300,
                       env=dict(os.environ, GC_CHECK='1'))
    progs = rm.sc_parse(out, k)
    bad = [p for p in progs if P[k].check(p)]
    ok = r.returncode == 0 and re.search(r'\bmiss 0\s*$', r.stdout, re.M) is not None and progs and not bad
    print('     smoke %s: exit %d, %d programs (%d invalid), best %s (start %d)' % (
        os.path.basename(os.path.dirname(exe)), r.returncode, len(progs), len(bad),
        min(len(p) for p in progs) if progs else None, len(q[k]['start'])))
    sys.exit(0 if ok else 1)
finally:
    shutil.rmtree(d, ignore_errors=True)
