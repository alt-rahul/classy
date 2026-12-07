# push_retry.py SLUG FILE [MAX_HOURS] - push a private GPU kernel (elf-g* only); while the account's two GPU session
# slots are busy (other projects), retry every 5 minutes; exits after the first successful push.
import json, sys, time
sys.path.insert(0, '/home/user/classy/elf/kaggle')
import kapi
slug, path = sys.argv[1], sys.argv[2]
assert slug.startswith('elf-g')
deadline = time.time() + 3600 * float(sys.argv[3] if len(sys.argv) > 3 else 6)
while time.time() < deadline:
    text = open(path).read()
    try:
        r = kapi.kernel_push(slug, slug.replace('-', ' '), text, datasets=(), competitions=(), gpu=True)
    except kapi.KaggleError as e:
        r = {'error': str(e)[:300]}
    err = r.get('error') if isinstance(r, dict) else None
    print(time.strftime('%H:%M:%S'), 'push', slug, 'error' if err else 'ok', err or json.dumps({k: r.get(k) for k in ('ref', 'url', 'versionNumber')}), flush=True)
    if not err:
        break
    time.sleep(300)
