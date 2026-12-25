"""Validation-only A/B diagnostics from completed Dec28 runs; never trains.

Re-evaluates 24 hard models (eight controls, sixteen A/B candidates) in bounded
NumPy batches. Counts transitions across batch boundaries, observed constants,
and selected truth-table rules. Reads no official test data or live C runs.
"""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn import hard  # noqa: E402
from dlgn.experiment import array_identity, digest  # noqa: E402
from scripts.summarize_penalty_confirmatory import check_pair  # noqa: E402
from scripts.summarize_penalty_discovery import (  # noqa: E402
    PLAN, RESULTS, SHORT, SWEEPS, check_common, load, load_run, point, summarize)

DEFAULT_OUT = RESULTS / "figures/ab_diagnostics_v1"
ARTIFACTS = ("config.json", "model.json", "metrics.json", "history.json",
             "x_validation_bits.npy", "y_validation.npy", "validation_scores.npy",
             "validation_classes.npy", "provenance.json", "split_indices.npz",
             "checkpoint_manifest.json", "dataset.json")


def stream_diagnostics(net, inputs, batch_size=256):
    """Golden NumPy evaluation, preserving the previous sample between chunks.

    Observed constants are constant on THIS ordered workload only; truth-table
    constants (IDs 0/15) are constant for every possible two-bit input.
    """
    x = np.asarray(inputs)
    if x.ndim != 2 or x.dtype != np.bool_ or len(x) < 2:
        raise ValueError("Require at least two Boolean input rows")
    if type(batch_size) is not int or batch_size < 1:
        raise ValueError("batch_size must be a positive integer")
    if x.shape[1] != net["in_dim"] or len(net["layers"]) != net["depth"]:
        raise ValueError("Network dimensions differ from input/metadata")
    width = x.shape[1]
    changes = []
    for layer in net["layers"]:
        ia, ib, ids = (np.asarray(layer[k]) for k in ("ia", "ib", "gates"))
        if any(a.ndim != 1 or a.dtype.kind not in "iu" for a in (ia, ib, ids)):
            raise ValueError("Connections and rules must be integer vectors")
        if not len(ids) or len(ia) != len(ids) or len(ib) != len(ids):
            raise ValueError("Layer connection/rule widths differ")
        if np.any(ia < 0) or np.any(ib < 0) or np.any(ia >= width) or np.any(ib >= width):
            raise ValueError("Connection outside previous layer")
        if np.any(ids < 0) or np.any(ids > 15):
            raise ValueError("Gate rule outside 0..15")
        width = len(ids)
        changes.append(np.zeros(width, dtype=np.int64))
    classes = net["n_classes"]
    if not changes or classes < 1 or width % classes:
        raise ValueError("Invalid class/readout dimensions")
    previous = [None] * len(changes)
    scores = np.empty((len(x), classes), dtype=np.int64)
    for start in range(0, len(x), batch_size):
        outputs = hard.forward_bits(net, x[start:start + batch_size])
        for i, values in enumerate(outputs):
            if previous[i] is not None:
                changes[i] += values[0] != previous[i]
            changes[i] += np.count_nonzero(values[1:] != values[:-1], axis=0)
            previous[i] = values[-1].copy()
        scores[start:start + len(outputs[-1])] = outputs[-1].reshape(
            len(outputs[-1]), classes, -1).sum(axis=2)
    layers = []
    for i, (counts, spec) in enumerate(zip(changes, net["layers"]), 1):
        rules = np.bincount(spec["gates"], minlength=16)
        n = len(counts)
        layers.append(dict(layer=i, gates=n, image_pairs=len(x) - 1,
                           opportunities=n * (len(x) - 1), toggles=int(counts.sum()),
                           toggle_rate=float(counts.sum() / (n * (len(x) - 1))),
                           observed_constant_gates=int(np.count_nonzero(counts == 0)),
                           truth_table_constant_gates=int(rules[0] + rules[15]),
                           rule_counts=rules.tolist()))
    return dict(eval_n=len(x), image_pairs=len(x) - 1,
                num_gates=sum(d["gates"] for d in layers),
                hard_total_toggles=sum(d["toggles"] for d in layers), layers=layers), scores


def verify_artifacts(folder):
    """Validate the inputs actually consumed; checkpoints are not deserialized."""
    status = load(folder / "status.json")
    if status.get("status") != "complete":
        raise ValueError(f"{folder.name}: refuse incomplete/live run")
    if status.get("manifest_sha256") != digest(folder / "manifest.json"):
        raise ValueError(f"{folder.name}: manifest hash mismatch")
    manifest = load(folder / "manifest.json")
    hashes = {}
    for name in ARTIFACTS:
        value = digest(folder / name)
        if manifest["files"].get(name) != value:
            raise ValueError(f"{folder.name}: artifact hash mismatch: {name}")
        hashes[name] = value
    sources = load(folder / "provenance.json")["sources"]
    if sources != manifest["sources"] or not sources:
        raise ValueError(f"{folder.name}: source provenance mismatch")
    for name, value in sources.items():
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or digest(folder / "sources" / path) != value:
            raise ValueError(f"{folder.name}: archived source mismatch: {name}")
    if sources.get("dlgn/hard.py") != digest(ROOT / "dlgn/hard.py"):
        raise ValueError("Current golden reference differs from the archived reference")
    hashes.update({name: digest(folder / name) for name in
                   ("status.json", "manifest.json", "registry_row.json")})
    return hashes


def evaluate_run(folder, dataset, seed, method, batch_size):
    hashes = verify_artifacts(folder)
    run = load_run(folder)
    problems = check_common(run, 60)
    expected_dataset = "MNIST" if dataset == "mnist" else "Fashion-MNIST"
    if run["row"].get("dataset") != expected_dataset or run["config"].get("dataset") != (
            expected_dataset + "-official-training-only"):
        problems.append("dataset metadata mismatch")
    if problems:
        raise ValueError(f"{folder.name}: {problems}")
    x = np.load(folder / "x_validation_bits.npy", mmap_mode="r", allow_pickle=False)
    y = np.load(folder / "y_validation.npy", allow_pickle=False)
    if array_identity(x) != run["row"]["eval_order_id"]:
        raise ValueError(f"{folder.name}: evaluation input identity mismatch")
    diagnostic, scores = stream_diagnostics(load(folder / "model.json"), x, batch_size)
    saved_scores = np.load(folder / "validation_scores.npy", allow_pickle=False)
    saved_classes = np.load(folder / "validation_classes.npy", allow_pickle=False)
    if not np.array_equal(scores, saved_scores) or not np.array_equal(scores.argmax(1), saved_classes):
        raise ValueError(f"{folder.name}: golden scores/classes differ from saved outputs")
    if y.shape != (len(x),) or y.dtype.kind not in "iu" or np.any(y < 0) or np.any(y >= scores.shape[1]):
        raise ValueError(f"{folder.name}: invalid validation labels")
    correct = int(np.count_nonzero(scores.argmax(1) == y))
    m = run["metrics"]
    expected = dict(eval_n=len(x), correct=correct, num_gates=diagnostic["num_gates"],
                    image_pairs=len(x) - 1, hard_total_toggles=diagnostic["hard_total_toggles"],
                    opportunities=sum(d["opportunities"] for d in diagnostic["layers"]),
                    per_layer_toggles=[d["toggles"] for d in diagnostic["layers"]])
    for key, value in expected.items():
        if m.get(key) != value:
            raise ValueError(f"{folder.name}: recomputation mismatch: {key}")
    for key, value in dict(hard_toggle_rate=expected["hard_total_toggles"] / expected["opportunities"],
                           toggles_per_pair=expected["hard_total_toggles"] / expected["image_pairs"],
                           hard_accuracy_pct=100 * correct / len(x)).items():
        if not math.isclose(m[key], value, rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError(f"{folder.name}: recomputation mismatch: {key}")
    # Detect concurrent mutation of a supposedly completed artifact.
    if any(digest(folder / name) != value for name, value in hashes.items()):
        raise ValueError(f"{folder.name}: artifact changed during analysis")
    diagnostic.update(run_id=folder.name, dataset=dataset, seed=seed, method=method,
                      correct=correct, soft_correct=m["soft_correct"],
                      hard_accuracy_pct=100 * correct / len(x),
                      soft_hard_gap_pp=100 * (m["soft_correct"] - correct) / len(x),
                      input_sha256=hashes, source_sha256=load(folder / "provenance.json")["sources"])
    return run, diagnostic


def read_discovery_snapshot():
    discovery, candidates = summarize(load(PLAN))
    if discovery["problems"] or discovery != load(RESULTS / "02_penalty_sweeps/discovery_summary_v1.json"):
        raise ValueError("Discovery summary is invalid or stale")
    if candidates != load(RESULTS / "02_penalty_sweeps/discovery_candidates_v1.json"):
        raise ValueError("Discovery candidates are stale")
    return discovery, candidates


def build_analysis(batch_size=256):
    discovery, candidates = read_discovery_snapshot()
    saved = load(RESULTS / "03_confirmatory/confirmatory_summary_v1.json")
    runs, pairs = [], []
    for ds in ("mnist", "fashion"):
        for seed in (1, 2, 3, 4):
            cid = f"{ds}-s{seed}-ctrl-l0"
            control, cd = evaluate_run(SWEEPS / cid, ds, seed, "unregularized", batch_size)
            runs.append(cd)
            print(f"checked {cid}", flush=True)
            for method in ("batch_mean", "direct"):
                lam = candidates[ds][method]
                selected = discovery["datasets"][ds]["methods"][method]["selected_lambda"]
                if lam != selected:
                    raise ValueError("Candidate differs from frozen discovery selection")
                rid = f"{ds}-s{seed}-{SHORT[method]}-l{lam:g}"
                run, diagnostic = evaluate_run(SWEEPS / rid, ds, seed, method, batch_size)
                problems = check_pair(run, control, ds, seed, method, lam)
                for name in ("x_validation_bits.npy", "y_validation.npy", "split_indices.npz"):
                    if diagnostic["input_sha256"][name] != cd["input_sha256"][name]:
                        problems.append(f"paired {name} differs")
                if problems:
                    raise ValueError(f"{rid}: {problems}")
                p = point(run, control, lam)
                original = next(q for q in saved["datasets"][ds]["methods"][method]["points"]
                                if q["seed"] == seed)
                if any(original.get(k) != v for k, v in p.items()):
                    raise ValueError(f"{rid}: saved confirmation point is stale")
                p.update(dataset=ds, seed=seed, method=method, control_run_id=cid)
                pairs.append(p)
                runs.append(diagnostic)
                print(f"checked {rid}", flush=True)
    return dict(schema="dec28-ab-diagnostics-v1", status="ready_for_independent_verification",
                partition="validation", protocol_id="dec28-penalty-v1", batch_size=batch_size,
                scope="24 completed confirmatory A/B/control models only; C confirmation excluded",
                constants_definition={
                    "truth_table": "selected rule ID 0 or 15: output constant for every two-bit input",
                    "observed": "zero transitions over all 9,999 adjacent validation pairs; workload-specific"},
                limitations="Logical settled activity only, no mapping/energy/causal/novelty claim. "
                            "n=4 confirmation seeds; seed-0 discovery plotted separately. "
                            "Checkpoints not deserialized; consumed artifacts and source snapshots hashed.",
                sources={str(p.relative_to(ROOT)): digest(p) for p in (
                    Path(__file__), ROOT / "dlgn/hard.py", PLAN,
                    RESULTS / "02_penalty_sweeps/discovery_summary_v1.json",
                    RESULTS / "02_penalty_sweeps/discovery_candidates_v1.json",
                    RESULTS / "03_confirmatory/confirmatory_summary_v1.json")},
                runs=runs, pairs=pairs, discovery=discovery)


def write_tables(out, analysis):
    rows = []
    for run in analysis["runs"]:
        for layer in run["layers"]:
            row = {k: run[k] for k in ("run_id", "dataset", "seed", "method", "soft_hard_gap_pp")}
            row.update({k: v for k, v in layer.items() if k != "rule_counts"})
            row.update({f"rule_{i}": n for i, n in enumerate(layer["rule_counts"])})
            rows.append(row)
    with (out / "layer_diagnostics.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (out / "paired_tradeoffs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(analysis["pairs"][0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(analysis["pairs"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--batch-size", type=int, default=256)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    status = args.out / "status.json"
    status.write_text(json.dumps(dict(status="running")) + "\n")
    try:
        result = build_analysis(args.batch_size)
        (args.out / "diagnostics.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
        write_tables(args.out, result)
        files = {p.name: digest(p) for p in args.out.iterdir() if p.name != "status.json"}
        status.write_text(json.dumps(dict(status=result["status"], files_sha256=files), indent=2) + "\n")
    except Exception as exc:
        status.write_text(json.dumps(dict(status="failed", error=f"{type(exc).__name__}: {exc}")) + "\n")
        raise


if __name__ == "__main__":
    main()
