"""Joint score for virtual-analog (VA) window rows (E2 of docs/FABLE_PLAN_1207.md).

A test molecule's VA window is the set of compact-tier rows (``casmi-db-va-compact``: one-edit
products of >= 2 known seeds) within a ppm window of its neutral mass. Ranking that window by
``n_seeds`` alone ignores the spectrum; this module adds the E1 contrastive encoder (tta
instrument token) as a likelihood and combines both in one linear score

    score = w_ls * log(n_seeds) + w_lpp * log(n_pairs / n_seeds) + w_rate * rule_np_rate
            + w_tb * log1p(seed PubMed count) + sum_k w_k * z_k + w_ppm * ppm + w_ppm2 * ppm^2,

with z_k the encoder scores (con, fpcos, bern) z-scored INSIDE the window (never pool-scale)
and ppm the query-minus-candidate mass error (a Gaussian log-likelihood of the timsTOF error;
the public notebooks' asymmetric -3.0..+4.6 ppm window is the hard version of this term).
Terms whose weight is absent from the config are not used.
The weights are a conditional logit fitted on held-out natural products in the C3h world
(truth and every Tanimoto >= 0.75 neighbour masked; ``scripts/fit_va_score.py``) and live in
``configs/va_score.yaml`` with the rule NP rates and the calibration of p(top row correct).

Kaggle use (CPU or GPU; torch, rdkit and the casmi code dataset attached)::

    from casmi.va_score import VAScorer
    sc = VAScorer.from_files(model_path, "configs/va_score.yaml")   # or find_checkpoint()
    sc.seed_pubmed = pubmed_by_seed_id                                # optional (term tb)
    sc.encode(test_df[test_df.molecule_id.isin(weak_ids)], deadline=t0 + 600)
    sc.prefetch(all_window_smiles)                                    # fingerprints in parallel
    for m in weak_ids:
        w = window_of(m)               # compact-tier rows, -4..+8 ppm, n_seeds >= 2, with 'rule'
        ranked, p = sc.rank(w, m)      # best first (column va_score), p = P(best row correct)

E5 (reach extension: whole n_seeds >= 1 windows of the full tier, ``configs/va_score_e5.yaml``
with ``one_flag: true`` and ``min_seeds: 1``; v5 behaviour is unchanged without the switch)::

    from casmi.va import VATier
    from casmi.va_score import E5_CONFIG_NAME, VAScorer, default_config_path, load_windows
    tier = VATier("/kaggle/input/casmi-db-va")                       # full tier, n_seeds >= 1
    sc = VAScorer.from_files(model_path, default_config_path(E5_CONFIG_NAME))
    sc.seed_pubmed = tier.seeds()["pubmed_count"]
    sc.encode(test_df[test_df.molecule_id.isin(weak_ids)], deadline=t0 + 600)
    W = load_windows(tier, {m: sc.mass[m] for m in weak_ids if m in sc.mass})   # -4..+8 ppm
    sc.prefetch(W["smiles"].unique().tolist())
    for m, w in W.groupby("molecule_id", sort=False):
        ranked, p = sc.rank(w, m)

or the one-shot ``va_score(window_df, query_spectra)``. Window columns: ``smiles``, ``n_seeds``,
``n_pairs`` (required); ``ppm`` = (M - mono_mass) / mono_mass x 1e6, or ``mono_mass`` with the
query mass M (``score(..., query_mass=M)``; ``va_score`` uses the M of ``io.mass_tables``);
``rule`` (rule code, for the NP rate); ``tb`` or ``seed_pubmed_count`` (log1p of the preferred
seed's PubMed count) or ``seed_id`` with ``VAScorer.seed_pubmed``. Missing optional columns
contribute 0 (a warning is logged once).
"""

from __future__ import annotations

import logging
import math
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

FEATS: tuple[str, ...] = ("ls", "lpp", "rate", "tb", "z_con", "z_fpcos", "z_bern", "ppm", "ppm2")
ENC_KEYS: tuple[str, ...] = ("con", "fpcos", "bern")
# E5 (n_seeds >= 1 windows, config ``one_flag: true``): the n_seeds == 1 flag and its interactions
ONE_FEATS: tuple[str, ...] = ("one", "one_rate", "one_z_con", "one_z_fpcos", "one_z_bern")
E5_CONFIG_NAME = "va_score_e5.yaml"
CHECKPOINT_NAME = "encoder_e1_focal_con.pt"
_WARNED: set = set()


# ======================================================================================
# features (shared with the fitting script)
# ======================================================================================

def window_z(values: np.ndarray, groups: np.ndarray | None = None) -> np.ndarray:
    """(x - mean) / sd within each group over finite values (population sd); 0 for a group
    with one value or no spread, and for non-finite x."""
    v = np.asarray(values, np.float64)
    n = len(v)
    if not n:
        return np.zeros(0)
    g = (np.zeros(n, np.int64) if groups is None
         else pd.factorize(pd.Series(np.asarray(groups, dtype=object)), sort=False)[0])
    ok = np.isfinite(v)
    cnt = np.bincount(g, weights=ok.astype(np.float64))
    s1 = np.bincount(g, weights=np.where(ok, v, 0.0))
    s2 = np.bincount(g, weights=np.where(ok, v * v, 0.0))
    mean = s1 / np.maximum(cnt, 1)
    sd = np.sqrt(np.maximum(s2 / np.maximum(cnt, 1) - mean ** 2, 0.0))
    big = sd[g] > 1e-9
    z = np.where(big, (v - mean[g]) / np.where(big, sd[g], 1.0), 0.0)
    return np.where(ok, z, 0.0)


def features(D: pd.DataFrame, rate_fill: float = 0.0, one_flag: bool = False) -> pd.DataFrame:
    """Add ``FEATS`` to window rows. Input columns: ``n_seeds``, ``n_pairs``, ``tb``, ``rate``
    (rule NP rate, NaN filled with ``rate_fill``), ``enc_con`` / ``enc_fpcos`` / ``enc_bern``,
    ``ppm`` ((M_query - M_candidate) / M_candidate x 1e6; ``ppm2`` is its square) and
    optionally ``molecule_id`` (z-scores per molecule; one window without it). ``one_flag``
    (E5): also ``ONE_FEATS``, the n_seeds == 1 indicator and its products with the rule NP
    rate and the three z-scores (the z-scores are taken over the whole n_seeds >= 1 window)."""
    D = D.copy()
    s = np.maximum(pd.to_numeric(D["n_seeds"], errors="coerce").fillna(1).to_numpy(np.float64), 1.0)
    p = pd.to_numeric(D["n_pairs"], errors="coerce").fillna(0).to_numpy(np.float64)
    D["ls"] = np.log(s)
    D["lpp"] = np.log(np.maximum(p, s) / s)
    r = pd.to_numeric(D["rate"], errors="coerce").to_numpy(np.float64) if "rate" in D else np.full(len(D), np.nan)
    D["rate"] = np.where(np.isfinite(r), r, rate_fill)
    D["tb"] = pd.to_numeric(D["tb"], errors="coerce").fillna(0.0).to_numpy(np.float64) if "tb" in D else 0.0
    if "ppm" in D:
        e = pd.to_numeric(D["ppm"], errors="coerce").fillna(0.0).to_numpy(np.float64)
        D["ppm"] = e
        D["ppm2"] = e * e
    else:
        D["ppm"] = 0.0
        D["ppm2"] = 0.0
    grp = D["molecule_id"].to_numpy() if "molecule_id" in D else None
    for k in ENC_KEYS:
        c = f"enc_{k}"
        D[f"z_{k}"] = window_z(D[c].to_numpy(np.float64), grp) if c in D else 0.0
    if one_flag:
        one = (pd.to_numeric(D["n_seeds"], errors="coerce").to_numpy(np.float64) == 1).astype(np.float64)
        D["one"] = one
        D["one_rate"] = one * D["rate"].to_numpy(np.float64)
        for k in ENC_KEYS:
            D[f"one_z_{k}"] = one * D[f"z_{k}"].to_numpy(np.float64)
    return D


# ======================================================================================
# configuration (fitted weights)
# ======================================================================================

@dataclass
class VAScoreConfig:
    """Fitted weights of the joint score and the p(top row correct) calibration."""
    weights: dict[str, float]
    rule_np_rate: list[float] = field(default_factory=list)
    rate_fill: float = 0.0
    min_seeds: int = 2
    one_flag: bool = False          # E5 features (ONE_FEATS) and the calibration term one1
    calib_intercept: float = 0.0
    calib_coef: dict[str, float] = field(default_factory=dict)
    meta: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "VAScoreConfig":
        cal = d.get("calibration", {}) or {}
        return cls(weights={str(k): float(v) for k, v in (d.get("weights") or {}).items()},
                   rule_np_rate=[float("nan") if v is None else float(v) for v in d.get("rule_np_rate", [])],
                   rate_fill=float(d.get("rate_fill", 0.0)), min_seeds=int(d.get("min_seeds", 2)),
                   one_flag=bool(d.get("one_flag", False)),
                   calib_intercept=float(cal.get("intercept", 0.0)),
                   calib_coef={str(k): float(v) for k, v in (cal.get("coef") or {}).items()},
                   meta=dict(d.get("meta", {}) or {}))

    @classmethod
    def load(cls, path: str | Path | None = None) -> "VAScoreConfig":
        """``configs/va_score.yaml`` (YAML, or JSON when the file ends in .json)."""
        p = Path(path) if path is not None else default_config_path()
        txt = p.read_text()
        if p.suffix == ".json":
            import json
            return cls.from_dict(json.loads(txt))
        import yaml
        return cls.from_dict(yaml.safe_load(txt))


def default_config_path(name: str = "va_score.yaml") -> Path:
    """``<CASMI_CONFIGS or repo>/configs/<name>``; on Kaggle the code dataset's copy. The
    CASMI_VA_SCORE_CONFIG variable overrides the default name only. ``E5_CONFIG_NAME`` is the
    n_seeds >= 1 (E5) configuration."""
    here = Path(__file__).resolve().parent
    env = os.environ.get("CASMI_VA_SCORE_CONFIG", "") if name == "va_score.yaml" else ""
    for c in (env, here.parent.parent / "configs" / name, here.parent / "configs" / name):
        if c and Path(c).is_file():
            return Path(c)
    from . import paths
    return paths.CONFIGS / name


def find_checkpoint(root: str | Path = "/kaggle/input", name: str = CHECKPOINT_NAME) -> Path | None:
    """First ``name`` under ``root`` (Kaggle inputs; datasets casmi-enc-e1-model or
    casmi-encoder-models), or the local models/encoder/v1 copy."""
    r = Path(root)
    if r.is_dir():
        for dp, dn, fn in os.walk(r, followlinks=True):
            if name in fn:
                return Path(dp) / name
            if dp[len(str(r)):].count(os.sep) >= 5:
                dn[:] = []
            dn.sort()
    from . import paths
    p = paths.MODELS / "encoder" / "v1" / name
    return p if p.is_file() else None


def load_windows(tier: Any, masses: Mapping[str, float], ppm: tuple[float, float] = (-4.0, 8.0),
                 min_seeds: int = 1) -> pd.DataFrame:
    """VA window rows of many molecules: the tier's rows with lo <= (M - mono_mass) / mono_mass
    x 1e6 <= hi (``ppm`` = (lo, hi)) and n_seeds >= ``min_seeds``, for each molecule's neutral
    mass M (``masses``: molecule_id -> M, e.g. ``VAScorer.mass`` after ``encode``). Columns:
    ``molecule_id``, the tier's columns (``va.VA_COLUMNS``) and ``ppm``; molecules in the order
    of ``masses``, rows by mono_mass then ik14. ``tier``: a ``va.VATier`` or its directory. The
    E5 configuration needs the full tier (Kaggle dataset ``casmi-db-va``, mounted at
    ``/kaggle/input/casmi-db-va``; ``casmi-db-va-compact`` holds only n_seeds >= 2 rows) and
    the whole n_seeds >= 1 window per molecule (its z-scores are taken over all of it)."""
    from .va import VA_COLUMNS, VATier

    t = tier if isinstance(tier, VATier) else VATier(tier)
    ids = [str(k) for k in masses]
    M = np.asarray([float(masses[k]) for k in masses], np.float64)
    lo, hi = float(ppm[0]), float(ppm[1])
    W = t.windows(M / (1 + hi * 1e-6), M / (1 + lo * 1e-6)) if len(M) else None
    if W is None or not len(W):
        return pd.DataFrame(columns=["molecule_id", *VA_COLUMNS, "ppm"])
    q = W["_q"].to_numpy()
    W = W.drop(columns=["_q"])
    W.insert(0, "molecule_id", np.asarray(ids, dtype=object)[q])
    mm = W["mono_mass"].to_numpy(np.float64)
    W["ppm"] = (M[q] - mm) / mm * 1e6
    keep = pd.to_numeric(W["n_seeds"], errors="coerce").fillna(0).to_numpy() >= min_seeds
    return W[keep].reset_index(drop=True)


# ======================================================================================
# scorer
# ======================================================================================

def _warn_once(key: str, msg: str, *args: Any) -> None:
    if key not in _WARNED:
        _WARNED.add(key)
        log.warning(msg, *args)


def normalise_spectra(df: pd.DataFrame) -> pd.DataFrame:
    """Test-schema spectra in the form ``io.read_test`` gives (float arrays, lower-case
    ionization_mode, string ids, sorted)."""
    from .io import _float_array

    df = df.copy()
    df["molecule_id"] = df["molecule_id"].astype(str)
    df["spectrum_id"] = df["spectrum_id"].astype(str)
    df["ionization_mode"] = df["ionization_mode"].astype(str).str.strip().str.lower()
    df["precursor_mz"] = df["precursor_mz"].astype(np.float64)
    df["ms2_mzs"] = [_float_array(x, np.float32) for x in df["ms2_mzs"]]
    df["ms2_normalized_intensities"] = [_float_array(x, np.float32) for x in df["ms2_normalized_intensities"]]
    if "collision_energy_ev" in df.columns:
        df["collision_energy_ev"] = [_float_array(x, np.float64) for x in df["collision_energy_ev"]]
    return df.sort_values(["molecule_id", "spectrum_id"], kind="mergesort").reset_index(drop=True)


class VAScorer:
    """Encoder-backed joint scorer of VA window rows (see the module docstring)."""

    def __init__(self, model: Any, config: VAScoreConfig, cfg: Any = None, n_jobs: int = 1,
                 seed_pubmed: np.ndarray | None = None):
        from .config import Config

        self.model = model
        self.conf = config
        self.cfg = cfg or Config()
        self.n_jobs = int(n_jobs)
        self.seed_pubmed = seed_pubmed
        self.enc: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        self.mass: dict[str, float] = {}       # neutral mass M per encoded molecule (io.mass_tables)
        self.fp_cache: dict[str, tuple[np.ndarray, bool]] = {}

    @classmethod
    def from_files(cls, model_path: str | Path | None = None, config_path: str | Path | None = None,
                   device: str = "auto", n_jobs: int | None = None, **kw: Any) -> "VAScorer":
        from . import encoder as E

        mp = Path(model_path) if model_path is not None else find_checkpoint()
        if mp is None or not Path(mp).is_file():
            raise FileNotFoundError(f"encoder checkpoint not found ({model_path})")
        model = E.EncoderModel.load(mp, E.resolve_device(device))
        nj = n_jobs if n_jobs is not None else max(1, min(4, os.cpu_count() or 1))
        return cls(model, VAScoreConfig.load(config_path), n_jobs=nj, **kw)

    # ---- queries
    def encode(self, spectra: pd.DataFrame, deadline: float | None = None, chunk: int = 200) -> int:
        """Encode the molecules of a test-schema frame (tta instrument token per
        ``cfg.enc_infer_instrument``), ``chunk`` molecules per forward batch. ``deadline``
        (``time.time()`` value): molecules not reached in time stay unencoded and score with
        the family terms only (the CPU fallback guard). Returns the number encoded."""
        import time

        from .io import mass_tables

        if spectra is None or not len(spectra):
            return 0
        df = normalise_spectra(spectra)
        mt = mass_tables(df, self.cfg)[0]
        self.mass.update(zip(mt["molecule_id"].astype(str), mt["M"].astype(float)))
        ids = mt["molecule_id"].astype(str).to_numpy()
        n = 0
        for a in range(0, len(ids), max(1, int(chunk))):
            if deadline is not None and time.time() > deadline:
                _warn_once("deadline", "va_score: encoder deadline reached; %d of %d molecules encoded",
                           n, len(ids))
                break
            part = set(ids[a:a + chunk])
            mc = mt[mt["molecule_id"].astype(str).isin(part)].reset_index(drop=True)
            dd = df[df["molecule_id"].isin(part)].reset_index(drop=True)
            e = self.model.encode_frame(dd, self.cfg, mc)
            proba = np.asarray(e["proba"], np.float64)
            for i, m in enumerate(e["molecule_id"]):
                self.enc[str(m)] = (np.asarray(e["z"][i], np.float32), proba[i])
            n += len(e["molecule_id"])
        return n

    # ---- candidates
    def fingerprints(self, smiles: list[str]) -> tuple[np.ndarray, np.ndarray]:
        """Packed Morgan fingerprints (the encoder's convention, ``chem.morgan_fps``), cached."""
        from .chem import morgan_fps

        todo = sorted({s for s in smiles if s not in self.fp_cache})
        if todo:
            fp, ok = morgan_fps(todo, self.cfg, n_jobs=self.n_jobs if len(todo) >= 2000 else 1)
            for s, f, o in zip(todo, fp, ok):
                self.fp_cache[s] = (f, bool(o))
        packed = np.zeros((len(smiles), 512), np.uint8)
        ok = np.zeros(len(smiles), bool)
        for i, s in enumerate(smiles):
            f, o = self.fp_cache[s]
            packed[i], ok[i] = f, o
        return packed, ok

    def prefetch(self, smiles: list[str]) -> None:
        """Fingerprint many SMILES at once (parallel), e.g. every window row of all molecules."""
        self.fingerprints(list(smiles))

    def encoder_scores(self, window_df: pd.DataFrame, molecule_id: str) -> dict[str, np.ndarray]:
        """Raw encoder scores (con, fpcos, bern) of the rows for one encoded molecule; NaN
        where the fingerprint failed, all NaN when the molecule was not encoded."""
        n = len(window_df)
        got = self.enc.get(str(molecule_id))
        if got is None:
            _warn_once("noenc:" + str(molecule_id), "va_score: molecule %s not encoded", molecule_id)
            return {k: np.full(n, np.nan) for k in ENC_KEYS}
        packed, ok = self.fingerprints(window_df["smiles"].astype(str).tolist())
        s = self.model.score(got[0], got[1], packed, self.cfg)
        out = {}
        for k in ENC_KEYS:
            v = np.asarray(s.get(k, np.full(n, np.nan)), np.float64)
            out[k] = np.where(ok, v, np.nan)
        return out

    def frame(self, window_df: pd.DataFrame, molecule_id: str | None = None,
              query_mass: float | None = None) -> pd.DataFrame:
        """Feature frame (``FEATS``) of one molecule's window. ``ppm`` from the window's
        ``ppm`` column, else from ``query_mass`` and ``mono_mass``, else 0 (warned once)."""
        w = window_df.reset_index(drop=True)
        D = pd.DataFrame({"n_seeds": w["n_seeds"].to_numpy(), "n_pairs": w["n_pairs"].to_numpy()})
        if "ppm" in w:
            D["ppm"] = pd.to_numeric(w["ppm"], errors="coerce").to_numpy(np.float64)
        elif query_mass is not None and "mono_mass" in w:
            mm = pd.to_numeric(w["mono_mass"], errors="coerce").to_numpy(np.float64)
            D["ppm"] = (float(query_mass) - mm) / mm * 1e6
        elif self.conf.weights.get("ppm", 0.0) or self.conf.weights.get("ppm2", 0.0):
            _warn_once("ppm", "va_score: no 'ppm' column and no query_mass; mass-error terms set to 0")
        rates = np.asarray(self.conf.rule_np_rate, np.float64)
        if "rate" in w:
            D["rate"] = pd.to_numeric(w["rate"], errors="coerce").to_numpy(np.float64)
        elif "rule" in w and len(rates):
            rl = pd.to_numeric(w["rule"], errors="coerce").fillna(-1).to_numpy(np.int64)
            D["rate"] = np.where((rl >= 0) & (rl < len(rates)), rates[np.clip(rl, 0, len(rates) - 1)], np.nan)
        else:
            _warn_once("rule", "va_score: window has no 'rule' column; rule NP rate set to its fill value")
            D["rate"] = np.nan
        if "tb" in w:
            D["tb"] = pd.to_numeric(w["tb"], errors="coerce").fillna(0.0).to_numpy(np.float64)
        elif "seed_pubmed_count" in w:
            D["tb"] = np.log1p(np.maximum(pd.to_numeric(w["seed_pubmed_count"], errors="coerce")
                                          .fillna(0.0).to_numpy(np.float64), 0.0))
        elif "seed_id" in w and self.seed_pubmed is not None and len(self.seed_pubmed):
            sid = pd.to_numeric(w["seed_id"], errors="coerce").fillna(0).to_numpy(np.int64)
            pub = np.asarray(self.seed_pubmed, np.float64)[np.clip(sid, 0, len(self.seed_pubmed) - 1)]
            D["tb"] = np.log1p(np.maximum(pub, 0.0))
        else:
            if self.conf.weights.get("tb", 0.0):
                _warn_once("tb", "va_score: window has no seed PubMed information; tb = 0")
            D["tb"] = 0.0
        if molecule_id is not None and any(self.conf.weights.get(f"z_{k}", 0.0) for k in ENC_KEYS):
            for k, v in self.encoder_scores(w, molecule_id).items():
                D[f"enc_{k}"] = v
        return features(D, self.conf.rate_fill, one_flag=self.conf.one_flag)

    def score(self, window_df: pd.DataFrame, molecule_id: str | None = None,
              query_mass: float | None = None) -> np.ndarray:
        """Joint score per row (higher is better); rows with n_seeds < min_seeds get -inf.
        Without a molecule_id (or an encoding) the encoder terms are 0. ``query_mass``: the
        molecule's neutral mass M (for the mass-error terms when the window has no ``ppm``)."""
        if window_df is None or not len(window_df):
            return np.zeros(0)
        D = self.frame(window_df, molecule_id, query_mass)
        s = np.zeros(len(D))
        for k, wv in self.conf.weights.items():
            if k in D:
                s = s + wv * D[k].to_numpy(np.float64)
        low = pd.to_numeric(window_df["n_seeds"], errors="coerce").fillna(0).to_numpy() < self.conf.min_seeds
        return np.where(low, -np.inf, s)

    def rank(self, window_df: pd.DataFrame, molecule_id: str | None = None,
             query_mass: float | None = None) -> tuple[pd.DataFrame, float]:
        """(rows with n_seeds >= min_seeds, best first, with column ``va_score``; p_top).
        Ties broken by ik14 (ascending), so the order is deterministic."""
        if window_df is None or not len(window_df):
            return (window_df if window_df is not None else pd.DataFrame()), 0.0
        s = self.score(window_df, molecule_id, query_mass)
        p = self.p_top(window_df, s)
        w = window_df.reset_index(drop=True).assign(va_score=s)
        ik = w["ik14"].astype(str).to_numpy() if "ik14" in w else np.arange(len(w)).astype(str)
        o = np.lexsort((ik, -s))
        w = w.iloc[o]
        return w[np.isfinite(w["va_score"].to_numpy())].reset_index(drop=True), p

    def p_top(self, window_df: pd.DataFrame, scores: np.ndarray) -> float:
        """Calibrated P(the best-scoring row is the answer) on a weak-group-like mix of class-3
        and class-2 molecules (``calib_features``)."""
        x = calib_features(window_df, scores, one_flag=self.conf.one_flag)
        if x is None:
            return 0.0
        z = self.conf.calib_intercept + sum(self.conf.calib_coef.get(k, 0.0) * v for k, v in x.items())
        return 1.0 / (1.0 + math.exp(-max(-50.0, min(50.0, z))))


def calib_features(window_df: pd.DataFrame, scores: np.ndarray, one_flag: bool = False
                   ) -> dict[str, float] | None:
    """Molecule-level features of the window's best row: softmax share of the best row
    (``p_soft``), its log n_seeds (``ls1``), log of its n_seeds over the largest other n_seeds
    (``lratio``), score gap to the runner-up (``gap``, capped at 10) and log window size
    (``lnw``); with ``one_flag`` (E5) also ``one1``, whether the best row has n_seeds == 1.
    None for an empty window."""
    sc = np.asarray(scores, np.float64)
    ok = np.isfinite(sc)
    if not ok.any():
        return None
    s = pd.to_numeric(window_df["n_seeds"], errors="coerce").fillna(0).to_numpy(np.float64)[ok]
    sc = sc[ok]
    i = int(np.argmax(sc))
    e = np.exp(sc - sc[i])
    other = np.delete(s, i)
    so = np.delete(sc, i)
    return {"p_soft": float(1.0 / e.sum()), "ls1": float(math.log(max(s[i], 1.0))),
            "lratio": float(math.log(max(s[i], 1.0) / max(other.max() if len(other) else 1.0, 1.0))),
            "gap": float(min(sc[i] - so.max(), 10.0)) if len(so) else 10.0,
            "lnw": float(math.log(len(sc))), **({"one1": float(s[i] == 1)} if one_flag else {})}


_DEFAULT: dict[str, VAScorer] = {}


def va_score(window_df: pd.DataFrame, query_spectra: pd.DataFrame | None, scorer: VAScorer | None = None,
             molecule_id: str | None = None, query_mass: float | None = None, **kw: Any) -> np.ndarray:
    """Joint scores of one molecule's VA window rows (higher is better).

    ``query_spectra``: that molecule's test-schema spectra (encoded on first use and cached by
    molecule_id); None scores with the family terms only. ``scorer``: a ``VAScorer`` (built
    from ``find_checkpoint()`` and the default config on first call when None)."""
    if scorer is None:
        key = "default"
        if key not in _DEFAULT:
            _DEFAULT[key] = VAScorer.from_files(**kw)
        scorer = _DEFAULT[key]
    mid = molecule_id
    if query_spectra is not None and len(query_spectra):
        ids = query_spectra["molecule_id"].astype(str).unique()
        if len(ids) != 1 and mid is None:
            raise ValueError("va_score: query_spectra holds several molecules; pass molecule_id")
        mid = str(mid if mid is not None else ids[0])
        if mid not in scorer.enc:
            scorer.encode(query_spectra[query_spectra["molecule_id"].astype(str) == mid])
        if query_mass is None and "ppm" not in window_df:
            query_mass = scorer.mass.get(mid)
    return scorer.score(window_df, mid, query_mass)
