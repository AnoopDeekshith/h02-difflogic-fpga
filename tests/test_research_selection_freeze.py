"""Selection policy on synthetic counts; never load actual datasets/models."""
import copy

import pytest

from scripts.freeze_research_selection import DATASETS, METHODS, POLICY, check_accepted_counts, decisions, write_freeze


def points():
    rows = []
    for ds in DATASETS:
        for method in METHODS:
            for seed in [1, 2, 3, 4]:
                loss = 1 if method == "gradual_batch_mean" else (5 if ds == "mnist" else 15)
                rows.append(dict(dataset=ds, method=method, seed=seed, coefficient=0.3,
                                 run_id=f"{ds}/{method}/{seed}", control_run_id=f"{ds}/control/{seed}",
                                 eval_n=1000, correct=900-loss, control_correct=900,
                                 toggles=90000 if method == "gradual_batch_mean" else 70000,
                                 control_toggles=100000))
    return rows


def test_global_and_dataset_winners_are_distinct_whole_cohorts():
    result = decisions(points())
    assert result["global_method"] == "gradual_batch_mean"
    assert result["dataset_winners"] == {"mnist": "batch_mean", "fashion": "gradual_batch_mean", "digits": "gradual_batch_mean"}
    assert result["selected_methods"]["mnist"] == ["gradual_batch_mean", "batch_mean"]
    assert len(result["groups"]) == 9
    assert POLICY["hardware_seed"] == 1


def test_one_failed_seed_cannot_hide_behind_passing_mean():
    rows = points()
    subset = [p for p in rows if p["dataset"] == "fashion" and p["method"] == "gradual_batch_mean"]
    subset[0]["correct"] = 889  # 1.1pp failure; group mean remains <1pp.
    result = decisions(rows)
    group = next(g for g in result["groups"] if g["dataset"] == "fashion" and g["method"] == "gradual_batch_mean")
    assert group["accuracy_loss_pp"]["mean"] < 1
    assert group["failed_seeds"] == [1] and not group["eligible"]
    assert result["global_method"] is None
    assert result["dataset_winners"]["fashion"] is None


def test_exact_digits_budget_allows_two_lost_but_rejects_three():
    rows = points()
    for p in rows:
        if p["dataset"] == "digits":
            p.update(eval_n=270, control_correct=248, correct=246)
    assert all(g["eligible"] for g in decisions(rows)["groups"] if g["dataset"] == "digits")
    next(p for p in rows if p["dataset"] == "digits" and p["method"] == "batch_mean")["correct"] = 245
    group = next(g for g in decisions(rows)["groups"] if g["dataset"] == "digits" and g["method"] == "batch_mean")
    assert group["failed_seeds"] == [1]


@pytest.mark.parametrize("toggles", [100000, 100001])
def test_nonpositive_reduction_is_ineligible(toggles):
    rows = points()
    rows[-1]["toggles"] = toggles
    group = decisions(rows)["groups"][-1]
    assert not group["eligible"] and group["failed_seeds"] == [4]


def test_accuracy_gains_and_failed_outcomes_are_retained():
    rows = points()
    rows[-1]["correct"] = 902
    result = decisions(rows)
    assert sum(len(g["points"]) for g in result["groups"]) == 36
    assert result["groups"][-1]["points"][-1]["accuracy_loss_pp"] == -0.2
    assert any(not g["eligible"] for g in result["groups"])


@pytest.mark.parametrize("damage", ["drop", "duplicate", "seed0", "retune", "mixed-n", "zero-control", "float-count", "nan-coefficient"])
def test_invalid_cohorts_fail_closed(damage):
    rows = points()
    if damage == "drop":
        rows.pop()
    elif damage == "duplicate":
        rows.append(copy.deepcopy(rows[0]))
    else:
        key, value = {"seed0": ("seed", 0), "retune": ("coefficient", 1.),
                      "mixed-n": ("eval_n", 999), "zero-control": ("control_toggles", 0),
                      "float-count": ("correct", 899.), "nan-coefficient": ("coefficient", float("nan"))}[damage]
        rows[-1][key] = value
    with pytest.raises(ValueError):
        decisions(rows)


def test_identical_reduction_tie_prefers_lower_loss_then_stable_method_order():
    rows = points()
    for p in rows:
        p["toggles"] = 80000
        p["correct"] = 899 if p["method"] == "direct" else 895
    assert decisions(rows)["global_method"] == "direct"
    for p in rows:
        p["correct"] = 899
    assert decisions(rows)["global_method"] == "batch_mean"


def test_selection_file_cannot_be_overwritten(tmp_path):
    path = tmp_path / "selection.json"
    write_freeze(path, {"frozen": True})
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        write_freeze(path, {"frozen": False})
    assert path.read_bytes() == original


@pytest.mark.parametrize("with_count", [True, False])
def test_both_accepted_soft_reference_formats_are_checked(with_count):
    raw = dict(correct=248, soft_correct=247, eval_n=270, hard_total_toggles=379602,
               soft_accuracy_pct=100*247/270)
    summary = {k: v for k, v in raw.items() if k != ("soft_accuracy_pct" if with_count else "soft_correct")}
    check_accepted_counts(raw, raw, summary)
    damaged = dict(summary)
    if with_count:
        damaged["soft_correct"] -= 1
    else:
        damaged["soft_accuracy_pct"] -= 100/270
    with pytest.raises(ValueError, match="Accepted soft"):
        check_accepted_counts(raw, raw, damaged)


def test_missing_soft_reference_or_changed_final_count_is_not_silently_ignored():
    raw = dict(correct=248, soft_correct=247, eval_n=270, hard_total_toggles=379602,
               soft_accuracy_pct=100*247/270)
    summary = {k: v for k, v in raw.items() if not k.startswith("soft_")}
    with pytest.raises(ValueError, match="Missing accepted soft"):
        check_accepted_counts(raw, raw, summary)
    with pytest.raises(ValueError, match="Raw/final soft"):
        check_accepted_counts(raw, dict(raw, soft_correct=246), raw)
