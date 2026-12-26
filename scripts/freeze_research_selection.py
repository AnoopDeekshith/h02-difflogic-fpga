"""Dec28 Step4.1: freeze reviewed validation choices; never load held-out data.

Reads/hashes accepted run artifacts and JSON metadata only. No tensor loading,
model inference, training, downloads or registry edits. Test evaluation requires
a separate independent acceptance of this freeze.
"""
import argparse
import csv
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = "results/research_dec28"
SEEDS = [1, 2, 3, 4]
METHODS = {"batch_mean": "A", "direct": "B", "gradual_batch_mean": "C"}
DATASETS = {"mnist": "MNIST", "fashion": "Fashion-MNIST", "digits": "Digits-sklearn-bundled"}
ABC = f"{BASE}/figures/abc_analysis_v1/combined_data.json"
DIGITS = f"{BASE}/03_confirmatory/digits_v1/confirmation_v1/summary.json"
ACCEPTANCES = (
    (f"{BASE}/figures/abc_analysis_v1/review_acceptance.json", ABC, "protected_code_data_images_sha256"),
    (f"{BASE}/03_confirmatory/digits_v1/review_acceptance.json", DIGITS, "protected_code_config_results_sha256"),
)
POLICY = dict(
    id="dec28-validation-selection-v1", partition="validation", seeds=SEEDS,
    accuracy_budget_pp=1, eligibility="Every seed:100*(control_correct-correct)<=eval_n AND candidate_toggles<control_toggles",
    dataset_ranking="Eligible methods:largest mean paired relative logical reduction; ties lower mean accuracy loss, then A/B/C order",
    global_ranking="Eligible on ALL three datasets; largest equal-dataset mean reduction; ties lower mean loss, then A/B/C order. Decision utility only, not pooled evidence",
    selected_methods="Global method primary; different dataset winner secondary; if no eligible global method, state none and retain eligible dataset winners",
    coefficient_rule="Keep reviewed seed0 discovery coefficients; never retune on confirmation or test",
    hardware_seed=1, hardware_seed_reason="Fixed seed1, not ranked by accuracy/activity; declared before any new hardware or held-out evaluation",
    fallback="No automatic best-seed fallback; preserve failures and require a documented separately reviewed change",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def number_equal(a, b, message):
    require(math.isfinite(float(a)) and math.isclose(float(a), float(b), rel_tol=1e-10, abs_tol=1e-10), message)


def check_accepted_counts(metrics, final, record):
    """Both reviewed summary formats retain a soft reference, in different units."""
    for key in ("correct", "hard_total_toggles", "eval_n"):
        require(metrics[key] == record[key] == final[key], f"Accepted count differs: {key}")
    require(type(metrics["soft_correct"]) is int and 0 <= metrics["soft_correct"] <= metrics["eval_n"]
            and metrics["soft_correct"] == final["soft_correct"], "Raw/final soft count differs")
    if "soft_correct" in record:
        require(metrics["soft_correct"] == record["soft_correct"], "Accepted soft count differs")
    else:
        require("soft_accuracy_pct" in record, "Missing accepted soft reference")
        number_equal(record["soft_accuracy_pct"], 100 * metrics["soft_correct"] / metrics["eval_n"], "Accepted soft accuracy differs")
    number_equal(metrics["soft_accuracy_pct"], 100 * metrics["soft_correct"] / metrics["eval_n"], "Raw soft accuracy differs")


def decisions(points):
    """Select whole paired cohorts, never seeds; exact integer budget arithmetic."""
    groups = []
    for dataset in DATASETS:
        for method in METHODS:
            pts = [p for p in points if p["dataset"] == dataset and p["method"] == method]
            require(sorted(p["seed"] for p in pts) == SEEDS, f"Missing/duplicate confirmation seeds: {dataset}/{method}")
            require(len({p["coefficient"] for p in pts}) == 1, "Retuned coefficient inside cohort")
            require(all(math.isfinite(p["coefficient"]) and p["coefficient"] > 0 for p in pts), "Invalid selected coefficient")
            require(len({p["eval_n"] for p in pts}) == 1, "Mixed validation denominator")
            for p in pts:
                require(all(type(p[k]) is int for k in ("correct", "control_correct", "eval_n", "toggles", "control_toggles")), "Integer counts required")
                require(p["eval_n"] > 1 and 0 <= p["correct"] <= p["eval_n"]
                        and 0 <= p["control_correct"] <= p["eval_n"] and p["control_toggles"] > 0
                        and p["toggles"] >= 0, "Invalid count/denominator")
            loss = [Fraction(100 * (p["control_correct"] - p["correct"]), p["eval_n"]) for p in pts]
            reductions = [Fraction(100 * (p["control_toggles"] - p["toggles"]), p["control_toggles"]) for p in pts]
            failures = [p["seed"] for p, l, r in zip(pts, loss, reductions) if l > 1 or r <= 0]
            groups.append(dict(dataset=dataset, method=method, label=METHODS[method], coefficient=pts[0]["coefficient"], n=4,
                               eligible=not failures, failed_seeds=failures,
                               accuracy_loss_pp=dict(mean=float(statistics.mean(loss)), sd=statistics.stdev(map(float, loss))),
                               switching_reduction_pct=dict(mean=float(statistics.mean(reductions)), sd=statistics.stdev(map(float, reductions))),
                               points=[dict(p, accuracy_loss_pp=float(l), switching_reduction_pct=float(r), within_1pp=l <= 1,
                                            positive_reduction=r > 0) for p, l, r in zip(pts, loss, reductions)],
                               prior_exposure="Historical step4.5 reproducibility; not extra independent seeds" if dataset == "digits" and method == "batch_mean" else "No extra seed count from reused controls"))
    require(len(points) == 36, "Unexpected candidates or discovery seeds")
    winners = {}
    rank = lambda g: (-g["switching_reduction_pct"]["mean"], g["accuracy_loss_pp"]["mean"], list(METHODS).index(g["method"]))
    for dataset in DATASETS:
        eligible = [g for g in groups if g["dataset"] == dataset and g["eligible"]]
        winners[dataset] = min(eligible, key=rank)["method"] if eligible else None
    global_candidates = []
    for method in METHODS:
        cohort = [g for g in groups if g["method"] == method]
        if all(g["eligible"] for g in cohort):
            global_candidates.append(dict(method=method, mean_reduction=statistics.mean(g["switching_reduction_pct"]["mean"] for g in cohort),
                                          mean_loss=statistics.mean(g["accuracy_loss_pp"]["mean"] for g in cohort)))
    global_candidates.sort(key=lambda g: (-g["mean_reduction"], g["mean_loss"], list(METHODS).index(g["method"])))
    global_method = global_candidates[0]["method"] if global_candidates else None
    selected = {ds: list(dict.fromkeys(m for m in (global_method, winners[ds]) if m is not None)) for ds in DATASETS}
    return dict(groups=groups, global_method=global_method, global_eligible_methods=[g["method"] for g in global_candidates],
                dataset_winners=winners, selected_methods=selected,
                reason="Eligibility is all-seeds, then activity ranking; global choice and dataset-specific winners kept separately. No test evidence used.")


def build(root=ROOT):
    root = Path(root).resolve()
    inputs = {}

    def hashed(path):
        p = Path(path)
        p = p if p.is_absolute() else root / p
        inputs[str(p.relative_to(root))] = digest(p)
        return inputs[str(p.relative_to(root))]

    def load(path):
        hashed(path)
        return json.loads((root / path).read_text())

    for path, source, key in ACCEPTANCES:
        accepted = load(path)
        committed = subprocess.check_output(["git", "show", f"HEAD:{path}"], cwd=root)
        require(hashlib.sha256(committed).hexdigest() == hashed(path), "Acceptance record changed from committed evidence")
        require(accepted["status"] == "VERIFIED" and accepted["blocking_findings"] == [], "Source evidence not accepted")
        require(hashed(accepted["review_report"]) == accepted["review_report_sha256"], "Review report changed")
        require(hashed(source) == accepted[key][source], "Accepted summary changed")
    abc, digits = load(ABC), load(DIGITS)
    require(abc["partition"] == digits["partition"] == "validation" and abc["seeds"] == digits["seeds"] == SEEDS, "Wrong summary partition/seeds")
    evidence = {r["run_id"]: r for r in abc["runs"]}
    require(len(evidence) == 32, "Unexpected standard-dataset model inventory")
    for record in list(digits["controls"].values()) + [p for m in digits["methods"].values() for p in m["points"]]:
        require(record["run_id"] not in evidence, "Duplicate evidence model")
        evidence[record["run_id"]] = record
    require(len(evidence) == 48, "Expected48 unique confirmation models/controls")
    hashed(f"{BASE}/run_registry.csv")
    rows = list(csv.DictReader((root / BASE / "run_registry.csv").open()))
    registry = {}
    for row in rows:
        if row["run_id"] in evidence:
            require(row["run_id"] not in registry, "Duplicate registry run")
            registry[row["run_id"]] = row
        elif (row["status"] == "complete" and row["run_role"] == "confirmatory" and
              int(row["seed"]) in SEEDS and row["dataset"] in DATASETS.values()):
            raise ValueError("Unaccounted confirmation run; version the selection scope explicitly")
    require(set(registry) == set(evidence), "Missing registry run")
    frozen = {}
    for rid, record in evidence.items():
        row = registry[rid]
        ds = next(k for k, v in DATASETS.items() if v == row["dataset"])
        raw = row["artifact_path"]
        if Path(raw).is_absolute():
            require("/runs/" in raw, "Unsupported raw artifact location")
            raw = "runs/" + raw.split("/runs/", 1)[1]
        folder = root / raw
        for name, expected in record["input_sha256"].items():
            require(Path(name).name == name and "test" not in name and "reserved" not in name, "Non-validation artifact")
            require(hashed(folder / name) == expected, f"Accepted raw artifact changed: {rid}/{name}")
        c, m, h, data, status, manifest, cp = [load(folder / n) for n in (
            "config.json", "metrics.json", "history.json", "dataset.json", "status.json", "manifest.json", "checkpoint_manifest.json")]
        require(c == load(row["config_path"]), "Frozen config differs")
        require(status["status"] == row["status"] == "complete" and row["eval_partition"] == "validation", "Incomplete/non-validation run")
        require(c["seed"] in SEEDS and c["seed"] == int(row["seed"]) and c["epochs"] == 60 and cp["epoch"] == 60,
                "Wrong seed/checkpoint epoch")
        require([e["epoch"] for e in h] == list(range(1, 61)), "Incomplete training history")
        require(m["test_evaluated"] is False and m["scores_match"] is True and m["classes_match"] is True, "Evaluation flags changed")
        if ds == "digits":
            require(data["reserved_evaluated"] is False and data["historical_reserved_already_exposed"] is True, "Digits exposure flags")
        else:
            require(data["official_test_accessed"] is False and data["split_id"] == row["split_id"], "Official test/split flag")
        for name, expected in manifest["files"].items():
            require(Path(name).name == name and "test" not in name and "reserved" not in name, "Non-validation manifest")
            require(hashed(folder / name) == expected, f"Run manifest mismatch: {rid}/{name}")
        require(hashed(folder / "checkpoint.pt") == cp["sha256"], "Checkpoint hash differs")
        require(status["manifest_sha256"] == hashed(folder / "manifest.json"), "Completion manifest changed")
        check_accepted_counts(m, h[-1], record)
        for k in ("correct", "hard_total_toggles", "eval_n", "num_gates"):
            require(m[k] == int(row[k]), "Registry counts differ")
        require(m["opportunities"] == m["num_gates"] * (m["eval_n"] - 1) and sum(m["per_layer_toggles"]) == m["hard_total_toggles"], "Wrong activity denominator")
        require(row["eval_order_id"] == m["eval_order_id"], "Evaluation order changed")
        raw_row = load(folder / "registry_row.json")
        for key in ("init_hash", "connectivity_hash"):
            require(row[key] and row[key] == raw_row[key], "Initialization/wiring provenance differs")
        training = {k: v for k, v in c.items() if k not in {"run_role", "method", "schedule", "lambda", "control_run_id"}}
        frozen[rid] = dict(run_id=rid, dataset=ds, seed=c["seed"], method=c["method"], coefficient=c["lambda"],
                           config_id=row["config_path"], config_sha256=hashed(row["config_path"]),
                           protocol_id=c["protocol_id"], source_directory=raw,
                           checkpoint_sha256=cp["sha256"], model_sha256=hashed(folder / "model.json"),
                           manifest_sha256=hashed(folder / "manifest.json"), validation_correct=m["correct"],
                           soft_correct=m["soft_correct"], validation_n=m["eval_n"],
                           validation_total_toggles=m["hard_total_toggles"], opportunities=m["opportunities"],
                           split_id=row["split_id"], eval_order_id=row["eval_order_id"],
                           validation_inputs_sha256=hashed(folder / "x_validation_bits.npy"),
                           validation_labels_sha256=hashed(folder / "y_validation.npy"),
                           init_hash=row["init_hash"], connectivity_hash=row["connectivity_hash"],
                           training_settings_sha256=hashlib.sha256(json.dumps(training, sort_keys=True).encode()).hexdigest(),
                           training_orders_sha256=hashlib.sha256(json.dumps([e["order_id"] for e in h]).encode()).hexdigest(),
                           width=c["width"], depth=c["depth"], tau=c["tau"], schedule=c.get("schedule", "none"),
                           control_run_id=c.get("control_run_id", ""))
    points = []
    for ds in DATASETS:
        if ds == "digits":
            source_points = [dict(p, method=method, coefficient=m["coefficient"]) for method, m in digits["methods"].items() for p in m["points"]]
        else:
            source_points = [p for p in abc["pairs"] if p["dataset"] == ds]
        for p in source_points:
            run, control = frozen[p["run_id"]], frozen[p["control_run_id"]]
            require(run["dataset"] == control["dataset"] == ds and run["seed"] == control["seed"] == p["seed"], "Mismatched paired identity")
            require(run["method"] == p["method"] and run["coefficient"] == p["coefficient"] and control["method"] == "unregularized" and control["coefficient"] == 0,
                    "Coefficient/method differs from confirmation")
            require(run["control_run_id"] == control["run_id"], "Wrong candidate control")
            for key in ("split_id", "eval_order_id", "validation_n", "opportunities", "width", "depth", "tau", "validation_inputs_sha256", "validation_labels_sha256", "init_hash", "connectivity_hash", "training_settings_sha256", "training_orders_sha256"):
                require(run[key] == control[key], f"Unmatched pair {key}")
            points.append(dict(dataset=ds, method=p["method"], seed=p["seed"], coefficient=p["coefficient"],
                               run_id=run["run_id"], control_run_id=control["run_id"], correct=run["validation_correct"],
                               control_correct=control["validation_correct"], eval_n=run["validation_n"],
                               toggles=run["validation_total_toggles"], control_toggles=control["validation_total_toggles"]))
            number_equal(p["accuracy_loss_pp"], 100 * (points[-1]["control_correct"] - points[-1]["correct"]) / points[-1]["eval_n"], "Saved loss differs")
    decision = decisions(points)
    selected_ids, test_jobs = set(), []
    for ds, methods in decision["selected_methods"].items():
        for method in methods:
            for p in [p for p in points if p["dataset"] == ds and p["method"] == method]:
                selected_ids.update([p["run_id"], p["control_run_id"]])
                if ds != "digits":
                    test_jobs.append(dict(dataset=ds, seed=p["seed"], method=method,
                                          role="primary_global" if method == decision["global_method"] else "secondary_dataset_winner",
                                          candidate_run_id=p["run_id"], control_run_id=p["control_run_id"]))
    selected = {rid: frozen[rid] for rid in sorted(selected_ids)}
    hardware_method = decision["global_method"] or decision["dataset_winners"]["digits"]
    hp = next((p for p in points if p["dataset"] == "digits" and p["method"] == hardware_method and p["seed"] == 1), None)
    hardware = dict(candidate_run_id=hp["run_id"], control_run_id=hp["control_run_id"], seed=1,
                    method=hardware_method, accepted_by_validation_rule=True, target="iCE40UP5K-SG48", clock_hz=12000000,
                    head_pipeline=True, layer_pipeline=False, placement_seeds=[1, 2, 3],
                    workload="All270 ordered validation inputs; no reserved images", eval_order_id=frozen[hp["run_id"]]["eval_order_id"],
                    input_sha256=frozen[hp["run_id"]]["validation_inputs_sha256"],
                    fallback=POLICY["fallback"], scope="Matched export/implementation plan only; no new RTL or energy evidence") if hp else None
    test_ids = sorted({j[k] for j in test_jobs for k in ("candidate_run_id", "control_run_id")})
    hashed(Path(__file__))
    return dict(schema="dec28_research_selection_v1", status="FROZEN_PENDING_INDEPENDENT_VERIFICATION",
                policy=POLICY, decision=decision, selected_models=selected, confirmation_inventory=frozen,
                hardware_pair=hardware,
                expected_test_evaluation=dict(status="LOCKED; require separate independent Step4.1 acceptance matching this file hash",
                                              datasets=["mnist", "fashion"], examples_per_model=10000,
                                              encoding="uint8>=128,row-major784; identical to frozen local validation protocol",
                                              order="Original official test order, no shuffling/augmentation", checkpoints="Final epoch60, no test selection",
                                              pairs=test_jobs, unique_model_ids=test_ids, unique_models=len(test_ids),
                                              outputs="Save every model's soft/hard accuracy, integer scores/classes, ordered activity; every pair's losses/failures",
                                              rule="One evaluation; no retuning/drop of failed outcomes. Unexpected interruption recorded before a documented recovery",
                                              digits="No reserved450 inference authorized; historically exposed", cifar="Deferred; no test job"),
                source_files_sha256=dict(sorted(inputs.items())),
                limits=["Validation-selected decision, not new blind confirmation or universal optimality",
                        "Logical settled learned-gate switching is not energy; no significance/causal gain/novelty claim",
                        "Digits historical A/control duplicates count once; seed0 excluded",
                        "Step3.1 Anoop-authored notes remain open; selection preparation proceeds at explicit user request"])


def write_freeze(path, document):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as f:
        f.write(json.dumps(document, indent=2, allow_nan=False) + "\n")


def check_freeze(path):
    saved = json.loads(Path(path).read_text())
    timestamp = datetime.fromisoformat(saved["frozen_at_utc"])
    require(timestamp.utcoffset() == timezone.utc.utcoffset(timestamp) and timestamp <= datetime.now(timezone.utc), "Invalid freeze timestamp")
    base = saved["evidence_base_head"]
    require(subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"], cwd=ROOT, capture_output=True).returncode == 0, "Freeze base not in current history")
    expected = build()
    recorded = {k: v for k, v in saved.items() if k not in ("frozen_at_utc", "evidence_base_head")}
    require(recorded == expected, "Freeze no longer reproduces from reviewed validation artifacts")
    return saved


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "results/selection.json", help="New freeze file; existing files never overwritten")
    parser.add_argument("--check", type=Path, help="Read-only reproduce/verify an existing freeze")
    args = parser.parse_args()
    if args.check:
        doc = check_freeze(args.check)
        print(f"PASS: freeze reproduces; {len(doc['selected_models'])} selected models; held-out remains locked")
    else:
        if args.out.exists():
            raise FileExistsError(f"Preserve existing selection freeze: {args.out}")
        doc = build()
        doc["frozen_at_utc"] = datetime.now(timezone.utc).isoformat()
        doc["evidence_base_head"] = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        write_freeze(args.out, doc)
        print(f"FROZEN pending review: global={doc['decision']['global_method']}; {doc['expected_test_evaluation']['unique_models']} future official-test models; no test data accessed")
