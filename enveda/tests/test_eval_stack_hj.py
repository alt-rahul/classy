"""scripts/eval_stack_hj.py: the swap then the DreaMS cell on a synthetic bank (no Kaggle, no models, no third-party
code): the swap writes [challenger, leader, rest], and the DreaMS lock reads its margins off the post-swap lists."""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import eval_bank_all as eb  # noqa: E402
import eval_stack_hj as es  # noqa: E402


def _bank(tmp_path: Path) -> eb.Bank:
    lists = {m: [f"{m}_{i}" for i in range(5)] for m in ("m1", "m2", "m3", "m4")}
    key = {s: s.upper().ljust(14, "X")[:14] for L in lists.values() for s in L}
    # v10 prefers rank 2 on m1 (a swap candidate: negative fork margin), the fork's leader elsewhere
    v10 = {m: {s: 5.0 - i for i, s in enumerate(L)} for m, L in lists.items()}
    v10["m1"] = {s: (9.0 if i == 1 else 5.0 - i) for i, s in enumerate(lists["m1"])}
    return eb.Bank(d=tmp_path, bank="v1", truth_path=tmp_path, test_path=tmp_path, base_file="submission_pre_rrf.csv",
                   lists=lists, raw={}, mids=sorted(lists), truth={}, tkey={}, key=key, form={}, scores={"v10": v10},
                   lm={m: 0.1 for m in lists}, lm_frozen={}, weak=set(), blind=set(), all_pos={}, e160={}, layers={},
                   top25={}, pool={})


def test_swap_then_dreams_reads_margins_off_the_post_swap_lists(tmp_path, monkeypatch):
    B = _bank(tmp_path)
    seen = []

    def fake_arm(arm, lists, S, lm, form, key, guard=None, agree6=False):
        seen.append((arm, agree6))
        e = [{"mid": "m1", "lead": "m1_0", "chal": "m1_1"}] if arm == "a" else []
        return e, {"lists": len(lists)}

    monkeypatch.setattr(es.ea, "sanpier_arm", fake_arm)
    X, fired, st = es.swap_lists(B, dict(B.lists), es.SWAPS["swap_b6"])
    assert seen == [("a", False), ("b", True)] and set(fired) == {"m1"}
    assert X["m1"] == ["m1_1", "m1_0", "m1_2", "m1_3", "m1_4"] and X["m2"] == B.lists["m2"]
    assert st["a"]["cap"] == 1 and st["b6"]["cap"] == 1          # caps 15 / 10 scaled to 4 lists
    S = {"dg0": {m: {s: float(i) for i, s in enumerate(L)} for m, L in B.lists.items()}}   # DreaMS: last first
    _, inf_fork = es.dreams_lists(B, S, dict(B.lists))
    XD, inf_swap = es.dreams_lists(B, S, X)
    assert inf_fork["margins"]["m1"] < 0 < inf_swap["margins"]["m1"]          # the cell sees the swapped order
    assert inf_swap["margins"]["m2"] == inf_fork["margins"]["m2"]
    assert inf_swap["thr"] >= inf_fork["thr"] and "m1" in inf_swap["locked"] and "m1" not in inf_fork["locked"]
    assert XD["m1"][0] == "m1_1"                                              # locked: the swap's leader stays
    for m in B.mids:
        assert sorted(XD[m]) == sorted(B.lists[m])
