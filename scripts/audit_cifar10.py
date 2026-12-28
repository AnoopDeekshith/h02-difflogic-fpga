"""Replay saved hard classifications and settled activity on CIFAR-10 validation only."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn import cifar10, hard
from dlgn.data import validation_indices
from dlgn.experiment import array_identity, digest
from scripts import run_cifar10 as runs
from scripts import compare_cifar10 as comparison


def audit(rid, train, validation, bits, labels):
    run = runs.checked(rid)
    folder = run["dir"]
    with np.load(folder / "split_indices.npz", allow_pickle=False) as split:
        if not np.array_equal(split["train"], train) or not np.array_equal(split["validation"], validation):
            raise ValueError(f"{rid}: split mismatch")
    if not np.array_equal(np.load(folder / "x_validation_bits.npy"), bits):
        raise ValueError(f"{rid}: validation bits mismatch")
    if not np.array_equal(np.load(folder / "y_validation.npy"), labels):
        raise ValueError(f"{rid}: validation labels mismatch")
    net = hard.load(folder / "model.json")
    scores, totals, previous = [], np.zeros(4, dtype=np.int64), None
    for i in range(0, len(bits), 127):
        states = hard.forward_bits(net, bits[i:i+127])
        for layer, state in enumerate(states):
            totals[layer] += np.count_nonzero(state[1:] != state[:-1])
            if previous is not None:
                totals[layer] += np.count_nonzero(state[0] != previous[layer])
        previous = [s[-1].copy() for s in states]
        scores.append(states[-1].reshape(len(states[-1]), 10, 1200).sum(axis=2))
    scores = np.concatenate(scores)
    classes = scores.argmax(axis=1)
    metrics = run["metrics"]
    if (not np.array_equal(scores, np.load(folder / "validation_scores.npy"))
            or not np.array_equal(classes, np.load(folder / "validation_classes.npy"))
            or np.count_nonzero(classes == labels) != metrics["correct"]
            or totals.tolist() != metrics["per_layer_toggles"]
            or metrics["hard_total_toggles"] != totals.sum()
            or metrics["eval_order_id"] != array_identity(bits)):
        raise ValueError(f"{rid}: hard scores, classes, activity or order mismatch")
    print(f"{rid} OK: {metrics['correct']}/5000, {totals.sum()} transitions", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", choices=["baseline", "discovery", "all"])
    args = parser.parse_args()
    plan = json.loads(comparison.PLAN.read_text())
    for name, expected in plan["source_hashes"].items():
        if digest(ROOT / name) != expected:
            raise ValueError(f"Source differs from frozen plan: {name}")
    ids = [runs.run_id(0, runs.CONTROL, 0)]
    if args.scope in ("discovery", "all"):
        for method in runs.METHODS:
            ids.extend(runs.run_id(0, method, lam) for lam in runs.GRID)
    if args.scope == "all":
        summary = json.loads(comparison.CONFIRMATION.read_text())
        for seed in runs.SEEDS:
            ids.append(runs.run_id(seed, runs.CONTROL, 0))
            for method, result in summary["methods"].items():
                ids.append(runs.run_id(seed, method, result["lambda"]))
    images, labels, _ = cifar10.load_training(runs.DATA)
    train, validation = validation_indices(len(labels), labels, .1, 0)
    bits = cifar10.encode(images[validation])
    del images
    for rid in ids:
        audit(rid, train, validation, bits, labels[validation])


if __name__ == "__main__":
    main()
