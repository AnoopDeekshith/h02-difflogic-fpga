"""Write Dec-28 Step 2 run configs and the frozen sweep plan (no training).

Creates configs/research_dec28/penalty_v1/<run_id>.json for:
  * equivalence: lambda-0 one-epoch runs checked against the verified pilots;
  * discovery (seed 0): 3 methods x grid, sharing the verified seed-0 baselines;
  * confirmatory controls (seeds 1-4, lambda 0). Confirmatory candidates are
    added only after discovery selection, with --candidates.
Refuses to overwrite an existing config with different content.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_penalty_training import FROZEN, PROTOCOL, SCHEDULES, validate_config

OUT = ROOT / "configs/research_dec28/penalty_v1"
GRID = [0.01, 0.03, 0.1, 0.3]
METHODS = ["batch_mean", "direct", "gradual_batch_mean"]
SHORT = {"unregularized": "ctrl", "batch_mean": "A", "direct": "B", "gradual_batch_mean": "C"}
DATASETS = {"mnist": "MNIST-official-training-only", "fashion": "Fashion-MNIST-official-training-only"}
CONTROLS_S0 = {"mnist": "mnist-s0-baseline01", "fashion": "fashion-s0-baseline01"}


def run_id(ds, seed, method, lam, role):
    tag = "equiv" if role == "equivalence" else SHORT[method]
    return f"{ds}-s{seed}-{tag}-l{lam:g}"


def config(ds, seed, method, lam, role, control):
    c = dict(protocol_id=PROTOCOL, run_role=role, dataset=DATASETS[ds], **FROZEN,
             method=method, schedule=SCHEDULES[method], **{"lambda": lam},
             epochs=1 if role == "equivalence" else 60, seed=seed,
             checkpoint_rule="final epoch; no early stopping or test selection",
             control_run_id=control)
    validate_config(c)
    return c


def write(c, rid):
    path = OUT / f"{rid}.json"
    text = json.dumps(c, indent=2) + "\n"
    if path.exists() and path.read_text() != text:
        raise SystemExit(f"Refusing to change existing config {path}")
    path.write_text(text)
    return str(path.relative_to(ROOT))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--candidates", help="JSON {dataset: {method: lambda}} chosen on discovery")
    args = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    runs = []
    if args.candidates:
        chosen = json.loads(Path(args.candidates).read_text())
        for ds, per_method in chosen.items():
            for method, lam in per_method.items():
                for seed in (1, 2, 3, 4):
                    rid = run_id(ds, seed, method, lam, "confirmatory")
                    runs.append(dict(run_id=rid, config=write(config(ds, seed, method, lam, "confirmatory",
                                     f"{ds}-s{seed}-ctrl-l0"), rid)))
        print(json.dumps(runs, indent=2))
        return
    for ds in DATASETS:
        rid = run_id(ds, 0, "unregularized", 0, "equivalence")
        runs.append(dict(run_id=rid, role="equivalence",
                         config=write(config(ds, 0, "unregularized", 0, "equivalence", ""), rid)))
        for method in METHODS:
            for lam in GRID:
                rid = run_id(ds, 0, method, lam, "discovery")
                runs.append(dict(run_id=rid, role="discovery",
                                 config=write(config(ds, 0, method, lam, "discovery", CONTROLS_S0[ds]), rid)))
        for seed in (1, 2, 3, 4):
            rid = run_id(ds, seed, "unregularized", 0, "confirmatory")
            runs.append(dict(run_id=rid, role="confirmatory-control",
                             config=write(config(ds, seed, "unregularized", 0, "confirmatory", ""), rid)))
    plan = dict(protocol_id=PROTOCOL, grid=GRID, methods=METHODS, discovery_seed=0,
                confirmatory_seeds=[1, 2, 3, 4], seed0_controls=CONTROLS_S0,
                seed0_control_reuse_condition="equivalence runs must reproduce the verified one-epoch "
                "pilots bit for bit (model and optimizer state, scores, history); otherwise retrain controls",
                gradual_schedule="E=60: epochs 1-12 lambda 0; 13-36 lambda_max*(e-12)/24; 37-60 lambda_max",
                selection_rule="per dataset and method, on validation: lowest hard toggle rate with "
                "accuracy loss <= 1.0 pp vs the matched control; ties -> higher hard accuracy, then smaller lambda. "
                "If none qualifies the control stays the accepted reference.",
                conditional_extension="if even lambda 0.01 exceeds 1 pp for a method, add 0.003 and 0.001 for "
                "that method/dataset (plan 2.5.2); 1.0 only as a labelled stress test",
                descriptive_thresholds_pp=[0.5, 0.0], runs=runs)
    path = ROOT / "results/research_dec28/02_penalty_sweeps/sweep_plan_v1.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(plan, indent=2) + "\n"
    if path.exists() and path.read_text() != text:
        raise SystemExit(f"Refusing to change frozen plan {path}")
    path.write_text(text)
    print(f"{len(runs)} configs; plan {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
