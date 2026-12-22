"""Merge openly licensed public Santa 2026 programs (Kaggle datasets and public notebook outputs) into the store.

Sources: the Kaggle dataset searches in SEARCHES (up to --pages pages of 20 each, newest first), kept only if the
title, subtitle or ref names Santa 2026 or the Elf calculator; and the output files of public competition notebooks
(the --recent most recently run plus the top --kernels by score).
Only datasets whose Kaggle license is in ALLOWED are used ("Other"/unknown are skipped); public notebooks carry
Kaggle's default Apache 2.0 license. Sources on the skip-list (SKIP_*) are never used.
Downloads are untrusted data: they go to a temp dir, are read in memory with size and decompression caps (nothing is
extracted to disk), and only parsed as CSV/TSV, JSON or JSONL text, optionally .xz/.gz/.bz2 compressed; nothing
downloaded is executed, eval'd or unpickled. Every program is re-validated by common.offer before it enters the store
(tag pub:<owner>/<file> or pubnb:<owner>/<notebook>/<file>).
Dataset versions and notebook outputs already scanned are remembered in CACHE for CACHE_TTL, so unchanged sources are
not downloaded again every hour (--nocache ignores it). --dry writes neither the store nor the cache.
Kaggle rate-limits notebook output listings (HTTP 429): at most --kcalls per run, throttled; failures are retried next run.
When every dataset search fails (HTTP 429 on listings while downloads still work, as on 21-22 Dec), the datasets in
FALLBACK are downloaded directly, at most once per hour each; their licenses were checked earlier and are in THIRD_PARTY.md.
Usage: python3 src/refresh_public.py [--dry] [--nocache] [--max N] [--pages N] [--kernels N] [--recent N] [--kcalls N]
                                     [--budget S]
"""
import bz2, csv, datetime, hashlib, io, json, lzma, os, re, shutil, subprocess, sys, tempfile, time, urllib.parse
import zipfile, zlib
from collections import Counter
sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, load_puzzles, load_store, save_store, offer, check

API = 'https://www.kaggle.com/api/v1'
ALLOWED = {'Apache 2.0', 'CC0: Public Domain', 'CC BY-SA 4.0', 'CC BY 4.0', 'MIT', 'Attribution 4.0 International (CC BY 4.0)'}
SEARCHES = ('santa-2026', 'santa 2026', 'elf calculator', 'santa2026')
TITLE_KEYS = ('santa-2026', 'santa 2026', 'santa2026', 'santa_2026')
ELF = re.compile(r'(?<![a-z])elf(?![a-z])')
NOT_OURS = ('santa marta', 'santa-marta')  # Colombian housing data titled "... Santa 2026"
# Skip-list (PROGRESS.md section 3, research/round9/SCOUT.md A2). tkm2261's datasets ag-santa2026-exp8d-* were public by
# accident and nagiss re-uploaded them: never use either (tkm2261's later notebook was released on purpose and is fine).
# Amin Ebrahimzadeh's accidentally public file was on GitHub, not Kaggle: skip anything that names him.
SKIP_REF_PARTS = ('ag-santa2026-exp8d',)
SKIP_OWNERS = {'nagiss'}
SKIP_TEXT = ('ebrahimzadeh',)
REF = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*')
# Fallback list (22 Dec): used only when every dataset search fails. The largest public sources of the store, each with
# the license Kaggle listed for it (THIRD_PARTY.md lines 7-25); the normal checks (skip-list, ALLOWED) still apply.
FALLBACK = {
    'ishankarnick/santa-2026-frontier-programs': 'Apache 2.0',
    'viktorbarbarich/santa-2026-best-programs-explained': 'CC0: Public Domain',
    'viktorbarbarich/santa-2026-value-graph-lns-programs': 'CC0: Public Domain',
    'prvsiyan/santa-is-not-happy-programs': 'Apache 2.0',
    'goodpjw2008/santa-2026-dag-lns-programs': 'Apache 2.0',
    'sefacicek46/santa-2026-hyperwalk-programs-127988': 'Apache 2.0',
    'ozertuu/santa-2026-sota-portfolio-programs': 'Apache 2.0',
    'alexchilton/santa-2026-rudolph-programs': 'CC0: Public Domain',
    'leoprovorov/santa-2026-ice-and-fire-programs': 'CC0: Public Domain',
    'takuyakataiwa22fb055/santa-2026-124011-steps-public-baseline': 'Apache 2.0',   # azusa, 22 Dec (THIRD_PARTY.md)
}

MAX_DATASET_BYTES = 60e6     # listed dataset size
MAX_DOWNLOAD = 64 << 20      # bytes per downloaded file (curl --max-filesize and a check after)
MAX_FILE = 96 << 20          # decompressed bytes per CSV/JSONL file
MAX_JSON = 48 << 20          # decompressed bytes per JSON file (json.loads holds all of it)
MAX_ARCHIVE = 512 << 20      # bytes read from one zip in total
MAX_MEMBERS = 4000           # zip members looked at
MAX_NODES = 4_000_000        # JSON nodes visited per file
MAX_ROWS = 2_000_000         # CSV rows / JSONL lines per file
MAX_PROG = 4096              # instructions (validator limit)
MAX_CELL = 1 << 20           # characters of one program cell
MAX_CAND = 64                # shorter candidates kept per puzzle per file
MAX_KFILES = 40              # output files per notebook
RUN_MAX = 13 * 3600          # Kaggle runs end within 12 h: an older run's outputs are final
CACHE = os.path.join(ROOT, 'store', 'refresh_public_cache.json')
CACHE_TTL = 24 * 3600        # everything is rescanned after 24-48 h (spread per entry)
KCALL_GAP = 0.5              # seconds between notebook output listings
PARSER = 2                   # bump when parsing changes so cached sources are read again
csv.field_size_limit(16 * MAX_CELL)
# Lead ledger: shortest valid PUBLIC program length per puzzle (seen since 7 Dec; seeded from the store's public-tagged
# entries, our own entries seeded as ties). Our lead on a puzzle = ledger len - store len.
LEDGER_PATH = os.path.join(ROOT, 'store', 'public_best.json')
LEDGER = {}
LED_KEEP = 3                 # shortest raw candidates per puzzle per file checked against the ledger


def load_ledger(st):
    try:
        return json.load(open(LEDGER_PATH))
    except (OSError, ValueError):
        now = int(time.time())
        return {k: {'len': v['len'], 'src': v.get('tag', '') if str(v.get('tag', '')).startswith('pub')
                    else 'assumed tie (seed 7 Dec)', 'at': now} for k, v in st.items()}


def save_ledger():
    tmp = LEDGER_PATH + '.tmp'
    with open(tmp, 'w') as fh:
        json.dump(LEDGER, fh, separators=(',', ':'), sort_keys=True)
    os.replace(tmp, LEDGER_PATH)


def update_ledger(P, sink, tag):
    n = 0
    for pid, lst in sink.led.items():
        if pid not in P:
            continue
        for raw in sorted(lst, key=len):
            cur = LEDGER.get(pid, {}).get('len', 1 << 30)
            if len(raw) >= cur:
                break
            prog = normalize(raw)
            if prog is None or check(P[pid], prog):
                continue
            LEDGER[pid] = {'len': len(prog), 'src': tag, 'at': int(time.time())}; n += 1
            break
    return n


def get(url, out=None, max_time=60, max_bytes=None):
    """Plain curl (https only). With out: download to out, True on success. Else: response body bytes."""
    cmd = ['curl', '-s', '-L', '--fail', '--proto', '=https', '--proto-redir', '=https', '--max-time', str(max_time)]
    if max_bytes:
        cmd += ['--max-filesize', str(int(max_bytes))]
    cmd.append(url)
    if out:
        r = subprocess.run(cmd + ['-o', out], check=False)
        return r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) <= (max_bytes or 1 << 62)
    return subprocess.run(cmd, capture_output=True, check=False).stdout


def get_json(url):
    try:
        return json.loads(get(url))
    except Exception:
        return None


# ---- program formats -------------------------------------------------------------------------------------------
OPS = {'+': '+', '-': '-', '*': '*', '/': '/', 'add': '+', 'sub': '-', 'mul': '*', 'div': '/'}
OP_KEYS = ('op', 'operator', 'operation')
A_KEYS = ('a', 'src1', 'lhs', 'left', 'x', 'i')
B_KEYS = ('b', 'src2', 'rhs', 'right', 'y', 'j')
D_KEYS = ('dst', 'd', 'dest', 'out', 'to', 'c', 'k')
REG = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijkl'   # compact form: op + 3 register chars per instruction
REGI = {c: i for i, c in enumerate(REG)}
COMPACT = re.compile(r'(?:[-+*/][0-9A-Za-l]{3})+')
ID_KEYS = ('id', 'puzzle', 'puzzle_id', 'puzzleId', 'pid')
ID_COLS = {'id', 'puzzle', 'puzzle_id', 'puzzleid', 'puzzle id', 'pid'}


def _reg(x):
    if type(x) is int:
        return x if 0 <= x < 4096 else None
    if isinstance(x, str) and 0 < len(x) <= 4 and x.isascii() and x.isdigit():
        return int(x)
    return None


def _ins(x):
    """[op, a, b, dst] from a 4-list, a dict or a 'op a b dst' string; None if x is not an instruction."""
    if isinstance(x, (list, tuple)):
        if len(x) != 4:
            return None
        op, a, b, d = x
    elif isinstance(x, dict):
        op, a, b, d = (next((x[k] for k in ks if k in x), None) for ks in (OP_KEYS, A_KEYS, B_KEYS, D_KEYS))
    elif isinstance(x, str) and len(x) <= 64:
        parts = x.replace(',', ' ').split()
        if len(parts) != 4:
            return None
        op, a, b, d = parts
    else:
        return None
    op = OPS.get(op.strip().lower()) if isinstance(op, str) else None
    a, b, d = _reg(a), _reg(b), _reg(d)
    if op is None or a is None or b is None or d is None:
        return None
    return [op, a, b, d]


def decode(x):
    """A list that looks like a program (from a list, a JSON string or the compact string form), else None."""
    if isinstance(x, str):
        s = x.strip()
        if not s or len(s) > MAX_CELL:
            return None
        if s[0] == '[':
            try:
                x = json.loads(s)
            except Exception:
                return None
        elif len(s) % 4 == 0 and len(s) <= 4 * MAX_PROG and COMPACT.fullmatch(s):
            return [[s[i], REGI[s[i + 1]], REGI[s[i + 2]], REGI[s[i + 3]]] for i in range(0, len(s), 4)]
        else:
            return None
    if isinstance(x, list) and x and _ins(x[0]) is not None:
        return x
    return None


def normalize(lst):
    """Our program format: a list of [op, a, b, dst] with op in '+-*/' and int registers; None if not possible."""
    if len(lst) > MAX_PROG:
        return None
    out = []
    for ins in lst:
        n = _ins(ins)
        if n is None:
            return None
        out.append(n)
    return out


class Sink:
    """Collects, per puzzle, the distinct programs shorter than the store from one file."""

    def __init__(self, st):
        self.st, self.n, self.cands, self.led = st, 0, {}, {}

    def __call__(self, pid, lst):
        self.n += 1
        if len(lst) < LEDGER.get(pid, {}).get('len', 1 << 30):   # candidate for the public-best ledger
            l = self.led.setdefault(pid, [])
            if len(l) < LED_KEEP or len(lst) < max(len(x) for x in l):
                l.append(lst); l.sort(key=len); del l[LED_KEEP:]
        cur = self.st.get(pid)
        if cur is not None and len(lst) >= cur['len']:
            return
        prog = normalize(lst)
        if prog is None:
            return
        c = self.cands.setdefault(pid, {})
        if len(c) < MAX_CAND:
            c.setdefault(json.dumps(prog, separators=(',', ':')), prog)


class Walker:
    """Finds programs anywhere in parsed JSON: under puzzle-id keys, or in objects that carry a puzzle id field."""

    def __init__(self, pids, emit):
        self.pids, self.emit, self.budget = pids, emit, MAX_NODES

    def pid_of(self, v):
        return self.pids.get(v.strip()) if isinstance(v, str) else None

    def walk(self, o, pid=None, depth=0):
        self.budget -= 1
        if self.budget < 0 or depth > 32:
            return
        if isinstance(o, dict):
            for k in ID_KEYS:
                p = self.pid_of(o.get(k))
                if p:
                    pid = p
                    break
            for k, v in o.items():
                p = self.pid_of(k) or pid
                if isinstance(v, (list, str)):
                    lst = decode(v)
                    if lst is not None:
                        if p:
                            self.emit(p, lst)
                        continue
                if isinstance(v, (dict, list)):
                    self.walk(v, p, depth + 1)
        elif isinstance(o, list):
            lst = decode(o)
            if lst is not None:
                if pid:
                    self.emit(pid, lst)
                return
            for v in o:
                if self.budget < 0:
                    return
                if isinstance(v, (dict, list)):
                    self.walk(v, pid, depth + 1)
                elif pid and isinstance(v, str):
                    lst = decode(v)
                    if lst is not None:
                        self.emit(pid, lst)


def parse_csv(text, name, pids, emit):
    first = text[:65536].split('\n', 1)[0]
    delim = '\t' if name.lower().endswith('.tsv') or ('\t' in first and ',' not in first) else ','
    rd = csv.reader(io.StringIO(text), delimiter=delim)
    try:
        cols = [h.strip().lower() for h in next(rd)]
        idc = [i for i, c in enumerate(cols) if c in ID_COLS]
        if not idc:
            return
        head = []
        for r in rd:
            head.append(r)
            if len(head) >= 200:
                break
        # program columns: any column whose cells decode to programs (id,program; before_program/after_program; ...)
        pcs = sorted({i for r in head for i, cell in enumerate(r)
                      if i not in idc and cell.lstrip()[:1] in ('[', '+', '-', '*', '/') and decode(cell) is not None})
        if not pcs:
            return
        n = 0
        for rows in (head, rd):
            for r in rows:
                n += 1
                if n > MAX_ROWS:
                    return
                pid = next((pids[r[i].strip()] for i in idc if i < len(r) and r[i].strip() in pids), None)
                if not pid:
                    continue
                for i in pcs:
                    if i < len(r):
                        lst = decode(r[i])
                        if lst is not None:
                            emit(pid, lst)
    except csv.Error:
        return


KINDS = (('.csv', 'csv'), ('.tsv', 'csv'), ('.jsonl', 'jsonl'), ('.ndjson', 'jsonl'), ('.json', 'json'))
COMPRESSED = ('.xz', '.lzma', '.gz', '.bz2')


def kind_of(name):
    """(parser, compression suffix or None) for a file name; parser None if the file is not read."""
    n, comp = name.lower(), None
    for c in COMPRESSED:
        if n.endswith(c):
            n, comp = n[:-len(c)], c
            break
    return next((k for e, k in KINDS if n.endswith(e)), None), comp


def decompress(raw, comp, cap):
    """At most cap decompressed bytes; None if the data is corrupt or would decompress to more (bombs)."""
    try:
        if comp is None:
            out = raw
        elif comp in ('.xz', '.lzma'):
            out = lzma.LZMADecompressor(memlimit=256 << 20).decompress(raw, max_length=cap + 1)
        elif comp == '.gz':
            out = zlib.decompressobj(47).decompress(raw, cap + 1)
        else:
            out = bz2.BZ2Decompressor().decompress(raw, max_length=cap + 1)
    except Exception:
        return None
    return out if len(out) <= cap else None


def parse_bytes(raw, name, pids, st):
    """Sink with the programs found in one (possibly compressed) file, or None if it is not a program file."""
    kind, comp = kind_of(name)
    if not kind:
        return None
    data = decompress(raw, comp, MAX_JSON if kind == 'json' else MAX_FILE)
    if not data:
        return None
    text = data.decode('utf-8-sig', 'replace')
    del data
    sink = Sink(st)
    try:
        if kind == 'csv':
            parse_csv(text, name, pids, sink)
        elif kind == 'json':
            Walker(pids, sink).walk(json.loads(text))
        else:
            w = Walker(pids, sink)
            for i, line in enumerate(io.StringIO(text)):
                if i >= MAX_ROWS or w.budget < 0:
                    break
                s = line.strip()
                if s[:1] in ('{', '['):
                    try:
                        o = json.loads(s)
                    except Exception:
                        continue
                    w.walk(o)
    except Exception:   # malformed or hostile content (ValueError, RecursionError, ...): keep what was read
        pass
    return sink if sink.n else None


def scan_zip(path, pids, st):
    """{member name: Sink} for the program files in a zip; None if path is not a readable zip."""
    try:
        z = zipfile.ZipFile(path)
    except Exception:
        return None
    out, total = {}, 0
    with z:
        for info in z.infolist()[:MAX_MEMBERS]:
            kind, comp = kind_of(info.filename)
            if info.is_dir() or not kind or total > MAX_ARCHIVE:
                continue
            cap = MAX_DOWNLOAD if comp else (MAX_JSON if kind == 'json' else MAX_FILE)
            if info.file_size > cap:
                continue
            try:
                with z.open(info) as f:
                    raw = f.read(cap + 1)   # bounded even if the header lies about the size
            except Exception:
                continue
            total += len(raw)
            if len(raw) > cap:
                continue
            sink = parse_bytes(raw, info.filename, pids, st)
            if sink:
                out[info.filename] = sink
    return out


def scan_file(path, name, pids, st):
    """{name: Sink} for one downloaded notebook output file (a zip is scanned member by member)."""
    if name.lower().endswith('.zip'):
        return scan_zip(path, pids, st) or {}
    with open(path, 'rb') as f:
        raw = f.read(MAX_DOWNLOAD + 1)
    sink = parse_bytes(raw, name, pids, st) if len(raw) <= MAX_DOWNLOAD else None
    return {name: sink} if sink else {}


def merge(st, P, sink, tag):
    """Offer the file's shorter candidates, shortest first, to the store. Returns (puzzles improved, instructions)."""
    wins = gain = 0
    for pid, c in sink.cands.items():
        for prog in sorted(c.values(), key=len):
            cur = st[pid]['len']
            if len(prog) >= cur:
                break
            try:
                ok = offer(st, P[pid], prog, tag)
            except Exception:
                ok = False
            if ok:
                wins += 1
                gain += cur - len(prog)
                break
    return wins, gain


# ---- sources ---------------------------------------------------------------------------------------------------
def list_datasets(pages):
    """(datasets found by all searches, newest first; number of failed listing calls)."""
    seen, fails = {}, 0
    for q in SEARCHES:
        for page in range(1, pages + 1):
            d = get_json(f'{API}/datasets/list?search={urllib.parse.quote(q)}&sortBy=updated&page={page}')
            if d is None:   # HTTP error (e.g. 429 rate limit) or garbage: the rest of this search waits for the next run
                fails += 1
                break
            if not isinstance(d, list) or not d:
                break
            for x in d:
                if isinstance(x, dict) and REF.fullmatch(str(x.get('ref', ''))):
                    seen.setdefault(x['ref'], x)
    return sorted(seen.values(), key=lambda x: str(x.get('lastUpdated') or ''), reverse=True), fails


def list_kernels(sort, n):
    d = get_json(f'{API}/kernels/list?competition=santa-2026&sortBy={sort}&pageSize=100')
    if not isinstance(d, list):
        print(f'notebook listing ({sort}) failed')
        return []
    return [k for k in d if isinstance(k, dict) and REF.fullmatch(str(k.get('ref', '')))][:n]


def relevant(x):
    t = ' '.join(str(x.get(k) or '') for k in ('title', 'subtitle', 'ref')).lower()
    if any(s in t for s in NOT_OURS):
        return False
    return any(k in t for k in TITLE_KEYS) or bool(ELF.search(t))


def on_skip_list(ref, *texts):
    t = ' '.join([ref] + [json.dumps(x) if not isinstance(x, str) else x for x in texts]).lower()
    return (ref.split('/')[0].lower() in SKIP_OWNERS or any(s in t for s in SKIP_REF_PARTS)
            or any(s in t for s in SKIP_TEXT) or any(f'"{o}/' in t or f' {o}/' in t for o in SKIP_OWNERS))


def age_seconds(ts):
    try:
        t = datetime.datetime.fromisoformat(str(ts).replace('Z', '+00:00'))
        return time.time() - t.timestamp()
    except Exception:
        return 0.0


def load_cache():
    try:
        c = json.load(open(CACHE))
        now = time.time()
        return {k: t for k, t in c.items() if isinstance(t, (int, float))
                and now - t < CACHE_TTL * (1 + int(hashlib.md5(k.encode()).hexdigest()[:4], 16) / 65536)}
    except Exception:
        return {}


def save_cache(c):
    tmp = CACHE + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(c, f, separators=(',', ':'), sort_keys=True)
    os.replace(tmp, CACHE)


FLAGS, OPTIONS = {'--dry', '--nocache'}, {'--max', '--pages', '--kernels', '--recent', '--kcalls', '--budget'}


def main(argv):
    def opt(name, default):
        return int(argv[argv.index(name) + 1]) if name in argv else default

    rest = [a for i, a in enumerate(argv) if a not in FLAGS | OPTIONS and not (i and argv[i - 1] in OPTIONS)]
    if rest:   # --help or a typo: show usage instead of running a real refresh
        print(__doc__)
        sys.exit(0 if rest in (['--help'], ['-h']) else 2)

    dry, nocache = '--dry' in argv, '--nocache' in argv
    mx, pages, nk, nr, budget = opt('--max', 200), opt('--pages', 8), opt('--kernels', 40), opt('--recent', 100), opt('--budget', 1500)
    kcalls = opt('--kcalls', 50)
    t0 = time.time()
    puzzles = load_puzzles('scored')
    P = {p.id: p for p in puzzles}
    pids = {p.id: p.id for p in puzzles}
    for p in puzzles:   # some files key programs by sha256 of the puzzle as compact JSON [starting_values, targets, limit]
        pids[hashlib.sha256(json.dumps([p.sv, p.targets, p.limit], separators=(',', ':')).encode()).hexdigest()] = p.id
    st = load_store()
    LEDGER.clear(); LEDGER.update(load_ledger(st))
    before = sum(v['len'] for v in st.values())
    cache = load_cache()
    use = {} if nocache else cache
    done = {}
    tot = Counter()

    def commit():
        if dry:
            return
        save_store(st)
        save_ledger()
        save_cache({**cache, **done})

    def merge_files(files, tag_of, label):
        wins = gain = 0
        for name, sink in files.items():
            w, g = merge(st, P, sink, tag_of(name))
            tot['ledger'] += update_ledger(P, sink, tag_of(name))
            wins, gain = wins + w, gain + g
            tot['files'] += 1
            tot['programs'] += sink.n
            if w:
                print(f'  {label} {name}: improves {w} puzzles by {g}')
        tot['gain'] += gain
        return wins, gain

    ds, list_fails = list_datasets(pages)
    fallback = not ds and list_fails > 0
    if fallback:   # listings rate-limited: the known sources directly, once per hour (the hour is the cache key)
        hour = time.strftime('%Y-%m-%dT%H', time.gmtime())
        ds = [{'ref': r, 'title': 'Santa 2026 (fallback list)', 'licenseName': lic, 'currentVersionNumber': 'fallback',
               'lastUpdated': hour, 'totalBytes': 0} for r, lic in FALLBACK.items()]
    skip, cands = Counter(), []
    for x in ds:
        ref = x['ref']
        if not relevant(x):
            skip['unrelated'] += 1
        elif on_skip_list(ref, x.get('title'), x.get('subtitle'), x.get('creatorName'), x.get('ownerName')):
            skip['skip-list'] += 1
        elif x.get('licenseName') not in ALLOWED:
            skip['license'] += 1
        elif (x.get('totalBytes') or 0) >= MAX_DATASET_BYTES:
            skip['too large'] += 1
        else:
            cands.append(x)
    print(f'store before {before}; datasets: {len(ds)} ' + ('from the FALLBACK list (every search failed)' if fallback else f'found by {len(SEARCHES)} searches')
          + (f' ({list_fails} listing calls failed: rate limit?)' if list_fails else '') + f', {len(cands)} openly licensed '
          f'Santa 2026 candidates (skipped: {", ".join(f"{v} {k}" for k, v in sorted(skip.items()))})')
    tmp = tempfile.mkdtemp(prefix='elfpub_')
    try:
        n_dl = n_cached = n_late = 0
        for x in cands:
            ref, ver = x['ref'], x.get('currentVersionNumber')
            key = f'd:{ref}@{ver}@{x.get("lastUpdated")}:p{PARSER}'
            if key in use:
                n_cached += 1
                continue
            if n_dl >= mx or time.time() - t0 > budget:
                n_late += 1
                continue
            n_dl += 1
            zp = os.path.join(tmp, ref.replace('/', '_') + '.zip')
            ok = get(f'{API}/datasets/download/{ref}', zp, max_time=180, max_bytes=MAX_DOWNLOAD)
            files = scan_zip(zp, pids, st) if ok else None
            if os.path.exists(zp):
                os.remove(zp)
            if files is None:
                print(f'  {ref} v{ver}: download failed or not a zip')
                continue
            owner = ref.split('/')[0]
            wins, gain = merge_files(files, lambda n: f'pub:{owner}/{os.path.basename(n)}', f'{ref} [{x["licenseName"]}]')
            print(f'  {ref} v{ver} [{x["licenseName"]}]: {len(files)} program files, '
                  f'{sum(s.n for s in files.values())} programs; improves {wins} puzzles by {gain}')
            done[key] = time.time()
            if wins:
                commit()
        print(f'datasets: {n_dl} downloaded, {n_cached} unchanged since last scan, {n_late} left for the next run')

        # Public competition notebooks (Kaggle's default license for public notebooks is Apache 2.0): their outputs.
        ks, seen_k = [], set()
        for k in list_kernels('dateRun', nr) + list_kernels('scoreAscending', nk):
            if k['ref'] not in seen_k:
                seen_k.add(k['ref'])
                ks.append(k)
        # Least recently checked first (19 Dec): notebooks that are still being re-run are never cached, so in list
        # order they used every call of the budget and the rest of the list (top-scoring notebooks included) starved.
        ks.sort(key=lambda k: use.get(f'kchk:{k["ref"]}', 0))
        n_k = n_kcached = n_klate = n_kskip = n_kfiles = n_kfail = fails_in_row = 0
        for k in ks:
            ref, lrt = k['ref'], str(k.get('lastRunTime') or '')
            if on_skip_list(ref, k.get('title'), k.get('author'), k.get('datasetDataSources'), k.get('kernelDataSources')):
                n_kskip += 1
                continue
            kkey = f'k:{ref}@{lrt}:p{PARSER}'
            if kkey in use:
                n_kcached += 1
                continue
            if time.time() - t0 > budget or n_k + n_kfail >= kcalls or fails_in_row >= 3:
                n_klate += 1
                continue
            if n_k + n_kfail:
                time.sleep(KCALL_GAP)
            user, slug = ref.split('/', 1)
            o = get_json(f'{API}/kernels/output?userName={user}&kernelSlug={slug}')
            if not isinstance(o, dict):
                n_kfail += 1
                fails_in_row += 1
                continue
            n_k += 1
            fails_in_row = 0
            done[f'kchk:{ref}'] = time.time()
            outs = [f for f in (o.get('files') or []) if isinstance(f, dict) and isinstance(f.get('fileName'), str)
                    and isinstance(f.get('url'), str) and f['url'].startswith('https://')
                    and (kind_of(f['fileName'])[0] or f['fileName'].lower().endswith('.zip'))][:MAX_KFILES]
            complete = True
            files, n_new = {}, 0
            for f in outs:
                name = f['fileName']
                m = re.search(r'/kf/(\d+)/', f['url'])
                fkey = f'kf:{m.group(1) if m else ref + "@" + lrt}/{name}:p{PARSER}'
                if fkey in use:
                    continue
                if time.time() - t0 > budget:
                    complete = False
                    break
                fp = os.path.join(tmp, 'k.bin')
                if get(f['url'], fp, max_time=180, max_bytes=MAX_DOWNLOAD):
                    files.update(scan_file(fp, name, pids, st))
                    done[fkey] = time.time()
                    n_new += 1
                else:
                    complete = False
                if os.path.exists(fp):
                    os.remove(fp)
            n_kfiles += n_new
            if files:
                wins, gain = merge_files(files, lambda n: f'pubnb:{ref}/{n}', f'notebook {ref}')
                print(f'  notebook {ref}: {n_new} new output files, {len(files)} with programs, '
                      f'{sum(s.n for s in files.values())} programs; improves {wins} puzzles by {gain}')
                if wins:
                    commit()
            if complete and lrt and age_seconds(lrt) > RUN_MAX:
                done[kkey] = time.time()
        print(f'notebooks: {len(ks)} listed ({nr} most recently run + top {nk} by score), {n_k} checked, '
              f'{n_kfiles} new output files read, {n_kcached} unchanged, {n_kskip} skip-list, {n_kfail} listing failures '
              f'(rate limit?), {n_klate} left for the next run')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    after = sum(v['len'] for v in st.values())
    print(f'scanned {tot["files"]} program files ({tot["programs"]} programs) in {time.time() - t0:.0f} s; '
          f'store after {after} (public gain {tot["gain"]})')
    if dry:
        print('dry run: store and cache not written')
        return
    if tot['gain']:
        save_store(st)
        print('saved')
    save_ledger()
    lead = sum(max(0, LEDGER[k]['len'] - v['len']) for k, v in st.items() if k in LEDGER)
    print(f'ledger: {tot["ledger"]} public-best updates; our lead over the public: {lead} instructions')
    save_cache({**cache, **done})


if __name__ == '__main__':
    main(sys.argv[1:])
