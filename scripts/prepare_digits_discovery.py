"""Freeze the complete Digits seed-0 grid before launching any penalty runs."""
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import digest  # noqa: E402
from scripts.run_digits_penalty_training import FROZEN, SOURCES, validate_config  # noqa: E402
from scripts.run_penalty_training import SCHEDULES, now  # noqa: E402

GRID = (0.01, 0.03, 0.1, 0.3)
METHODS = dict(A="batch_mean", B="direct", C="gradual_batch_mean")
RESULT = ROOT / "results/research_dec28/02_penalty_sweeps/digits_v1"
PLAN = RESULT / "sweep_plan_v1.json"
RAW = ROOT / "runs/research_dec28/02_penalty_sweeps/digits_v1"
BASELINE = ROOT / "runs/research_dec28/01_benchmarks/digits_baseline/digits-s0-baseline01"
ACCEPTANCE = ROOT / "results/research_dec28/01_benchmarks/digits_baseline/review_acceptance.json"


def strict_config(config):
    """Also reject equal values of alternate types in future frozen configs."""
    validate_config(config)
    for key, value in FROZEN.items():
        if type(config[key]) is not type(value):
            raise ValueError(f"Frozen type differs: {key}")
        if isinstance(value, list) and any(type(a) is not type(b) for a, b in zip(config[key], value)):
            raise ValueError(f"Frozen element type differs: {key}")


def main():
    if PLAN.exists() or RAW.exists():
        raise ValueError("Discovery already frozen or launched; never overwrite it")
    acceptance = json.loads(ACCEPTANCE.read_text())
    if acceptance["status"] != "VERIFIED":
        raise ValueError("Baseline acceptance required")
    for name, h in acceptance["protected_code_config_results_sha256"].items():
        if digest(ROOT / name) != h:
            raise ValueError(f"Accepted evidence changed: {name}")
    control = json.loads((BASELINE / "config.json").read_text())
    if json.loads((BASELINE / "status.json").read_text())["status"] != "complete":
        raise ValueError("Control is incomplete")
    entries = []
    for short, method in METHODS.items():
        for coefficient in GRID:
            c = copy.deepcopy(control)
            c.update(run_role="discovery", method=method, schedule=SCHEDULES[method],
                     control_run_id=BASELINE.name, **{"lambda": coefficient})
            strict_config(c)
            rid = f"digits-s0-{short}-l{coefficient:g}"
            path = ROOT / f"configs/research_dec28/digits_v1/discovery/{rid}.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x") as f:
                f.write(json.dumps(c, indent=2) + "\n")
            entries.append(dict(run_id=rid, method=method, coefficient=coefficient,
                                config=str(path.relative_to(ROOT)), config_sha256=digest(path)))
    plan = dict(protocol_id=control["protocol_id"], scope="Dec28 Step2.5 Digits discovery only",
                frozen_at=now(), grid=list(GRID), methods=METHODS, seed=0, epochs=60,
                baseline_run_id=BASELINE.name, baseline_folder=str(BASELINE.relative_to(ROOT)),
                output_root=str(RAW.relative_to(ROOT)), runs=entries,
                source_sha256={name: digest(ROOT / name) for name in SOURCES},
                preparation_source_sha256=digest(Path(__file__)),
                control_files_sha256={p.name: digest(p) for p in BASELINE.iterdir() if p.is_file()},
                baseline_acceptance_sha256=digest(ACCEPTANCE),
                selection_rule="Per method: lowest hard total toggles with <=1.0pp loss vs seed0 control; ties: higher correct count, then smaller coefficient. If none qualifies retain control. Discovery is not final hardware selection.",
                conditional_extension="If coefficient0.01 fails the 1pp rule, run0.003 and0.001 for that method only before final discovery selection. No lambda1.0 stress test in this scope.",
                extension_grid=[0.003, 0.001], descriptive_thresholds_pp=[0.5, 0.0],
                confirmation_seeds=[1, 2, 3, 4], max_workers=4,
                limits="Validation only; reserved historically exposed; no reserved inference or official test access. All outcomes retained. Existing controls are reproducibility checks, not extra independent seeds. No RTL/power/energy/novelty result.")
    RESULT.mkdir(parents=True, exist_ok=True)
    with PLAN.open("x") as f:
        f.write(json.dumps(plan, indent=2) + "\n")
    print(json.dumps(dict(plan=str(PLAN.relative_to(ROOT)), sha256=digest(PLAN), runs=len(entries))))


if __name__ == "__main__":
    main()
