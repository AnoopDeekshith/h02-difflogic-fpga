"""Step 1.5: consolidate accepted controls without inference or training.

This is an audit/aggregation of saved metadata, not a new correctness oracle.
Prior reviews establish model correctness; this derived table needs its own review.
"""
import argparse
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = "results/research_dec28"
SPECS = {
    "MNIST": dict(prefix="mnist", depth=6, width=8000, bits=784, train=50000,
                  val=10000, split="304f5841af63455ab01e3fca2b3984344777438dae168fee95e6a6221d7e6fdd",
                  context=f"{RESULTS}/01_benchmarks/mnist_baseline/benchmark_context.md",
                  reference="Petersen2022 MNIST small: 97.69% +/-0.11% in published test context; architecture/tau match only; encoding, split, budget, connectivity and reporting differ"),
    "Fashion-MNIST": dict(prefix="fashion", depth=6, width=8000, bits=784, train=50000,
                         val=10000, split="f8fbcef248f70411317304b97bb6121cda8dc915115c5d9f610e9c85ada02721",
                         context=f"{RESULTS}/01_benchmarks/fashion_mnist_baseline/benchmark_context.md",
                         reference="Matched local MNIST transfer; no matched published numerical Fashion reference established"),
    "Digits-sklearn-bundled": dict(prefix="digits", depth=4, width=1000, bits=192,
                                  train=1077, val=270,
                                  split="32cda77fef5b43f60b516578467380c704249082c8619a4948f17f6faed3a38a",
                                  context="docs/steps/dec28-1.4-digits-anchor-baselines.md",
                                  reference="Historical corrected-protocol controls reproduced exactly; not additional independent seeds"),
}
REVIEW_PATHS = [
    "docs/reviews/dec28-1.1-realdata-review.md",
    "docs/steps/dec28-1.2-fashion-mnist-baseline.md",
    "docs/reviews/dec28-1.2-independent-review.md",
    "docs/reviews/dec28-1.2-debug-review.md",
    "docs/reviews/dec28-2-independent-reviews.md",
    "docs/reviews/dec28-3.2-ab-diagnostics-external-review.md",
    "docs/reviews/dec28-3.2-three-method-analysis-external-review.md",
    "docs/reviews/dec28-1.4-digits-baselines-external-review.md",
    f"{RESULTS}/01_benchmarks/digits_baseline/review_acceptance.json",
    f"{RESULTS}/limitations.md",
]
METRICS = ("soft_accuracy_pct", "hard_accuracy_pct", "soft_hard_gap_pp",
           "hard_toggle_rate", "hard_total_toggles", "toggles_per_pair", "runtime_s")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(actual, expected, name):
    require(math.isfinite(float(actual)) and
            math.isclose(float(actual), expected, rel_tol=1e-10, abs_tol=1e-10), name)


def expected_runs():
    return {f"{s['prefix']}-s{seed}-" +
            ("baseline01" if seed == 0 or s['prefix'] == "digits" else "ctrl-l0"):
            (dataset, seed) for dataset, s in SPECS.items() for seed in range(5)}


def select_rows(rows):
    expected = expected_runs()
    selected = {}
    for row in rows:
        run_id = row["run_id"]
        if run_id not in expected:
            continue
        require(run_id not in selected, f"duplicate control: {run_id}")
        dataset, seed = expected[run_id]
        require(row["dataset"] == dataset and int(row["seed"]) == seed,
                f"identity: {run_id}")
        role = "confirmatory" if seed and dataset != "Digits-sklearn-bundled" else "baseline"
        require(row["status"] == "complete" and row["run_role"] == role and
                row["method"] == "unregularized" and float(row["lambda"]) == 0 and
                int(row["epochs"]) == 60 and row["eval_partition"] == "validation",
                f"not a completed 60-epoch validation control: {run_id}")
        selected[run_id] = row
    require(set(selected) == set(expected), "missing accepted controls")
    return selected


def summarize(records, seeds):
    require(sorted(r["seed"] for r in records) == seeds, "incomplete/duplicate cohort")
    for key in ("split_id", "eval_order_id", "architecture", "encoding", "eval_n"):
        require(len({r[key] for r in records}) == 1, f"mixed cohort {key}")
    return {k: {"mean": statistics.mean(r[k] for r in records),
                "sd": statistics.stdev(r[k] for r in records) if len(records) > 1 else None}
            for k in METRICS}


def generate(root=ROOT):
    root = Path(root).resolve()
    hashes = {}

    def read(path):
        path = Path(path)
        path = path if path.is_absolute() else root / path
        data = path.read_bytes()
        hashes[str(path.relative_to(root))] = hashlib.sha256(data).hexdigest()
        return data

    def load(path):
        return json.loads(read(path))

    registry = f"{RESULTS}/run_registry.csv"
    rows = select_rows(list(csv.DictReader(read(registry).decode().splitlines())))
    for path in REVIEW_PATHS + [s["context"] for s in SPECS.values()]:
        read(path)
    controls = []
    for run_id, (dataset, seed) in expected_runs().items():
        row, spec = rows[run_id], SPECS[dataset]
        # Registry absolute paths are historical provenance; resolve their runs/ suffix
        # within this checkout so an archive can be reproduced on another machine.
        source = row["artifact_path"]
        if Path(source).is_absolute():
            require("/runs/" in source, f"unsupported artifact path: {source}")
            source = "runs/" + source.split("/runs/", 1)[1]
        path = root / source
        manifest = load(path / "manifest.json")
        status = load(path / "status.json")
        require(status["status"] == "complete" and status["manifest_sha256"] ==
                hashes[str((path / "manifest.json").relative_to(root))], f"manifest: {run_id}")
        loaded = {}
        for name in ("config.json", "metrics.json", "history.json", "dataset.json"):
            loaded[name] = load(path / name)
            require(hashes[str((path / name).relative_to(root))] == manifest["files"][name],
                    f"changed artifact: {run_id}/{name}")
        c, m, h, d = (loaded[k] for k in ("config.json", "metrics.json", "history.json", "dataset.json"))
        require(load(row["config_path"]) == c, f"frozen config: {run_id}")
        require(c["seed"] == seed and c["epochs"] == 60 and c["method"] == "unregularized"
                and c["lambda"] == 0 and c["depth"] == spec["depth"]
                and c["width"] == spec["width"] and c["tau"] == 10
                and c["batch_size"] == 100 and c["learning_rate"] == 0.01
                and c["device"] == "cpu" and c["threads"] == 1
                and c["checkpoint_rule"] == "final epoch; no early stopping or test selection",
                f"config: {run_id}")
        require([e["epoch"] for e in h] == list(range(1, 61)), f"epochs: {run_id}")
        require(m["test_evaluated"] is False and m["scores_match"] is True
                and m["classes_match"] is True, f"evaluation flags: {run_id}")
        if dataset == "Digits-sklearn-bundled":
            require(d["reserved_evaluated"] is False and d["historical_reserved_already_exposed"]
                    is True and c["thresholds"] == [0.25, 0.5, 0.75], f"Digits protocol: {run_id}")
            encoding = "192 thermometer bits; raw pixel >4, >8, >12"
        else:
            require(d["official_test_accessed"] is False and d["split_id"] == spec["split"]
                    and d["train_n"] == spec["train"] and d["validation_n"] == spec["val"]
                    and c["encoding"] == "uint8-ge128-row-major-784", f"data protocol: {run_id}")
            encoding = "784 binary bits; uint8 pixel >=128"
        n, gates = spec["val"], spec["depth"] * spec["width"]
        require(row["split_id"] == spec["split"] and int(row["input_bits"]) == spec["bits"]
                and m["eval_n"] == n and m["num_gates"] == gates and
                m["opportunities"] == gates * (n - 1) and m["image_pairs"] == n - 1,
                f"denominator/split: {run_id}")
        require(sum(m["per_layer_toggles"]) == m["hard_total_toggles"], f"layers: {run_id}")
        close(m["soft_accuracy_pct"], 100 * m["soft_correct"] / n, "soft accuracy")
        close(m["hard_accuracy_pct"], 100 * m["correct"] / n, "hard accuracy")
        close(m["hard_toggle_rate"], m["hard_total_toggles"] / m["opportunities"], "rate")
        close(m["toggles_per_pair"], m["hard_total_toggles"] / (n - 1), "pair count")
        for key in ("eval_n", "correct", "num_gates", "hard_total_toggles",
                    "soft_accuracy_pct", "hard_accuracy_pct", "hard_toggle_rate", "toggles_per_pair"):
            close(row[key], m[key], f"registry {run_id}/{key}")
            close(h[-1][key], m[key], f"final epoch {run_id}/{key}")
        require(row["eval_order_id"] == m["eval_order_id"], f"order: {run_id}")
        runtime = float(row["runtime_s"])
        require(math.isfinite(runtime) and runtime >= sum(e["seconds"] for e in h) > 0,
                f"runtime: {run_id}")
        controls.append(dict(dataset=dataset, run_id=run_id, seed=seed, source=source,
                             protocol_id=c["protocol_id"], split_id=row["split_id"],
                             eval_order_id=m["eval_order_id"], train_n=spec["train"], eval_n=n,
                             architecture=f"{spec['depth']}x{spec['width']}; tau10", encoding=encoding,
                             num_gates=gates, opportunities=m["opportunities"],
                             correct=m["correct"], soft_correct=m["soft_correct"],
                             **{k: m[k] for k in METRICS if k not in ("runtime_s", "soft_hard_gap_pp")},
                             soft_hard_gap_pp=100 * (m["soft_correct"] - m["correct"]) / n,
                             runtime_s=runtime))
    cohorts = []
    for dataset, spec in SPECS.items():
        all_runs = [r for r in controls if r["dataset"] == dataset]
        # Also reject a seed-0/confirmation split or encoding mismatch.
        summarize(all_runs, list(range(5)))
        for seeds, role in (([0], "discovery"), ([1, 2, 3, 4], "paired controls")):
            records = [r for r in all_runs if r["seed"] in seeds]
            cohorts.append(dict(dataset=dataset, role=role, seeds=seeds, n=len(records),
                                split_id=spec["split"], architecture=records[0]["architecture"],
                                encoding=records[0]["encoding"], train_n=spec["train"],
                                eval_n=spec["val"], published_protocol_match=spec["reference"],
                                stats=summarize(records, seeds)))
    return dict(step="dec28:1.5", status="READY FOR INDEPENDENT VERIFICATION",
                partition="validation", uncertainty="sample SD across model seeds; shared validation inputs, not independent datasets",
                runtime="Recorded per-run wall seconds including overhead; concurrency differs, not a speed benchmark",
                correctness="Inherited accepted model reviews plus metadata/denominator checks; no new inference",
                controls=controls, cohorts=cohorts,
                deferred=[dict(dataset="CIFAR-10", status="DEFERRED", seed_count=0,
                               metrics=None, reason="User deferred Dec23 for compute/deadline; no experiment")],
                input_sha256=dict(sorted(hashes.items())))


def write_outputs(data, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(data, indent=2) + "\n")
    fields = list(data["controls"][0])
    with (out / "controls.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(data["controls"])
    lines = ["# Step 1.5 — baseline quality and protocol table", "",
             "**READY FOR INDEPENDENT VERIFICATION.** Accepted controls; this new aggregation is pending review.", "",
             "Mean ± sample SD for seeds 1–4; seed 0 separate. — means unavailable SD, never zero.", "",
             "| Dataset | Cohort (n) | Architecture / encoding | Soft val (%) | Hard val (%) | Soft−hard (pp) | Toggles/gate/pair | Total toggles/pair | Runtime/run (s) |",
             "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for c in data["cohorts"]:
        def fmt(key, digits):
            s = c["stats"][key]
            return f"{s['mean']:.{digits}f}" + (f" ±{s['sd']:.{digits}f}" if s["sd"] is not None else " (SD —)")
        bits = "192 thermometer bits" if c["dataset"] == "Digits-sklearn-bundled" else "784 binary bits"
        values = [fmt(k, d) for k, d in (("soft_accuracy_pct", 3), ("hard_accuracy_pct", 3),
                  ("soft_hard_gap_pp", 3), ("hard_toggle_rate", 6), ("toggles_per_pair", 3), ("runtime_s", 2))]
        lines.append("| " + " | ".join([c["dataset"], f"{c['role']} ({c['n']})",
                     c["architecture"] + "; " + bits] + values) + " |")
    lines += ["| CIFAR-10 | DEFERRED (0) | — | — | — | — | — | — | — |", "",
              "Full split IDs, evaluation-order IDs, individual counts, absolute sequence toggles, denominators and input hashes are in JSON/CSV.", "",
              "| Dataset | Split ID | Train / validation / reserved or locked official test | Published reference / protocol match | Baseline status |",
              "|---|---|---|---|---|"]
    for dataset, spec in SPECS.items():
        sizes = "1,077 /270 /450 historically exposed" if spec["prefix"] == "digits" else "50,000 /10,000 /10,000 official locked"
        lines.append(f"| {dataset} | `{spec['split']}` | {sizes} | {spec['reference']} | Accepted reference; derived table pending review |")
    lines += ["| CIFAR-10 | — | — | No experiment/reference quality gate performed | DEFERRED |", "",
              "All controls: Adam 0.01, batch100, final epoch60, tau10, CPU one thread. Frozen protocol IDs differ between discovery and standard-dataset confirmation; see JSON.",
              "Different dataset examples, targets, architectures and evaluation orders prevent causal cross-dataset comparisons.",
              "Digits controls reproduce historical models; count once. Historical 93.56% on450 images is a different, exposed exploratory evaluation and is excluded.",
              "Accuracy resolution: 0.01 pp per image for MNIST/Fashion validation; 100/270=0.37037 pp for Digits. No new minimum accuracy threshold or superiority claim is introduced.",
              "Published-reference context is inherited from reviewed Step1.1/1.2 notes, not a new literature audit or exact published reproduction. Step3.1 remains open.",
              "Runtime is recorded wall time, includes overhead and varies with concurrency; no dataset or method speedup comparison.",
              "Learned-gate settled activity excludes encoder/readout/routing/glitches/clocks. No new RTL, power/energy, significance or verified novelty evidence.", ""]
    (out / "summary.md").write_text("\n".join(lines))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / RESULTS / "01_benchmarks/baseline_quality_v1")
    args = parser.parse_args()
    write_outputs(generate(), args.out)
    print(f"Wrote 15 controls, 6 cohorts and explicit CIFAR deferral to {args.out}")
