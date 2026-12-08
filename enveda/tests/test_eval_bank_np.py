"""W15 NP-JUDGE driver: the pre-registered labels (docs/W15_NP_JUDGE.md 2.2) and the P4R constants (section 3)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import eval_bank_np as ev  # noqa: E402


def test_labels():
    assert ev.label(0.01, [0.001, 0.02], 5, 5) == "PASS"
    assert ev.label(0.01, [0.001, 0.02], 4, 5) == "NEUTRAL"      # lost > gained blocks PASS
    assert ev.label(0.01, [-0.001, 0.02], 9, 0) == "NEUTRAL"
    assert ev.label(-0.01, [-0.02, -0.001], 0, 0) == "HARM"      # CI upper < 0
    assert ev.label(0.0, [-0.01, 0.01], 1, 3) == "HARM"          # lost >= 3 and lost > 2 x gained
    assert ev.label(0.0, [-0.01, 0.01], 2, 4) == "NEUTRAL"       # lost = 2 x gained is not HARM


def test_p4r_constants_match_doc():
    assert ev.P4R == {"vs_glst_min": 0.010, "vs_glst_ci_lo_gt": 0.0, "vs_d_min": 0.010, "vs_d_ci_lo_ge": -0.002,
                      "lost_frac": 1 / 3}
    doc = (Path(__file__).resolve().parents[1] / "docs" / "W15_NP_JUDGE.md").read_text()
    for s in ("delta >= +0.010 and CI lower > 0", "delta >= +0.010 and CI lower >= -0.002",
              "rank-1 truths lost <= one third of rank-1 truths gained", "lost >= 3 and lost > 2 x gained"):
        assert s in doc, s


def test_stage_order_unique():
    names = [f for f, _ in ev.STAGES]
    assert len(names) == len(set(names))
    cells = [c for _, c in ev.STAGES]
    assert cells == sorted(cells)
