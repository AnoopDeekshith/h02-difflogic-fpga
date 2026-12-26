"""Population, pairing and boundary guards for accepted A/B/C aggregation."""
import copy

import pytest

from scripts.combine_confirmation_analysis import AB, C, combine, load, merge_models, paired_point


def inputs():
    # Small tracked metadata, no gitignored models, training or test data.
    return (load(AB / "diagnostics.json"), load(C / "model_checks.json"), load(C / "summary.json"))


def test_exact_population_deduplicated_controls_and_all_failed_seeds_retained():
    data = combine(*inputs())
    assert len(data["runs"]) == 32 and len(data["pairs"]) == 24 and len(data["groups"]) == 6
    assert sum(r["method"] == "unregularized" for r in data["runs"]) == 8
    assert {(p["dataset"], p["method"], p["seed"]) for p in data["pairs"] if not p["within_1pp"]} == {
        ("mnist", "direct", 2), ("fashion", "batch_mean", 1), ("fashion", "direct", 1)}
    c = next(g for g in data["groups"] if g["dataset"] == "fashion" and g["method"] == "gradual_batch_mean")
    assert c["accuracy_loss_pp"]["mean"] == pytest.approx(-0.15)
    assert c["seeds_within_1pp"] == 4


def test_integer_accuracy_budget_at_boundary():
    ab, _, _ = inputs()
    control = copy.deepcopy(next(r for r in ab["runs"] if r["run_id"] == "mnist-s1-ctrl-l0"))
    candidate = copy.deepcopy(next(r for r in ab["runs"] if r["run_id"] == "mnist-s1-A-l0.1"))
    control["correct"] = 9700
    candidate["correct"] = 9600
    p = paired_point(candidate, control, 0.1)
    assert p["accuracy_loss_pp"] == 1.0 and p["within_1pp"]
    candidate["correct"] = 9599
    p = paired_point(candidate, control, 0.1)
    assert p["accuracy_loss_pp"] == 1.01 and not p["within_1pp"]


@pytest.mark.parametrize("case", ["control conflict", "missing C seed", "duplicate candidate", "discovery seed",
                                   "bad denominator", "bad histogram", "bad constants"])
def test_invalid_model_merge_rejected(case):
    ab, c, _ = inputs()
    a, b = copy.deepcopy(ab["runs"]), copy.deepcopy(c["models"])
    if case == "control conflict": b[0]["soft_hard_gap_pp"] += 1
    if case == "missing C seed": b = [r for r in b if r["run_id"] != "fashion-s4-C-l0.3"]
    if case == "duplicate candidate": a.append(copy.deepcopy(a[1]))
    if case == "discovery seed": a[0]["seed"] = 0
    if case == "bad denominator": a[0]["layers"][0]["opportunities"] -= 1
    if case == "bad histogram": a[0]["layers"][0]["rule_counts"][0] += 1
    if case == "bad constants": a[0]["layers"][0]["observed_constant_gates"] = 0
    with pytest.raises(ValueError):
        merge_models(a, b)


@pytest.mark.parametrize("case", ["paired inputs", "stale point", "wrong coefficient", "stale mean",
                                   "duplicate seed", "wrong partition", "pending"])
def test_bad_pair_or_summary_rejected(case):
    ab, c, summary = copy.deepcopy(inputs())
    method = summary["datasets"]["mnist"]["methods"]["gradual_batch_mean"]
    if case == "paired inputs":
        next(r for r in c["models"] if r["run_id"] == "mnist-s1-C-l0.3")["input_sha256"]["x_validation_bits.npy"] = "wrong"
    if case == "stale point": method["points"][0]["correct"] -= 1
    if case == "wrong coefficient": method["lambda"] = 1.0
    if case == "stale mean": method["accuracy_loss_pp"]["mean"] += 1
    if case == "duplicate seed": method["points"][3]["seed"] = 1
    if case == "wrong partition": summary["partition"] = "test"
    if case == "pending": summary["pending"] = ["unfinished"]
    with pytest.raises(ValueError):
        combine(ab, c, summary)


def test_combining_does_not_mutate_accepted_inputs():
    args = inputs()
    before = copy.deepcopy(args)
    combine(*args)
    assert args == before
