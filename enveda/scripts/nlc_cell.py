# ===== Ours (NLC): structure-conditioned neutral-loss rerank of the weak tail (runs after STRAT, fail closed) =====
# Source: scripts/nlc_cell.py, inlined verbatim into the notebook by scripts/make_nlc_cell.py (settings above, call
# below); tests/test_nlc_cell.py imports this same file.
#
# Provenance: a port of the one appended CPU cell of the public notebook ctfxiao/cas-dec06-c2-0524-formal-v2
# (cell 45, adapter 'c2-wave-s1-20261206-r2', Apache 2.0, credit ctfxiao). On the omer 0.524 code that cell moved
# the page score 0.524 -> 0.527 against the same author's verbatim control ctfxiao/cas-dec06-c1-0524-clean (0.524).
# The scoring and rerank functions below (marked 'vendored') were copied from its embedded bundle (wave_s1/hcov.py,
# wave_s1/nlc_v11.py, run_c2_wave_s1.py) after a line-by-line static review; names carry an _nlc_ prefix so they
# cannot collide with the fork's globals; the scoring and ordering logic is unchanged. Not copied: the base64/lzma
# bundle loader, the RDKit pip-install path (subprocess) and its exact-version assert (the version is logged instead),
# the 553k catalogue tail fill and its R3 exclusion table (the catalogue sits in a private dataset; without it the
# original records 'catalog_missing' and only reranks), the per-query receipts and report writers, the unused
# extra_losses argument, the formate masked-peak counters (counts only), the ast.literal_eval fallback for string
# peak arrays (test.parquet holds arrays) and the unused collision energy field. Rows whose list does not change keep
# their original text byte for byte.
#
# What it does (identical to the original with the catalogue absent): for each molecule with library_max < 0.50
# (frozen_candidate_evidence.parquet, max over its rows) and >= 2 candidates, each candidate gets
#   NLC = share of MS2 intensity at precursor_mz - loss (tolerance max(0.004 Da, 8 ppm), one peak per loss), losses
#         offered only on a structural cue (O-glycoside, ester, sulfate, phosphate, aryl C-glycoside, OH, O-methyl,
#         carboxyl; NH3 for [M+NH4]+), weight-averaged over positive charge-1 views (HCOV: native [M+H]+ only when
#         present, else [M+NH4]+ / [M-H2O+H]+ re-tagged to [M+H]+ and [M+Na]+ at weight 0.5);
# then inside each same-formula group with >= 2 members fused = z(1/(slot+1)) + 0.5 * z(NLC) (sample z within the
# group, z(NLC) over the scored members only) and the members are re-sorted into the group's own slots, slot 0
# (rank 1) hard-locked. Candidates never cross formula groups.
#
# Fail closed: any exception, a failed check, the time budget or the session guard keeps the fork's submission.csv
# byte for byte. Session guard: skipped when the notebook has run longer than NLC_SESSION_END_S at entry (elapsed
# from the fork's NB_T0 or the kernel process start, the earlier). The commit run (12 smoke lists, all library hits)
# lifts the library_max gate when NLC_COMMIT_EXERCISE so the whole path runs, and re-raises after restoring the file
# so a broken cell cannot pass a smoke commit; the scoring rerun never exercises and never raises.
import json as _nlc_json
import math as _nlc_math
import os as _nlc_os
import time as _nlc_time
from collections import defaultdict as _nlc_defaultdict
from dataclasses import dataclass as _nlc_dataclass, field as _nlc_field, replace as _nlc_replace
from functools import cmp_to_key as _nlc_cmp_to_key

NLC_DEFAULTS = {
    'NLC_ON': True,
    'NLC_LM_CAP': 0.50,              # weak gate: library_max < this (the original LM_CAP)
    'NLC_LAMBDA': 0.50,              # fused = z(1/(slot+1)) + NLC_LAMBDA * z(NLC) (the original NLC_LAMBDA)
    'NLC_BUDGET_S': 900.0,           # hard budget of the cell
    'NLC_SESSION_END_S': 8.5 * 3600,   # entry guard: skip when the notebook has run longer (Kaggle limit 9 h)
    'NLC_HARD_END_S': 8.85 * 3600,     # every step stops by this notebook elapsed time (fork file kept)
    'NLC_COMMIT_EXERCISE': True,     # commit run only: every list with >= 2 entries is eligible (library gate lifted)
}

# ----------------------------------------------------------------------------------------------------------------
# vendored: wave_s1/hcov.py (HCOV positive-ion view filter and proxy re-tag; peaks never shifted)
# ----------------------------------------------------------------------------------------------------------------
_NLC_ADDUCT_INFO = {
    "[M+H]+": ("pos", 1),
    "[M+NH4]+": ("pos", 1),
    "[M-H2O+H]+": ("pos", 1),
    "[M+Na]+": ("pos", 1),
    "[M-H]-": ("neg", -1),
    "[M+CH2O2-H]-": ("neg", -1),
}

_NLC_PROXY_MAP = {
    "[M+NH4]+": "[M+H]+",
    "[M-H2O+H]+": "[M+H]+",
}


@_nlc_dataclass(frozen=True)
class _NLCView:
    spectrum_id: str
    adduct: str
    ionization_mode: str
    charge: int
    precursor_mz: float
    ms2_mzs: tuple
    ms2_intensities: tuple
    is_proxy: bool = False
    proxy_for: str = None
    proxy_origin_adduct: str = None
    nlc_weight: float = 1.0
    notes: tuple = _nlc_field(default=())


def _nlc_classify_view(v):
    """'keep_native' | 'proxy_candidate' | 'drop'."""
    if v.charge >= 2:
        return "drop"
    mode, charge = _NLC_ADDUCT_INFO.get(v.adduct, (v.ionization_mode, v.charge))
    if v.charge != charge or v.ionization_mode != mode:
        return "drop"
    if mode != "pos" or v.charge != 1:
        return "drop"
    if v.adduct == "[M+H]+":
        return "keep_native"
    if v.adduct in _NLC_PROXY_MAP:
        return "proxy_candidate"
    if v.adduct == "[M+Na]+":
        return "keep_native"
    return "drop"


def _nlc_convert_to_proxy(view):
    """Re-tag a positive charge-1 adduct view to [M+H]+ WITHOUT touching peaks."""
    if view.adduct not in _NLC_PROXY_MAP:
        raise ValueError(f"adduct {view.adduct} is not an allowed HCOV proxy source")
    if view.charge != 1 or view.ionization_mode != "pos":
        raise ValueError("proxy conversion only allowed for positive charge-1 views")
    return _nlc_replace(
        view,
        is_proxy=True,
        proxy_for="[M+H]+",
        proxy_origin_adduct=view.adduct,
        adduct="[M+H]+",
        notes=view.notes + ("hcov_proxy_retag_no_peak_shift",),
    )


def _nlc_build_positive_views(views, allow_proxy=True):
    """A real [M+H]+ view has priority: when present, proxy and sodium views are not used."""
    raw = list(views)
    native_h = [v for v in raw if _nlc_classify_view(v) == "keep_native" and v.adduct == "[M+H]+"]
    kept, dropped = [], []
    proxy_used = {}
    if native_h:
        native_ids = {v.spectrum_id for v in native_h}
        for v in raw:
            if v.spectrum_id in native_ids:
                kept.append(_nlc_replace(v, nlc_weight=1.0))
            else:
                dropped.append((v.spectrum_id, v.adduct, "native_h_priority"))
        return kept, dropped, proxy_used

    for v in raw:
        cls = _nlc_classify_view(v)
        if cls == "keep_native":
            w = 0.5 if v.adduct == "[M+Na]+" else 1.0
            kept.append(_nlc_replace(v, nlc_weight=w))
        elif cls == "proxy_candidate" and allow_proxy:
            pv = _nlc_convert_to_proxy(v)
            kept.append(pv)
            proxy_used[v.adduct] = proxy_used.get(v.adduct, 0) + 1
        else:
            dropped.append((v.spectrum_id, v.adduct, cls))
    for v in kept:
        assert v.ionization_mode == "pos" and v.charge == 1, "negative view leaked into HCOV output"
    return kept, dropped, proxy_used


# ----------------------------------------------------------------------------------------------------------------
# vendored: wave_s1/nlc_v11.py (structure-conditioned neutral-loss compatibility score; RDKit loaded lazily)
# ----------------------------------------------------------------------------------------------------------------
_NLC_FORMATE_ADDUCT = "[M+CH2O2-H]-"
_NLC_FORMATE_ALIASES = frozenset({_NLC_FORMATE_ADDUCT, "[M+HCOO]-", "[M+FA-H]-"})
_NLC_FORMIC_ACID_MASS = 46.005479
_NLC_SUPPORTED_CHANNELS = {
    ("pos", 1, "[M+H]+"),
    ("pos", 1, "[M+NH4]+"),
    ("pos", 1, "[M-H2O+H]+"),
    ("pos", 1, "[M+Na]+"),
    ("neg", -1, "[M-H]-"),
    ("neg", -1, _NLC_FORMATE_ADDUCT),
}
_NLC_SMARTS = {
    "o_glycoside": "[OX2;!$(O=*)]-[CX4;R]-[OX2;R]",
    "ester": "[CX3](=O)-[OX2]-[#6]",
    "sulfate": "[OX2]-[SX4](=O)(=O)-[OX2,OX1H1]",
    "phosphate": "[OX2]-[PX4](=O)([OX2,OX1H1])[OX2,OX1H1]",
    "aryl_c_glyco": "[CX4;R]-[c]",
    "amide": "[CX3](=O)-[NX3H1,NX3H2]",
    "carboxyl": "[CX3](=O)-[OX1H1]",
}
_NLC_PATTERNS = {}


def _nlc_rdkit():
    """(Chem, rdMolDescriptors) with the SMARTS compiled once; RDKit logging off."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors
    RDLogger.DisableLog("rdApp.*")
    if not _NLC_PATTERNS:
        _NLC_PATTERNS.update({k: Chem.MolFromSmarts(v) for k, v in _NLC_SMARTS.items()})
    return Chem, rdMolDescriptors


@_nlc_dataclass(frozen=True)
class _NLCLoss:
    family: str
    mass: float
    channel: object = "all"


def _nlc_canonical_adduct(adduct):
    return _NLC_FORMATE_ADDUCT if adduct in _NLC_FORMATE_ALIASES else adduct


def _nlc_named_losses_for_structure(mol, mode, charge, adduct):
    """Return only named losses with a matching structural/channel cue."""
    _nlc_rdkit()
    has = {name: bool(pattern is not None and mol.HasSubstructMatch(pattern)) for name, pattern in _NLC_PATTERNS.items()}
    out = []
    if has["o_glycoside"]:
        out.extend([_NLCLoss("hexose_oglyco", 162.0528), _NLCLoss("pentose_oglyco", 132.0423)])
    if has["ester"]:
        out.append(_NLCLoss("caffeoyl_ester", 162.0317))
    if has["sulfate"]:
        out.append(_NLCLoss("sulfate_SO3", 79.9568))
    if has["phosphate"]:
        out.extend([_NLCLoss("phosphate_H3PO4", 97.9769), _NLCLoss("phosphate_HPO3", 79.9663)])
    if has["aryl_c_glyco"]:
        out.extend([_NLCLoss("aryl_Cglyco_120", 120.04226), _NLCLoss("aryl_Cglyco_90", 90.03169)])
    if any(atom.GetAtomicNum() == 8 and atom.GetTotalNumHs() > 0 for atom in mol.GetAtoms()):
        out.append(_NLCLoss("water_H2O", 18.01056))
    if any(atom.GetAtomicNum() == 8 and atom.GetTotalNumHs() == 0 and any(n.GetAtomicNum() == 6 and n.GetTotalNumHs() == 3 for n in atom.GetNeighbors()) for atom in mol.GetAtoms()):
        out.append(_NLCLoss("methanol", 32.0262))
    if has["carboxyl"]:
        out.append(_NLCLoss("CO2", 43.98983))
    if (mode, charge, _nlc_canonical_adduct(adduct)) == ("pos", 1, "[M+NH4]+"):
        out.append(_NLCLoss("NH3", 17.02655, ("pos", 1, "[M+NH4]+")))
    return out


def _nlc_tol_da(precursor_mz):
    return max(0.004, 8e-6 * precursor_mz)


def _nlc_channel_supported(mode, charge, adduct):
    return (mode, charge, _nlc_canonical_adduct(adduct)) in _NLC_SUPPORTED_CHANNELS


def _nlc_score(mol, mode, charge, adduct, precursor_mz, ms2_mzs, ms2_intensities, view_weight=1.0):
    """Deterministic NLC compatibility score in [0, 1] (unsupported channel -> supported False)."""
    canonical = _nlc_canonical_adduct(adduct)
    if charge >= 2:
        return {"score": 0.0, "supported": False, "reason": "charge>=2_unsupported", "n_peaks_assigned": 0}
    if not _nlc_channel_supported(mode, charge, canonical):
        return {"score": 0.0, "supported": False, "reason": f"unsupported_channel:{mode}/{charge}/{adduct}",
                "n_peaks_assigned": 0}
    tol = _nlc_tol_da(precursor_mz)
    losses = _nlc_named_losses_for_structure(mol, mode, charge, canonical)
    uniq = {(l.family, round(l.mass, 4)): l for l in losses}
    losses = sorted(uniq.values(), key=lambda l: (l.family, l.mass))

    is_formate = canonical == _NLC_FORMATE_ADDUCT
    if is_formate:
        losses = [l for l in losses if abs(l.mass - _NLC_FORMIC_ACID_MASS) > 1e-6]
        secondary_centers = [_NLC_FORMIC_ACID_MASS] + [l.mass + _NLC_FORMIC_ACID_MASS for l in losses]
    else:
        secondary_centers = []

    peaks = sorted(zip(ms2_mzs, ms2_intensities), key=lambda p: (-p[1], p[0]))
    total_i = sum(ms2_intensities) or 1.0
    if is_formate:
        usable = []
        for mz, inten in peaks:
            hits = [c for c in secondary_centers if abs(mz - (precursor_mz - c)) <= tol]
            if not hits:
                usable.append((mz, inten))
        peaks = usable
    used_peaks = set()
    assigned = []
    for loss in losses:
        center = precursor_mz - loss.mass
        best = None
        for idx, (mz, inten) in enumerate(peaks):
            if idx in used_peaks:
                continue
            err = abs(mz - center)
            if err <= tol:
                cand = (err, -inten, idx)
                if best is None or cand < best[0]:
                    best = (cand, idx, inten)
        if best is not None:
            _, idx, inten = best
            used_peaks.add(idx)
            assigned.append({"family": loss.family, "peak_mz": peaks[idx][0], "intensity": inten})
    if is_formate:
        assigned = [item for item in assigned
                    if not [c for c in secondary_centers if abs(item["peak_mz"] - (precursor_mz - c)) <= tol]]
    score = sum(a["intensity"] for a in assigned) / total_i
    return {"score": float(score), "supported": True, "n_peaks_assigned": len(assigned), "tol": tol}


# ----------------------------------------------------------------------------------------------------------------
# vendored: run_c2_wave_s1.py (views from test.parquet, candidate score, same-formula KEEP1 rerank)
# ----------------------------------------------------------------------------------------------------------------
_NLC_TIE_EPS = 1e-9


def _nlc_finite(value):
    try:
        return _nlc_math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def _nlc_float_or_none(value):
    return float(value) if _nlc_finite(value) else None


def _nlc_as_array(value):
    if value is None:
        return []
    if hasattr(value, "tolist"):
        value = value.tolist()
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        try:
            value = _nlc_json.loads(text)
        except ValueError:
            return []
    if not isinstance(value, (list, tuple)):
        value = [value]
    return [float(item) for item in value if _nlc_finite(item)]


def _nlc_split_slate(value):
    return [part.strip() for part in str(value).split(";") if part.strip()]


def _nlc_mol(smiles):
    Chem, _ = _nlc_rdkit()
    try:
        return Chem.MolFromSmiles(smiles)
    except Exception:
        return None


def _nlc_formula(smiles, cache):
    if smiles in cache:
        return cache[smiles]
    _, rdMolDescriptors = _nlc_rdkit()
    mol = _nlc_mol(smiles)
    value = None
    if mol is not None:
        try:
            value = str(rdMolDescriptors.CalcMolFormula(mol))
        except Exception:
            value = None
    cache[smiles] = value
    return value


def _nlc_sample_z(values):
    if not values:
        return []
    mean = sum(values) / len(values)
    if len(values) < 2:
        return [0.0] * len(values)
    variance = sum((value - mean) ** 2 for value in values) / (len(values) - 1)
    scale = _nlc_math.sqrt(variance)
    if scale <= 0.0:
        return [0.0] * len(values)
    return [(value - mean) / scale for value in values]


def _nlc_fused_cmp(left, right, fused):
    delta = float(fused[left]) - float(fused[right])
    if abs(delta) <= _NLC_TIE_EPS:
        return -1 if left < right else (1 if left > right else 0)
    return -1 if delta > 0.0 else 1


def _nlc_normalise_mode(value):
    text = str(value or "").strip().lower()
    if text in {"positive", "pos", "+"}:
        return "pos"
    if text in {"negative", "neg", "-"}:
        return "neg"
    return text


def _nlc_raw_views(test_df):
    """molecule_id -> list of _NLCView (rows without peaks or precursor m/z skipped)."""
    result = _nlc_defaultdict(list)
    for row_number, row in enumerate(test_df.to_dict("records")):
        mid = str(row.get("molecule_id", "")).strip()
        if not mid:
            continue
        mode = _nlc_normalise_mode(row.get("ionization_mode", ""))
        adduct = str(row.get("adduct", "")).strip()
        charge = row.get("charge")
        if not _nlc_finite(charge):
            charge = 1 if mode == "pos" else (-1 if mode == "neg" else 0)
        else:
            charge = int(float(charge))
        mzs = _nlc_as_array(row.get("ms2_mzs"))
        intensities = _nlc_as_array(row.get("ms2_normalized_intensities"))
        n = min(len(mzs), len(intensities))
        if n == 0 or not _nlc_finite(row.get("precursor_mz")):
            continue
        result[mid].append(_NLCView(
            spectrum_id=str(row.get("spectrum_id", f"{mid}:{row_number}")),
            adduct=adduct, ionization_mode=mode, charge=charge, precursor_mz=float(row["precursor_mz"]),
            ms2_mzs=tuple(mzs[:n]), ms2_intensities=tuple(intensities[:n])))
    return dict(result)


def _nlc_score_candidate(smiles, views):
    """Weight-averaged NLC over the supported HCOV views; None when unscored."""
    mol = _nlc_mol(smiles)
    if mol is None or not views:
        return None
    weighted_sum = 0.0
    weight_sum = 0.0
    for view in views:
        result = _nlc_score(mol, view.ionization_mode, view.charge, view.adduct, view.precursor_mz,
                            view.ms2_mzs, view.ms2_intensities, view_weight=view.nlc_weight)
        if not result.get("supported"):
            continue
        weight = float(view.nlc_weight)
        weighted_sum += float(result.get("score", 0.0)) * weight
        weight_sum += weight
    if weight_sum <= 0.0:
        return None
    return weighted_sum / weight_sum


def _nlc_rerank_full_groups(smiles, formulas, scores, lam=0.5):
    """Same-formula groups: fused = z(1/(slot+1)) + lam * z(NLC); members re-sorted into the group's own slots,
    slot 0 kept. Returns (new list, number of groups whose order changed)."""
    order = list(range(len(smiles)))
    groups = _nlc_defaultdict(list)
    for index, formula in enumerate(formulas):
        if formula is not None:
            groups[formula].append(index)
    changed_groups = 0
    for formula in sorted(groups):
        slots = groups[formula]
        if len(slots) < 2:
            continue
        base = [1.0 / (slot + 1) for slot in slots]
        fused = _nlc_sample_z(base)
        score_positions = [pos for pos, slot in enumerate(slots) if scores[slot] is not None]
        if len(score_positions) >= 2:
            nlc_z = _nlc_sample_z([float(scores[slots[pos]]) for pos in score_positions])
            for pos, value in zip(score_positions, nlc_z):
                fused[pos] += lam * value
        fused_map = {slot: float(value) for slot, value in zip(slots, fused)}
        ranked = sorted(slots, key=_nlc_cmp_to_key(lambda a, b: _nlc_fused_cmp(a, b, fused_map)))
        new_slots = [0] + [slot for slot in ranked if slot != 0] if 0 in slots else ranked
        for slot, member in zip(slots, new_slots):
            order[slot] = member
        changed_groups += int(new_slots != slots)
    return [smiles[index] for index in order], changed_groups


# ----------------------------------------------------------------------------------------------------------------
# ours: inputs from the fork's /kaggle/working, guards, checks, atomic replace
# ----------------------------------------------------------------------------------------------------------------
class _NLCSkip(Exception):
    pass


def _nlc_session_t0(nb_t0, now):
    """(notebook start, source): the fork's NB_T0 or the kernel process start, the earlier; else the cell start."""
    c = []
    if isinstance(nb_t0, (int, float)):
        c.append((float(nb_t0), 'NB_T0'))
    try:
        import psutil
        c.append((float(psutil.Process(_nlc_os.getpid()).create_time()), 'process'))
    except Exception:
        pass
    c = [x for x in c if now - 36 * 3600 < x[0] <= now]
    return min(c) if c else (now, 'cell')


def _nlc_find_test(comp, input_dir):
    if comp is not None and _nlc_os.path.isfile(_nlc_os.path.join(str(comp), 'test.parquet')):
        return _nlc_os.path.join(str(comp), 'test.parquet')
    for dp, dn, fn in _nlc_os.walk(input_dir):
        if 'test.parquet' in fn and 'sample_submission.csv' in fn:
            return _nlc_os.path.join(dp, 'test.parquet')
        if dp[len(input_dir):].count(_nlc_os.sep) >= 3:
            dn[:] = []
        dn.sort()
    raise FileNotFoundError('competition test.parquet not found')


def _nlc_apply(cfg, work, comp, input_dir, is_rerun, nb_t0, st):
    import pandas as pd
    t0 = _nlc_time.time()
    sess_t0, src = _nlc_session_t0(nb_t0, t0)
    el = t0 - sess_t0
    st['elapsed_h'] = round(el / 3600, 3)
    st['t0_source'] = src
    if not cfg['NLC_ON']:
        st['status'] = 'off: submission.csv untouched'
        return
    if el > float(cfg['NLC_SESSION_END_S']):
        st['status'] = f"skipped: notebook elapsed {el / 3600:.2f} h > {float(cfg['NLC_SESSION_END_S']) / 3600:.2f} h"
        return

    def check_time():
        now = _nlc_time.time()
        if now - t0 > float(cfg['NLC_BUDGET_S']):
            raise _NLCSkip(f"budget {cfg['NLC_BUDGET_S']} s exceeded")
        if now - sess_t0 > float(cfg['NLC_HARD_END_S']):
            raise _NLCSkip(f"notebook elapsed > {float(cfg['NLC_HARD_END_S']) / 3600:.2f} h")

    exercise = bool(cfg['NLC_COMMIT_EXERCISE']) and not is_rerun
    st.update(rerun=bool(is_rerun), exercise=exercise)
    sub_path = _nlc_os.path.join(work, 'submission.csv')
    with open(sub_path, 'rb') as fh:
        before = fh.read()
    sub = pd.read_csv(sub_path, dtype=str, keep_default_na=False)
    if list(sub.columns) != ['molecule_id', 'smiles']:
        raise RuntimeError(f'unexpected submission schema {list(sub.columns)}')
    if sub.molecule_id.duplicated().any():
        raise RuntimeError('duplicate molecule_id in submission.csv')
    ev_path = _nlc_os.path.join(work, 'frozen_candidate_evidence.parquet')
    if not _nlc_os.path.isfile(ev_path):
        raise RuntimeError('frozen_candidate_evidence.parquet not found: library_max unavailable')
    ev = pd.read_parquet(ev_path, columns=['molecule_id', 'library_max'])
    lm = {}
    for mid, value in ev.groupby('molecule_id').library_max.max().items():
        lm[str(mid)] = _nlc_float_or_none(value)
    test_path = _nlc_find_test(comp, input_dir)
    test_df = pd.read_parquet(test_path)
    need = {'molecule_id', 'adduct', 'ionization_mode', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities'}
    if need - set(test_df.columns):
        raise RuntimeError(f'test.parquet misses {sorted(need - set(test_df.columns))}')
    import rdkit
    st['rdkit'] = rdkit.__version__
    raw = _nlc_raw_views(test_df)
    ids = [str(m) for m in sub.molecule_id]
    lists = {m: _nlc_split_slate(x) for m, x in zip(ids, sub.smiles)}
    cap = float(cfg['NLC_LM_CAP'])
    weak = [m for m in ids if lm.get(m) is not None and lm[m] < cap]
    st['molecules'] = len(ids)
    st['weak'] = len(weak)
    gate = set(weak) | (set(m for m in ids if len(lists[m]) >= 2) if exercise else set())
    new = dict(lists)
    cache = {}
    n_active = n_views = n_scored = n_cands = n_groups = 0
    for m in ids:
        L = lists[m]
        if m not in gate or len(L) < 2:
            continue
        check_time()
        n_active += 1
        views, _, _ = _nlc_build_positive_views(raw.get(m, []), allow_proxy=True)
        n_views += len(views)
        scores = [_nlc_score_candidate(s, views) for s in L]
        n_cands += len(L)
        n_scored += sum(v is not None for v in scores)
        formulas = [_nlc_formula(s, cache) for s in L]
        new[m], g = _nlc_rerank_full_groups(L, formulas, scores, lam=float(cfg['NLC_LAMBDA']))
        n_groups += g
    check_time()
    changed = [m for m in ids if new[m] != lists[m]]
    weak_set = set(weak)
    st.update(active=n_active, hcov_views=n_views, candidates=n_cands, scored=n_scored, changed_groups=n_groups,
              changed=len(changed), changed_weak=sum(1 for m in changed if m in weak_set))
    # checks: same ids and order, a permutation of each list, rank 1 kept, rows outside the gate byte-identical
    res = pd.DataFrame({'molecule_id': sub.molecule_id,
                        'smiles': [';'.join(new[m]) if new[m] != lists[m] else x for m, x in zip(ids, sub.smiles)]})
    assert len(res) == len(sub) and list(res.molecule_id) == list(sub.molecule_id), 'ids / order'
    r1 = 0
    for m, x0, x1 in zip(ids, sub.smiles, res.smiles):
        L0, L1 = lists[m], new[m]
        assert sorted(L0) == sorted(L1), f'not a permutation {m}'
        assert len(L1) <= 25, f'list length {m}'
        if L0 and L1[0] != L0[0]:
            r1 += 1
        if m not in gate or len(L0) < 2:
            assert x1 == x0, f'protected row mutated {m}'
    st['rank1_changed'] = r1
    if r1:
        raise RuntimeError(f'KEEP1 invariant failed on {r1} molecules')
    with open(sub_path, 'rb') as fh:
        assert fh.read() == before, 'submission.csv changed while the cell ran'
    if not changed:
        st['status'] = 'no list changed: fork submission kept'
        return
    tmp = sub_path + '.nlc_tmp'
    res.to_csv(tmp, index=False)
    chk = pd.read_csv(tmp, dtype=str, keep_default_na=False)
    assert list(chk.molecule_id) == list(sub.molecule_id) and list(chk.smiles) == list(res.smiles), 'staged file differs'
    with open(_nlc_os.path.join(work, 'submission_pre_nlc.csv'), 'wb') as fh:
        fh.write(before)
    check_time()
    _nlc_os.replace(tmp, sub_path)
    st['status'] = 'applied'


def _nlc_run(cfg, work='/kaggle/working', comp=None, input_dir='/kaggle/input', is_rerun=False, nb_t0=None):
    """Run the rerank, write nlc_report.json, print the [nlc] line. Fail closed (see the header)."""
    st = {'status': 'init'}
    t0 = _nlc_time.time()
    sub_path = _nlc_os.path.join(work, 'submission.csv')
    snap = None
    err = None
    try:
        with open(sub_path, 'rb') as fh:
            snap = fh.read()
        _nlc_apply(cfg, work, comp, input_dir, is_rerun, nb_t0, st)
    except Exception as e:  # noqa: BLE001 - fail closed: the lists stay as they were
        err = e
        st['status'] = f'kept: {type(e).__name__}: {str(e)[:300]}'
        if snap is not None:
            try:
                with open(sub_path, 'rb') as fh:
                    cur = fh.read()
                if cur != snap:
                    with open(sub_path + '.nlc_restore', 'wb') as fh:
                        fh.write(snap)
                    _nlc_os.replace(sub_path + '.nlc_restore', sub_path)
            except Exception as e2:  # noqa: BLE001
                st['restore_error'] = repr(e2)
        try:
            if _nlc_os.path.exists(sub_path + '.nlc_tmp'):
                _nlc_os.remove(sub_path + '.nlc_tmp')
        except OSError:
            pass
    st['seconds'] = round(_nlc_time.time() - t0, 2)
    try:
        with open(_nlc_os.path.join(work, 'nlc_report.json'), 'w', encoding='utf-8') as fh:
            _nlc_json.dump(dict(st, cfg=cfg), fh, indent=1, default=str)
    except Exception as e:  # noqa: BLE001
        st['report_error'] = repr(e)
    print('[nlc]', _nlc_json.dumps({k: st.get(k) for k in (
        'elapsed_h', 'weak', 'changed', 'rank1_changed', 'seconds', 'status', 'rerun', 'exercise', 'molecules',
        'active', 'candidates', 'scored', 'hcov_views', 'changed_groups', 'changed_weak', 't0_source', 'rdkit')},
        default=str), flush=True)
    if err is not None and not is_rerun:
        raise RuntimeError(f"[nlc] commit run failed ({st['status']}); submission.csv kept") from err
    return st
