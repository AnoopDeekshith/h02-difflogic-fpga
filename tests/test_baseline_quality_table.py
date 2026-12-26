"""Guard cohort composition and scientific aggregation; no raw-run dependency."""
import copy
import math

import pytest

from scripts.build_baseline_quality_table import (
    METRICS, expected_runs, select_rows, summarize,
)


def registry_rows():
    return [dict(run_id=run, dataset=dataset, seed=str(seed), status="complete",
                 run_role="confirmatory" if seed and dataset != "Digits-sklearn-bundled" else "baseline",
                 method="unregularized", **{"lambda": "0"}, epochs="60",
                 eval_partition="validation")
            for run, (dataset, seed) in expected_runs().items()]


def records():
    return [dict(seed=seed, split_id="same-split", eval_order_id="same-order",
                 architecture="4x1000", encoding="thermometer", eval_n=270,
                 **{key: value for key in METRICS})
            for seed, value in enumerate([1., 2., 4., 5.], 1)]


def test_cohorts_are_fifteen_unique_controls_not_repeated_per_method():
    rows = registry_rows()
    # Pilot, historical duplicate, candidate, failure are not extra controls.
    rows += [dict(run_id=name) for name in ("digits-s0-pilot01", "historical-control",
                                          "digits-s1-A-l0.3", "mnist-s0-download-attempt01")]
    assert len(select_rows(rows)) == 15


@pytest.mark.parametrize("damage", ["missing", "duplicate", "penalty", "test", "short", "failed", "wrong-dataset"])
def test_do_not_silently_promote_or_drop_a_control(damage):
    rows = registry_rows()
    if damage == "missing":
        rows.pop()
    elif damage == "duplicate":
        rows.append(copy.deepcopy(rows[0]))
    else:
        key, value = {"penalty": ("lambda", "0.3"), "test": ("eval_partition", "test"),
                      "short": ("epochs", "1"), "failed": ("status", "failed"),
                      "wrong-dataset": ("dataset", "Fashion-MNIST")}[damage]
        rows[0][key] = value
    with pytest.raises(ValueError):
        select_rows(rows)


def test_sample_sd_and_discovery_exclusion():
    cohort = records()
    summary = summarize(cohort, [1, 2, 3, 4])
    # [1,2,4,5]: mean3, sum of squared deviations10; sample variance10/3.
    assert summary["hard_accuracy_pct"]["mean"] == 3
    assert summary["hard_accuracy_pct"]["sd"] == pytest.approx(math.sqrt(10 / 3))
    discovery = copy.deepcopy(cohort[0])
    discovery.update(seed=0, hard_accuracy_pct=99)
    with pytest.raises(ValueError, match="cohort"):
        summarize([discovery] + cohort, [1, 2, 3, 4])
    assert summarize([discovery], [0])["hard_accuracy_pct"]["sd"] is None


@pytest.mark.parametrize("key", ["split_id", "eval_order_id", "architecture", "encoding", "eval_n"])
def test_reject_unmatched_cohorts(key):
    cohort = records()
    cohort[-1][key] = "different"
    with pytest.raises(ValueError, match="mixed cohort"):
        summarize(cohort, [1, 2, 3, 4])


def test_negative_discretization_gaps_are_preserved():
    cohort = records()
    for record, gap in zip(cohort, [-1., -2., 0., 1.]):
        record["soft_hard_gap_pp"] = gap
    assert summarize(cohort, [1, 2, 3, 4])["soft_hard_gap_pp"]["mean"] == -0.5
