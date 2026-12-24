"""Check the Step 2 runner at lambda 0 reproduces the verified Step 1 pilots.

Compares a one-epoch `run_penalty_training.py` equivalence run with the
verified one-epoch pilot of the old runner (same data, split, seed, order):
every model and Adam state tensor bit for bit, RNG states, validation scores,
model.json and all epoch-1 metrics. Also checks the pilot's epoch-1 history
equals epoch 1 of the 60-epoch baseline, so the pilot stands for that control.
Read-only on the old runs; writes one JSON report.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

KEYS = ("train_loss", "order_id", "eval_n", "soft_correct", "correct", "validation_loss",
        "hard_total_toggles", "opportunities", "per_layer_toggles", "eval_order_id")


def tensors_equal(a, b, path=""):
    """Recursively compare nested state; return list of differing paths."""
    if isinstance(a, torch.Tensor):
        return [] if isinstance(b, torch.Tensor) and a.dtype == b.dtype and torch.equal(a, b) else [path]
    if isinstance(a, dict):
        if not isinstance(b, dict) or a.keys() != b.keys():
            return [path + " (keys)"]
        return [d for k in a for d in tensors_equal(a[k], b[k], f"{path}/{k}")]
    if isinstance(a, (list, tuple)):
        if not isinstance(b, (list, tuple)) or len(a) != len(b):
            return [path + " (len)"]
        return [d for i, (x, y) in enumerate(zip(a, b)) for d in tensors_equal(x, y, f"{path}[{i}]")]
    return [] if a == b else [path]


def check(new, pilot, baseline):
    new, pilot, baseline = Path(new), Path(pilot), Path(baseline)
    sn = torch.load(new / "checkpoint.pt", weights_only=False, map_location="cpu")
    sp = torch.load(pilot / "checkpoint.pt", weights_only=False, map_location="cpu")
    out = dict(new_run=str(new), pilot_run=str(pilot), baseline_run=str(baseline))
    out["model_state_diffs"] = tensors_equal(sp["model"], sn["model"], "model")
    out["optimizer_state_diffs"] = tensors_equal(sp["optimizer"], sn["optimizer"], "optimizer")
    out["order_rng_equal"] = torch.equal(sp["order_rng"], sn["order_rng"])
    out["torch_rng_equal"] = torch.equal(sp["torch_rng"], sn["torch_rng"])
    out["split_id_equal"] = sp["split_id"] == sn["split_id"]
    out["model_json_equal"] = (new / "model.json").read_bytes() == (pilot / "model.json").read_bytes()
    out["validation_scores_equal"] = bool(np.array_equal(np.load(new / "validation_scores.npy"),
                                                         np.load(pilot / "validation_scores.npy")))
    hn = json.loads((new / "history.json").read_text())[0]
    hp = json.loads((pilot / "history.json").read_text())[0]
    hb = json.loads((baseline / "history.json").read_text())[0]
    out["new_vs_pilot_epoch1_diffs"] = [k for k in KEYS if hn[k] != hp[k]]
    out["pilot_vs_baseline_epoch1_diffs"] = [k for k in KEYS if hp[k] != hb[k]]
    out["new_lambda_epoch"] = hn["lambda_epoch"]
    out["equivalent"] = (not out["model_state_diffs"] and not out["optimizer_state_diffs"]
                         and out["order_rng_equal"] and out["torch_rng_equal"] and out["split_id_equal"]
                         and out["model_json_equal"] and out["validation_scores_equal"]
                         and not out["new_vs_pilot_epoch1_diffs"] and not out["pilot_vs_baseline_epoch1_diffs"]
                         and hn["lambda_epoch"] == 0)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--new", required=True)
    p.add_argument("--pilot", required=True)
    p.add_argument("--baseline", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    result = check(a.new, a.pilot, a.baseline)
    Path(a.out).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["equivalent"] else 1)


if __name__ == "__main__":
    main()
