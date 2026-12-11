import json
from pathlib import Path

from mediamix.oasis_skill import render_engine_bundle

BUNDLE = json.loads((Path(__file__).resolve().parent.parent / "web" / "bundle.json").read_text())


def test_skill_has_frontmatter_and_both_rounds():
    md = render_engine_bundle(BUNDLE)
    assert md.startswith("---\nname: engine-bundle\n")
    assert "## Round 1" in md and "## Round 2" in md


def test_skill_quotes_exact_allocations_and_headline():
    md = render_engine_bundle(BUNDLE)
    for r in BUNDLE["rounds"]:
        for ch, dollars in r["allocation"].items():
            assert f"${dollars:,}" in md
        assert f"{r['lift_pct']:+.1f}%" in md


def test_skill_states_the_assumptions_and_the_rule():
    md = render_engine_bundle(BUNDLE)
    assert "synthetic" in md.lower()
    assert "never state a number that is not in this file" in md.lower()
    assert f"{BUNDLE['meta']['margin']:.2f}" in md


def test_skill_lists_caps_and_geo_test_channels_for_round_two():
    md = render_engine_bundle(BUNDLE)
    r2 = BUNDLE["rounds"][1]
    for ch in r2["geo_test_channels"]:
        assert ch in md
    assert "20%" in md or "10%" in md


def test_skill_does_not_hand_agents_unidentified_saturation_figures():
    md = render_engine_bundle(BUNDLE)
    assert "Saturation spend" not in md
    assert "not reliably identified" in md


def test_skill_caveats_the_overcredit_ratio_and_states_paid_bias():
    md = render_engine_bundle(BUNDLE)
    assert "can be wrong for individual channels" in md
    assert "over-credited about" in md
