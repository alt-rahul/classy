# push_retry.py SLUG FILE SESSION_H [STOP_AT_EPOCH] - push a private GPU kernel (elf-g* only), at most once.
# Every 5 minutes: read GET /kernels/quota; push only if the GPU quota left after reservations
# (allowed - used - reserved) is at least SESSION_H + 0.5 h (the reserved time belongs to the user's other project),
# and the push itself fails while the account's two GPU session slots are busy. Stops after the first successful
# push or at STOP_AT_EPOCH (default: 2 h from now).
import json, sys, time
sys.path.insert(0, '/home/user/classy/elf/kaggle')
import kapi
slug, path, sess_h = sys.argv[1], sys.argv[2], float(sys.argv[3])
assert slug.startswith('elf-g')
stop = float(sys.argv[4]) if len(sys.argv) > 4 else time.time() + 7200
while time.time() < stop:
    try:
        q = kapi.call('GET', '/kernels/quota')['gpuQuota']
        left = (q['totalTimeAllowed']['seconds'] - q['timeUsed']['seconds'] - q['timeReserved']['seconds']) / 3600
    except (kapi.KaggleError, KeyError, TypeError) as e:
        left = -1; print(time.strftime('%H:%M:%S'), 'quota read failed', str(e)[:200], flush=True)
    if left < sess_h + 0.5:
        print(time.strftime('%H:%M:%S'), 'no push: quota left after reservations %.2f h < %.2f h' % (left, sess_h + 0.5), flush=True)
    else:
        text = open(path).read()
        try:
            r = kapi.kernel_push(slug, slug.replace('-', ' '), text, datasets=(), competitions=(), gpu=True)
        except kapi.KaggleError as e:
            r = {'error': str(e)[:300]}
        err = r.get('error') if isinstance(r, dict) else None
        print(time.strftime('%H:%M:%S'), 'push', slug, 'quota left %.2f h' % left, 'error' if err else 'ok', err or json.dumps({k: r.get(k) for k in ('ref', 'url', 'versionNumber')}), flush=True)
        if not err:
            break
    time.sleep(300)
print(time.strftime('%H:%M:%S'), 'retry loop ended', flush=True)
