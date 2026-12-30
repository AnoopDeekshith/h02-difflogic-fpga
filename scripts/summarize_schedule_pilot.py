"""Check the six completed seed-0 schedule runs and report their validation counts."""
import argparse
import csv
import io
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn import hard
from dlgn.experiment import array_identity, digest


def read(folder, name):
    return json.loads((folder / name).read_text())


def final_model(folder, arm):
    if read(folder, "status.json")["status"] != "complete":
        raise ValueError(f"Incomplete run: {folder}")
    manifest = read(folder, "manifest.json")
    for name, sha256 in manifest["files"].items():
        if digest(folder / name) != sha256:
            raise ValueError(f"Artifact differs from training manifest: {folder / name}")
    config = read(folder, "config.json")
    frozen = ROOT / "configs/research_dec28/schedule_pilot_v1" / (folder.name + ".json")
    assert config == json.loads(frozen.read_text())
    assert read(folder, "provenance.json")["config_sha256"] == digest(frozen)
    history = read(folder, "history.json")
    assert [h["epoch"] for h in history] == list(range(1, 61))
    for h in history:
        ramp = 0.3 * min(1, max(0, (h["epoch"] - 12) / 24))
        expected = {"ctrl": 0, "fixed": 0.1825, "gradual": ramp}[arm]
        assert math.isclose(h["lambda_epoch"], expected)
    assert math.isclose(sum(h["lambda_epoch"] for h in history), 0 if arm == "ctrl" else 10.95)
    record = read(folder, "registry_row.json")
    assert record["seed"] == config["seed"] == 0
    m = read(folder, "metrics.json")
    x = np.load(folder / "x_validation_bits.npy")
    y = np.load(folder / "y_validation.npy")
    assert len(x) == len(y) == m["eval_n"] == 10000
    assert array_identity(x) == record["eval_order_id"]
    assert m["test_evaluated"] is False and read(folder, "dataset.json")["official_test_accessed"] is False

    net = read(folder, "model.json")
    scores = np.load(folder / "validation_scores.npy")
    predicted = np.load(folder / "validation_classes.npy")
    assert scores.shape == (len(x), 10)
    assert np.array_equal(predicted, scores.argmax(axis=1))
    changes = np.zeros(6, dtype=np.int64)
    previous = None
    for start in range(0, len(x), 113):
        states = hard.forward_bits(net, x[start:start + 113])
        n = len(states[-1])
        replay = states[-1].reshape(n, 10, 800).sum(axis=2)
        assert np.array_equal(replay, scores[start:start + n])
        for i, state in enumerate(states):
            changes[i] += np.count_nonzero(state[1:] != state[:-1])
            if previous is not None:
                changes[i] += np.count_nonzero(state[0] != previous[i])
        previous = [state[-1].copy() for state in states]
    assert changes.tolist() == m["per_layer_toggles"]
    assert int(changes.sum()) == m["hard_total_toggles"] == int(record["hard_total_toggles"])
    assert np.count_nonzero(predicted == y) == m["correct"] == int(record["correct"])
    return record, history, m, manifest


def summarize(models):
    rows = []
    for dataset in ("mnist", "fashion"):
        control, ctrl_history, base, sources = final_model(models / f"{dataset}-s0-schedule-ctrl", "ctrl")
        for arm in ("ctrl", "fixed", "gradual"):
            folder = models / f"{dataset}-s0-schedule-{arm}"
            if arm == "ctrl":
                record, hist, m = control, ctrl_history, base
            else:
                record, hist, m, manifest = final_model(folder, arm)
                assert record["baseline_run_id"] == control["run_id"]
                for key in ("split_id", "init_hash", "connectivity_hash", "eval_order_id", "architecture_id"):
                    assert record[key] and record[key] == control[key]
                assert manifest["sources"] == sources["sources"]
                assert [h["order_id"] for h in hist] == [h["order_id"] for h in ctrl_history]
                if arm == "gradual":
                    for h, c in zip(hist[:12], ctrl_history[:12]):
                        for key in ("correct", "per_layer_toggles", "train_loss"):
                            assert h[key] == c[key]
            diff_correct = base["correct"] - m["correct"]
            saved = base["hard_total_toggles"] - m["hard_total_toggles"]
            rows.append(dict(dataset=dataset, arm=arm, seed=0, validation_n=m["eval_n"],
                             correct=m["correct"], accuracy_pct=m["correct"] / 100,
                             loss_pp=diff_correct / 100, transitions=m["hard_total_toggles"],
                             reduction_pct=100 * saved / base["hard_total_toggles"],
                             within_1pp=diff_correct <= 100,
                             model_sha256=digest(folder / "model.json")))
    return rows


def write_report(rows, folder):
    folder.mkdir(parents=True, exist_ok=True)
    csv_text = io.StringIO()
    writer = csv.DictWriter(csv_text, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    lines = [
        "# Seed-0 schedule pilot — final validation checkpoints",
        "",
        "Linux CPU, 60 epochs, 10,000 validation images per dataset. Both penalties sum to 10.95 across epochs.",
        "Loss is control minus candidate accuracy in percentage points. Each reduction is relative to the local control.",
        "",
        "| Dataset | Arm | Correct | Loss (pp) | Transitions | Reduction (%) |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(f"| {r['dataset']} | {r['arm']} | {r['correct']:,} | {r['loss_pp']:+.2f} | "
                     f"{r['transitions']:,} | {r['reduction_pct']:.3f} |")
    lines += ["", "## Direct comparison", ""]
    for dataset in ("mnist", "fashion"):
        by_arm = {r["arm"]: r for r in rows if r["dataset"] == dataset}
        fixed, gradual = by_arm["fixed"], by_arm["gradual"]
        extra_errors = gradual["correct"] - fixed["correct"]
        delta = (fixed["transitions"] - gradual["transitions"]) / 9999
        lines.append(f"- {dataset}: fixed minus gradual was {extra_errors:+d} errors per "
                     f"10,000 images and {delta:+.2f} settled transitions per adjacent pair.")
    lines += ["", "One post hoc validation seed per dataset. This comparison is descriptive. "
              "The four-seed historical selection and official-test evaluation remain frozen. "
              "These counts measure logical activity. The independent verifier accepted the six archived fits (docs/reviews/dec28-8-schedule-pilot-external-review.md).", ""]
    for name, content in (("paired_validation.csv", csv_text.getvalue()), ("summary.md", "\n".join(lines))):
        with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as f:
            f.write(content)
            temp_path = f.name
        os.replace(temp_path, folder / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, default=Path("runs/research_dec28/schedule_pilot_v1/models"))
    parser.add_argument("--report-dir", type=Path, help="Save checked CSV and Markdown summary to this folder")
    args = parser.parse_args()
    rows = summarize(args.models)
    if args.report_dir:
        write_report(rows, args.report_dir)
    else:
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
