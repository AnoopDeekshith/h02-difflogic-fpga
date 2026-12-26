"""Combine accepted A/B and C validation artifacts; no training or test reads.

Creates a new 32-model / 24-pair presentation bundle. Shared controls must
agree exactly. Coefficients remain frozen; no final method is selected here.
"""
import argparse
import copy
import csv
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import digest  # noqa: E402

RESULTS = ROOT / "results/research_dec28"
AB = RESULTS / "figures/ab_diagnostics_v1"
C = RESULTS / "03_confirmatory/method_C_v1"
DEFAULT_OUT = RESULTS / "figures/abc_analysis_v1"
DATASETS = ("mnist", "fashion")
METHODS = ("batch_mean", "direct", "gradual_batch_mean")
COHORTS = ("unregularized", *METHODS)
COEFFICIENTS = dict(batch_mean=0.1, direct=0.03, gradual_batch_mean=0.3)
TAGS = dict(unregularized="ctrl-l0", batch_mean="A-l0.1", direct="B-l0.03", gradual_batch_mean="C-l0.3")
NAMES = dict(unregularized="Control", batch_mean="A", direct="B", gradual_batch_mean="C")


def load(path):
    return json.loads(path.read_text())


def close(actual, expected, name):
    if type(actual) not in (int, float) or not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12):
        raise ValueError(f"{name}: {actual!r} != {expected!r}")


def accepted_file(folder, name):
    acceptance = load(folder / "review_acceptance.json")
    path = folder / name
    if acceptance.get("status") != "VERIFIED":
        raise ValueError(f"{folder.name}: independent acceptance required")
    report = ROOT / acceptance["review_report"]
    if digest(report) != acceptance["review_report_sha256"]:
        raise ValueError("Accepted report hash differs")
    if acceptance["reviewed_files_sha256"].get(str(path.relative_to(ROOT))) != digest(path):
        raise ValueError(f"Accepted artifact changed: {path}")
    return load(path)


def validate_model(run):
    ds, seed, method = run["dataset"], run["seed"], run["method"]
    if ds not in DATASETS or seed not in (1, 2, 3, 4) or method not in COHORTS:
        raise ValueError("Unexpected model cohort; discovery/test data are excluded")
    if run["run_id"] != f"{ds}-s{seed}-{TAGS[method]}":
        raise ValueError("Run ID differs from cohort")
    if (run["eval_n"], run["image_pairs"], run["num_gates"], len(run["layers"])) != (10000, 9999, 48000, 6):
        raise ValueError("Model/workload dimensions differ from frozen protocol")
    if type(run["correct"]) is not int or not 0 <= run["correct"] <= 10000:
        raise ValueError("Invalid correct count")
    close(run["hard_accuracy_pct"], 100 * run["correct"] / 10000, "hard accuracy")
    for i, layer in enumerate(run["layers"], 1):
        if (layer["layer"], layer["gates"], layer["image_pairs"], layer["opportunities"]) != (i, 8000, 9999, 79992000):
            raise ValueError("Layer denominator differs")
        if not 0 <= layer["toggles"] <= layer["opportunities"]:
            raise ValueError("Invalid transition count")
        close(layer["toggle_rate"], layer["toggles"] / layer["opportunities"], "layer rate")
        rules = layer["rule_counts"]
        if len(rules) != 16 or any(type(n) is not int or n < 0 for n in rules) or sum(rules) != 8000:
            raise ValueError("Invalid rule population")
        if layer["truth_table_constant_gates"] != rules[0] + rules[15]:
            raise ValueError("Explicit constant count differs from rules 0/15")
        if not 0 <= layer["truth_table_constant_gates"] <= layer["observed_constant_gates"] <= 8000:
            raise ValueError("Invalid constant populations")
    if run["hard_total_toggles"] != sum(layer["toggles"] for layer in run["layers"]):
        raise ValueError("Total transitions differ from layers")


def merge_models(ab_models, c_models):
    merged = {}
    for run in [*ab_models, *c_models]:
        validate_model(run)
        rid = run["run_id"]
        if rid in merged:
            if run["method"] != "unregularized" or run != merged[rid]:
                raise ValueError(f"Duplicate or inconsistent model: {rid}")
        else:
            merged[rid] = copy.deepcopy(run)
    want = {f"{ds}-s{s}-{TAGS[m]}" for ds in DATASETS for s in (1, 2, 3, 4) for m in COHORTS}
    if set(merged) != want:
        raise ValueError("Require exactly 32 unique models, including every seed/cohort")
    return [merged[rid] for rid in sorted(merged)]


def paired_point(candidate, control, coefficient):
    if (candidate["dataset"], candidate["seed"]) != (control["dataset"], control["seed"]) or control["method"] != "unregularized":
        raise ValueError("Wrong paired control")
    method = candidate["method"]
    if method not in METHODS or coefficient != COEFFICIENTS[method]:
        raise ValueError("Coefficient differs from frozen discovery choice")
    for name in ("x_validation_bits.npy", "y_validation.npy", "split_indices.npz"):
        if not candidate["input_sha256"].get(name) or candidate["input_sha256"][name] != control["input_sha256"].get(name):
            raise ValueError(f"Paired input mismatch: {name}")
    ct = control["hard_total_toggles"]
    if ct == 0:
        raise ValueError("Relative reduction undefined for zero-activity control")
    lost = control["correct"] - candidate["correct"]
    return dict(dataset=candidate["dataset"], seed=candidate["seed"], method=method,
                run_id=candidate["run_id"], control_run_id=control["run_id"], coefficient=coefficient,
                correct=candidate["correct"], control_correct=control["correct"], eval_n=candidate["eval_n"],
                accuracy_loss_pp=100 * lost / candidate["eval_n"],
                switching_reduction_pct=100 * (ct - candidate["hard_total_toggles"]) / ct,
                within_1pp=100 * lost <= candidate["eval_n"],
                control_toggles_per_pair=ct / control["image_pairs"],
                method_toggles_per_pair=candidate["hard_total_toggles"] / candidate["image_pairs"])


def describe(values):
    return dict(mean=statistics.mean(values), sd=statistics.stdev(values))


def combine(ab, checks, summary):
    if ab.get("partition") != "validation" or checks.get("partition") != "validation" or summary.get("partition") != "validation":
        raise ValueError("Require validation-only inputs")
    if summary["problems"] or summary["pending"]:
        raise ValueError("Summary has pending/invalid comparisons")
    runs = merge_models(ab["runs"], checks["models"])
    by_id = {r["run_id"]: r for r in runs}
    pairs, groups = [], []
    for ds in DATASETS:
        if set(summary["datasets"][ds]["methods"]) != set(METHODS):
            raise ValueError("Require all three methods")
        for method in METHODS:
            source = summary["datasets"][ds]["methods"][method]
            if source["n"] != 4 or len(source["points"]) != 4 or {p["seed"] for p in source["points"]} != {1, 2, 3, 4}:
                raise ValueError("Require four distinct paired seeds")
            points = []
            for old in source["points"]:
                candidate = by_id[old["run_id"]]
                if candidate["dataset"] != ds or candidate["method"] != method or candidate["seed"] != old["seed"]:
                    raise ValueError("Point/cohort mismatch")
                p = paired_point(candidate, by_id[old["control_run_id"]], source["lambda"])
                for key in ("correct", "control_correct", "eval_n", "within_1pp"):
                    if p[key] != old[key]:
                        raise ValueError(f"Accepted pair differs: {key}")
                for key in ("accuracy_loss_pp", "switching_reduction_pct", "control_toggles_per_pair"):
                    close(old[key], p[key], key)
                close(old["toggles_per_pair"], p["method_toggles_per_pair"], "candidate toggles/pair")
                points.append(p)
            loss = describe([p["accuracy_loss_pp"] for p in points])
            red = describe([p["switching_reduction_pct"] for p in points])
            for key, value in (("accuracy_loss_pp", loss), ("switching_reduction_pct", red)):
                for stat in ("mean", "sd"):
                    close(source[key][stat], value[stat], f"{key} {stat}")
            groups.append(dict(dataset=ds, method=method, coefficient=source["lambda"], n=4,
                               accuracy_loss_pp=loss, switching_reduction_pct=red,
                               seeds_within_1pp=sum(p["within_1pp"] for p in points),
                               all_reductions_positive=all(p["switching_reduction_pct"] > 0 for p in points),
                               accepted_outcome=source["outcome"],
                               control_toggles_per_pair=statistics.mean(p["control_toggles_per_pair"] for p in points),
                               method_toggles_per_pair=statistics.mean(p["method_toggles_per_pair"] for p in points)))
            pairs.extend(sorted(points, key=lambda p: p["seed"]))
    return dict(schema="dec28-abc-analysis-v1", status="ready_for_independent_verification",
                partition="validation", seeds=[1, 2, 3, 4], runs=runs, pairs=pairs, groups=groups,
                note="Accepted input counts reused without re-evaluating or training models. "
                     "Eight controls deduplicated; seed0 discovery excluded from all confirmation means. "
                     "No final method selected. Logical switching only, not energy or causal evidence.")


def comparison_markdown(data):
    lines = ["# A/B/C validation comparison — new presentation awaiting review", "",
             "Accepted source results, n=4 paired confirmation seeds. Mean ± sample SD;",
             "settled logical transitions over 9,999 adjacent validation pairs, 48,000 gates.",
             "No held-out evaluation, significance, energy, causal benefit or final selection.", "",
             "| Dataset | Method | λ / λ_max | Loss (pp) | Reduction (%) | Toggles/pair control → candidate | ≤1 pp | Outcome |",
             "|---|---|---:|---:|---:|---|:---:|---|"]
    for g in data["groups"]:
        f = lambda key: f"{g[key]['mean']:.3f} ± {g[key]['sd']:.3f}"
        lines.append(f"| {g['dataset']} | {NAMES[g['method']]} | {g['coefficient']:g} | "
                     f"{f('accuracy_loss_pp')} | {f('switching_reduction_pct')} | "
                     f"{g['control_toggles_per_pair']:.3f} → {g['method_toggles_per_pair']:.3f} | "
                     f"{g['seeds_within_1pp']}/4 | {g['accepted_outcome']} |")
    lines += ["", "C is within 1 pp on every seed in both datasets. A is within on every MNIST seed;",
              "MNIST B and Fashion A/B each fail on one seed. This describes the frozen settings,",
              "not a universal ranking. The final method/held-out selection gate remains separate.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    status = args.out / "status.json"
    status.write_text('{"status":"running"}\n')
    try:
        ab = accepted_file(AB, "diagnostics.json")
        checks, summary = accepted_file(C, "model_checks.json"), accepted_file(C, "summary.json")
        data = combine(ab, checks, summary)
        inputs = [AB / "diagnostics.json", AB / "review_acceptance.json", C / "model_checks.json",
                  C / "summary.json", C / "review_acceptance.json", Path(__file__)]
        data["sources_sha256"] = {str(p.relative_to(ROOT)): digest(p) for p in inputs}
        (args.out / "combined_data.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
        (args.out / "comparison.md").write_text(comparison_markdown(data))
        with (args.out / "paired_comparisons.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(data["pairs"][0]), lineterminator="\n")
            writer.writeheader(); writer.writerows(data["pairs"])
        layers = []
        for r in data["runs"]:
            for layer in r["layers"]:
                row = {k: r[k] for k in ("run_id", "dataset", "seed", "method", "soft_hard_gap_pp")}
                row.update({k: v for k, v in layer.items() if k != "rule_counts"})
                row.update({f"rule_{i}": v for i, v in enumerate(layer["rule_counts"])})
                layers.append(row)
        with (args.out / "layer_diagnostics.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(layers[0]), lineterminator="\n")
            writer.writeheader(); writer.writerows(layers)
        status.write_text(json.dumps(dict(status=data["status"], files_sha256={p.name: digest(p)
                                         for p in args.out.iterdir() if p.name != "status.json"}), indent=2) + "\n")
        print("Combined 32 models, 24 pairs, six method/dataset groups; shared controls counted once.")
    except Exception as exc:
        status.write_text(json.dumps(dict(status="failed", error=f"{type(exc).__name__}: {exc}")) + "\n")
        raise


if __name__ == "__main__":
    main()
