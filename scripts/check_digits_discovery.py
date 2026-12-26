"""Audit every frozen Digits discovery run and apply validation-only selection."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import digest  # noqa: E402
from dlgn.mnist_baseline import evaluate  # noqa: E402
from dlgn.model import DLGN  # noqa: E402
from dlgn.penalties import epoch_lambda  # noqa: E402
from scripts.analyze_penalty_models import stream_diagnostics, verify_artifacts  # noqa: E402
from scripts.check_digits_baselines import check_run  # noqa: E402
from scripts.prepare_digits_discovery import BASELINE, METHODS, PLAN, RAW, RESULT, strict_config  # noqa: E402
from scripts.summarize_penalty_discovery import check_discovery, load_run, point, select  # noqa: E402


def pairing(run, control, expected):
    """Reject changed workloads, config, trajectory records and penalty schedule."""
    strict_config(run["config"])
    if run["config"] != expected:
        raise ValueError("Config differs from the pre-launch freeze")
    errors = check_discovery(run, control, expected["method"], expected["lambda"], BASELINE.name, 60)
    if errors:
        raise ValueError(str(errors))
    allowed = {"method", "schedule", "lambda", "control_run_id", "run_role"}
    if {k: v for k, v in expected.items() if k not in allowed} != {
            k: v for k, v in control["config"].items() if k not in allowed}:
        raise ValueError("Unmatched training configuration")
    for h in run["history"]:
        lam = epoch_lambda(expected["method"], expected["lambda"], h["epoch"], 60)
        if h["lambda_epoch"] != lam:
            raise ValueError("Wrong epoch coefficient")
        raw = h["raw_direct_penalty"] if expected["method"] == "direct" else h["raw_batch_mean_penalty"]
        if not math.isclose(h["weighted_penalty"], lam * raw, abs_tol=1e-7, rel_tol=1e-6):
            raise ValueError("Weighted penalty differs from raw term and coefficient")
        if not math.isclose(h["train_objective"], h["train_loss"] + h["weighted_penalty"], abs_tol=1e-6, rel_tol=1e-6):
            raise ValueError("Objective differs from CE plus weighted penalty")
    if expected["method"] == "gradual_batch_mean":
        strip = lambda h: {k: v for k, v in h.items() if k != "seconds"}
        if any(strip(a) != strip(b) for a, b in zip(run["history"][:12], control["history"][:12])):
            raise ValueError("Gradual warm-up differs from control")


def audit_run(entry, control, plan):
    folder = RAW / entry["run_id"]
    hashes = verify_artifacts(folder)
    run = load_run(folder)
    path = ROOT / entry["config"]
    if digest(path) != entry["config_sha256"]:
        raise ValueError("Frozen config hash differs")
    expected = json.loads(path.read_text())
    pairing(run, control, expected)
    if run["row"]["run_id"] != entry["run_id"] or run["row"]["status"] != "complete":
        raise ValueError("Wrong run identity/status")
    provenance = json.loads((folder / "provenance.json").read_text())
    if provenance["sources"] != plan["source_sha256"] or provenance["config_sha256"] != entry["config_sha256"]:
        raise ValueError("Run did not use frozen source/config")
    for name in ("x_validation_bits.npy", "y_validation.npy", "dataset.json"):
        if digest(folder / name) != digest(BASELINE / name):
            raise ValueError(f"Paired input mismatch: {name}")
    for name, array in np.load(BASELINE / "split_indices.npz", allow_pickle=False).items():
        np.testing.assert_array_equal(np.load(folder / "split_indices.npz", allow_pickle=False)[name], array)
    x = np.load(folder / "x_validation_bits.npy", allow_pickle=False)
    y = np.load(folder / "y_validation.npy", allow_pickle=False)
    net = json.loads((folder / "model.json").read_text())
    diagnostics, scores = stream_diagnostics(net, x, 256)
    np.testing.assert_array_equal(scores, np.load(folder / "validation_scores.npy", allow_pickle=False))
    np.testing.assert_array_equal(scores.argmax(1), np.load(folder / "validation_classes.npy", allow_pickle=False))
    m = run["metrics"]
    if m["correct"] != int(np.count_nonzero(scores.argmax(1) == y)) or m["hard_total_toggles"] != diagnostics["hard_total_toggles"]:
        raise ValueError("Saved hard result differs")
    if m["per_layer_toggles"] != [l["toggles"] for l in diagnostics["layers"]] or m["opportunities"] != 1076000:
        raise ValueError("Layer counts or denominator differs")
    if [h["epoch"] for h in run["history"]] != list(range(1, 61)) or any(run["history"][-1].get(k) != v for k, v in m.items()):
        raise ValueError("Stale metrics or wrong history")
    checkpoint_hash = digest(folder / "checkpoint.pt")
    if checkpoint_hash != json.loads((folder / "checkpoint_manifest.json").read_text())["sha256"]:
        raise ValueError("Checkpoint digest differs")
    state = torch.load(folder / "checkpoint.pt", weights_only=True, map_location="cpu")
    if state["completed_epochs"] != 60 or state["config"] != expected or state["history"] != run["history"]:
        raise ValueError("Checkpoint config/history/epoch differs")
    if state["split_id"] != run["row"]["split_id"]:
        raise ValueError("Checkpoint split differs")
    gen = torch.Generator().manual_seed(0)
    for _ in range(60):
        torch.randperm(1077, generator=gen)
    if not torch.equal(state["order_rng"], gen.get_state()):
        raise ValueError("Checkpoint data-order RNG differs")
    for parameter in state["optimizer"]["state"].values():
        if parameter["step"].item() != 660:
            raise ValueError("Adam update count differs")
    model = DLGN(192, 1000, 4, 10, 10.0, seed=0)
    for i, layer in enumerate(net["layers"]):
        for field in ("ia", "ib"):
            np.testing.assert_array_equal(state["model"][f"layers.{i}.{field}"].numpy(), layer[field])
            np.testing.assert_array_equal(getattr(model.layers[i], field).numpy(), layer[field])
        np.testing.assert_array_equal(state["model"][f"layers.{i}.weights"].argmax(-1).numpy(), layer["gates"])
    model.load_state_dict(state["model"])
    recomputed, torch_scores = evaluate(model, net, x, y, 256)
    if recomputed != m:
        raise ValueError("Checkpoint inference differs from saved metrics")
    np.testing.assert_array_equal(torch_scores, scores)
    if any(digest(folder / name) != h for name, h in hashes.items()):
        raise ValueError("Artifact changed during audit")
    return dict(point(run, control, expected["lambda"]), method=expected["method"],
                layers=diagnostics["layers"], checkpoint_sha256=checkpoint_hash, input_sha256=hashes)


def summarize(plan, points):
    groups = {}
    for method in METHODS.values():
        pts = [p for p in points if p["method"] == method]
        if len(pts) != len(plan["grid"]) or sorted(p["lambda"] for p in pts) != sorted(plan["grid"]):
            raise ValueError("Missing or duplicated grid point")
        best = select(pts)
        trigger = not min(pts, key=lambda p: p["lambda"])["within_1pp"]
        groups[method] = dict(points=pts, selected=best["run_id"] if best else None,
                              selected_lambda=best["lambda"] if best else None,
                              extension_required=trigger, accepted_reference="candidate" if best else "control",
                              descriptive={flag: (select(pts, flag) or {}).get("run_id")
                                           for flag in ("within_0_5pp", "within_0pp")})
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=RESULT / "discovery_v1")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    status = args.out / "status.json"
    status.write_text('{"status":"running"}\n')
    try:
        torch.set_num_threads(1)
        torch.use_deterministic_algorithms(True)
        plan = json.loads(PLAN.read_text())
        for name, h in plan["source_sha256"].items():
            if digest(ROOT / name) != h:
                raise ValueError(f"Frozen source changed: {name}")
        for name, h in plan["control_files_sha256"].items():
            if digest(BASELINE / name) != h:
                raise ValueError(f"Control artifact changed: {name}")
        control_check = check_run(BASELINE, 0)
        control = load_run(BASELINE)
        points = []
        registry = {r["run_id"]: r for r in csv.DictReader((ROOT / "results/research_dec28/run_registry.csv").open())}
        for entry in plan["runs"]:
            p = audit_run(entry, control, plan)
            row = registry[p["run_id"]]
            rawrow = load_run(RAW / p["run_id"])["row"]
            if any(row[k] != str(v) for k, v in rawrow.items() if k in row):
                raise ValueError("Shared registry differs from raw run row")
            points.append(p)
            print(f"checked {p['run_id']}: {p['correct']}/270, loss {p['accuracy_loss_pp']:.3f}pp, reduction {p['switching_reduction_pct']:.3f}%", flush=True)
        groups = summarize(plan, points)
        pending = [method for method, g in groups.items() if g["extension_required"]]
        result = dict(status="conditional_extension_required" if pending else "ready_for_independent_verification",
                      partition="validation", seed=0, control=control_check, methods=groups,
                      selection_rule=plan["selection_rule"], pending_extensions=pending,
                      plan_sha256=digest(PLAN), analysis_source_sha256=digest(Path(__file__)),
                      note="Discovery only; independent review and seeds1–4 confirmation required. No held-out/RTL/energy/novelty claim.")
        (args.out / "summary.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
        lines = ["# Digits A/B/C discovery — awaiting independent review", "",
                 "Seed 0, validation only; 60 epochs, all grid points retained. No energy claim.", "",
                 "| Method | Coefficient | Correct /270 | Loss (pp) | Switching reduction (%) | Within 1 pp | Selected |",
                 "|---|---:|---:|---:|---:|:---:|:---:|"]
        for code, method in METHODS.items():
            g = groups[method]
            for p in g["points"]:
                lines.append(f"| {code} | {p['lambda']:g} | {p['correct']} | {p['accuracy_loss_pp']:.3f} | {p['switching_reduction_pct']:.3f} | {p['within_1pp']} | {p['run_id'] == g['selected']} |")
        lines += ["", f"Conditional weaker-grid methods: {', '.join(pending) or 'none'}.",
                  "Discovery choices are provisional until review; no confirmation or hardware pair selected."]
        (args.out / "summary.md").write_text("\n".join(lines) + "\n")
        status.write_text(json.dumps(dict(status=result["status"], files_sha256={p.name: digest(p) for p in args.out.iterdir() if p != status}), indent=2) + "\n")
    except BaseException as exc:
        status.write_text(json.dumps(dict(status="failed", error=f"{type(exc).__name__}: {exc}"), indent=2) + "\n")
        raise


if __name__ == "__main__":
    main()
