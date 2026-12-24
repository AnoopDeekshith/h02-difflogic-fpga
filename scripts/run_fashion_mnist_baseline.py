"""Isolated Step 1.2 derivative of the verified MNIST runner.

The model/training/evaluation algorithm is unchanged; dataset and provenance
metadata are separate so the frozen Step 1.1 source stays intact.

Run only Dec-28 Step 1.2; no official-test loading or penalty conditions.

Example: .venv/bin/python scripts/run_fashion_mnist_baseline.py --config
configs/research_dec28/fashion_mnist_baseline_v1.json --run-id fashion-mnist-discovery-s0 --download
"""
import argparse
import contextlib
import csv
from datetime import datetime, timezone
import fcntl
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
import time
import traceback
from urllib.error import URLError

import numpy as np
import torch
from torch.nn import functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.data import validation_indices
from dlgn.experiment import array_identity, digest
from dlgn.mnist_baseline import BaselineDLGN, encode, evaluate
from dlgn.fashion_mnist_baseline import load_training

SOURCES = ("scripts/run_fashion_mnist_baseline.py", "dlgn/fashion_mnist_baseline.py", "dlgn/mnist_baseline.py", "dlgn/model.py",
           "dlgn/gates.py", "dlgn/hard.py", "dlgn/data.py", "dlgn/experiment.py")
FIELDS = "run_id,step_id,status,dataset,split_id,architecture_id,input_bits,num_gates,method,lambda,lambda_max,schedule,seed,epochs,batch_size,learning_rate,optimizer,init_hash,connectivity_hash,config_path,git_commit,device,start_time,end_time,runtime_s,eval_partition,eval_order_id,eval_n,correct,soft_accuracy_pct,hard_accuracy_pct,hard_toggle_rate,hard_total_toggles,toggles_per_pair,baseline_run_id,accuracy_loss_pp,switching_reduction_pct,within_1pp,artifact_path,error_or_notes".split(",")
FIELDS.append("run_role")


def now():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def command(args):
    try:
        p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=20)
        return dict(command=args, returncode=p.returncode, stdout=p.stdout.strip(), stderr=p.stderr.strip())
    except (OSError, subprocess.TimeoutExpired) as exc:
        return dict(command=args, error=str(exc))


def environment():
    return dict(timestamp=now(), python=sys.version, platform=platform.platform(),
                machine=platform.machine(), logical_cpus=os.cpu_count(),
                torch=str(torch.__version__), cuda_available=torch.cuda.is_available(),
                cuda_devices=torch.cuda.device_count(), mps_available=torch.backends.mps.is_available(),
                gpu_memory_bytes=None, memory_note="CPU run; GPU memory N/A. Host RAM query may be unavailable.",
                packages={p: importlib.metadata.version(p) for p in ("torch", "numpy", "scikit-learn", "pytest")},
                deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
                threads=torch.get_num_threads(),
                tools=[command(c) for c in (["yosys", "-V"], ["nextpnr-ice40", "--version"],
                                            ["iverilog", "-V"], ["icepack", "-h"])],
                host_memory=command(["sysctl", "-n", "hw.memsize"]),
                git_commit=command(["git", "rev-parse", "HEAD"])["stdout"],
                git_status=command(["git", "status", "--short"]),
                pip_freeze=command([sys.executable, "-m", "pip", "freeze"]))


def registry_update(path, row):
    """Serialize writers and atomically replace the complete CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        rows = list(csv.DictReader(path.open())) if path.exists() else []
        if any(r["run_id"] == row["run_id"] and
               (r["dataset"] != row["dataset"] or r["step_id"] != row["step_id"]) for r in rows):
            raise ValueError("Cannot overwrite a run from another dataset or step")
        rows = [r for r in rows if r["run_id"] != row["run_id"]] + [row]
        temporary = path.with_suffix(".tmp")
        with temporary.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        temporary.replace(path)


def validate_config(c):
    if c["dataset"] != "Fashion-MNIST-official-training-only":
        raise ValueError("Step 1.2 requires Fashion-MNIST training data")
    if c["protocol_id"] != "dec28-fashion-mnist-baseline-v1" or c["method"] != "unregularized" or c["lambda"] != 0:
        raise ValueError("Step 1.2 supports only the unregularized v1 protocol")
    if c["run_role"] not in ("smoke", "baseline"):
        raise ValueError("Explicit smoke or baseline run role required")
    if c["run_role"] == "smoke" and c["epochs"] != 1:
        raise ValueError("Smoke config must use one epoch")
    if c["run_role"] == "baseline" and c["epochs"] != 60:
        raise ValueError("The frozen baseline protocol requires 60 epochs")
    for name in ("width", "depth", "epochs", "batch_size", "eval_batch_size", "threads", "validation_n"):
        if type(c[name]) is not int or c[name] <= 0:
            raise ValueError(f"{name} must be a positive integer")
    if c["width"] % 10 or c["encoding"] != "uint8-ge128-row-major-784" or c["device"] != "cpu":
        raise ValueError("Invalid dimensions, encoding or unsupported device")
    if any(not np.isfinite(c[k]) or c[k] <= 0 for k in ("tau", "learning_rate")):
        raise ValueError("Temperature and learning rate must be finite and positive")


def run(config_path, run_id, data_root, output_root, ledger_root, download=False, resume=False):
    c = json.loads(Path(config_path).read_text())
    validate_config(c)
    if not run_id or Path(run_id).name != run_id or run_id in (".", ".."):
        raise ValueError("run-id must be a simple directory name")
    folder = Path(output_root) / run_id
    registry = Path(ledger_root) / "run_registry.csv"
    if not resume and registry.exists():
        if any(r["run_id"] == run_id for r in csv.DictReader(registry.open())):
            raise ValueError("Run ID already exists in the shared registry")
    if resume:
        if json.loads((folder / "config.json").read_text()) != c:
            raise ValueError("Resume configuration differs")
        if json.loads((folder / "status.json").read_text())["status"] == "complete":
            raise ValueError("Cannot resume a completed run")
        provenance = json.loads((folder / "provenance.json").read_text())
        if provenance["sources"] != {s: digest(ROOT / s) for s in SOURCES}:
            raise ValueError("Resume sources differ from original run")
        checkpoint_manifest = json.loads((folder / "checkpoint_manifest.json").read_text())
        if checkpoint_manifest["sha256"] != digest(folder / "checkpoint.pt"):
            raise ValueError("Resume checkpoint hash differs")
        row = json.loads((folder / "registry_row.json").read_text())
    else:
        folder.mkdir(parents=True, exist_ok=False)
        row = dict(run_id=run_id, step_id="dec28:1.2", status="running", dataset="Fashion-MNIST",
                   run_role=c["run_role"],
                   architecture_id=f"d{c['depth']}-w{c['width']}-tau{c['tau']}",
                   input_bits=784, num_gates=c["width"]*c["depth"], method="unregularized",
                   **{"lambda": 0}, seed=c["seed"], epochs=c["epochs"], batch_size=c["batch_size"],
                   learning_rate=c["learning_rate"], optimizer="Adam", config_path=str(config_path),
                   device="cpu", start_time=now(), eval_partition="validation",
                   artifact_path=str(folder), error_or_notes="Official test locked; discovery only")
        atomic_json(folder / "config.json", c)
        snapshots = folder / "sources"
        for name in SOURCES:
            dest = snapshots / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((ROOT / name).read_bytes())
        atomic_json(folder / "provenance.json", dict(sources={s: digest(ROOT / s) for s in SOURCES},
                    command=sys.argv, created=now()))
    row["status"] = "running"
    atomic_json(folder / "registry_row.json", row)
    registry_update(registry, row)
    atomic_json(folder / "status.json", dict(status="running", updated=now()))
    started = time.perf_counter()
    try:
        torch.set_num_threads(c["threads"])
        torch.use_deterministic_algorithms(True)
        random.seed(c["seed"])
        np.random.seed(c["seed"])
        torch.manual_seed(c["seed"])
        env = environment()
        atomic_json(folder / ("resume_environment.json" if resume else "environment.json"), env)
        row["git_commit"] = env["git_commit"]
        images, labels, dataset = load_training(data_root, download=download)
        if c["validation_n"] >= len(labels):
            raise ValueError("Validation partition exhausts training pool")
        tr, va = validation_indices(len(labels), labels, c["validation_n"]/len(labels), c["split_seed"])
        x = encode(images)
        del images
        split_id = array_identity(np.concatenate([tr, va]))
        row["split_id"] = split_id
        if resume:
            archived_data = json.loads((folder / "dataset.json").read_text())
            if (archived_data["encoded_inputs_identity"] != array_identity(x)
                    or archived_data["labels_identity"] != array_identity(labels)):
                raise ValueError("Resume encoded dataset or labels differ")
        np.savez(folder / "split_indices.npz", train=tr, validation=va)
        atomic_json(folder / "dataset.json", dict(resources=dataset, dataset="Fashion-MNIST", protocol_id=c["protocol_id"], official_test_accessed=False,
                    split_id=split_id, train_n=len(tr), validation_n=len(va),
                    split_seed=c["split_seed"], stratified=True,
                    train_identity=array_identity(tr), validation_identity=array_identity(va),
                    train_class_counts=np.bincount(labels[tr], minlength=10).tolist(),
                    validation_class_counts=np.bincount(labels[va], minlength=10).tolist(),
                    encoding=c["encoding"], encoded_inputs_identity=array_identity(x),
                    labels_identity=array_identity(labels)))
        xtr = torch.from_numpy(x[tr].astype(np.float32))
        ytr = torch.from_numpy(labels[tr])
        xval, yval = x[va], labels[va]
        np.save(folder / "x_validation_bits.npy", xval)
        np.save(folder / "y_validation.npy", yval)
        model = BaselineDLGN(784, c["width"], c["depth"], 10, c["tau"], seed=c["seed"])
        opt = torch.optim.Adam(model.parameters(), lr=c["learning_rate"])
        generator = torch.Generator().manual_seed(c["seed"])
        history, completed, prior_runtime = [], 0, 0
        row["init_hash"] = array_identity(np.concatenate([p.detach().numpy().ravel() for p in model.parameters()]))
        row["connectivity_hash"] = array_identity(np.concatenate([v.numpy() for l in model.layers for v in (l.ia, l.ib)]))
        if resume:
            state = torch.load(folder / "checkpoint.pt", weights_only=False, map_location="cpu")
            if state["config"] != c or state["split_id"] != split_id:
                raise ValueError("Resume checkpoint config/data differs")
            model.load_state_dict(state["model"])
            opt.load_state_dict(state["optimizer"])
            generator.set_state(state["order_rng"])
            torch.set_rng_state(state["torch_rng"])
            completed, history, prior_runtime = state["completed_epochs"], state["history"], state["runtime_s"]
        for epoch in range(completed+1, c["epochs"]+1):
            model.train()
            model.set_hard(False)
            order = torch.randperm(len(tr), generator=generator)
            loss_total = 0.
            epoch_start = time.perf_counter()
            for start in range(0, len(tr), c["batch_size"]):
                idx = order[start:start+c["batch_size"]]
                loss = F.cross_entropy(model(xtr[idx]), ytr[idx])
                if not torch.isfinite(loss):
                    raise ValueError("Nonfinite training loss")
                opt.zero_grad()
                loss.backward()
                if start == 0 and any(p.grad is None or not torch.isfinite(p.grad).all() for p in model.parameters()):
                    raise ValueError("Missing or nonfinite gradient")
                opt.step()
                loss_total += loss.item()*len(idx)
            net = model.to_json(folder / "model.json")
            metrics, scores = evaluate(model, net, xval, yval, c["eval_batch_size"])
            record = dict(epoch=epoch, train_loss=loss_total/len(tr),
                          seconds=time.perf_counter()-epoch_start, order_id=array_identity(order.numpy()), **metrics)
            history.append(record)
            atomic_json(folder / "history.json", history)
            atomic_json(folder / "metrics.json", metrics)
            np.save(folder / "validation_scores.npy", scores)
            np.save(folder / "validation_classes.npy", scores.argmax(1))
            state = dict(config=c, split_id=split_id, completed_epochs=epoch,
                         model=model.state_dict(), optimizer=opt.state_dict(),
                         order_rng=generator.get_state(), torch_rng=torch.get_rng_state(),
                         history=history, runtime_s=prior_runtime+time.perf_counter()-started)
            torch.save(state, folder / "checkpoint.tmp")
            (folder / "checkpoint.tmp").replace(folder / "checkpoint.pt")
            atomic_json(folder / "checkpoint_manifest.json", dict(sha256=digest(folder / "checkpoint.pt"), epoch=epoch))
            row.update({k:v for k,v in metrics.items() if k in FIELDS})
            row["runtime_s"] = state["runtime_s"]
            row["error_or_notes"] = f"Discovery; completed {epoch}/{c['epochs']} epochs; official test locked"
            atomic_json(folder / "registry_row.json", row)
            registry_update(registry, row)
            print(json.dumps(record), flush=True)
        initial = json.loads((folder / "provenance.json").read_text())["sources"]
        if initial != {s:digest(ROOT / s) for s in SOURCES}:
            raise ValueError("Source files changed during the run")
        atomic_json(folder / "manifest.json", dict(
            files={p.name:digest(p) for p in folder.iterdir() if p.is_file() and p.name not in
                   ("manifest.json", "stdout.log", "status.json", "registry_row.json")}, sources=initial))
        row.update(status="complete", end_time=now(), error_or_notes="Final fixed-budget checkpoint; official test locked")
        atomic_json(folder / "status.json", dict(status="complete", updated=now(),
                    manifest_sha256=digest(folder / "manifest.json")))
        return metrics
    except BaseException as exc:
        status = "blocked" if isinstance(exc, (FileNotFoundError, URLError)) else "failed"
        row.update(status=status, end_time=now(), runtime_s=time.perf_counter()-started,
                   error_or_notes=f"{type(exc).__name__}: {exc}")
        (folder / "error.log").write_text(traceback.format_exc())
        atomic_json(folder / "status.json", dict(status=status, error=row["error_or_notes"], updated=now()))
        raise
    finally:
        atomic_json(folder / "registry_row.json", row)
        registry_update(registry, row)


class Tee(io.TextIOBase):
    def __init__(self, *streams):
        self.streams = streams
    def write(self, value):
        for stream in self.streams:
            stream.write(value)
            stream.flush()
        return len(value)
    def flush(self):
        for stream in self.streams:
            stream.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--data-root", default="runs/research_dec28/data/fashion_mnist")
    parser.add_argument("--output-root", default="runs/research_dec28/01_benchmarks/fashion_mnist_baseline")
    parser.add_argument("--ledger-root", default="results/research_dec28")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    # Keep logging outside the run directory so existing-run rejection cannot
    # alter a previous run. Each invocation gets its own raw transcript.
    logdir = Path(args.output_root) / "invocations"
    logdir.mkdir(parents=True, exist_ok=True)
    with (logdir / f"{time.time_ns()}.log").open("x") as log:
        with contextlib.redirect_stdout(Tee(sys.stdout, log)), contextlib.redirect_stderr(Tee(sys.stderr, log)):
            try:
                run(args.config, args.run_id, args.data_root, args.output_root,
                    args.ledger_root, args.download, args.resume)
            except BaseException:
                traceback.print_exc()
                raise SystemExit(1)


if __name__ == "__main__":
    main()
