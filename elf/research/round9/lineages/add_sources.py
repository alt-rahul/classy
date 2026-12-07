"""Add close alternative programs (excess <= 1 over the store, value overlap < 0.7 with the best and with the
puzzle's other close lineages) from openly licensed public banks to the fleet's lineage pool.
Inputs are untrusted zips (parsed with csv/json only). Usage: python3 -I add_sources.py [--dry]"""
import sys, os, io, csv, json, zipfile, time, collections
ROOT = '/home/user/classy/elf'
sys.path.insert(0, ROOT + '/src'); sys.path.insert(0, ROOT + '/kaggle')
from common import load_puzzles, load_store, check
import queues
csv.field_size_limit(10**9)
DS = '/tmp/claude-0/-home-user-classy/1d160dbb-3e03-591e-a40c-f5c8c1649727/scratchpad/scout9/ds/'
SRC = [  # (name, zip, member, kind) - licenses checked by the round 9 scout (SCOUT.md A3/B4)
    ('sefacicek46/verified-excess0-lineages-pool (Apache 2.0)', 'sefacicek46_santa-2026-verified-excess0-lineages-pool/d.zip', 'verified_lineages.csv', 'csv'),
    ('suyongan/125303-programs (Apache 2.0)', 'suyongan_santa-2026-elf-calculator-125303-programs/d.zip', 'best_programs.csv', 'csv'),
    ('hillsidecollective/hillside-santa-2026-frontier (CC0)', 'hillsidecollective_hillside-santa-2026-frontier/d.zip', 'submission.csv', 'csv'),
    ('johntaylorai/gpu-io v12_astra (CC0)', 'johntaylorai_santa-2026-gpu-io/d.zip', 'v12_astra_filtered.csv', 'csv'),
    ('johntaylorai/gpu-io v12_bridges (CC0)', 'johntaylorai_santa-2026-gpu-io/d.zip', 'v12_bridges_filtered.csv', 'csv'),
    ('johntaylorai/gpu-io v12_shard (CC0)', 'johntaylorai_santa-2026-gpu-io/d.zip', 'v12_shard_filtered.csv', 'csv'),
    ('jtheyogi/apex-lineage-bank (CC0)', 'jtheyogi_santa-2026-apex-lineage-bank/d.zip', 'lineage_bank_50_150.json', 'jbank'),
    ('jtheyogi/apex-lineage-bank submission (CC0)', 'jtheyogi_santa-2026-apex-lineage-bank/d.zip', 'submission.csv', 'csv'),
]
MAXB = 64 << 20

def items(zp, member, kind):
    z = zipfile.ZipFile(DS + zp)
    if z.getinfo(member).file_size > MAXB: return
    if kind == 'csv':
        for r in csv.DictReader(io.TextIOWrapper(z.open(member), 'utf-8', errors='replace')):
            try: yield r['id'], json.loads(r['program'])
            except Exception: pass
    else:
        o = json.loads(z.read(member))
        for k, v in o.items():
            if isinstance(v, dict):
                for kk, vv in v.items():
                    if isinstance(vv, list) and vv and isinstance(vv[0], list) and len(vv[0]) == 4 and isinstance(vv[0][0], str): yield k, vv
                    elif isinstance(vv, list):
                        for w in vv:
                            if isinstance(w, list) and w and isinstance(w[0], list) and len(w[0]) == 4: yield k, w
                            elif isinstance(w, dict):
                                for x in w.values():
                                    if isinstance(x, list) and x and isinstance(x[0], list) and len(x[0]) == 4: yield k, x

def ok_prog(q):
    return isinstance(q, list) and all(isinstance(i, list) and len(i) == 4 and i[0] in '+-*/' and all(isinstance(t, int) for t in i[1:]) for i in q)

def main(dry):
    P = {p.id: p for p in load_puzzles()}; st = load_store()
    pool = queues.load_pool(); known = {r['lid'] for r in pool}
    close = collections.defaultdict(list)
    for r in pool:
        if r['k'] in st and r['len'] - st[r['k']]['len'] <= 1: close[r['k']].append(queues.mids(P[r['k']], r['p']))
    stat = collections.Counter(); added = 0
    for name, zp, member, kind in SRC:
        n0 = added
        for k, q in items(zp, member, kind):
            if k not in P or k not in st or not ok_prog(q): stat['skip'] += 1; continue
            best = st[k]['prog']
            if len(best) < 20 or len(q) > len(best) + 1: stat['excess>1'] += 1; continue
            lid = '%s:%s' % (k, queues.phash(q))
            if lid in known: stat['known'] += 1; continue
            if check(P[k], q) is not None: stat['invalid'] += 1; continue
            m = queues.mids(P[k], q); base = queues.mids(P[k], best)
            reps = [base] + close[k]
            if len(reps) > 8: stat['full'] += 1; continue
            if any(queues.overlap(m, r) >= 0.7 for r in reps): stat['similar'] += 1; continue
            close[k].append(m); known.add(lid); added += 1
            pool.append({'lid': lid, 'k': k, 'p': q, 'len': len(q), 'len0': len(q), 'src': 'pub:' + name.split(' (')[0],
                         'ov': round(queues.overlap(m, base), 3), 'tries': 0, 'gain': 0, 'at': time.time()})
        print('%-55s added %d' % (name, added - n0))
    print('total added', added, dict(stat), 'pool', len(pool))
    nclose = sum(1 for r in pool if r['k'] in st and r['len'] - st[r['k']]['len'] <= 1)
    print('close lineages (excess <= 1) now', nclose, 'on', len({r['k'] for r in pool if r['k'] in st and r['len'] - st[r['k']]['len'] <= 1}), 'puzzles')
    if not dry: queues.save_pool(pool); print('saved')

main('--dry' in sys.argv)
