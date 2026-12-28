"""Run the frozen CIFAR-10 validation comparison and verify matched pairs."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import digest
from scripts import run_cifar10 as runs
from scripts import summarize_penalty_confirmatory as confirm
from scripts import summarize_penalty_discovery as discover

PROTOCOL = runs.trainer.CIFAR_PROTOCOL
EPOCHS = runs.trainer.CIFAR_EPOCHS
OUT = runs.OUT
CONTROL = runs.CONTROL
PLAN = OUT / "plan.json"
DISCOVERY = OUT / "discovery.json"
CONFIRMATION = OUT / "confirmation.json"


def freeze_plan():
    sources = runs.trainer.SOURCES + ("dlgn/cifar10.py", "dlgn/cifar_cpu.cpp", "dlgn/cifar_cpu.py",
                                    "scripts/run_cifar10.py", "scripts/compare_cifar10.py",
                                    "scripts/summarize_penalty_discovery.py",
                                    "scripts/summarize_penalty_confirmatory.py")
    plan = dict(protocol_id=PROTOCOL, partition="validation", official_test_accessed=False,
                discovery_seed=0, grid=runs.GRID, methods=runs.METHODS,
                confirmatory_seeds=runs.SEEDS, control=runs.config(0, CONTROL, 0),
                baseline_gate="hard >=40%, absolute soft-hard gap <=5 pp, nonzero activity",
                selection="within 1 pp, then fewest toggles, most correct, smallest lambda",
                source_hashes={s: digest(ROOT / s) for s in sources})
    runs.save_once(PLAN, plan)
    for seed in (0, *runs.SEEDS):
        runs.save_once(runs.CONFIGS / f"{runs.run_id(seed, CONTROL, 0)}.json",
                       runs.config(seed, CONTROL, 0))
    for method in runs.METHODS:
        for lam in runs.GRID:
            rid = runs.run_id(0, method, lam)
            runs.save_once(runs.CONFIGS / f"{rid}.json", runs.config(0, method, lam))


def model(seed, method, lam, train):
    rid = runs.run_id(seed, method, lam)
    run = runs.launch(seed, method, lam) if train else runs.checked(rid)
    if run["config"] != runs.config(seed, method, lam) or run["row"]["run_id"] != rid:
        raise ValueError(f"Incorrect configuration for {rid}")
    return run


def validate_control(control):
    m = control["metrics"]
    if m["hard_accuracy_pct"] < 40 or abs(m["soft_accuracy_pct"] - m["hard_accuracy_pct"]) > 5:
        raise ValueError("Check baseline quality before proceeding (hard <40% or gap >5 pp)")
    if m["hard_total_toggles"] <= 0:
        raise ValueError("Control has no transitions")


def compare(run, control, method, lam, seed):
    rid = runs.run_id(seed, method, lam)
    cid = runs.run_id(seed, CONTROL, 0)
    if seed:
        errors = confirm.check_pair(run, control, "cifar10", seed, method, lam, epochs=EPOCHS)
    else:
        errors = discover.check_discovery(run, control, method, lam, cid, EPOCHS)
    if digest(run["dir"] / "dataset.json") != digest(control["dir"] / "dataset.json"):
        errors.append("dataset mismatch")
    if errors:
        raise ValueError(f"{rid}: {errors}")
    point = discover.point(run, control, lam)
    point.update(seed=seed, control_run_id=cid, control_correct=control["metrics"]["correct"],
                 control_hard_total_toggles=control["metrics"]["hard_total_toggles"],
                 manifest_sha256=digest(run["dir"] / "manifest.json"),
                 control_manifest_sha256=digest(control["dir"] / "manifest.json"))
    print(f"{rid}: loss {point['accuracy_loss_pp']:.2f} pp, "
          f"reduction {point['switching_reduction_pct']:.3f}%", flush=True)
    return point


def discovery(train):
    control = model(0, CONTROL, 0, train)
    validate_control(control)
    results = dict(protocol_id=PROTOCOL, plan_sha256=digest(PLAN),
                   control=control["metrics"], points={}, selected={})
    for method in runs.METHODS:
        points = []
        for lam in runs.GRID:
            candidate = model(0, method, lam, train)
            points.append(compare(candidate, control, method, lam, 0))
        results["points"][method] = points
        chosen = discover.select(points)
        results["selected"][method] = chosen["lambda"] if chosen else None
    runs.save_once(DISCOVERY, results)
    return results["selected"]


def confirmation(selected, train):
    results = dict(protocol_id=PROTOCOL, discovery_sha256=digest(DISCOVERY), methods={})
    groups = {m: [] for m, lam in selected.items() if lam is not None}
    for seed in runs.SEEDS:
        for method in groups:
            lam = selected[method]
            rid = runs.run_id(seed, method, lam)
            runs.save_once(runs.CONFIGS / f"{rid}.json", runs.config(seed, method, lam))
    for seed in runs.SEEDS:
        control = model(seed, CONTROL, 0, train)
        validate_control(control)
        for method in groups:
            lam = selected[method]
            run = model(seed, method, lam, train)
            groups[method].append(compare(run, control, method, lam, seed))
    for method, points in groups.items():
        results["methods"][method] = dict(
            **{"lambda": selected[method]}, n=len(points), points=points,
            accuracy_loss_pp=confirm.describe([p["accuracy_loss_pp"] for p in points]),
            switching_reduction_pct=confirm.describe([p["switching_reduction_pct"] for p in points]),
            seeds_within_1pp=sum(p["within_1pp"] for p in points),
            all_reductions_positive=all(p["switching_reduction_pct"] > 0 for p in points),
            outcome=confirm.outcome(points))
    runs.save_once(CONFIRMATION, results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("plan", "discovery", "confirmation", "all", "verify"))
    stage = parser.parse_args().stage
    freeze_plan()
    if stage == "plan":
        return
    selected = discovery(stage in ("all", "discovery"))
    if stage != "discovery":
        confirmation(selected, stage in ("confirmation", "all"))


if __name__ == "__main__":
    main()
