"""Joint LightGBM lambdarank over the R5 candidate table, class-mix weights, rank-1 gate (R8).

Training data: the R5 feature tables (``casmi.features``, ``scripts/build_features.py``), one
group per (set, cell, molecule), label 1 for rows whose ik14 is a truth key of the cell (the
metric key of the truth), else 0. Groups whose truth is not in the shortlist carry no gradient
and are left out of training (they still count, as misses, in every evaluation).

Group weights (``group_weights``), mirroring the LB proxy (ROADMAP 2.4, ``validation._weights``):
each report cell (C1 = NP-TIMS C1, C1o = NP-OTHER C1, C2-NP, C2-PC) gets a total share from the
mix (``cfg.rank_mix``; pi_1 split between C1 and C1o by ``rank_c1o_share``), the C2-PC share is
capped at ``rank_pc_weight_cap`` (ROADMAP 2.5: synthetic groups carry at most 15 percent), and
inside a cell a group weighs ``w_fast x w_obs`` (``w_obs`` = (1 + pmid)^-alpha of the mix on C1,
C1o and C2-NP, as in the proxy). Weights are rescaled to mean 1 per training group.

Model (``fit``): LightGBM ``lambdarank``, truncation level 25 (``rank_truncation_level``),
``rank_n_trees`` trees, ``rank_lr``, ``rank_num_leaves``, ``rank_min_data_in_leaf``,
``rank_feature_fraction`` (bagging by feature only), ``rank_lambda_l2``, +1 monotone constraints
on the raw count priors (``features.COUNT_PRIORS``) when ``rank_monotone_priors``; deterministic
(``deterministic``, ``force_row_wise``, ``rank_threads`` threads, seed from ``cfg.seed``).
``cross_fit`` gives out-of-fold scores with 5 folds grouped by the holdout ``fold``; the final
model is a ``rank_n_seeds`` bag fitted on every group.

Rank-1 gate (``gate_fit`` / ``apply_gate``; ROADMAP R8): a base ranker on robust features
(``rank_gate_groups``) names the leader; the full ranker's leader replaces it only when the full
ranker's score margin (its leader minus the base leader) exceeds a threshold fitted so that
replacements are right in at least ``rank_gate_precision`` of the weighted cases where exactly
one of the two leaders is the truth (wins / (wins + losses); break-even 0.5). Out of fold the
threshold is itself cross-fitted (fitted on the other folds' flips). Ranks 2-25 always follow
the full ranker.

Inference (stage ``rank``, plugin ``casmi.ranker``, after ``score``): ``RankerModel.load`` of
``MODELS/<rank_model_dir>`` (LightGBM text boosters ``full_seed<k>.txt`` / ``base_seed<k>.txt``
and ``meta.json`` with the feature lists and the gate threshold); the fusion score becomes the
``b1_score`` feature and the ranker score replaces ``score``; features missing from the pool are
NaN. Inference path: numpy, pandas, lightgbm.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

from . import paths
from .config import Config

__all__ = [
    "GROUP_KEY",
    "LABEL",
    "prepare_table",
    "report_cell",
    "group_weights",
    "lgb_params",
    "fit",
    "predict",
    "cross_fit",
    "leaders",
    "gate_fit",
    "apply_gate",
    "flip_report",
    "RankerModel",
    "model_dir",
    "stage_rank",
]

log = logging.getLogger(__name__)

GROUP_KEY = ("set", "cell", "molecule_id")
LABEL = "is_truth"


def report_cell(cell: str, set_name: str) -> str | None:
    if cell == "C1":
        return "C1" if set_name == "NP-TIMS" else ("C1o" if set_name == "NP-OTHER" else None)
    return cell


def prepare_table(df: pd.DataFrame) -> pd.DataFrame:
    """Rows sorted by group (stable; pool order inside), ``b1_score`` (the stored fusion
    ``score``), ``_g`` (group code) and ``rcell``."""
    d = df
    if "b1_score" not in d.columns and "score" in d.columns:
        d = d.assign(b1_score=d["score"].astype(np.float32))
    key = (d["set"].astype(str) + "|" + d["cell"].astype(str) + "|" + d["molecule_id"].astype(str))
    order = np.argsort(key.to_numpy(object), kind="mergesort")
    d = d.iloc[order].reset_index(drop=True)
    key = key.iloc[order].reset_index(drop=True)
    codes, _ = pd.factorize(key, sort=False)
    d["_g"] = codes.astype(np.int64)
    d["rcell"] = [report_cell(c, s) for c, s in zip(d["cell"].astype(str), d["set"].astype(str))]
    return d


def group_weights(groups: pd.DataFrame, attrs: pd.DataFrame, cfg: Config,
                  meta: Mapping[str, Any] | None = None, mix: str | None = None) -> np.ndarray:
    """Weight per group. ``groups``: one row per group with ``rcell`` and ``mkey``; ``attrs``:
    ``validation.v2_attributes`` (index mkey: w_fast, pmid_count)."""
    from .splits import w_obs_weights
    from .validation import W_OBS_CELLS, v2_mixes

    mix = mix or cfg.rank_mix
    pi = v2_mixes(cfg)[mix]
    alpha = float(((meta or {}).get("alpha") or {}).get(mix, 0.0))
    share = {"C1": pi[0] * (1.0 - cfg.rank_c1o_share), "C1o": pi[0] * cfg.rank_c1o_share,
             "C2-NP": pi[1], "C2-PC": pi[2]}
    present = set(groups["rcell"].dropna().astype(str))
    share = {c: v for c, v in share.items() if c in present}
    tot = sum(share.values())
    share = {c: v / tot for c, v in share.items()} if tot > 0 else share
    cap = float(cfg.rank_pc_weight_cap)
    if "C2-PC" in share and share["C2-PC"] > cap and len(share) > 1:
        rest = 1.0 - share["C2-PC"]
        share = {c: (cap if c == "C2-PC" else v * (1.0 - cap) / rest) for c, v in share.items()}
    a = attrs.reindex(groups["mkey"].astype(str))
    wf = a["w_fast"].astype(float).fillna(1.0).to_numpy(np.float64) if "w_fast" in a.columns \
        else np.ones(len(groups))
    wo = w_obs_weights(a["pmid_count"].to_numpy(), alpha)
    rc = groups["rcell"].astype(object).to_numpy(object)
    w = wf * np.where(np.isin(rc, list(W_OBS_CELLS)), wo, 1.0)
    out = np.zeros(len(groups))
    for c, s in share.items():
        m = rc == c
        if m.any() and w[m].sum() > 0:
            out[m] = s * w[m] / w[m].sum()
    return out


def lgb_params(cfg: Config, seed: int) -> dict[str, Any]:
    return {
        "objective": "lambdarank", "metric": "ndcg", "eval_at": [1, 5, 25],
        "lambdarank_truncation_level": int(cfg.rank_truncation_level),
        "learning_rate": float(cfg.rank_lr), "num_leaves": int(cfg.rank_num_leaves),
        "min_data_in_leaf": int(cfg.rank_min_data_in_leaf),
        "min_sum_hessian_in_leaf": float(cfg.rank_min_sum_hessian),
        "feature_fraction": float(cfg.rank_feature_fraction), "lambda_l2": float(cfg.rank_lambda_l2),
        "seed": int(seed), "bagging_seed": int(seed), "feature_fraction_seed": int(seed),
        "data_random_seed": int(seed), "deterministic": True, "force_row_wise": True,
        "num_threads": int(cfg.rank_threads), "verbose": -1,
    }


def _monotone(features: Sequence[str], cfg: Config) -> list[int] | None:
    if not cfg.rank_monotone_priors:
        return None
    from .features import COUNT_PRIORS

    m = [1 if f in COUNT_PRIORS else 0 for f in features]
    return m if any(m) else None


def _matrix(df: pd.DataFrame, features: Sequence[str]) -> np.ndarray:
    X = np.empty((len(df), len(features)), dtype=np.float32)
    for j, f in enumerate(features):
        if f in df.columns:
            s = df[f]
            try:
                X[:, j] = s.to_numpy(dtype=np.float32, na_value=np.nan)
            except (TypeError, ValueError):
                X[:, j] = pd.to_numeric(s, errors="coerce").to_numpy(dtype=np.float32)
        else:
            X[:, j] = np.nan
    return X


def fit(df: pd.DataFrame, features: Sequence[str], group_w: np.ndarray, cfg: Config, seed: int,
        n_trees: int | None = None) -> Any:
    """One lambdarank booster. ``df``: prepared rows (``prepare_table``) of the training groups;
    ``group_w``: weight per group code present in ``df`` (indexed by ``_g``)."""
    import lightgbm as lgb

    g = df["_g"].to_numpy(np.int64)
    cuts = np.flatnonzero(np.diff(g)) + 1
    sizes = np.diff(np.r_[0, cuts, len(g)])
    y = df[LABEL].astype(bool).to_numpy().astype(np.int32)
    w = np.asarray(group_w, np.float64)[g]
    X = _matrix(df, features)
    params = lgb_params(cfg, seed)
    mono = _monotone(features, cfg)
    if mono is not None:
        params["monotone_constraints"] = mono
        params["monotone_constraints_method"] = "basic"
    ds = lgb.Dataset(X, label=y, group=sizes, weight=w, feature_name=list(features),
                     free_raw_data=True, params={"verbose": -1, "max_bin": 255})
    bst = lgb.train(params, ds, num_boost_round=int(n_trees or cfg.rank_n_trees))
    return bst


def predict(boosters: Sequence[Any], X: np.ndarray) -> np.ndarray:
    out = np.zeros(len(X), np.float64)
    for b in boosters:
        out += b.predict(X, num_threads=1)
    return out / max(1, len(boosters))


def _train_mask(df: pd.DataFrame) -> np.ndarray:
    """Rows of groups that hold a positive (only those carry a lambdarank gradient)."""
    pos = df.groupby("_g")[LABEL].transform("any").to_numpy(bool)
    return pos


def cross_fit(df: pd.DataFrame, features: Sequence[str], gw: np.ndarray, folds: np.ndarray,
              cfg: Config, seeds: Sequence[int], train_groups: np.ndarray | None = None,
              n_trees: int | None = None) -> np.ndarray:
    """Out-of-fold scores (mean over ``seeds``) for every row of ``df``; ``folds``: fold per
    row; ``train_groups``: optional bool per group code (groups allowed in training)."""
    oof = np.zeros(len(df), np.float64)
    usable = _train_mask(df)
    if train_groups is not None:
        usable &= np.asarray(train_groups, bool)[df["_g"].to_numpy(np.int64)]
    for f in sorted(set(int(x) for x in folds)):
        test = folds == f
        tr = usable & ~test
        if not tr.any() or not test.any():
            continue
        Xt = _matrix(df.loc[test], features)
        s = np.zeros(int(test.sum()))
        for sd in seeds:
            b = fit(df.loc[tr], features, gw, cfg, seed=int(sd), n_trees=n_trees)
            s += b.predict(Xt, num_threads=int(cfg.rank_threads))
        oof[test] = s / max(1, len(seeds))
    return oof


# ---------------------------------------------------------------------- rank-1 gate

def leaders(df: pd.DataFrame, score: np.ndarray) -> pd.DataFrame:
    """Per group: row index of the leader under ``score`` (ties: pool order, i.e. the earlier
    row), and its score; columns _g, row, s."""
    g = df["_g"].to_numpy(np.int64)
    s = np.asarray(score, np.float64)
    o = np.lexsort((np.arange(len(g)), -s, g))
    first = np.r_[True, g[o][1:] != g[o][:-1]]
    rows = o[first]
    return pd.DataFrame({"_g": g[rows], "row": rows, "s": s[rows]})


def _flips(df: pd.DataFrame, base: np.ndarray, full: np.ndarray, gw: np.ndarray) -> pd.DataFrame:
    lb = leaders(df, base).set_index("_g")
    lf = leaders(df, full).set_index("_g")
    j = lb.join(lf, lsuffix="_b", rsuffix="_f")
    y = df[LABEL].astype(bool).to_numpy()
    full_s = np.asarray(full, np.float64)
    j["flip"] = j["row_b"] != j["row_f"]
    j["margin"] = full_s[j["row_f"].to_numpy()] - full_s[j["row_b"].to_numpy()]
    j["win"] = y[j["row_f"].to_numpy()] & ~y[j["row_b"].to_numpy()]
    j["loss"] = ~y[j["row_f"].to_numpy()] & y[j["row_b"].to_numpy()]
    j["w"] = np.asarray(gw, np.float64)[j.index.to_numpy()]
    return j


def _threshold(fl: pd.DataFrame, precision: float) -> float:
    """Smallest margin threshold t such that flips with margin > t are right (weighted
    wins / (wins + losses)) at least ``precision``; +inf if none."""
    f = fl[fl["flip"] & (fl["win"] | fl["loss"])]
    if not len(f):
        return float("inf")
    o = np.argsort(-f["margin"].to_numpy(), kind="mergesort")
    m = f["margin"].to_numpy()[o]
    w = f["w"].to_numpy()[o]
    win = f["win"].to_numpy()[o]
    cw = np.cumsum(w * win)
    ct = np.cumsum(w)
    prec = cw / np.where(ct > 0, ct, 1.0)
    ok = np.flatnonzero(prec >= precision)
    if not len(ok):
        return float("inf")
    # largest prefix (lowest margin) whose precision holds; threshold just below its margin
    k = int(ok[-1])
    return float(m[k] - 1e-9)


def gate_fit(df: pd.DataFrame, base: np.ndarray, full: np.ndarray, gw: np.ndarray,
             precision: float, folds_g: np.ndarray | None = None) -> dict[str, Any]:
    """Threshold on all groups, and per fold (fitted on the other folds) when ``folds_g``
    (fold per group code) is given."""
    fl = _flips(df, base, full, gw)
    out: dict[str, Any] = {"threshold": _threshold(fl, precision)}
    if folds_g is not None:
        fg = np.asarray(folds_g)[fl.index.to_numpy()]
        per = {}
        for f in sorted(set(int(x) for x in fg)):
            per[f] = _threshold(fl[fg != f], precision)
        out["per_fold"] = per
    return out


def apply_gate(df: pd.DataFrame, base: np.ndarray, full: np.ndarray,
               threshold: float | Mapping[int, float], folds_g: np.ndarray | None = None
               ) -> tuple[np.ndarray, pd.DataFrame]:
    """Final scores: the full ranker's, except that in groups where the leaders differ and the
    margin is at most the threshold the base leader is moved to rank 1. Returns (scores, flip
    table with ``kept`` = replacement allowed)."""
    fl = _flips(df, base, full, np.ones(int(df["_g"].max()) + 1 if len(df) else 0))
    if isinstance(threshold, Mapping):
        fg = np.asarray(folds_g)[fl.index.to_numpy()]
        thr = np.array([threshold.get(int(f), float("inf")) for f in fg])
    else:
        thr = np.full(len(fl), float(threshold))
    fl["kept"] = fl["flip"] & (fl["margin"] > thr)
    out = np.asarray(full, np.float64).copy()
    g = df["_g"].to_numpy(np.int64)
    gmax = pd.Series(out).groupby(g).transform("max").to_numpy()
    revert = fl[fl["flip"] & ~fl["kept"]]
    rows = revert["row_b"].to_numpy(np.int64)
    out[rows] = gmax[rows] + 1.0
    return out, fl


def flip_report(fl: pd.DataFrame, df: pd.DataFrame) -> dict[str, Any]:
    """Flips proposed / kept, won / lost per report cell."""
    rc = df.groupby("_g")["rcell"].first()
    f = fl.join(rc, how="left")
    out = {}
    for c, g in f.groupby("rcell"):
        prop = g[g["flip"]]
        kept = g[g["kept"]] if "kept" in g.columns else prop
        out[str(c)] = {"groups": int(len(g)), "flips": int(len(prop)), "flips_won": int(prop["win"].sum()),
                       "flips_lost": int(prop["loss"].sum()), "kept": int(len(kept)),
                       "kept_won": int(kept["win"].sum()), "kept_lost": int(kept["loss"].sum())}
    return out


# ---------------------------------------------------------------------- model on disk

def model_dir(cfg: Config) -> Path:
    p = Path(cfg.rank_model_dir)
    return p if p.is_absolute() else paths.MODELS / p


@dataclass
class RankerModel:
    features: list[str]
    boosters: list[Any]
    base_features: list[str] = field(default_factory=list)
    base_boosters: list[Any] = field(default_factory=list)
    threshold: float = float("inf")
    meta: dict[str, Any] = field(default_factory=dict)

    def save(self, d: Path | str) -> Path:
        d = paths.ensure_dir(d)
        for k, b in enumerate(self.boosters):
            b.save_model(str(d / f"full_seed{k}.txt"))
        for k, b in enumerate(self.base_boosters):
            b.save_model(str(d / f"base_seed{k}.txt"))
        meta = dict(self.meta)
        meta.update(features=list(self.features), base_features=list(self.base_features),
                    threshold=(None if not np.isfinite(self.threshold) else float(self.threshold)),
                    n_full=len(self.boosters), n_base=len(self.base_boosters))
        (d / "meta.json").write_text(json.dumps(meta, indent=2, default=str))
        return d

    @classmethod
    def load(cls, d: Path | str) -> "RankerModel":
        import lightgbm as lgb

        d = Path(d)
        meta = json.loads((d / "meta.json").read_text())
        full = [lgb.Booster(model_file=str(d / f"full_seed{k}.txt")) for k in range(int(meta["n_full"]))]
        base = [lgb.Booster(model_file=str(d / f"base_seed{k}.txt")) for k in range(int(meta.get("n_base", 0)))]
        thr = meta.get("threshold")
        return cls(features=list(meta["features"]), boosters=full,
                   base_features=list(meta.get("base_features") or []), base_boosters=base,
                   threshold=float("inf") if thr is None else float(thr), meta=meta)

    def score(self, pool: pd.DataFrame, gate: bool = True) -> np.ndarray:
        """Final score per row (groups = molecule_id); the gate when base boosters exist."""
        d = pool.assign(_g=pd.factorize(pool["molecule_id"].astype(str), sort=True)[0].astype(np.int64))
        if "b1_score" not in d.columns and "score" in d.columns:
            d = d.assign(b1_score=d["score"])
        full = predict(self.boosters, _matrix(d, self.features))
        if not gate or not self.base_boosters:
            return full
        if LABEL not in d.columns:
            d = d.assign(**{LABEL: False})
        base = predict(self.base_boosters, _matrix(d, self.base_features))
        out, _ = apply_gate(d, base, full, self.threshold)
        return out


_MODELS: dict[str, RankerModel] = {}


def get_model(cfg: Config) -> RankerModel:
    key = str(model_dir(cfg))
    if key not in _MODELS:
        _MODELS[key] = RankerModel.load(key)
    return _MODELS[key]


def stage_rank(state: Any, cfg: Config) -> Any:
    """Pipeline stage "rank": ranker score replaces ``score`` (fusion score kept as b1_score)."""
    pool = state.pool
    if pool is None or not len(pool):
        return state
    t0 = time.perf_counter()
    model = get_model(cfg)
    pool = pool.reset_index(drop=True)
    pool["b1_score"] = pd.to_numeric(pool["score"], errors="coerce") if "score" in pool.columns else np.nan
    s = model.score(pool, gate=bool(cfg.rank_gate))
    pool["rank_score"] = s
    pool["score"] = s
    state.pool = pool
    log.debug("rank: %d rows in %.2f s", len(pool), time.perf_counter() - t0)
    return state


try:  # registration at import, as pipeline plugins expect
    from . import pipeline as _pipeline

    _pipeline.register_stage("rank", stage_rank)
except Exception:  # noqa: BLE001 - never fail an import because of the registry
    log.debug("rank stage not registered", exc_info=True)
