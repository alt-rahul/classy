"""W10 bug-fix bundle on the swap notebook (docs/FABLE_AUDIT_1207.md sections 0.1, 0.3, 0.5, 0.6; docs/W10_FIX.md).

Base: the swap notebook = our 0.527 fork + sanpier's e160 export line + the swap cell right after STRAT, built with
``make_swap.add_swap(fork, arm='a', cap=None, at=STRAT+1)`` (checked equal to ``make_swap.build('swap')``). Each fix is
a separate, toggleable patch; every patch locates its cell by content and asserts that its anchor occurs exactly once.
All patches are static text edits of the notebook source; no third-party code is executed here.

    1  fix1_sign      cell 16 (plain) ``_dual_mode_mass_sync``: TIMSTOF_SCALE = 1.0 - (-1.5)*1e-6 -> 1.0 + (-1.5)*1e-6
    2  fix2_adducts   cell 17 (packed base85+lzma, sha256-pinned): ExtLib ADDUCT_DELTA gains '[M-2H2O+H]+' and
                      '[M-H2O-H]-' (same convention as its '[M-H2O+H]+' entry); decoded, edited, re-encoded, pin updated
    3  fix3_dedup     a cell after the last list-writing cell (the swap cell), before the proof cell: per list keep the
                      first SMILES of each metric key, refill shortened lists from earlier-stage snapshots (W10_BACKFILL)
    4  fix4_pre_uniq  a cell right before UNIQ (cell 21) copies submission.csv to submission_pre_uniq.csv
                      unconditionally, and UNIQ's own conditional write of that file is removed (packed cell 21
                      re-encoded): the weak group of cells 33 / 37 no longer depends on whether UNIQ changed a list

Arms (private, GPU T4, internet off, the fork's Docker image and data sources, COMMIT_MODE as in the fork)::

    fix    casmi26-0527-swap-fix    swap + fixes 1, 2, 3, 4
    fix1   casmi26-0527-swap-fix1   swap + fix 1 only

Commands::

    python scripts/make_fix.py verify-sign                       # the fix-1 check on train (np-examples, enveda-180)
    python scripts/make_fix.py notebook [--arm fix]               # dist/kaggle/fix/<slug>.ipynb
    python scripts/make_fix.py push --arm fix [--after-started SLUG] [--wait --fetch]
    python scripts/make_fix.py fetch|check --arm fix [--version-tag v1] [--ref DIR]
"""

from __future__ import annotations

import argparse
import base64
import collections
import hashlib
import json
import lzma
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kaggle_common as kc  # noqa: E402
import make_rrf as mr  # noqa: E402
import make_swap as ms  # noqa: E402

ROOT = kc.ENV_ROOT
OUT_DIR = ROOT / "dist" / "kaggle" / "fix"
FETCH_DIR = ROOT / "dist" / "kaggle" / "output"
LEASE_DIR = ROOT / "logs" / "gpu_lease"
SWAP_SLUG = "casmi26-0527-swap"
AGENT = "w10-fix-agent"
LEASE_MIN = 120

# --- packed cells ("Upstream V66AG code cell N, stored losslessly": base85 + lzma, sha256-pinned) ------------------

V66AG_BLOB = re.compile(r"^_v66ag_body = _v66ag_lz\.decompress\(_v66ag_b64\.b85decode\('([^']+)'\)\)$", re.M)
V66AG_SHA = re.compile(r"^assert _v66ag_hash\.sha256\(_v66ag_body\)\.hexdigest\(\) == '([0-9a-f]{64})'$", re.M)


def _src(cell: dict) -> str:
    return mr._src(cell)


def is_v66ag(cell_src: str) -> bool:
    return len(V66AG_BLOB.findall(cell_src)) == 1 and len(V66AG_SHA.findall(cell_src)) == 1


def unpack_v66ag(cell_src: str) -> str:
    """The decoded source of a packed V66AG cell (its sha256 pin checked)."""
    (blob,), (sha,) = V66AG_BLOB.findall(cell_src), V66AG_SHA.findall(cell_src)
    body = lzma.decompress(base64.b85decode(blob))
    assert hashlib.sha256(body).hexdigest() == sha, "packed cell sha256 pin does not match its blob"
    return body.decode("utf-8")


def repack_v66ag(cell_src: str, new_body: str, note: str) -> str:
    """The packed cell with its blob and sha256 pin replaced by ``new_body`` (round trip checked) and one comment line
    ``note`` inserted after the header comment."""
    old = unpack_v66ag(cell_src)
    assert new_body != old, "repack without a change"
    compile(new_body, "v66ag_repacked", "exec")
    raw = new_body.encode("utf-8")
    blob = base64.b85encode(lzma.compress(raw, format=lzma.FORMAT_XZ, preset=9)).decode("ascii")
    assert "'" not in blob and "\n" not in blob
    assert lzma.decompress(base64.b85decode(blob)) == raw
    sha = hashlib.sha256(raw).hexdigest()
    out = V66AG_BLOB.sub(lambda _m: f"_v66ag_body = _v66ag_lz.decompress(_v66ag_b64.b85decode('{blob}'))", cell_src)
    out = V66AG_SHA.sub(lambda _m: f"assert _v66ag_hash.sha256(_v66ag_body).hexdigest() == '{sha}'", out)
    lines = out.split("\n")
    assert lines[0].startswith("# Upstream V66AG code cell"), lines[0][:80]
    h0 = hashlib.sha256(old.encode("utf-8")).hexdigest()[:16]
    lines.insert(1, f"# ours (W10, scripts/make_fix.py): {note} Packed source = the fork's (sha256 {h0}...) with that "
                    f"edit (sha256 {sha[:16]}...).")
    out = "\n".join(lines)
    assert unpack_v66ag(out) == new_body
    return out


def _cells_with(nb: dict, needle: str, packed: bool | None = None) -> list[int]:
    """Indices of code cells whose source (decoded, for packed cells) contains ``needle``."""
    out = []
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] != "code":
            continue
        s = _src(c)
        if is_v66ag(s):
            if packed is not False and needle in unpack_v66ag(s):
                out.append(i)
        elif packed is not True and needle in s:
            out.append(i)
    return out


def _one(nb: dict, needle: str, packed: bool | None = None) -> int:
    idx = _cells_with(nb, needle, packed)
    assert len(idx) == 1, f"{needle[:60]!r}: {len(idx)} cells {idx}"
    return idx[0]


def _replace_once(text: str, old: str, new: str) -> str:
    assert text.count(old) == 1, f"anchor occurs {text.count(old)} times: {old[:70]!r}"
    return text.replace(old, new)


def _code(text: str, cid: str) -> dict:
    return mr._code(text, cid)


# --- fix 1: dual-mode mass sync calibration sign (cell 16) ----------------------------------------------------------

SIGN_OLD = "    TIMSTOF_SCALE = 1.0 - (-1.5) * 1e-6\n"
SIGN_NEW = ("    TIMSTOF_SCALE = 1.0 + (-1.5) * 1e-6   # ours (W10 fix 1): was 1.0 - (-1.5) * 1e-6, which moved the target "
            "1.5 ppm AWAY from the truth (timsTOF (exact - measured)/measured is about -1.5 ppm)\n")


def fix1_sign(nb: dict) -> dict:
    out = json.loads(json.dumps(nb))
    i = _one(out, "def _dual_mode_mass_sync(", packed=False)
    assert _cells_with(out, "TIMSTOF_SCALE") == [i], _cells_with(out, "TIMSTOF_SCALE")
    s = _src(out["cells"][i])
    out["cells"][i]["source"] = _replace_once(s, SIGN_OLD, SIGN_NEW)
    assert out["cells"][i]["source"].count("TIMSTOF_SCALE") == s.count("TIMSTOF_SCALE")
    return out


# --- fix 2: ExtLib ADDUCT_DELTA (cell 17, packed) -------------------------------------------------------------------

# Convention of the table (checked in tests): proton 1.007276, H2O 18.010565, so '[M-H2O+H]+' = -17.003289.
PROTON, WATER = 1.007276, 18.010565
NEW_ADDUCTS = {"[M-2H2O+H]+": round(PROTON - 2 * WATER, 6), "[M-H2O-H]-": round(-PROTON - WATER, 6)}
ADDUCT_ANCHOR = "      '[M+CH3COO]-': 59.013851,\n  }\n"
ADDUCT_NEW = ("      '[M+CH3COO]-': 59.013851,\n"
              f"      '[M-2H2O+H]+': {NEW_ADDUCTS['[M-2H2O+H]+']:.6f},   # ours (W10 fix 2): was missing (proton default)\n"
              f"      '[M-H2O-H]-': {NEW_ADDUCTS['[M-H2O-H]-']:.6f},   # ours (W10 fix 2): was missing (proton default)\n"
              "  }\n")


def fix2_adducts(nb: dict) -> dict:
    out = json.loads(json.dumps(nb))
    i = _one(out, "  ADDUCT_DELTA = {\n", packed=True)
    s = _src(out["cells"][i])
    body = unpack_v66ag(s)
    assert body.count("ADDUCT_DELTA = {") == 1
    for k in NEW_ADDUCTS:
        assert f"'{k}'" not in body, k
    new_body = _replace_once(body, ADDUCT_ANCHOR, ADDUCT_NEW)
    out["cells"][i]["source"] = repack_v66ag(s, new_body, "ExtLib ADDUCT_DELTA gains '[M-2H2O+H]+' and '[M-H2O-H]-' "
                                                          "(audit 0.3), nothing else changed.")
    return out


# --- fix 3: metric-key dedup + backfill (cell after the last list-writing cell) -------------------------------------

DEDUP_CELL_ID = "w10-dedup"
DEDUP_CELL = r'''
# ===== ours (W10 fix 3, scripts/make_fix.py): metric-key dedup of every list, after the last list-writing cell =====
# Per list: keep the first SMILES of each metric key (stereo removed, RDKit canonical tautomer, InChIKey first block:
# the official metric's key; an unparsable SMILES is keyed by its string). A list that lost entries is refilled up to
# its old length from the lists of earlier stages (W10_BACKFILL, in that order, each in rank order), skipping keys
# already listed. Lists without a duplicate stay byte-identical. Session guard or any error in the scoring rerun:
# submission.csv stays as it is (the commit run raises on code errors).
W10_DEDUP_ON = True
W10_DEDUP_START_MAX_H = 8.90      # session hours: later -> skipped
W10_DEDUP_ABORT_H = 8.95          # session hours: stop; the lists not reached stay as they are
W10_BACKFILL = ('submission_pre_overlay.csv', 'submission_pre_strat.csv', 'submission_before_vt.csv',
                'submission_pre_e180x.csv', 'submission_pre_npx.csv', 'submission_pre_uniq.csv')


def _w10_dedup(work='/kaggle/working', nb_t0=None):
    import json, os, time
    import pandas as pd
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog('rdApp.*')
    t0 = time.time()
    el = (t0 - float(nb_t0)) / 3600.0 if nb_t0 is not None else 0.0
    audit = dict(session_h=round(el, 3), status='started')
    aud_path = os.path.join(work, 'w10_dedup_audit.json')
    if el > W10_DEDUP_START_MAX_H:
        audit['status'] = 'skipped: session guard'
        json.dump(audit, open(aud_path, 'w'), indent=1)
        print('[w10-dedup] skipped: session %.2f h' % el, flush=True)
        return audit
    deadline = float(nb_t0) + W10_DEDUP_ABORT_H * 3600.0 if nb_t0 is not None else float('inf')
    sub_path = os.path.join(work, 'submission.csv')
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    taut = rdMolStandardize.TautomerEnumerator()
    cache = {}

    def key(s):
        k = cache.get(s)
        if k is None:
            k = 'raw:' + s
            try:
                m = Chem.MolFromSmiles(s)
                if m is not None:
                    Chem.RemoveStereochemistry(m)
                    ik = Chem.MolToInchiKey(taut.Canonicalize(m))
                    if ik:
                        k = ik[:14]
            except Exception:
                pass
            cache[s] = k
        return k

    back = []
    for name in W10_BACKFILL:
        p = os.path.join(work, name)
        if os.path.exists(p):
            try:
                d = pd.read_csv(p, dtype=str, keep_default_na=False)
                back.append((name, dict(zip(d.iloc[:, 0].astype(str), d.iloc[:, 1].astype(str)))))
            except Exception as e:
                audit.setdefault('backfill_errors', {})[name] = repr(e)[:200]
    audit['backfill_sources'] = [n for n, _ in back]
    new, examples = [], []
    n = dict(lists=0, reached=0, changed=0, dup_slots=0, filled=0, left_short=0)
    for mid, x in zip(sub.molecule_id.astype(str), sub.smiles):
        n['lists'] += 1
        if time.time() > deadline:
            new.append(x)
            continue
        n['reached'] += 1
        L = [t for t in x.split(';') if t]
        seen, keep, drop = set(), [], []
        for r, s in enumerate(L, 1):
            k = key(s)
            if k in seen:
                drop.append(r)
                continue
            seen.add(k)
            keep.append(s)
        if not drop:
            new.append(x)
            continue
        target, fill = min(25, len(L)), []
        for name, d in back:
            for s in d.get(mid, '').split(';'):
                if len(keep) >= target:
                    break
                k = key(s) if s else None
                if not s or k in seen or k.startswith('raw:'):
                    continue
                seen.add(k)
                keep.append(s)
                fill.append(name)
            if len(keep) >= target:
                break
        assert 1 <= len(keep) <= 25 and all(t and ';' not in t for t in keep), (mid, keep[:3])
        n['changed'] += 1
        n['dup_slots'] += len(drop)
        n['filled'] += len(fill)
        n['left_short'] += len(keep) < target
        examples.append(dict(mid=mid, dropped_ranks=drop, filled_from=fill))
        new.append(';'.join(keep))
    audit.update(n, lists_changed=examples[:50], keyed=len(cache), seconds=round(time.time() - t0, 1),
                 aborted=n['reached'] < n['lists'])
    if n['changed']:
        res = sub.assign(smiles=new)
        assert len(res) == len(sub) and (res.molecule_id == sub.molecule_id).all()
        assert all(1 <= len(v.split(';')) <= 25 and all(v.split(';')) for v in res.smiles)
        sub.to_csv(os.path.join(work, 'submission_pre_w10dedup.csv'), index=False)
        res.to_csv(sub_path + '.w10_tmp', index=False)
        os.replace(sub_path + '.w10_tmp', sub_path)
        audit['status'] = 'applied'
    else:
        audit['status'] = 'no duplicates: submission.csv unchanged'
    json.dump(audit, open(aud_path, 'w'), indent=1, default=str)
    print('[w10-dedup]', json.dumps({k: v for k, v in audit.items() if k != 'lists_changed'}, default=str), flush=True)
    for e in examples[:20]:
        print('[w10-dedup]', json.dumps(e), flush=True)
    return audit


if __name__ != 'w10_test' and W10_DEDUP_ON:
    try:
        _w10_dedup(work=str(globals().get('ROOT', '/kaggle/working')), nb_t0=globals().get('NB_T0'))
    except Exception:
        import traceback as _w10_tb
        _w10_tb.print_exc()
        if not globals().get('IS_RERUN'):
            raise
        print('[w10-dedup] failed in the scoring rerun: submission.csv kept', flush=True)
'''

PROOF_NEEDLE = "000-v66ag-proof.json"


def fix3_dedup(nb: dict) -> dict:
    """Insert the dedup cell right after the last list-writing cell: before the proof cell, after the swap cell."""
    out = json.loads(json.dumps(nb))
    assert not any(c.get("id") == DEDUP_CELL_ID for c in out["cells"]), "dedup cell already present"
    proof = _one(out, PROOF_NEEDLE, packed=False)
    swap = [i for i, c in enumerate(out["cells"]) if c.get("id") == ms.SWAP_CELL_ID]
    strat = _one(out, "_strat()", packed=False)
    if swap and swap[0] > proof:          # swap appended last (add_swap default): dedup goes after it
        at = len(out["cells"])
    else:
        at = proof
        assert all(i < proof for i in swap) and strat < proof
    out["cells"].insert(at, _code(DEDUP_CELL, DEDUP_CELL_ID))
    return out


# --- fix 4: submission_pre_uniq.csv written unconditionally before UNIQ (cell 21) -----------------------------------

PREUNIQ_CELL_ID = "w10-pre-uniq"
PREUNIQ_CELL = r'''
# ===== ours (W10 fix 4, scripts/make_fix.py): the pre-UNIQ snapshot, written unconditionally =====
# The weak group (cell 33 VT stratum, cell 37 _weak_group: no library match >= 0.825, ExtLib left rank 1 alone, positive
# spectra only) compares rank 1 of the pre-ExtLib snapshot with rank 1 of submission_pre_uniq.csv if that file exists,
# else with a later list. UNIQ (next cell) wrote the file only when it changed a list. It is now written here, always,
# right before UNIQ (same bytes UNIQ would have written: its input), and UNIQ's own conditional write is removed.
import os as _w10_os, shutil as _w10_sh
try:
    _w10_root = str(globals().get('ROOT', '/kaggle/working'))
    _w10_sp = _w10_os.path.join(_w10_root, 'submission.csv')
    if _w10_os.path.exists(_w10_sp):
        _w10_sh.copyfile(_w10_sp, _w10_os.path.join(_w10_root, 'submission_pre_uniq.csv'))
        print('[w10-preuniq] submission_pre_uniq.csv written (unconditional)', flush=True)
    else:
        print('[w10-preuniq] submission.csv not found: nothing written', flush=True)
except Exception as _w10_e:
    print('[w10-preuniq] failed:', repr(_w10_e), flush=True)
    if not globals().get('IS_RERUN'):
        raise
'''
UNIQ_WRITE_OLD = "                (Path(work) / 'submission_pre_uniq.csv').write_bytes(before)\n"
UNIQ_WRITE_NEW = ("                # ours (W10 fix 4): submission_pre_uniq.csv is written unconditionally by the cell "
                  "before UNIQ (same bytes)\n")


def fix4_pre_uniq(nb: dict) -> dict:
    out = json.loads(json.dumps(nb))
    assert not any(c.get("id") == PREUNIQ_CELL_ID for c in out["cells"]), "pre-uniq cell already present"
    i = _one(out, "def uniq_run(", packed=True)
    assert _cells_with(out, "'submission_pre_uniq.csv').write_bytes(") == [i]
    s = _src(out["cells"][i])
    body = unpack_v66ag(s)
    new_body = _replace_once(body, UNIQ_WRITE_OLD, UNIQ_WRITE_NEW)
    out["cells"][i]["source"] = repack_v66ag(s, new_body, "UNIQ no longer writes submission_pre_uniq.csv on change "
                                                          "(the cell before it writes it unconditionally; audit 0.6).")
    readers = _cells_with(out, "submission_pre_uniq.csv")
    assert all(r >= i for r in readers), readers        # cell 25 (report), 33 (VT stratum), 37 (_weak_group): all later
    out["cells"].insert(i, _code(PREUNIQ_CELL, PREUNIQ_CELL_ID))
    return out


# --- hypothesis toggles from the mass-gate audit (gate_audit; OFF in both pushed arms) ----------------------------

VT_CFG_OLD = "VT_CFG = {'BUDGET_S': 6000, "
VT_ERR = (-2.3, 5.3)       # vt_core default (-3.0, 4.6) shifted +0.7 ppm, same width: np-examples truths out 3.2% -> 2.0%


def fix5_vt_window(nb: dict, lo: float = VT_ERR[0], hi: float = VT_ERR[1]) -> dict:
    """Cell 33 (packed): VT_CFG gains ERR_LO / ERR_HI (vt_runner and vt_core read them from the cfg over their
    defaults -3.0 / 4.6), so the generated-tier window is centred on the measured timsTOF offset."""
    out = json.loads(json.dumps(nb))
    i = _one(out, VT_CFG_OLD, packed=True)
    s = _src(out["cells"][i])
    body = unpack_v66ag(s)
    assert "'ERR_LO'" not in body.split("VT_SMOKE_N")[0]
    new = f"VT_CFG = {{'ERR_LO': {lo}, 'ERR_HI': {hi}, 'BUDGET_S': 6000, "
    out["cells"][i]["source"] = repack_v66ag(s, _replace_once(body, VT_CFG_OLD, new),
                                             f"VT window ERR_LO/ERR_HI {lo}/{hi} ppm (vt_core default -3.0/4.6).")
    return out


MASS_OLD = "MASS_CENTER, MASS_FREE, MASS_FULL, MASS_W = -1.5, 3.0, 8.0, 0.15"


def fix6_mass_free(nb: dict, free: float = 4.0) -> dict:
    """Cell 1 (plain config): MASS_FREE 3.0 -> ``free`` (V8 prior penalises np-examples truths 5.6% -> 1.6% at 4.0;
    the same global is the runner tolerance of the mass rank-1 rule and the N-1c guard)."""
    out = json.loads(json.dumps(nb))
    i = _one(out, MASS_OLD, packed=False)
    out["cells"][i]["source"] = _replace_once(_src(out["cells"][i]), MASS_OLD,
                                              f"MASS_CENTER, MASS_FREE, MASS_FULL, MASS_W = -1.5, {free}, 8.0, 0.15")
    return out


FIXES = {1: fix1_sign, 2: fix2_adducts, 3: fix3_dedup, 4: fix4_pre_uniq, 5: fix5_vt_window, 6: fix6_mass_free}
ORDER = (1, 2, 4, 5, 6, 3)  # content-located, so the order only fixes the metadata; 3 last (it inserts near the end)

ARMS = {"fix": {"slug": "casmi26-0527-swap-fix", "title": "CASMI26 0527 swap fix", "fixes": (1, 2, 3, 4)},
        "fix1": {"slug": "casmi26-0527-swap-fix1", "title": "CASMI26 0527 swap fix1", "fixes": (1,)}}
OWN = {a["slug"] for a in ARMS.values()}


# --- build ----------------------------------------------------------------------------------------------------------

def swap_notebook() -> dict:
    """The swap notebook: fork + add_swap(arm 'a', cap None) at sanpier's place (right after STRAT), checked equal to
    make_swap.build('swap') (the notebook pushed as casmi26-0527-swap)."""
    fork, _ = mr.fork_notebook()
    nb = ms.add_swap(fork, arm="a", cap=None, at=mr.STRAT_INDEX + 1)
    ref = ms.build("swap")
    assert [(_src(a), a.get("id")) for a in nb["cells"]] == [(_src(b), b.get("id")) for b in ref["cells"]], \
        "add_swap(fork) differs from make_swap.build('swap')"
    nb.setdefault("metadata", {})["swap"] = ref["metadata"]["swap"]
    return nb


def apply_fixes(nb: dict, fixes) -> dict:
    out = nb
    for k in ORDER:
        if k in fixes:
            out = FIXES[k](out)
    for c in out["cells"]:
        if c["cell_type"] == "code":
            compile(_src(c), c.get("id", "?"), "exec")
    return out


def build(arm: str) -> dict:
    base = swap_notebook()
    fixes = tuple(ARMS[arm]["fixes"])
    out = apply_fixes(base, fixes)
    a = {(_src(c), c.get("id")) for c in base["cells"]}
    changed = [i for i, c in enumerate(out["cells"]) if (_src(c), c.get("id")) not in a]
    out["metadata"]["w10_fix"] = {"arm": arm, "slug": ARMS[arm]["slug"], "fixes": list(fixes),
                                  "base": f"make_swap.add_swap(fork, arm='a', cap=None) == {SWAP_SLUG}",
                                  "changed_or_inserted_cells": changed, "git": mr._git_commit()}
    return out


def write(arm: str) -> Path:
    nb = build(arm)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for t in (SIGN_NEW, ADDUCT_NEW, DEDUP_CELL, PREUNIQ_CELL, UNIQ_WRITE_NEW):     # our text only
        for bad in ("\u2014", "/home/", "/root/"):
            assert bad not in t, bad
    path = OUT_DIR / f"{ARMS[arm]['slug']}.ipynb"
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    kc.say(f"wrote {path.relative_to(ROOT)}: {len(nb['cells'])} cells, fixes {ARMS[arm]['fixes']}, changed or "
           f"inserted cells {nb['metadata']['w10_fix']['changed_or_inserted_cells']} ({path.stat().st_size / 1e6:.2f} MB)")
    return path


# --- fix-1 verification on train (own code, the cell-16 arithmetic) ----------------------------------------------

def verify_sign(train: Path | None = None, gate_ppm: float = 3.0, spread_cap: float = 25.0) -> dict:
    """Share of dual-mode molecules ([M+H]+ and [M-H]-) whose true exact mass lies outside the cell-16 gate, with
    the shipped scale, the fixed scale and no scale; molecules = inchikey within ingest_lib."""
    import numpy as np
    import pandas as pd
    import pyarrow.parquet as pq
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Descriptors
    RDLogger.DisableLog("rdApp.*")
    train = train or ROOT / "data" / "raw" / "train.parquet"
    libs = ["enveda-np-examples", "enveda-180"]
    df = pq.read_table(train, columns=["ingest_lib", "inchikey", "normalized_smiles", "adduct", "precursor_mz"],
                       filters=[("ingest_lib", "in", libs), ("adduct", "in", ["[M+H]+", "[M-H]-"])]).to_pandas()
    H = 1.007276466812
    scales = {"shipped": 1.0 - (-1.5) * 1e-6, "fixed": 1.0 + (-1.5) * 1e-6, "none": 1.0}
    med = df.groupby(["ingest_lib", "inchikey", "adduct"]).precursor_mz.median().unstack("adduct").dropna()
    smi = df.groupby(["ingest_lib", "inchikey"]).normalized_smiles.first()
    exact = {s: Descriptors.ExactMolWt(Chem.MolFromSmiles(s)) for s in smi.loc[med.index].unique()}
    med["exact"] = smi.loc[med.index].map(exact).to_numpy()
    res = {}
    for lib in libs:
        q = med.loc[lib]
        r = {"molecules": int(df[df.ingest_lib == lib].inchikey.nunique()), "dual": int(len(q))}
        for name, sc in scales.items():
            nm_pos, nm_neg = (q["[M+H]+"] - H) * sc, (q["[M-H]-"] + H) * sc
            avg = 0.5 * (nm_pos + nm_neg)
            ok = (avg > 0) & ((nm_pos - nm_neg).abs() / avg * 1e6 <= spread_cap)
            err = ((q.exact - avg) / avg * 1e6)[ok]
            r[name] = {"qualify": int(ok.sum()), "outside_pct": round(float((err.abs() > gate_ppm).mean() * 100), 1),
                       "outside_n": int((err.abs() > gate_ppm).sum()), "median_signed_ppm": round(float(np.median(err)), 2)}
        res[lib] = r
    return res


# --- every mass gate of the fork, measured on train (own code; the fork's arithmetic re-implemented) --------------

E_MASS = 0.00054857990
_M = dict(H=1.00782503207, C=12.0, N=14.0030740048, O=15.9949146196, Na=22.9897692809, K=38.96370668, Cl=34.96885268)
_PROTON = _M["H"] - E_MASS
_H2O = 2 * _M["H"] + _M["O"]
_NH4 = _M["N"] + 4 * _M["H"]
_FORMATE = _M["C"] + 2 * _M["H"] + 2 * _M["O"]
_ACETATE = 2 * _M["C"] + 4 * _M["H"] + 2 * _M["O"]
# frozen Engine 1 / PubChem / VT / UNIQ target: pv.ADDUCTS (n, z, d): neutral = (mz * z - d) / n (complete table)
PV_ADDUCTS = {
    "[M+H]+": (1, 1, _PROTON), "[M+NH4]+": (1, 1, _NH4 - E_MASS), "[M+Na]+": (1, 1, _M["Na"] - E_MASS),
    "[M+K]+": (1, 1, _M["K"] - E_MASS), "[M-H2O+H]+": (1, 1, _PROTON - _H2O), "[M-2H2O+H]+": (1, 1, _PROTON - 2 * _H2O),
    "[M-H]-": (1, 1, -_PROTON), "[M-H2O-H]-": (1, 1, -_PROTON - _H2O), "[M+CH2O2-H]-": (1, 1, _FORMATE - _PROTON),
    "[M+C2H4O2-H]-": (1, 1, _ACETATE - _PROTON), "[M+Cl]-": (1, 1, _M["Cl"] + E_MASS),
    "[2M+H]+": (2, 1, _PROTON), "[2M+Na]+": (2, 1, _M["Na"] - E_MASS), "[2M+NH4]+": (2, 1, _NH4 - E_MASS),
    "[2M+K]+": (2, 1, _M["K"] - E_MASS), "[2M-H]-": (2, 1, -_PROTON), "[2M+CH2O2-H]-": (2, 1, _FORMATE - _PROTON),
    "[2M+C2H4O2-H]-": (2, 1, _ACETATE - _PROTON)}
# cell 13 _ADD (V8 mass prior, mass rank-1 rule, N-1c guard): unknown adducts -> NaN, dropped
C13_ADD = {"[M+H]+": 1.007276, "[M-H]-": -1.007276, "[M+Na]+": 22.989218, "[M+NH4]+": 18.033823, "[M+K]+": 38.963158,
           "[M+CH2O2-H]-": 44.998201, "[M+HCOO]-": 44.998201, "[M+CHO2]-": 44.998201, "[M+Cl]-": 34.969402,
           "[M-H2O+H]+": -17.003289, "[M+CH3COO]-": 59.013851}
# cell 17 ExtLib ADDUCT_DELTA (fork): unknown adducts -> 1.007276 * mode
C17_ADD = dict(C13_ADD)
# analog_core.ADDUCT_MASS (cells 31 / 32): unknown adducts skipped
AN_ADD = {"[M+H]+": 1.007276, "[M+NH4]+": 18.033823, "[M-H2O+H]+": -17.003289, "[M-2H2O+H]+": -35.013854,
          "[M+Na]+": 22.989218, "[M+K]+": 38.963158, "[M-H]-": -1.007276, "[M-H2O-H]-": -19.01784,
          "[M+CH2O2-H]-": 44.998201, "[M+Cl]-": 34.969402}


def gate_audit(train: Path | None = None, libs=("enveda-np-examples", "enveda-180"), cal_ppm: float = -1.5) -> dict:
    """Share of truths outside every precursor-mass gate of the fork, with the fork's computation and a corrected one.
    Molecule = inchikey within ingest_lib (all its spectra). ``cal_ppm``: the timsTOF offset (exact - measured)/measured
    used by the corrected variants (the fork's own MASS_CENTER)."""
    import numpy as np
    import pandas as pd
    import pyarrow.parquet as pq
    from rdkit import Chem, RDLogger
    from rdkit.Chem import Descriptors
    RDLogger.DisableLog("rdApp.*")
    train = train or ROOT / "data" / "raw" / "train.parquet"
    df = pq.read_table(train, columns=["ingest_lib", "inchikey", "normalized_smiles", "adduct", "precursor_mz",
                                       "ionization_mode"], filters=[("ingest_lib", "in", list(libs))]).to_pandas()
    smi = df.drop_duplicates("normalized_smiles").normalized_smiles
    ex = {s: Descriptors.ExactMolWt(Chem.MolFromSmiles(s)) for s in smi}
    df["E"] = df.normalized_smiles.map(ex)
    mz, ad = df.precursor_mz.to_numpy(float), df.adduct.astype(str)
    mode = np.where(df.ionization_mode.astype(str).str.lower().str.startswith("pos"), 1.0, -1.0)
    n = ad.map(lambda a: PV_ADDUCTS.get(a, (np.nan,) * 3)[0]).to_numpy(float)
    z = ad.map(lambda a: PV_ADDUCTS.get(a, (np.nan,) * 3)[1]).to_numpy(float)
    d = ad.map(lambda a: PV_ADDUCTS.get(a, (np.nan,) * 3)[2]).to_numpy(float)
    df["nm_pv"] = (mz * z - d) / n
    df["nm_13"] = mz - ad.map(C13_ADD).to_numpy(float)
    fork_d = ad.map(C17_ADD).to_numpy(float)
    df["nm_17"] = mz - np.where(np.isfinite(fork_d), fork_d, 1.007276 * mode)
    fixed = dict(C17_ADD, **NEW_ADDUCTS)
    fix_d = ad.map(fixed).to_numpy(float)
    df["nm_17f"] = mz - np.where(np.isfinite(fix_d), fix_d, 1.007276 * mode)
    df["nm_an"] = mz - ad.map(AN_ADD).to_numpy(float)
    ppm = lambda e, t: (e - t) / t * 1e6          # noqa: E731 - signed (exact - measured)/measured
    k = 1.0 + cal_ppm * 1e-6
    out = {}
    for lib in libs:
        g = df[df.ingest_lib == lib]
        mol = g.groupby("inchikey").agg(E=("E", "first"), T=("nm_pv", "median"), T13=("nm_13", "median"))
        mol = mol[np.isfinite(mol["T"])]
        e_t, e_tc = ppm(mol.E, mol["T"]), ppm(mol.E, mol["T"] * k)
        e13 = ppm(mol.E, mol.T13).dropna()
        sp = g[np.isfinite(g.nm_pv)]
        e_sp = ppm(sp.E, sp.nm_pv)
        r = {"molecules": int(len(mol)), "spectra": int(len(g)),
             "err_ppm_median_molecule": round(float(e_t.median()), 2), "err_ppm_median_spectrum": round(float(e_sp.median()), 2),
             "err_ppm_sd_molecule": round(float(e_t.std()), 2)}
        pct = lambda m: round(float(np.mean(m)) * 100, 2)  # noqa: E731
        # A. candidate retrieval: Engine 1 pool, PubChem, UNIQ fp window, VT runner pool, library channel (+-10 ppm)
        r["A_retrieval_10ppm"] = {"fork": pct(e_t.abs() > 10), "centered": pct(e_tc.abs() > 10)}
        r["A2_lotus_fill_15ppm"] = {"fork": pct(e_t.abs() > 15), "centered": pct(e_tc.abs() > 15)}
        # C. dual-mode sync: verify_sign()
        # D. ExtLib 15 ppm gate on the best-matching spectrum's own neutral mass (per spectrum; molecules with any)
        for name, col in (("fork", "nm_17"), ("fixed_adducts", "nm_17f")):
            e = ppm(g.E, g[col]).abs() > 15
            r.setdefault("D_extlib_15ppm_spectra", {})[name] = pct(e)
            r.setdefault("D_extlib_15ppm_molecules_any", {})[name] = pct(e.groupby(g.inchikey).any())
        # E. V8 mass prior (soft penalty beyond |ppm - center| > 3), F. mass rank-1 rule / N-1c guard (> 5)
        r["E_v8_prior_penalised_3ppm"] = {"fork_center_-1.5": pct((e13 - cal_ppm).abs() > 3.0),
                                          "center_0": pct(e13.abs() > 3.0), "free_4ppm": pct((e13 - cal_ppm).abs() > 4.0)}
        r["F_rank1_rule_5ppm"] = {"fork": pct((e13 - cal_ppm).abs() > 5.0)}
        r["V8_err_median"] = round(float(e13.median()), 2)
        # H. VT window ERR_LO <= (target - m)/m*1e6 <= ERR_HI on the generated tier
        vt = ppm(mol["T"], mol.E)
        r["H_vt_window_-3.0_4.6"] = {"fork": pct((vt < -3.0) | (vt > 4.6)),
                                      "shifted_-2.3_5.3": pct((vt < -2.3) | (vt > 5.3)),
                                      "vt_err_median": round(float(vt.median()), 2)}
        # I. FC mass score (soft, cell 36): exp(-0.5 (ppm/5)^2), no center
        r["I_fc_mass_score_mean"] = {"fork": round(float(np.exp(-0.5 * (e_t / 5.0) ** 2).mean()), 3),
                                     "centered": round(float(np.exp(-0.5 * (e_tc / 5.0) ** 2).mean()), 3)}
        # K. analog direct match: |(mt - mass) - 0| <= max(0.006 Da, 10 ppm) per spectrum (unknown adduct: skipped)
        ga = g[np.isfinite(g.nm_an)]
        tol = np.maximum(0.006, 1e-5 * ga.nm_an)
        r["K_analog_direct_spectra"] = {"fork": pct((ga.nm_an - ga.E).abs() > tol),
                                        "skipped_adduct_spectra": pct(~np.isfinite(g.nm_an))}
        out[lib] = r
    return out


# --- Kaggle -----------------------------------------------------------------------------------------------------

def _body(arm: str, own: str) -> dict:
    a = ARMS[arm]
    path = write(arm)
    nb = json.loads(path.read_text(encoding="utf-8"))
    _, meta = mr.fork_notebook()
    assert a["title"].lower().replace(" ", "-") == a["slug"]
    body = {"slug": f"{own}/{a['slug']}", "newTitle": a["title"], "text": json.dumps(nb), "language": "python",
            "kernelType": "notebook", "isPrivate": True, "enableGpu": True, "enableTpu": False,
            "enableInternet": False, "datasetDataSources": list(meta["datasetDataSources"]),
            "competitionDataSources": list(meta["competitionDataSources"]),
            "kernelDataSources": list(meta["kernelDataSources"]), "modelDataSources": [],
            "categoryIds": [], "machineShape": meta.get("machineShape") or "NvidiaTeslaT4"}
    if meta.get("dockerImage"):
        body["dockerImage"] = meta["dockerImage"]
    return body


def _lease(slug: str) -> None:
    LEASE_DIR.mkdir(parents=True, exist_ok=True)
    (LEASE_DIR / slug).write_text(f"{AGENT} {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {LEASE_MIN}\n")


def _unlease(slug: str) -> None:
    try:
        (LEASE_DIR / slug).unlink()
    except FileNotFoundError:
        pass


def _after_started(own: str, slug: str, a: argparse.Namespace) -> None:
    """Wait (polling every >= 180 s) until ``slug`` has left QUEUED (RUNNING or terminal): priority to it."""
    t0 = time.time()
    while True:
        try:
            st, _ = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st = f"not pushed ({str(exc)[:60]})"
        if st in ("RUNNING", "COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED"):
            kc.say(f"  {slug}: {st} - go")
            return
        if time.time() - t0 > a.after_max_s:
            kc.say(f"  {slug} still {st or 'QUEUED'} after {a.after_max_s:.0f} s: no longer yielding to it")
            return
        kc.say(f"  waiting for {slug} to start: {st or 'QUEUED'} ({time.time() - t0:.0f} s)")
        time.sleep(max(180.0, a.poll_s))


def _log(arm: str, d: dict) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "pushes.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"arm": arm, "slug": ARMS[arm]["slug"], "version": d.get("versionNumber"),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")


def push(a: argparse.Namespace) -> int:
    own = kc.owner(a.owner)
    slug = ARMS[a.arm]["slug"]
    body = _body(a.arm, own)
    for s in [x for x in a.after_started.split(",") if x]:
        _after_started(own, s, a)
    ms._wait_slot(own, slug, a)          # scripts/gpu_slots.py: fewer than 2 casmi GPU kernels RUNNING/QUEUED
    _lease(slug)
    d = mr._save(body, a, own)
    ver = d.get("versionNumber")
    kc.say(f"pushed {d.get('ref')} version {ver} {d.get('url', '')}")
    _log(a.arm, d)
    try:
        pm = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]
        kc.say(f"  metadata: private {pm.get('isPrivate')}, internet {pm.get('enableInternet')}, GPU "
               f"{pm.get('enableGpu')} {pm.get('machineShape')}, {len(pm.get('datasetDataSources') or [])} datasets")
    except kc.KaggleError as exc:
        kc.say(f"  (metadata check failed: {exc})")
    if not a.wait:
        return 0
    return wait(a, own, ver, body)


def wait(a: argparse.Namespace, own: str, ver, body: dict | None = None) -> int:
    slug = ARMS[a.arm]["slug"]
    assert slug in OWN
    t0, last = time.time(), None
    while True:
        try:
            st, msg = kc.kernel_status(own, slug)
        except kc.KaggleError as exc:
            st, msg = "UNKNOWN", str(exc)
        st = st or "QUEUED"
        if st != last:
            kc.say(f"  kernel {own}/{slug} v{ver}: {st} after {time.time() - t0:.0f} s {msg}".rstrip())
            last = st
        if st in ("COMPLETE", "ERROR", "CANCEL_ACKNOWLEDGED", "CANCEL_REQUESTED"):
            _unlease(slug)
            break
        if time.time() - t0 > a.timeout:
            kc.die(f"{slug} still {st} after {a.timeout:.0f} s")
        time.sleep(max(180.0, a.poll_s))
    if a.fetch and st == "COMPLETE":
        if ver in (None, "current"):
            ver = kc.get_v1("kernels/pull", {"userName": own, "kernelSlug": slug})["metadata"]["currentVersionNumber"]
        dest = fetch(own, slug, f"v{ver}")
        return check(a.arm, dest, a.ref)
    return 0 if st == "COMPLETE" else 1


KEEP = re.compile(r"^(submission[^/]*\.csv|c2[a-z_]*\.(json|csv)|w10_[a-z_]+\.json|uniq_audit\.json|"
                  r"apex_extlib_audit\.json|e160_[a-z0-9_]+_audit\.json|000-v66ag-proof\.json)$")


def fetch(own: str, slug: str, tag: str, dest: Path | None = None) -> Path:
    import requests
    dest = dest or FETCH_DIR / f"{slug}_{tag}"
    dest.mkdir(parents=True, exist_ok=True)
    token, n, log_text = "", 0, None
    while True:
        body = {"userName": own, "kernelSlug": slug, "pageSize": 200}
        if token:
            body["pageToken"] = token
        d = kc.rpc("kernels.KernelsApiService", "ListKernelSessionOutput", body)
        if log_text is None:
            log_text = d.get("log") or ""
        for f in d.get("files", []) or []:
            name = f.get("fileName") or ""
            if KEEP.match(name):
                r = requests.get(f["url"], timeout=600)
                if r.status_code < 400:
                    (dest / name).write_bytes(r.content)
                    n += 1
        token = d.get("nextPageToken") or ""
        if not token:
            break
    lines = kc.log_text_lines(log_text or "")
    (dest / f"{slug}.log.txt").write_text("\n".join(lines) + "\n")
    kc.say(f"fetched {n} files and {len(lines)} log lines into {dest.relative_to(ROOT)}")
    for line in lines:
        if line.startswith(("[dual-sync]", "[w10", "[strat]", "[c2", "[vt] stratum", "[uniq]")):
            kc.say("  " + line[:600])
    return dest


def _lists(p: Path) -> dict[str, list[str]]:
    import pandas as pd
    df = pd.read_csv(p, dtype=str, keep_default_na=False)
    return {str(m): [t for t in str(s).split(";") if t] for m, s in zip(df.molecule_id, df.smiles)}


def dup_lists(lists: dict[str, list[str]]) -> dict[str, list[int]]:
    """Lists with a repeated metric key (casmi.metric.mkey; unparsable SMILES keyed by string): mid -> ranks."""
    sys.path.insert(0, str(ROOT / "src"))
    from casmi.metric import mkey
    out = {}
    for m, L in lists.items():
        seen, d = set(), []
        for r, s in enumerate(L, 1):
            k = mkey(s) or ("raw", s)
            if k in seen:
                d.append(r)
            seen.add(k)
        if d:
            out[m] = d
    return out


def validate(sub: Path) -> tuple[list[str], dict]:
    import pandas as pd
    probs = []
    df = pd.read_csv(sub, dtype=str)
    sample = pd.read_csv(ROOT / "data" / "raw" / "sample_submission.csv", dtype=str)
    n_g = df.smiles.fillna("").map(lambda x: len([t for t in x.split(";") if t]))
    info = {"rows": len(df), "ids_equal_sample": set(df.molecule_id) == set(sample.molecule_id),
            "nan": int(df.isna().sum().sum()), "min_guesses": int(n_g.min()), "max_guesses": int(n_g.max())}
    if list(df.columns) != ["molecule_id", "smiles"]:
        probs.append(f"columns {list(df.columns)}")
    if len(df) != 400 or len(df) != len(sample) or not df.molecule_id.is_unique:
        probs.append(f"{len(df)} rows / unique ids {df.molecule_id.is_unique}")
    if not info["ids_equal_sample"]:
        probs.append("ids differ from sample_submission")
    if info["nan"]:
        probs.append(f"{info['nan']} NaN")
    n_raw = df.smiles.fillna("").map(lambda x: len(x.split(";")))
    if not n_g.between(1, 25).all() or (n_g != n_raw).any():
        probs.append("guesses outside 1..25 or empty entries")
    dups = dup_lists(_lists(sub))
    info["dup_lists"] = len(dups)
    if dups:
        probs.append(f"duplicate metric keys in {len(dups)} lists {dict(list(dups.items())[:5])}")
    return probs, info


STAGES = ("submission_pre_dualsync.csv", "submission_pre_apex_extlib.csv", "submission_pre_p5tail.csv",
          "submission_pre_uniq.csv", "submission_pre_npx.csv", "submission_before_vt.csv", "submission_pre_overlay.csv",
          "submission_pre_strat.csv", "submission_pre_c2probe.csv", "submission_pre_w10dedup.csv", "submission.csv")


def diff_lists(a: dict[str, list[str]], b: dict[str, list[str]]) -> dict[str, int]:
    """mid -> first differing rank (1-based) for lists that differ."""
    out = {}
    for m in a:
        x, y = a[m], b.get(m, [])
        if x != y:
            out[m] = next((i + 1 for i in range(max(len(x), len(y))) if (x[i:i + 1] != y[i:i + 1])), 0)
    return out


def check(arm: str, dest: Path, ref: str | None = None) -> int:
    sub = dest / "submission.csv"
    if not sub.is_file():
        kc.say("FAIL: no submission.csv")
        return 1
    probs, info = validate(sub)
    kc.say(f"submission.csv: {info} -> {'OK' if not probs else 'FAIL ' + '; '.join(probs)}")
    ok = not probs
    for p in sorted(dest.glob("w10_*.json")):
        kc.say(f"{p.name}: {json.dumps({k: v for k, v in json.loads(p.read_text()).items() if k != 'lists_changed'})[:600]}")
    refd = Path(ref) if ref else max(FETCH_DIR.glob(f"{SWAP_SLUG}_v*"), default=None, key=lambda p: p.stat().st_mtime)
    if refd is None or not (refd / "submission.csv").is_file():
        kc.say("no plain swap output to diff against (pass --ref)")
        return 0 if ok else 1
    kc.say(f"diff vs {refd.relative_to(ROOT) if refd.is_relative_to(ROOT) else refd}:")
    for st in STAGES:
        p, q = dest / st, refd / st
        if p.is_file() and q.is_file():
            d = diff_lists(_lists(p), _lists(q))
            kc.say(f"  {st:34s} {len(d):3d} lists differ, first differing ranks {dict(collections.Counter(d.values()))} "
                   f"{sorted(d)[:12]}")
        else:
            kc.say(f"  {st:34s} present here {p.is_file()}, in ref {q.is_file()}")
    kc.say("CHECK " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("verify-sign", "gate-audit", "notebook", "push", "wait", "fetch", "check"))
    p.add_argument("--arm", default="fix", choices=tuple(ARMS))
    p.add_argument("--owner", default=None)
    p.add_argument("--after-started", default="", help="comma-separated slugs that must be RUNNING first (priority)")
    p.add_argument("--after-max-s", type=float, default=3 * 3600.0, help="stop yielding to --after-started after this")
    p.add_argument("--retry-gpu-s", type=float, default=10 * 3600.0)
    p.add_argument("--retry-every-s", type=float, default=300.0)
    p.add_argument("--poll-s", type=float, default=180.0)
    p.add_argument("--timeout", type=float, default=13 * 3600.0)
    p.add_argument("--wait", action="store_true")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--version-tag", default="latest")
    p.add_argument("--ref", default=None, help="plain swap output dir to diff against")
    a = p.parse_args(argv)
    a.yield_to, a.yield_versions, a.yield_until, a.yield_max_s = "", "", "", 0.0
    if a.cmd == "verify-sign":
        kc.say(json.dumps(verify_sign(), indent=1))
        return 0
    if a.cmd == "gate-audit":
        kc.say(json.dumps(gate_audit(), indent=1))
        return 0
    if a.cmd == "notebook":
        write(a.arm)
        return 0
    if a.cmd == "push":
        return push(a)
    own = kc.owner(a.owner)
    slug = ARMS[a.arm]["slug"]
    if a.cmd == "wait":
        return wait(a, own, "current")
    if a.cmd == "fetch":
        fetch(own, slug, a.version_tag)
        return 0
    return check(a.arm, FETCH_DIR / f"{slug}_{a.version_tag}", a.ref)


if __name__ == "__main__":
    sys.exit(main())
