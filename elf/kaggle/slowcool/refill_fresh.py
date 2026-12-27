"""Write a fresh-record slowcool queue for ONE account with correct pass limits.
usage: python3 refill.py T3_DIR ours|teammate OUT_QUEUE_JSON NOTE KEY [KEY ...]   (run from /home/user/classy/elf)
max_passes = that account's own harvested pass count + 1, because each fleet checks max_passes against its own
store/kaggle_out* only (27 Dec 12:25 lesson: limits from the other tree's count re-served 0634 and would have re-served 0986)."""
import json, glob, os, sys
T3, acct, out, note, keys = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]
X = os.environ.get('X') or open(os.environ.get('S', '.') + '/X_path').read().strip()
root = '.' if acct == 'ours' else os.path.join(X, 'elf')
cnt, tags = {}, set()
for fn in sorted(glob.glob(os.path.join(root, 'store', 'kaggle_out*', '*', 'stats.json'))):
    try: js = json.load(open(fn))
    except Exception: continue
    d = js.get('slowcool') or {}; tag = js.get('tag') or fn
    for k in d.get('done', []) + d.get('partial', []):
        if (tag, k) not in tags: cnt[k] = cnt.get(k, 0) + 1; tags.add((tag, k))
q = json.load(open(glob.glob(T3 + '/queue*.json')[0])); by = {x['k']: x for x in q['items']}
items = []
for k in keys:
    k = k if k.startswith('scored_') else 'scored_' + k
    x = dict(by[k]); x['group'] = 'R23 fresh | ' + x['group'].split(' | ', 1)[-1]
    x['max_passes'] = cnt.get(k, 0) + 1; items.append(x)
    print(acct, k[-4:], 'record', x['rec'], 'own passes', cnt.get(k, 0), '-> max_passes', x['max_passes'], x['rec_tag'][:40])
d = {k: v for k, v in q.items() if k not in ('items', 'skipped', 'file', 'note')}
d.update(file=os.path.basename(out)[:-5], note=note, items=items)
json.dump(d, open(out, 'w'), indent=1)
