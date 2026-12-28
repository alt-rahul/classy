"""Write a slowcool queue for ONE account (round 24 recipe), straight from the store and its git history.
usage (from elf/):  python3 kaggle/slowcool/refill_fresh.py ours|teammate OUT_QUEUE_JSON "NOTE" KEY [KEY ...]
  KEY: 'scored_0013' or '0013'; the queue keeps the given order (put fresh public records first).
Each item:
  start      the previous record (the shortest program in store history longer than today's record)
  starts     [record, record, record, previous]: with 8 seeds the runner gives seeds 1-6 the record program and
             seeds 7-8 the previous record (round 24: record-start seeds went below 5.1% vs 1.3% from the older start)
  once_after the time of this run: queues.py then allows exactly one pass of the item per account, by any kernel
             launched after it (this replaces max_passes, which only the older queues.py reads)
  max_passes that account's own harvested pass count + 1 (fallback for an older queues.py), because each fleet checks max_passes against its own
             store/kaggle_out* only (27 Dec 12:25 lesson: limits from the other tree's count re-served 0634)
Set REPLACE=1 to replace kept items of the given keys (second pass on the same record); a kept item whose start
record is older than the store's record is replaced anyway. Otherwise, if OUT exists, its items are kept exactly as they are (their max_passes untouched, so a pass already run is not
re-served) and only new keys are inserted at the front, in the given order (fresh public records go first).
The teammate's own passes are read from $X/elf/store/kaggle_out* (X = $X or the file $S/X_path).
Every start is checked with common.check; the record must be equal in both stores, else the item is dropped.
Round 25 (research/round25/REPORT.md):
  default    all 8 seeds start from the record (starts [record]*4; record-start seeds go below 4.1% vs 0.9%, p 1e-7).
             'start' stays the previous record only because queues.py needs a start longer than the record.
  R24=1      the round 24 layout (seeds 1-6 record, 7-8 previous record).
  TIES=1     tie-start test: seeds 1-6 from distinct record-length programs of store/lineage_pool.jsonl that differ
             from the record (up to 3), seeds 7-8 from the record; keys without a valid tie are dropped."""
import glob, json, os, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
sys.path.insert(0, os.path.join(ROOT, 'src'))
import common

acct, out, note, keys = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
assert acct in ('ours', 'teammate'), acct
keys = [k if k.startswith('scored_') else 'scored_' + k for k in keys]
kept = json.load(open(out))['items'] if os.path.exists(out) else []
# A requested key whose kept item starts from an older record (a follow-up after a find), or any requested key when
# REPLACE=1 (a second pass on the same record), gets a new item: the old one is dropped (27 Dec: 0345 / 0670 were
# silently skipped because a finished item for them was still in the file).
_st = json.load(open(os.path.join(ROOT, 'store', 'best.json')))
_drop = {x['k'] for x in kept if x['k'] in keys and (os.environ.get('REPLACE') == '1'
         or (x.get('starts_len') or [None])[0] != _st[x['k']]['len'])}
keys = [k for k in keys if k in _drop or k not in {x['k'] for x in kept}]
X = os.environ.get('X') or open(os.path.join(os.environ.get('S', '.'), 'X_path')).read().strip()


def own_passes(root):
    cnt, tags = {}, set()
    for fn in sorted(glob.glob(os.path.join(root, 'store', 'kaggle_out*', '*', 'stats.json'))):
        try:
            js = json.load(open(fn))
        except (OSError, ValueError):
            continue
        d = js.get('slowcool') or {}; tag = js.get('tag') or fn
        for k in d.get('done', []) + d.get('partial', []):
            if (tag, k) not in tags: cnt[k] = cnt.get(k, 0) + 1; tags.add((tag, k))
    return cnt


st = json.load(open(os.path.join(ROOT, 'store', 'best.json')))
st2 = json.load(open(os.path.join(X, 'elf', 'store', 'best.json')))
cnt = own_passes(ROOT if acct == 'ours' else os.path.join(X, 'elf'))
P = {p.id: p for p in common.load_puzzles()}
ex = json.load(open(os.path.join(ROOT, 'kaggle', 'slowcool', 'exclude.json')))
fleo = set(ex.get('fleongg_tried', [])) | set(ex.get('fleongg_credited', []))   # queued on purpose: fleongg_ok

# previous record of each key: walk store history back until a longer program shows up
prev, need = {}, set(keys)
commits = subprocess.check_output(['git', 'log', '--format=%h', '--', 'store/best.json'], cwd=ROOT, text=True).split()
for c in commits:
    if not need: break
    old = json.loads(subprocess.check_output(['git', 'show', c + ':elf/store/best.json'], cwd=ROOT))
    for k in list(need):
        if k in old and old[k]['len'] > st[k]['len']:
            prev[k] = (old[k]['prog'], old[k].get('tag', ''), c); need.discard(k)

ties = {}
if os.environ.get('TIES') == '1':
    for line in open(os.path.join(ROOT, 'store', 'lineage_pool.jsonl')):
        try: e = json.loads(line)
        except ValueError: continue
        k = e.get('k')
        if k in keys and len(e.get('p') or []) == st[k]['len'] and e['p'] != st[k]['prog'] \
                and e['p'] not in ties.get(k, []) and len(ties.get(k, [])) < 3 and common.check(P[k], e['p']) is None:
            ties.setdefault(k, []).append(e['p'])

items = []
for k in keys:
    rec = st[k]
    if st2.get(k, {}).get('len') != rec['len']:
        print('DROP', k, 'record differs between stores', rec['len'], st2.get(k, {}).get('len')); continue
    if k not in prev:
        print('DROP', k, 'no longer program in store history'); continue
    pp, ptag, pc = prev[k]
    if common.check(P[k], pp) is not None or common.check(P[k], rec["prog"]) is not None:
        print('DROP', k, 'invalid program'); continue
    if os.environ.get('TIES') == '1':
        tl = ties.get(k, [])
        if not tl: print('DROP', k, 'no valid record-length tie in the lineage pool'); continue
        starts = ([tl[0]] * 3 if len(tl) == 1 else (tl + tl)[:3]) + [rec['prog']]
        src = 'r25 tie test: seeds 1-6 from %d record-length pool tie(s), 7-8 from the record %d (%s)' % (
            len(tl), rec['len'], rec.get('tag', '')[:50])
    elif os.environ.get('R24') == '1':
        starts = [rec['prog']] * 3 + [pp]
        src = 'r24: seeds 1-6 from the record %d (%s), 7-8 from the previous record %d (%s @ %s)' % (
            rec['len'], rec.get('tag', '')[:50], len(pp), ptag[:50], pc)
    else:
        starts = [rec['prog']] * 4
        src = 'r25: all 8 seeds from the record %d (%s); start = previous record %d (%s @ %s) for eligibility only' % (
            rec['len'], rec.get('tag', '')[:50], len(pp), ptag[:50], pc)
    it = {'k': k, 'group': 'R25 | %s' % rec.get('tag', '')[:60], 'rec': rec['len'], 'rec_tag': rec.get('tag', ''),
          'start': pp, 'starts': starts, 'start_len': len(pp), 'starts_len': [len(x) for x in starts], 'src': src,
          'max_passes': cnt.get(k, 0) + 1, 'once_after': int(time.time())}
    if k in fleo: it['fleongg_ok'] = True
    items.append(it)
    print(acct, k[-4:], 'record', rec['len'], rec.get('tag', '')[:34], '| prev', len(pp), '| own passes', cnt.get(k, 0),
          '-> max_passes', it['max_passes'])
_new = {x['k'] for x in items}   # an old item goes only once its replacement passed every check
if _drop & _new: print('replacing', sorted(_drop & _new))
kept = [x for x in kept if x['k'] not in _new]
json.dump({'file': os.path.basename(out)[:-5], 'note': note, 'items': items + kept}, open(out, 'w'), indent=1)
print('%s: %d new items in front of %d kept' % (out, len(items), len(kept)))
