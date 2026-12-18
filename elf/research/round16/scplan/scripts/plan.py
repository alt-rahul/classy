"""Round 3+ candidate groups with starts -> data/round3_plan.json (+ a printed summary). python3 -I plan.py [STORE.json]
Record lengths: STORE.json if given (e.g. the teammate branch store after round 1), else store/best.json.
Start lineages from data/hist_summary.json (scripts/hist.py): 'own' = our own solvers' programs (tags without pub:/peer:/sample),
'pub' = older public programs. Start choice per group is described in NOTES.md section 5."""
import json, os, sys, csv, collections
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '../../../..'))
csv.field_size_limit(10 ** 9)
nt = {r['id']: len(json.loads(r['targets'])) for r in csv.DictReader(open(os.path.join(ROOT, 'data/puzzles.csv')))}
fam = {r['id']: r['fam'] for r in csv.DictReader(open(os.path.join(ROOT, 'kaggle/families.csv')))}
st = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'store/best.json')))
q = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/queue.json')))['items']
pos = {it['k']: i for i, it in enumerate(q)}; qi = {it['k']: it for it in q}
ex = json.load(open(os.path.join(ROOT, 'kaggle/slowcool/exclude.json')))
tried, cred = set(ex['fleongg_tried']), set(ex['fleongg_credited'])
hist = json.load(open(os.path.join(H, '../data/hist_summary.json')))
R1 = {r['k']: r for r in json.load(open(os.path.join(H, '../data/round1_rows.json')))}
def cands(k, rec):
    own = [c for c in hist[k] if not c[3].startswith(('pub', 'peer', 'sample')) and c[0] > rec]
    pub = [c for c in hist[k] if c[3].startswith('pub') and c[0] > rec]
    return own, pub
def pick(k, rec, prefer, avoid_len=None):
    """prefer 'own': shortest own-solver program 10-35% above the record, else public 7-16% (oldest), else public 16-25%
    (shortest), else own 35-60%. prefer 'pub': public 7-16% (oldest) first, then own 10-35%, public 16-25%, own 35-60%."""
    own, pub = cands(k, rec); e = lambda c: c[0] / rec - 1
    o1 = sorted((c for c in own if 0.10 <= e(c) <= 0.35 and c[0] != avoid_len), key=lambda c: c[0])
    p1 = sorted((c for c in pub if 0.07 <= e(c) <= 0.16 and c[0] != avoid_len), key=lambda c: (c[1], -c[0]))
    p2 = sorted((c for c in pub if 0.16 < e(c) <= 0.25 and c[0] != avoid_len), key=lambda c: c[0])
    o2 = sorted((c for c in own if 0.35 < e(c) <= 0.60 and c[0] != avoid_len), key=lambda c: c[0])
    for name, lst in ([('own', o1), ('pub', p1), ('pub', p2), ('own-far', o2)] if prefer == 'own' else [('pub', p1), ('own', o1), ('pub', p2), ('own-far', o2)]):
        if lst: c = lst[0]; return {'lineage': name, 'len': c[0], 'commit': c[2], 'tag': c[3], 'excess': round(e(c), 3)}
    return None
out = []
def add(group, k, prefer, why, avoid=None):
    rec = st[k]['len']; s = pick(k, rec, prefer, avoid)
    if prefer == 'queue':   # the queue's own start, unless it is 3-7% above (rule 3) or more than 30% above and a closer one exists
        it = qi[k]; s = {'lineage': 'queue rule %d' % it['rule'], 'len': it['start_len'], 'commit': it['src'].split()[0][4:], 'tag': '', 'excess': round(it['start_len'] / rec - 1, 3)}
        if it['rule'] == 3 or it['excess'] > 0.30:
            alt = pick(k, rec, 'own')
            if alt and alt['lineage'] != 'own-far': s = alt
    out.append({'group': group, 'k': k, 'fam': fam[k], 'rec': rec, 'targets': nt[k], 'ipt': round(rec / nt[k], 2), 'start': s, 'why': why})
# L1: second pass on round-1 puzzles that ended <= record + 1 with a real seed spread
for k, r in R1.items():
    if r['best'] <= 1 and r['aspread'] >= 2 and not (r['k'] == 'scored_0182'):
        used_own = 'b4f0c69' in r['src']
        add('L1 rerun', k, 'pub' if used_own else 'own', 'round 1: best %+d, cut seeds %s' % (r['best'], ' '.join('%+d' % (x - r['rec']) for x in r['a'])), avoid=r['start'])
# L2: fleongg's puzzles, 4.35 <= instr per target < 5
for k in sorted(tried | cred):
    if k in st and nt[k] >= 10 and 4.35 <= st[k]['len'] / nt[k] < 5:
        add('L2 fleongg 4.35-5', k, 'own', 'credited to fleongg' if k in cred else 'tried by fleongg without a gain')
# L3: multiplicative, untried, 28+ targets first
for it in q[90:]:
    k = it['k']
    if it['fam'] == 'multiplicative' and k not in tried and k not in cred:
        add('L3 multiplicative' if nt[k] >= 28 else 'L3b multiplicative small', k, 'queue', 'queue position %d' % pos[k])
# L4: the other round-1 puzzles with 4.35+ per target, other lineage
for k, r in R1.items():
    if r['ipt'] >= 4.35 and not (r['best'] <= 1 and r['aspread'] >= 2) and 2 <= r['best'] <= 4:
        add('L4 rerun other lineage', k, 'pub' if 'b4f0c69' in r['src'] else 'own', 'round 1: best %+d' % r['best'], avoid=r['start'])
# L5: mixed below 3.9 per target (no data anywhere): probe
for it in q[90:]:
    if it['fam'] == 'mixed': add('L5 mixed <3.9 probe', it['k'], 'queue', 'queue position %d' % pos[it['k']])
json.dump(out, open(os.path.join(H, '../data/round3_plan.json'), 'w'), indent=0)
c = collections.Counter(x['group'] for x in out)
for g in sorted(c):
    v = [x for x in out if x['group'] == g]
    print('%s: %d puzzles, %d ops, starts: %s, without a start: %d' % (g, len(v), sum(x['rec'] for x in v), dict(collections.Counter(x['start']['lineage'] for x in v if x['start'])), sum(x['start'] is None for x in v)))
    for x in v[:60] if not g.startswith('L3') and not g.startswith('L5') else v[:8]:
        s = x['start']
        print('   %s %s rec %d ipt %.2f | start %s | %s' % (x['k'], x['fam'][:5], x['rec'], x['ipt'], '%s %d (+%.0f%%) %s %s' % (s['lineage'], s['len'], 100 * s['excess'], s['commit'], s['tag'][:22]) if s else 'NONE', x['why']))
