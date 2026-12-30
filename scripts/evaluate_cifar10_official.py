"""Freeze CIFAR-10 confirmation checkpoints, then evaluate that freeze on the official test batch."""
import argparse
import hashlib
import json
import pickle
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn import cifar10, hard
from dlgn.cifar_cpu import CpuDLGN
from dlgn.experiment import array_identity
from dlgn.official_test import digest, evaluate, paired_summary, require

CONFIRMATION = ROOT / "results/research_dec28/03_confirmatory/cifar10_v2/confirmation.json"
ACCEPTED = "50bec4be58dd025d09cf2943390d52fb730a39e9d5b3b38eba73b4c1aa530cd8"
MEMBER = "cifar-10-batches-py/test_batch"
METHODS = (("gradual_batch_mean", 0.3, "primary"), ("batch_mean", 0.1, "secondary"))


def read(path):
    return json.loads(path.read_text())


def save_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as handle:
        json.dump(data, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")


def model_record(root, run_id, manifest_sha, method, seed, coefficient):
    folder = root / run_id
    require(digest(folder / "manifest.json") == manifest_sha, "Unreviewed manifest: " + run_id)
    files = read(folder / "manifest.json")["files"]
    hashes = {name: files[name] for name in ("model.json", "checkpoint.pt", "config.json", "dataset.json")}
    for name, expected in hashes.items():
        require(digest(folder / name) == expected, "Changed artifact: " + run_id + "/" + name)
    cfg = read(folder / "config.json")
    require((cfg["method"], cfg["seed"], cfg["lambda"], cfg["epochs"]) ==
            (method, seed, coefficient, 40), "Unexpected model selection")
    return dict(method=method, seed=seed, manifest_sha256=manifest_sha, hashes=hashes)


def freeze(args):
    require(digest(CONFIRMATION) == ACCEPTED, "Validation confirmation differs from accepted snapshot")
    models = {}
    pairs = []
    for method, coefficient, role in METHODS:
        group = read(CONFIRMATION)["methods"][method]
        require(group["lambda"] == coefficient and sorted(p["seed"] for p in group["points"]) == [1, 2, 3, 4],
                "Invalid validation group")
        for point in group["points"]:
            seed = point["seed"]
            ctrl, candidate = point["control_run_id"], point["run_id"]
            control = model_record(args.models, ctrl, point["control_manifest_sha256"], "unregularized", seed, 0)
            require(models.setdefault(ctrl, control) == control, "Shared control differs")
            models[candidate] = model_record(args.models, candidate, point["manifest_sha256"], method, seed, coefficient)
            pairs.append(dict(dataset="CIFAR-10", seed=seed, method=method, role=role,
                              candidate_run_id=candidate, control_run_id=ctrl))
    require(len(models) == 12 and len(pairs) == 8, "Invalid freeze population")
    sources = ["scripts/evaluate_cifar10_official.py", "dlgn/cifar10.py", "dlgn/cifar_cpu.py",
               "dlgn/cifar_cpu.cpp", "dlgn/hard.py", "dlgn/official_test.py", "dlgn/experiment.py",
               "dlgn/mnist_baseline.py", "dlgn/gates.py", "dlgn/model.py"]
    resources = [read(args.models / name / "dataset.json")["resources"] for name in models]
    require(all(r == resources[0] for r in resources), "Archive mismatch")
    save_new(args.plan, dict(frozen_at_utc=datetime.now(timezone.utc).isoformat(), confirmation_sha256=ACCEPTED,
                             sources={name: digest(ROOT / name) for name in sources}, models=models, pairs=pairs,
                             archive=resources[0], member=MEMBER, order="official stored order, indices 0 through 9999",
                             encoding=cifar10.ENCODING, rule="Report all eight pairs. Pass if transitions decrease and loss <= 100 correct of 10000.",
                             statistics="Per-seed paired loss and relative reduction, four-seed mean and sample SD, maximum loss."))
    print(digest(args.plan), flush=True)


def restore(folder, record):
    for name, expected in record["hashes"].items():
        require(digest(folder / name) == expected, "Frozen artifact changed: " + str(folder / name))
    cfg = read(folder / "config.json")
    checkpoint = torch.load(folder / "checkpoint.pt", map_location="cpu", weights_only=False)
    require(checkpoint["config"] == cfg and checkpoint["completed_epochs"] == 40, "Invalid final checkpoint")
    model = CpuDLGN(9216, cfg["width"], cfg["depth"], 10, cfg["tau"], cfg["seed"])
    model.load_state_dict(checkpoint["model"], strict=True)
    net = hard.load(folder / "model.json")
    exported = dict(model.cfg, layers=[dict(ia=l.ia.tolist(), ib=l.ib.tolist(), gates=l.gate_ids().tolist())
                                       for l in model.layers])
    require(exported == net, "Checkpoint differs from reviewed discrete network")
    return model, net


def run(args):
    require(digest(args.plan) == args.plan_sha256, "Incorrect freeze hash")
    plan = read(args.plan)
    for name, expected in plan["sources"].items():
        require(digest(ROOT / name) == expected, "Frozen source changed: " + name)
    args.output.mkdir(parents=True, exist_ok=False)
    torch.set_num_threads(1)
    models = {name: restore(args.models / name, record) for name, record in plan["models"].items()}
    require(digest(args.archive) == plan["archive"]["sha256"], "Unexpected archive")
    with tarfile.open(args.archive, "r:gz") as archive:
        with archive.extractfile(plan["member"]) as member:
            payload = member.read()
    batch = pickle.loads(payload, encoding="bytes")
    images, labels = batch[b"data"], np.array(batch[b"labels"], dtype=np.int64)
    require(images.shape == (10000, 3072) and labels.shape == (10000,) and
            np.array_equal(np.bincount(labels), np.full(10, 1000)), "Invalid official batch")
    inputs = cifar10.encode(images)
    datafile = args.output / "data.json"
    save_new(datafile, dict(archive=plan["archive"], member_sha256=hashlib.sha256(payload).hexdigest(),
                            member=plan["member"], inputs=array_identity(inputs), labels=array_identity(labels),
                            order=plan["order"], freeze_sha256=args.plan_sha256))
    records = []
    for name, (model, net) in models.items():
        metrics, outputs = evaluate(model, net, inputs, labels)
        record = plan["models"][name]
        output_file = args.output / (name + ".npz")
        np.savez_compressed(output_file, **outputs)
        metrics.update(run_id=name, dataset="CIFAR-10", seed=record["seed"], method=record["method"],
                       data_manifest_sha256=digest(datafile), outputs_sha256=digest(output_file))
        records.append(metrics)
        print(name, metrics["correct"], metrics["hard_total_toggles"], flush=True)
    summary = paired_summary(plan["pairs"], records)
    summary.update(freeze_sha256=args.plan_sha256, data=read(datafile))
    save_new(args.output / "results.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("freeze")
    evaluation = commands.add_parser("run")
    evaluation.add_argument("--plan-sha256", required=True)
    evaluation.add_argument("--archive", type=Path, required=True)
    evaluation.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "freeze":
        freeze(args)
    else:
        run(args)
