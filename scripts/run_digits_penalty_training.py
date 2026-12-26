"""New Dec28 Digits anchor: deterministic matched A/B/C-capable training.

Preserves the historical DLGN/encoder/split; uses a separately named protocol,
per-epoch records, source/config snapshots and resumable final-epoch checkpoints.
Only training/validation examples are encoded. The historical 450 reserved
Digits images are not evaluated; MNIST/Fashion official tests are never loaded.
"""
import argparse
import contextlib
import csv
import json
from pathlib import Path
import random
import sys
import time

import numpy as np
import torch
from torch.nn import functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.data import thermometer, validation_indices  # noqa: E402
from dlgn.experiment import array_identity, digest  # noqa: E402
from dlgn.model import DLGN  # noqa: E402
from dlgn.mnist_baseline import evaluate  # noqa: E402
from dlgn.penalties import batch_mean_penalty, direct_penalty, epoch_lambda, training_loss  # noqa: E402
from scripts.run_penalty_training import (  # noqa: E402
    SOURCES as PENALTY_SOURCES, SCHEDULES, Tee, atomic_json, environment, now, registry_update)

PROTOCOL = "dec28-digits-penalty-v1"
DATASET = "Digits-sklearn-bundled"
OUT = ROOT / "runs/research_dec28/01_benchmarks/digits_baseline"
SOURCES = (*PENALTY_SOURCES, "scripts/run_digits_penalty_training.py", "scripts/train.py")
FROZEN = dict(dataset=DATASET, width=1000, depth=4, tau=10.0, n_classes=10,
              batch_size=100, learning_rate=0.01, optimizer="Adam", threads=1,
              device="cpu", thresholds=[0.25, 0.5, 0.75], partition_seed=0,
              split_seed=0, reserved_fraction=0.25, validation_fraction=0.2,
              eval_batch_size=256, checkpoint_rule="final epoch; no early stopping or test selection")


def validate_config(c):
    if c.get("protocol_id") != PROTOCOL:
        raise ValueError("Wrong Digits protocol")
    for key, value in FROZEN.items():
        if c.get(key) != value:
            raise ValueError(f"{key} differs from frozen Digits value")
    role = c.get("run_role")
    if role not in ("pilot", "baseline", "discovery", "confirmatory"):
        raise ValueError("Unknown run role")
    if type(c.get("epochs")) is not int or c["epochs"] != (1 if role == "pilot" else 60):
        raise ValueError("Pilot requires 1 epoch; meaningful runs require 60")
    if type(c.get("seed")) is not int or c["seed"] not in (0, 1, 2, 3, 4):
        raise ValueError("Require model seed 0..4")
    if role in ("pilot", "discovery") and c["seed"] != 0:
        raise ValueError("Pilot/discovery uses seed 0")
    if role == "confirmatory" and c["seed"] == 0:
        raise ValueError("Confirmation uses seeds 1..4")
    method, lam = c.get("method"), c.get("lambda")
    if method not in SCHEDULES or c.get("schedule") != SCHEDULES[method]:
        raise ValueError("Unknown method/schedule")
    if type(lam) not in (int, float) or not np.isfinite(lam) or lam < 0:
        raise ValueError("Invalid coefficient")
    if (method == "unregularized") != (lam == 0):
        raise ValueError("Only controls use lambda 0")
    if role in ("pilot", "baseline") and method != "unregularized":
        raise ValueError("This pilot/baseline role requires a control")
    if method != "unregularized" and not c.get("control_run_id"):
        raise ValueError("Candidate requires an explicit matched control")


def load_data(c):
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    d = load_digits()
    labels = np.asarray(d.target, dtype=np.int64)
    pool, reserved = train_test_split(np.arange(len(labels)), test_size=c["reserved_fraction"],
                                    random_state=c["partition_seed"], stratify=labels)
    tr, va = validation_indices(len(pool), labels[pool], c["validation_fraction"], c["split_seed"])
    xpool = thermometer(d.data[pool] / 16.0, c["thresholds"])
    splits = dict(pool=pool, train_local=tr, validation_local=va,
                  train=pool[tr], validation=pool[va], reserved=reserved)
    if (len(tr), len(va), len(reserved), xpool.shape[1]) != (1077, 270, 450, 192):
        raise ValueError("Digits dimensions/split differ from frozen protocol")
    metadata = dict(dataset=DATASET, raw_inputs_identity=array_identity(d.data),
                    raw_labels_identity=array_identity(labels), input_bits=192,
                    train_inputs_identity=array_identity(xpool[tr].astype(bool)),
                    train_labels_identity=array_identity(labels[pool[tr]]),
                    validation_inputs_identity=array_identity(xpool[va].astype(bool)),
                    validation_labels_identity=array_identity(labels[pool[va]]),
                    reserved_evaluated=False, historical_reserved_already_exposed=True,
                    note="Reserved indices retained; reserved pixels not encoded/evaluated. This is not a pristine test set.")
    return xpool[tr], labels[pool[tr]], xpool[va].astype(bool), labels[pool[va]], splits, metadata


def train_epoch(model, optimizer, x, y, generator, c, epoch):
    model.train(); model.set_hard(False)
    lam = epoch_lambda(c["method"], c["lambda"], epoch, c["epochs"])
    order = torch.randperm(len(x), generator=generator)
    ce_total = objective = weighted = raw_a = raw_b = 0.0
    for start in range(0, len(x), c["batch_size"]):
        idx = order[start:start + c["batch_size"]]
        ce = F.cross_entropy(model(x[idx]), y[idx])
        outputs = [l.last_out for l in model.layers]
        loss, raw = training_loss(ce, c["method"], lam, outputs)
        if not torch.isfinite(loss):
            raise ValueError("Nonfinite objective")
        optimizer.zero_grad(); loss.backward()
        if any(p.grad is None or not torch.isfinite(p.grad).all() for p in model.parameters()):
            raise ValueError("Missing/nonfinite gradient")
        optimizer.step()
        with torch.no_grad():
            detached = [v.detach() for v in outputs]
            a, b = batch_mean_penalty(detached), direct_penalty(detached)
            raw_a += a.item() * len(idx)
            raw_b += (b.item() if b is not None else 0.0) * len(idx)
        ce_total += ce.item() * len(idx)
        objective += loss.item() * len(idx)
        weighted += (lam * raw.item() if raw is not None else 0.0) * len(idx)
    return dict(lambda_epoch=lam, train_loss=ce_total / len(x), train_objective=objective / len(x),
                weighted_penalty=weighted / len(x), raw_batch_mean_penalty=raw_a / len(x),
                raw_direct_penalty=raw_b / len(x), order_id=array_identity(order.numpy()))


def run(config_path, run_id, output_root=OUT, ledger_root=ROOT / "results/research_dec28", resume=False):
    c = json.loads(Path(config_path).read_text()); validate_config(c)
    if not run_id or Path(run_id).name != run_id or run_id in (".", ".."):
        raise ValueError("Run ID must be a simple name")
    folder, registry = Path(output_root) / run_id, Path(ledger_root) / "run_registry.csv"
    initial = {name: digest(ROOT / name) for name in SOURCES}
    if resume:
        if json.loads((folder / "status.json").read_text())["status"] == "complete":
            raise ValueError("Cannot resume completed run")
        if json.loads((folder / "config.json").read_text()) != c:
            raise ValueError("Resume configuration differs")
        if json.loads((folder / "provenance.json").read_text())["sources"] != initial:
            raise ValueError("Resume sources differ")
        if json.loads((folder / "checkpoint_manifest.json").read_text())["sha256"] != digest(folder / "checkpoint.pt"):
            raise ValueError("Resume checkpoint hash differs")
        row = json.loads((folder / "registry_row.json").read_text())
        attempts = folder / "attempts"; attempts.mkdir(exist_ok=True)
        atomic_json(attempts / f"{time.time_ns()}.json", dict(previous_status=json.loads((folder / "status.json").read_text()),
                                                           previous_row=row, resumed_at=now()))
    else:
        if registry.exists() and any(r["run_id"] == run_id for r in csv.DictReader(registry.open())):
            raise ValueError("Run ID already in registry")
        folder.mkdir(parents=True, exist_ok=False)
        for name in SOURCES:
            dest = folder / "sources" / name
            dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes((ROOT / name).read_bytes())
        atomic_json(folder / "config.json", c)
        atomic_json(folder / "provenance.json", dict(sources=initial, config_sha256=digest(Path(config_path)),
                                                     command=sys.argv, created=now()))
        row = dict(run_id=run_id, step_id="dec28:1.4" if c["run_role"] in ("pilot", "baseline") else "dec28:2-digits",
                   status="running", dataset=DATASET, architecture_id="d4-w1000-tau10", input_bits=192,
                   num_gates=4000, method=c["method"], **{"lambda": "" if c["method"] == "gradual_batch_mean" else c["lambda"]},
                   lambda_max=c["lambda"] if c["method"] == "gradual_batch_mean" else "", schedule=c["schedule"],
                   seed=c["seed"], epochs=c["epochs"], batch_size=c["batch_size"], learning_rate=c["learning_rate"],
                   optimizer="Adam", config_path=str(config_path), device="cpu", start_time=now(),
                   eval_partition="validation", baseline_run_id=c.get("control_run_id", ""),
                   artifact_path=str(folder), run_role=c["run_role"], error_or_notes="Reserved Digits and official benchmark tests not evaluated")
    row["status"] = "running"
    registry_update(registry, row); atomic_json(folder / "registry_row.json", row)
    atomic_json(folder / "status.json", dict(status="running", updated=now()))
    start = time.perf_counter()
    prior_runtime = 0.0
    try:
        torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
        random.seed(c["seed"]); np.random.seed(c["seed"]); torch.manual_seed(c["seed"])
        env = environment(); atomic_json(folder / ("resume_environment.json" if resume else "environment.json"), env)
        row["git_commit"] = env["git_commit"]
        xtr, ytr, xval, yval, splits, metadata = load_data(c)
        split_id = array_identity(np.concatenate([splits[k] for k in ("train", "validation", "reserved")]))
        if resume and (json.loads((folder / "dataset.json").read_text()) != metadata or row["split_id"] != split_id):
            raise ValueError("Resume dataset/split differs")
        atomic_json(folder / "dataset.json", metadata); np.savez(folder / "split_indices.npz", **splits)
        np.save(folder / "x_validation_bits.npy", xval); np.save(folder / "y_validation.npy", yval)
        row.update(split_id=split_id, eval_order_id=array_identity(xval), eval_n=len(xval))
        model = DLGN(192, 1000, 4, 10, 10.0, seed=c["seed"])
        row["init_hash"] = array_identity(np.concatenate([p.detach().numpy().ravel() for p in model.parameters()]))
        row["connectivity_hash"] = array_identity(np.concatenate([v.numpy() for l in model.layers for v in (l.ia, l.ib)]))
        optimizer = torch.optim.Adam(model.parameters(), lr=0.01)
        generator = torch.Generator().manual_seed(c["seed"])
        history, completed, prior_runtime = [], 0, 0.0
        if resume:
            state = torch.load(folder / "checkpoint.pt", map_location="cpu", weights_only=True)
            if state["config"] != c or state["split_id"] != split_id:
                raise ValueError("Checkpoint config/split differs")
            model.load_state_dict(state["model"]); optimizer.load_state_dict(state["optimizer"])
            generator.set_state(state["order_rng"]); torch.set_rng_state(state["torch_rng"])
            history, completed, prior_runtime = state["history"], state["completed_epochs"], state["runtime_s"]
            if not 1 <= completed <= c["epochs"] or [r["epoch"] for r in history] != list(range(1, completed + 1)):
                raise ValueError("Checkpoint epoch/history differs")
            metrics = json.loads((folder / "metrics.json").read_text())
            if completed == c["epochs"] and any(history[-1].get(k) != v for k, v in metrics.items()):
                raise ValueError("Final checkpoint metrics/history differs")
        x, y = torch.from_numpy(xtr), torch.from_numpy(ytr)
        for epoch in range(completed + 1, c["epochs"] + 1):
            epoch_start = time.perf_counter()
            record = train_epoch(model, optimizer, x, y, generator, c, epoch)
            net = model.to_json(folder / "model.json")
            metrics, scores = evaluate(model, net, xval, yval, c["eval_batch_size"])
            record.update(epoch=epoch, seconds=time.perf_counter() - epoch_start, **metrics)
            history.append(record)
            atomic_json(folder / "history.json", history); atomic_json(folder / "metrics.json", metrics)
            np.save(folder / "validation_scores.npy", scores); np.save(folder / "validation_classes.npy", scores.argmax(1))
            state = dict(config=c, split_id=split_id, completed_epochs=epoch, model=model.state_dict(),
                         optimizer=optimizer.state_dict(), order_rng=generator.get_state(), torch_rng=torch.get_rng_state(),
                         history=history, runtime_s=prior_runtime + time.perf_counter() - start)
            torch.save(state, folder / "checkpoint.tmp"); (folder / "checkpoint.tmp").replace(folder / "checkpoint.pt")
            atomic_json(folder / "checkpoint_manifest.json", dict(epoch=epoch, sha256=digest(folder / "checkpoint.pt")))
            row.update({k: v for k, v in metrics.items() if k in ("eval_n", "correct", "soft_accuracy_pct", "hard_accuracy_pct", "hard_toggle_rate", "hard_total_toggles", "toggles_per_pair")})
            row.update(runtime_s=state["runtime_s"], error_or_notes=f"{c['run_role']}; completed {epoch}/{c['epochs']}; reserved/test not evaluated")
            atomic_json(folder / "registry_row.json", row); registry_update(registry, row)
            print(json.dumps(record), flush=True)
        if initial != {name: digest(ROOT / name) for name in SOURCES}:
            raise ValueError("Sources changed during run")
        atomic_json(folder / "manifest.json", dict(files={p.name: digest(p) for p in folder.iterdir()
                    if p.is_file() and p.name not in ("status.json", "registry_row.json")}, sources=initial))
        row.update(status="complete", end_time=now(), error_or_notes="Final fixed-budget checkpoint; reserved/test not evaluated")
        atomic_json(folder / "status.json", dict(status="complete", updated=now(), manifest_sha256=digest(folder / "manifest.json")))
        return metrics
    except BaseException as exc:
        row.update(status="failed", end_time=now(), runtime_s=prior_runtime + time.perf_counter() - start,
                   error_or_notes=f"{type(exc).__name__}: {exc}")
        atomic_json(folder / "status.json", dict(status="failed", error=row["error_or_notes"], updated=now()))
        raise
    finally:
        atomic_json(folder / "registry_row.json", row); registry_update(registry, row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True); parser.add_argument("--run-id", required=True)
    parser.add_argument("--output-root", type=Path, default=OUT)
    parser.add_argument("--ledger-root", type=Path, default=ROOT / "results/research_dec28")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    logdir = args.output_root / "invocations"; logdir.mkdir(parents=True, exist_ok=True)
    with (logdir / f"{time.time_ns()}.log").open("x") as log:
        with contextlib.redirect_stdout(Tee(sys.stdout, log)), contextlib.redirect_stderr(Tee(sys.stderr, log)):
            run(args.config, args.run_id, args.output_root, args.ledger_root, args.resume)


if __name__ == "__main__":
    main()
