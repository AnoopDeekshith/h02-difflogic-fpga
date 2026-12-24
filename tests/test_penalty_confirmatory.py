"""Pair-matching and outcome-label checks for scripts/summarize_penalty_confirmatory.py."""
import copy

from scripts.summarize_penalty_confirmatory import EPOCHS, check_pair, outcome
from scripts.summarize_penalty_discovery import SHORT, point
from tests.test_penalty_summary import run as base_run


def run(correct, toggles, seed=2, method="batch_mean", lam=0.1):
    r = base_run(correct, toggles, lam=lam, method=method, epochs=EPOCHS)
    r["config"].update(run_role="confirmatory", seed=seed, control_run_id=f"mnist-s{seed}-ctrl-l0")
    r["row"].update(run_id=f"mnist-s{seed}-{SHORT[method]}-l{lam:g}" if method in SHORT else "",
                    seed=seed, epochs=EPOCHS, baseline_run_id=f"mnist-s{seed}-ctrl-l0")
    return r


def control(seed=2):
    c = run(9700, 1000, seed=seed, method="unregularized", lam=0)
    c["row"].update(run_id=f"mnist-s{seed}-ctrl-l0", baseline_run_id="")
    c["config"].update(control_run_id="")
    for e in c["history"]:
        e["lambda_epoch"] = 0
    return c


def test_matched_pair_has_no_problems():
    assert check_pair(run(9650, 700), control(), "mnist", 2, "batch_mean", 0.1) == []


def test_detects_pair_mismatches():
    cases = {
        "other seed's control": lambda r, c: c["row"].update(run_id="mnist-s3-ctrl-l0"),
        "control not lambda 0": lambda r, c: c["config"].update({"lambda": 0.1}),
        "control method": lambda r, c: c["config"].update(method="batch_mean"),
        "candidate seed": lambda r, c: r["config"].update(seed=3),
        "candidate role": lambda r, c: r["config"].update(run_role="discovery"),
        "init differs": lambda r, c: r["row"].update(init_hash="z"),
        "order differs": lambda r, c: r["history"][5].update(order_id="z"),
        "control incomplete": lambda r, c: c.update(status="failed"),
        "test opened": lambda r, c: r["metrics"].update(test_evaluated=True),
        "wrong lambda": lambda r, c: r["config"].update({"lambda": 0.03}),
        "run_id": lambda r, c: r["row"].update(run_id="mnist-s2-A-l0.3"),
    }
    for name, mutate in cases.items():
        r, c = copy.deepcopy(run(9650, 700)), copy.deepcopy(control())
        mutate(r, c)
        assert check_pair(r, c, "mnist", 2, "batch_mean", 0.1), name


def test_gradual_warmup_checked():
    c = control()
    r = copy.deepcopy(c)
    r["config"].update(method="gradual_batch_mean", run_role="confirmatory",
                       control_run_id="mnist-s2-ctrl-l0", **{"lambda": 0.3})
    r["row"].update(run_id="mnist-s2-C-l0.3", baseline_run_id="mnist-s2-ctrl-l0")
    assert check_pair(r, c, "mnist", 2, "gradual_batch_mean", 0.3) == []
    r["history"][11]["hard_total_toggles"] += 1
    assert check_pair(r, c, "mnist", 2, "gradual_batch_mean", 0.3)


def pts(*specs):
    c = control()
    return [point(run(k, t), c, 0.1) for k, t in specs]


def test_outcome_labels():
    assert outcome(pts((9650, 700), (9690, 800))) == "reduced activity, all seeds within accuracy budget"
    assert outcome(pts((9710, 700), (9705, 800))) == "reduced activity, improved accuracy on every seed"
    assert outcome(pts((9650, 700), (9599, 800))).startswith("reduced activity, budget failed")
    assert outcome(pts((9650, 1100), (9690, 1200))) == "activity increases"
    assert outcome(pts((9650, 700), (9690, 1200))) == "inconsistent activity change across seeds"
