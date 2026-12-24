"""Summarize recorded MNIST/Fashion-MNIST baselines, never promote smokes.

Execution records do not replace independent scientific acceptance. The
different datasets have different samples/classes and their own splits.
"""
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATASETS = {"MNIST": "dec28:1.1", "Fashion-MNIST": "dec28:1.2"}
FIELDS = ("dataset", "run_id", "status", "split_id", "architecture_id", "seed",
          "epochs", "eval_n", "soft_accuracy_pct", "hard_accuracy_pct",
          "hard_toggle_rate", "hard_total_toggles", "toggles_per_pair", "num_gates",
          "runtime_s", "eval_order_id", "artifact_path")


def generate(folder):
    folder = Path(folder)
    rows = list(csv.DictReader((folder / "run_registry.csv").open()))
    comparisons, fashion = [], []
    for dataset, step in DATASETS.items():
        runs = [r for r in rows if r["dataset"] == dataset and r["step_id"] == step]
        complete = [r for r in runs if r["status"] == "complete"
                    and r.get("run_role") == "baseline" and r.get("epochs") == "60"]
        if complete:
            comparisons.extend({k: r.get(k) or None for k in FIELDS} for r in complete)
        else:
            state = ("RUNNING" if any(r["status"] == "running" for r in runs) else
                     "PILOT_ONLY" if any(r["status"] == "complete" and r.get("run_role") == "smoke" for r in runs) else
                     "BLOCKED" if runs and all(r["status"] == "blocked" for r in runs) else "PENDING")
            comparisons.append(dict.fromkeys(FIELDS) | {"dataset": dataset, "status": state})
        if dataset == "Fashion-MNIST":
            fashion = runs
    target = folder / "01_benchmarks/fashion_mnist_baseline"
    target.mkdir(parents=True, exist_ok=True)
    summary = dict(step="dec28:1.2", runs=fashion,
                   baseline_completed=any(r["dataset"] == "Fashion-MNIST" and r["status"] == "complete" for r in comparisons),
                   acceptance="Execution record only; independent review/evidence establishes scientific acceptance.",
                   official_test_evaluation="Not supported by the train-only runner")
    (target / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (folder / "baseline_comparison.json").write_text(json.dumps(comparisons, indent=2) + "\n")
    with (folder / "baseline_comparison.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader(); writer.writerows(comparisons)
    lines = ["# Recorded discovery baselines", "",
             "Generated from `run_registry.csv` by `scripts/summarize_benchmark_baselines.py`.", "",
             "| Dataset | Run | Architecture | Soft val (%) | Hard val (%) | Toggles/gate/pair | Total toggles | Runtime (s) | Status |",
             "|---|---|---|---:|---:|---:|---:|---:|---|"]
    keys = ("dataset", "run_id", "architecture_id", "soft_accuracy_pct", "hard_accuracy_pct",
            "hard_toggle_rate", "hard_total_toggles", "runtime_s", "status")
    lines.extend("| " + " | ".join(str(r[k]) if r[k] is not None else "—" for k in keys) + " |" for r in comparisons)
    lines += ["", "Missing metrics are unavailable, never zero. Completed smoke runs are excluded from baseline metrics.",
              "Baseline rows require explicit role=baseline and 60 epochs; completion does not imply independent acceptance.",
              "Different datasets use different examples/classes and dataset-specific split/order identities (full IDs are in the CSV/JSON).",
              "Their accuracy/activity differences are descriptive, not paired method effects or proof that one dataset is intrinsically harder.",
              "Logical gate transitions exclude encoder, readout, mapped routing, glitches and clocking; no power/energy comparison is established.", ""]
    (folder / "baseline_comparison.md").write_text("\n".join(lines))
    return summary, comparisons


if __name__ == "__main__":
    generate(ROOT / "results/research_dec28")
