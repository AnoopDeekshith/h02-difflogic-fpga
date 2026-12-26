"""Export the Step5.1 frozen seed1 Digits control/C pair to a new run folder.

This reads existing model JSON and validation arrays. It does not train or
touch reserved/test data. The RTL testbench checks all scores and classes.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
from dlgn import hard
from dlgn.export_verilog import export
from dlgn.uart_export import export_uart

SELECTION = ROOT / "results/selection.json"
RUNS = ("digits-s1-baseline01", "digits-s1-C-l0.3")


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def build(outroot):
    selection = json.loads(SELECTION.read_text())
    pair = selection["hardware_pair"]
    expected_ids = {pair["candidate_run_id"], pair["control_run_id"]}
    if set(RUNS) != expected_ids or pair["seed"] != 1:
        raise ValueError("Selection no longer points to the fixed seed1 hardware pair")
    if outroot.exists():
        raise FileExistsError(f"Preserve existing Step5.1 export: {outroot}")
    outroot.mkdir(parents=True)
    records = {}
    for run_id in RUNS:
        record = selection["selected_models"][run_id]
        source = ROOT / record["source_directory"]
        checks = {"model.json": record["model_sha256"],
                  "checkpoint.pt": record["checkpoint_sha256"],
                  "x_validation_bits.npy": record["validation_inputs_sha256"],
                  "y_validation.npy": record["validation_labels_sha256"]}
        checks["config"] = record["config_sha256"]
        for name, expected in checks.items():
            path = ROOT / record["config_id"] if name == "config" else source / name
            if digest(path) != expected:
                raise ValueError(f"Frozen input changed: {run_id}/{name}")
        net = hard.load(source / "model.json")
        x = np.load(source / "x_validation_bits.npy", allow_pickle=False)
        labels = np.load(source / "y_validation.npy", allow_pickle=False)
        if x.shape != (270, 192) or labels.shape != (270,):
            raise ValueError("Unexpected fixed validation workload")
        scores = hard.scores(net, x)
        classes = scores.argmax(1)
        saved_scores = np.load(source / "validation_scores.npy", allow_pickle=False)
        saved_classes = np.load(source / "validation_classes.npy", allow_pickle=False)
        if not np.array_equal(scores, saved_scores) or not np.array_equal(classes, saved_classes):
            raise ValueError("NumPy scores/classes differ from frozen validation outputs")
        folder = outroot / run_id / "rtl_head"
        params = export_uart(net, x, folder, pipeline=False, head_pipeline=True,
                             sim_clks_per_bit=8)
        if params["LAT"] != 3 or params["clock_hz"] != 12_000_000:
            raise ValueError("Export changed the frozen head-only/12MHz protocol")
        np.save(folder / "frozen_scores.npy", scores)
        np.save(folder / "frozen_classes.npy", classes)
        np.save(folder / "frozen_labels.npy", labels)
        files = sorted(p for p in folder.iterdir() if p.is_file())
        records[run_id] = dict(source_directory=record["source_directory"],
                               config_id=record["config_id"],
                               checkpoint_sha256=record["checkpoint_sha256"],
                               model_sha256=record["model_sha256"],
                               config_sha256=record["config_sha256"],
                               input_sha256=record["validation_inputs_sha256"],
                               label_sha256=record["validation_labels_sha256"],
                               eval_order_id=record["eval_order_id"],
                               width=record["width"], depth=record["depth"],
                               num_validation=len(x), correct=int((classes == labels).sum()),
                               hard_tied_rows=int(((scores == scores.max(1, keepdims=True)).sum(1) > 1).sum()),
                               rtl_params=params,
                               export_files_sha256={p.name: digest(p) for p in files})
    evidence = dict(schema="dec28_step51_frozen_digits_pair_export_v1",
                    selection_sha256=digest(SELECTION),
                    pair=selection["hardware_pair"],
                    target="iCE40UP5K-SG48", clock_hz=12_000_000,
                    head_pipeline=True, layer_pipeline=False,
                    workload="all270 ordered validation inputs; no reserved images",
                    eval_order_id=selection["hardware_pair"]["eval_order_id"],
                    records=records,
                    simulator_commands=["bash sim/run_sim.sh <export>",
                                        "SIM=iverilog bash sim/run_sim.sh <export>"],
                    requirements="PASS line states270/270 UART images bit-exact scores and classes; recovery checks passed")
    (outroot / "export_manifest.json").write_text(json.dumps(evidence, indent=2) + "\n")
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    path = args.out if args.out.is_absolute() else ROOT / args.out
    evidence = build(path)
    print(f"Exported matched pair to {path}; verify with sim/run_sim.sh")
    for run_id, record in evidence["records"].items():
        print(run_id, record["correct"], "/", record["num_validation"],
              "ties", record["hard_tied_rows"])


if __name__ == "__main__":
    main()
