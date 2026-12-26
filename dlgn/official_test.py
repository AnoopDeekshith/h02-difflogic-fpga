"""Frozen official-test protocol. No training or dataset access at import time."""
import gzip
import hashlib
import json
from pathlib import Path
import statistics

import numpy as np
import torch
from torch.nn import functional as F

from . import hard
from .experiment import array_identity
from .mnist_baseline import BaselineDLGN, encode, read_idx

# Digests independently checked against torchvision and the official Fashion repo.
RESOURCE_REFERENCE = "https://raw.githubusercontent.com/pytorch/vision/main/torchvision/datasets/mnist.py"
RESOURCES = {
    "mnist": ("https://ossci-datasets.s3.amazonaws.com/mnist/", {
        "t10k-images-idx3-ubyte.gz": "9fb629c4189551a2d022fa330f9573f3",
        "t10k-labels-idx1-ubyte.gz": "ec29112dd5afa0611ce80d1b7f02629c"}),
    "fashion": ("https://raw.githubusercontent.com/zalandoresearch/fashion-mnist/master/data/fashion/", {
        "t10k-images-idx3-ubyte.gz": "bef4ecab320f06d8554ea6380940ec79",
        "t10k-labels-idx1-ubyte.gz": "bb300cfdad3c16e7a12a480ee83cd310"}),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def decode_archive(payload, expected_md5, shape):
    require(hashlib.md5(payload).hexdigest() == expected_md5, "Official archive checksum mismatch")
    return read_idx(gzip.decompress(payload), shape)


def input_arrays(images, labels):
    require(labels.dtype == np.uint8 and labels.shape == (len(images),)
            and len(labels) >= 2 and int(labels.max()) < 10, "Invalid official labels")
    return {"images_uint8": images, "labels_uint8": labels,
            "inputs": encode(images), "labels": labels.astype(np.int64),
            "order": np.arange(len(images), dtype=np.int64)}


def load_checkpoint(record, root):
    """No inference: strict final-state load and hard JSON/wiring equality."""
    folder = Path(root) / record["source_directory"]
    for name, key in (("checkpoint.pt", "checkpoint_sha256"), ("model.json", "model_sha256")):
        require(digest(folder / name) == record[key], f"Changed frozen {name}")
    cfg = json.loads((Path(root) / record["config_id"]).read_text())
    checkpoint = torch.load(folder / "checkpoint.pt", map_location="cpu", weights_only=False)
    require(checkpoint["completed_epochs"] == 60 and checkpoint["config"] == cfg
            and checkpoint["split_id"] == record["split_id"]
            and len(checkpoint["history"]) == 60
            and [h["epoch"] for h in checkpoint["history"]] == list(range(1, 61)),
            "Checkpoint is not frozen final epoch60")
    require(cfg["device"] == "cpu" and cfg["threads"] == 1 and cfg["eval_batch_size"] == 256,
            "Unexpected frozen evaluation settings")
    model = BaselineDLGN(784, record["width"], record["depth"], 10, record["tau"], record["seed"])
    model.load_state_dict(checkpoint["model"], strict=True)
    net = json.loads((folder / "model.json").read_text())
    rebuilt = dict(model.cfg, layers=[dict(ia=l.ia.tolist(), ib=l.ib.tolist(),
                                          gates=l.gate_ids().tolist()) for l in model.layers])
    require(rebuilt == net, "Checkpoint gates/wiring differ from frozen NumPy model")
    require(all(torch.isfinite(t).all() for t in model.parameters()), "Nonfinite checkpoint")
    return model, net


def evaluate(model, net, inputs, labels, batch_size=256):
    """Streaming soft inference + exact NumPy/PyTorch hard-score cross-check.

    Count every adjacent image pair, including across batch boundaries. Argmax
    uses the first maximum in both implementations (lowest class on a tie).
    """
    require(inputs.dtype == np.bool_ and labels.dtype == np.int64
            and inputs.ndim == 2 and inputs.shape[1] == net["in_dim"]
            and len(inputs) == len(labels) >= 2 and batch_size > 0
            and labels.min() >= 0 and labels.max() < net["n_classes"], "Invalid test inputs")
    saved_soft, saved_scores = [], []
    toggles = np.zeros(len(net["layers"]), dtype=np.int64)
    previous = None
    loss_sum = 0.0
    model.eval()
    try:
        with torch.no_grad():
            for start in range(0, len(inputs), batch_size):
                bits, y = inputs[start:start + batch_size], labels[start:start + batch_size]
                tensor = torch.from_numpy(bits.astype(np.float32))
                model.set_hard(False)
                logits = model(tensor)
                require(bool(torch.isfinite(logits).all()), "Nonfinite test logits")
                loss_sum += F.cross_entropy(logits, torch.from_numpy(y), reduction="sum").item()
                saved_soft.append(logits.numpy().copy())
                states = hard.forward_bits(net, bits)
                scores = states[-1].reshape(len(bits), net["n_classes"], -1).sum(-1).astype(np.int64)
                model.set_hard(True)
                hard_logits = model(tensor)
                torch_scores = model.layers[-1].last_out.reshape(len(bits), net["n_classes"], -1).sum(-1).to(torch.int64).numpy()
                require(np.array_equal(torch_scores, scores)
                        and np.array_equal(hard_logits.argmax(1).numpy(), scores.argmax(1))
                        and np.allclose(hard_logits.numpy() * net["tau"], scores, rtol=0, atol=1e-3),
                        "Hard NumPy/PyTorch score or class mismatch")
                for i, state in enumerate(states):
                    toggles[i] += np.count_nonzero(state[1:] != state[:-1])
                    if previous is not None:
                        toggles[i] += np.count_nonzero(state[0] != previous[i])
                previous = [state[-1].copy() for state in states]
                saved_scores.append(scores)
    finally:
        model.set_hard(False)
    scores, logits = np.concatenate(saved_scores), np.concatenate(saved_soft)
    outputs = dict(soft_logits=logits, soft_classes=logits.argmax(1),
                   hard_scores=scores, hard_classes=scores.argmax(1))
    n = len(labels)
    gates = sum(len(l["gates"]) for l in net["layers"])
    metrics = dict(eval_partition="official_test", test_evaluated=True, eval_n=n,
                   soft_correct=int((outputs["soft_classes"] == labels).sum()),
                   correct=int((outputs["hard_classes"] == labels).sum()),
                   test_cross_entropy=loss_sum / n, num_gates=gates, image_pairs=n - 1,
                   per_layer_toggles=toggles.tolist(), hard_total_toggles=int(toggles.sum()),
                   opportunities=gates * (n - 1), scores_match=True, classes_match=True,
                   hard_tied_rows=int(((scores == scores.max(1, keepdims=True)).sum(1) > 1).sum()))
    metrics.update(soft_accuracy_pct=100 * metrics["soft_correct"] / n,
                   hard_accuracy_pct=100 * metrics["correct"] / n,
                   hard_toggle_rate=metrics["hard_total_toggles"] / metrics["opportunities"],
                   toggles_per_pair=metrics["hard_total_toggles"] / (n - 1))
    return metrics, outputs


def paired_summary(pairs, models):
    """Descriptive paired statistics, with shared controls counted once."""
    require(len({m["run_id"] for m in models}) == len(models), "Duplicate test model")
    by_id = {m["run_id"]: m for m in models}
    required_ids = {p[k] for p in pairs for k in ("candidate_run_id", "control_run_id")}
    require(set(by_id) == required_ids, "Missing or extra official model")
    points = []
    for p in pairs:
        candidate, control = by_id[p["candidate_run_id"]], by_id[p["control_run_id"]]
        for key in ("dataset", "seed", "data_manifest_sha256", "eval_n", "opportunities"):
            require(candidate[key] == control[key], f"Unmatched official pair: {key}")
        require(candidate["dataset"] == p["dataset"] and candidate["seed"] == p["seed"], "Wrong pair metadata")
        n = candidate["eval_n"]
        loss = 100 * (control["correct"] - candidate["correct"]) / n
        require(control["hard_total_toggles"] > 0, "Zero control activity")
        reduction = 100 * (control["hard_total_toggles"] - candidate["hard_total_toggles"]) / control["hard_total_toggles"]
        within = 100 * (control["correct"] - candidate["correct"]) <= n
        points.append(dict(p, accuracy_loss_pp=loss, switching_reduction_pct=reduction,
                           within_1pp=within, positive_reduction=reduction > 0,
                           passes_frozen_rule=within and reduction > 0))
    groups = []
    for dataset, method, role in sorted({(p["dataset"], p["method"], p["role"]) for p in points}):
        pts = [p for p in points if (p["dataset"], p["method"], p["role"]) == (dataset, method, role)]
        require(sorted(p["seed"] for p in pts) == [1, 2, 3, 4], "Missing or duplicate paired seed")
        stats = {k: dict(mean=statistics.mean(p[k] for p in pts),
                         sd=statistics.stdev(p[k] for p in pts))
                 for k in ("accuracy_loss_pp", "switching_reduction_pct")}
        groups.append(dict(dataset=dataset, method=method, role=role, n=4, **stats,
                           within_1pp=sum(p["within_1pp"] for p in pts),
                           failed_seeds=[p["seed"] for p in pts if not p["passes_frozen_rule"]]))
    return dict(models=models, pairs=points, groups=groups,
                failures=[p for p in points if not p["passes_frozen_rule"]],
                interpretation="Descriptive sample SD over four seeds; reused controls are not extra observations. Test outcomes do not change the frozen selection. Logical activity is not mapped or electrical energy; novelty unverified.")
