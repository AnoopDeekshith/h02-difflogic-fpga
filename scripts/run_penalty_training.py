"""Dec-28 Step 2: train one MNIST, Fashion-MNIST or CIFAR-10 DLGN with a switching penalty.

Derived from the verified Step 1.2 runner. Data, split, encoding, model,
initialisation, batch order, optimizer and evaluation are unchanged; the only
difference is the optional penalty term from `dlgn.penalties`. When the
applied coefficient is 0 the loss is exactly the cross-entropy (no penalty
graph), so lambda-0 training is the control objective. Official test data are
never loaded.

Example: .venv/bin/python scripts/run_penalty_training.py --config
configs/research_dec28/penalty_v1/mnist-s0-direct-l0.1.json --run-id mnist-s0-direct-l0.1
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
from dlgn import cifar10, mnist_baseline, fashion_mnist_baseline
from dlgn.mnist_baseline import BaselineDLGN, encode, evaluate
from dlgn.penalties import METHODS, batch_mean_penalty, direct_penalty, epoch_lambda, training_loss

SOURCES = ("scripts/run_penalty_training.py", "dlgn/penalties.py", "dlgn/fashion_mnist_baseline.py",
           "dlgn/mnist_baseline.py", "dlgn/model.py", "dlgn/gates.py", "dlgn/hard.py",
           "dlgn/data.py", "dlgn/experiment.py")
FIELDS = "run_id,step_id,status,dataset,split_id,architecture_id,input_bits,num_gates,method,lambda,lambda_max,schedule,seed,epochs,batch_size,learning_rate,optimizer,init_hash,connectivity_hash,config_path,git_commit,device,start_time,end_time,runtime_s,eval_partition,eval_order_id,eval_n,correct,soft_accuracy_pct,hard_accuracy_pct,hard_toggle_rate,hard_total_toggles,toggles_per_pair,baseline_run_id,accuracy_loss_pp,switching_reduction_pct,within_1pp,artifact_path,error_or_notes".split(",")
FIELDS.append("run_role")

PROTOCOL = "dec28-penalty-v1"
DATASETS = {  # config dataset -> (registry name, loader)
    "MNIST-official-training-only": ("MNIST", mnist_baseline.load_training),
    "CIFAR-10-official-training-only": ("CIFAR-10", cifar10.load_training),
    "Fashion-MNIST-official-training-only": ("Fashion-MNIST", fashion_mnist_baseline.load_training),
}
SCHEDULES = {"unregularized": "none", "batch_mean": "constant", "direct": "constant",
             "gradual_batch_mean": "warmup20-ramp40-hold40"}
ROLES = {"equivalence": ("dec28:2.0-equivalence", 1), "discovery": ("dec28:2.5", 60),
         "confirmatory": ("dec28:2.6", 60)}
# Frozen settings shared with the Step 1.1/1.2 baselines (protocol_freeze.json).
FROZEN = dict(encoding="uint8-ge128-row-major-784", validation_n=10000, split_seed=0, width=8000,
              depth=6, tau=10.0, batch_size=100, eval_batch_size=256, learning_rate=0.01,
              threads=1, device="cpu")


CIFAR_DATASET = "CIFAR-10-official-training-only"
CIFAR_PROTOCOL = "dec28-cifar10-v2"
CIFAR_EPOCHS = 40
CIFAR_SETTINGS = dict(FROZEN, encoding=cifar10.ENCODING, validation_n=5000,
                      width=12000, depth=4, tau=1/0.03)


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
                gpu_memory_bytes=None, memory_note="CPU run; GPU memory N/A.",
                packages={p: importlib.metadata.version(p) for p in ("torch", "numpy", "scikit-learn", "pytest")},
                deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
                threads=torch.get_num_threads(),
                host_memory=command(["sysctl", "-n", "hw.memsize"] if sys.platform == "darwin"
                                    else ["grep", "MemTotal", "/proc/meminfo"]),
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
    is_cifar = c.get("dataset") == CIFAR_DATASET
    protocol = CIFAR_PROTOCOL if is_cifar else PROTOCOL
    if c.get("protocol_id") != protocol or c.get("dataset") not in DATASETS:
        raise ValueError("Dataset and protocol must match")
    for k, v in (CIFAR_SETTINGS if is_cifar else FROZEN).items():
        if c.get(k) != v:
            raise ValueError(f"{k} must equal the frozen baseline value {v!r}")
    role = c.get("run_role")
    if role not in ROLES:
        raise ValueError("Unknown training role")
    epochs = CIFAR_EPOCHS if is_cifar and role != "equivalence" else ROLES[role][1]
    if c.get("epochs") != epochs:
        raise ValueError(f"{role} must use {epochs} epochs")
    if c.get("method") not in METHODS or c.get("schedule") != SCHEDULES[c["method"]]:
        raise ValueError("Unknown method or schedule does not match method")
    lam = c.get("lambda")
    if type(lam) not in (int, float) or not np.isfinite(lam) or lam < 0:
        raise ValueError("lambda must be finite and >= 0")
    if (c["method"] == "unregularized") != (lam == 0):
        raise ValueError("Only the unregularized control uses lambda 0")
    if c["run_role"] == "discovery" and c["seed"] != 0:
        raise ValueError("Discovery uses seed 0 only")
    if c["run_role"] == "confirmatory" and c["seed"] not in (1, 2, 3, 4):
        raise ValueError("Confirmatory seeds are 1-4")
    if type(c.get("seed")) is not int:
        raise ValueError("seed must be an integer")


def run(config_path, run_id, data_root, output_root, ledger_root, resume=False):
    c = json.loads(Path(config_path).read_text())
    validate_config(c)
    if not run_id or Path(run_id).name != run_id or run_id in (".", ".."):
        raise ValueError("run-id must be a simple directory name")
    dataset_name, load_training = DATASETS[c["dataset"]]
    is_cifar = c["dataset"] == CIFAR_DATASET
    sources = SOURCES
    if is_cifar:
        sources += ("dlgn/cifar10.py", "dlgn/cifar_cpu.cpp", "dlgn/cifar_cpu.py",
                    "scripts/run_cifar10.py")
    step_id = ROLES[c["run_role"]][0]
    if is_cifar and c["run_role"] == "discovery" and c["method"] == "unregularized":
        step_id = "dec28:1.3"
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
        if provenance["sources"] != {s: digest(ROOT / s) for s in sources}:
            raise ValueError("Resume sources differ from original run")
        checkpoint_manifest = json.loads((folder / "checkpoint_manifest.json").read_text())
        if checkpoint_manifest["sha256"] != digest(folder / "checkpoint.pt"):
            raise ValueError("Resume checkpoint hash differs")
        row = json.loads((folder / "registry_row.json").read_text())
    else:
        folder.mkdir(parents=True, exist_ok=False)
        gradual = c["method"] == "gradual_batch_mean"
        row = dict(run_id=run_id, step_id=step_id, status="running", dataset=dataset_name,
                   run_role=c["run_role"], architecture_id=f"d{c['depth']}-w{c['width']}-tau{c['tau']}",
                   input_bits=9216 if is_cifar else 784, num_gates=c["width"]*c["depth"], method=c["method"],
                   **{"lambda": "" if gradual else c["lambda"]},
                   lambda_max=c["lambda"] if gradual else "", schedule=c["schedule"],
                   seed=c["seed"], epochs=c["epochs"], batch_size=c["batch_size"],
                   learning_rate=c["learning_rate"], optimizer="Adam", config_path=str(config_path),
                   device="cpu", start_time=now(), eval_partition="validation",
                   baseline_run_id=c.get("control_run_id", ""), artifact_path=str(folder),
                   error_or_notes="Official test locked")
        atomic_json(folder / "config.json", c)
        snapshots = folder / "sources"
        for name in sources:
            dest = snapshots / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes((ROOT / name).read_bytes())
        atomic_json(folder / "provenance.json", dict(sources={s: digest(ROOT / s) for s in sources},
                    config_sha256=digest(Path(config_path)), command=sys.argv, created=now()))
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
        images, labels, resources = load_training(data_root, download=False)
        tr, va = validation_indices(len(labels), labels, c["validation_n"]/len(labels), c["split_seed"])
        x = cifar10.encode(images) if is_cifar else encode(images)
        del images
        split_id = array_identity(np.concatenate([tr, va]))
        row["split_id"] = split_id
        if resume:
            archived = json.loads((folder / "dataset.json").read_text())
            if (archived["encoded_inputs_identity"] != array_identity(x)
                    or archived["labels_identity"] != array_identity(labels)):
                raise ValueError("Resume encoded dataset or labels differ")
        np.savez(folder / "split_indices.npz", train=tr, validation=va)
        atomic_json(folder / "dataset.json", dict(resources=resources, dataset=dataset_name,
                    protocol_id=c["protocol_id"], official_test_accessed=False,
                    split_id=split_id, train_n=len(tr), validation_n=len(va),
                    split_seed=c["split_seed"], stratified=True,
                    train_identity=array_identity(tr), validation_identity=array_identity(va),
                    train_class_counts=np.bincount(labels[tr], minlength=10).tolist(),
                    validation_class_counts=np.bincount(labels[va], minlength=10).tolist(),
                    encoding=c["encoding"], encoded_inputs_identity=array_identity(x),
                    labels_identity=array_identity(labels)))
        # Keep CIFAR-10 in Boolean form until each batch to save ~1.2 GB.
        xtr = torch.from_numpy(x[tr] if is_cifar else x[tr].astype(np.float32))
        ytr = torch.from_numpy(labels[tr])
        xval, yval = x[va], labels[va]
        del x
        np.save(folder / "x_validation_bits.npy", xval)
        np.save(folder / "y_validation.npy", yval)
        model_cls = BaselineDLGN
        if is_cifar:
            from dlgn.cifar_cpu import CpuDLGN
            model_cls = CpuDLGN
        model = model_cls(xtr.shape[1], c["width"], c["depth"], 10, c["tau"], seed=c["seed"])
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
            lam_e = epoch_lambda(c["method"], c["lambda"], epoch, c["epochs"])
            order = torch.randperm(len(tr), generator=generator)
            ce_total = objective_total = weighted_total = raw_a_total = raw_b_total = 0.
            epoch_start = time.perf_counter()
            for start in range(0, len(tr), c["batch_size"]):
                idx = order[start:start+c["batch_size"]]
                ce = F.cross_entropy(model(xtr[idx].float()), ytr[idx])
                outputs = [l.last_out for l in model.layers]
                loss, raw = training_loss(ce, c["method"], lam_e, outputs)
                if not torch.isfinite(loss):
                    raise ValueError("Nonfinite training loss")
                opt.zero_grad()
                loss.backward()
                if start == 0 and any(p.grad is None or not torch.isfinite(p.grad).all() for p in model.parameters()):
                    raise ValueError("Missing or nonfinite gradient")
                opt.step()
                # Diagnostics only: both raw surrogates on detached outputs, for every method.
                with torch.no_grad():
                    detached = [o.detach() for o in outputs]
                    raw_a_total += batch_mean_penalty(detached).item()*len(idx)
                    b = direct_penalty(detached)
                    raw_b_total += (b.item() if b is not None else 0.)*len(idx)
                ce_total += ce.item()*len(idx)
                objective_total += loss.item()*len(idx)
                weighted_total += (lam_e*raw.item() if raw is not None else 0.)*len(idx)
            net = model.to_json(folder / "model.json")
            metrics, scores = evaluate(model, net, xval, yval, c["eval_batch_size"])
            n = len(tr)
            record = dict(epoch=epoch, lambda_epoch=lam_e, train_loss=ce_total/n,
                          train_objective=objective_total/n, weighted_penalty=weighted_total/n,
                          raw_batch_mean_penalty=raw_a_total/n, raw_direct_penalty=raw_b_total/n,
                          seconds=time.perf_counter()-epoch_start, order_id=array_identity(order.numpy()),
                          **metrics)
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
            row.update({k: v for k, v in metrics.items() if k in FIELDS})
            row["runtime_s"] = state["runtime_s"]
            row["error_or_notes"] = f"{c['run_role']}; completed {epoch}/{c['epochs']} epochs; official test locked"
            atomic_json(folder / "registry_row.json", row)
            registry_update(registry, row)
            print(json.dumps(record), flush=True)
        initial = json.loads((folder / "provenance.json").read_text())["sources"]
        if initial != {s: digest(ROOT / s) for s in sources}:
            raise ValueError("Source files changed during the run")
        atomic_json(folder / "manifest.json", dict(
            files={p.name: digest(p) for p in folder.iterdir() if p.is_file() and p.name not in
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
    parser.add_argument("--data-root", help="Default: runs/research_dec28/data/<mnist|fashion_mnist>")
    parser.add_argument("--output-root", default="runs/research_dec28/02_penalty_sweeps")
    parser.add_argument("--ledger-root", default="results/research_dec28")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.data_root is None:
        dataset = json.loads(Path(args.config).read_text()).get("dataset", "")
        data_name = "fashion_mnist" if dataset.startswith("Fashion") else "mnist"
        if dataset == CIFAR_DATASET:
            data_name = "cifar10"
        args.data_root = "runs/research_dec28/data/" + data_name
    logdir = Path(args.output_root) / "invocations"
    logdir.mkdir(parents=True, exist_ok=True)
    with (logdir / f"{time.time_ns()}.log").open("x") as log:
        with contextlib.redirect_stdout(Tee(sys.stdout, log)), contextlib.redirect_stderr(Tee(sys.stderr, log)):
            try:
                run(args.config, args.run_id, args.data_root, args.output_root, args.ledger_root, args.resume)
            except BaseException:
                traceback.print_exc()
                raise SystemExit(1)


if __name__ == "__main__":
    main()
