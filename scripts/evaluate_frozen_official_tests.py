"""Step4.2: accepted selection -> data pinning -> one official evaluation.

No force/overwrite option. Acquisition retry is allowed only before inference.
Summaries read saved arrays; they never rerun a model.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import traceback
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import torch
from torch.nn import functional as F
from dlgn.experiment import array_identity
from dlgn.official_test import (RESOURCES, RESOURCE_REFERENCE, decode_archive, digest,
                                evaluate, input_arrays, load_checkpoint, paired_summary, require)
from scripts.freeze_research_selection import check_freeze

RAW = ROOT / "runs/research_dec28/04_heldout/official_test_v1"
SELECTION = ROOT / "results/selection.json"
ACCEPTANCE = ROOT / "results/research_dec28/04_selection/review_acceptance.json"
SOURCES = ["scripts/evaluate_frozen_official_tests.py", "dlgn/official_test.py",
           "tests/test_official_test_evaluation.py", "scripts/freeze_research_selection.py",
           "dlgn/mnist_baseline.py", "dlgn/model.py", "dlgn/gates.py", "dlgn/hard.py",
           "dlgn/experiment.py"]


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value, exclusive=False):
    path = Path(path)
    payload = json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if exclusive:
        with path.open("x") as f:
            f.write(payload)
    else:
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(payload)
        tmp.replace(path)


def event(kind, **fields):
    with (RAW / "events.jsonl").open("a") as f:
        f.write(json.dumps(dict(time_utc=now(), event=kind, **fields), sort_keys=True) + "\n")


def gate():
    """Validate reviewed bytes, committed acceptance, and all872 freeze inputs."""
    a = read(ACCEPTANCE)
    require(a["schema"] == "dec28_selection_acceptance_v1" and a["status"] == "VERIFIED",
            "Step4.1 is not independently accepted")
    require(a["selection_sha256"] == digest(SELECTION), "Selection acceptance hash differs")
    require(digest(ROOT / a["review_report"]) == a["review_report_sha256"], "Review report hash differs")
    for path in (SELECTION, ACCEPTANCE, ROOT / a["review_report"]):
        committed = subprocess.check_output(["git", "show", f"HEAD:{path.relative_to(ROOT)}"], cwd=ROOT)
        require(hashlib.sha256(committed).hexdigest() == digest(path), "Acceptance must be committed before tests")
    selection = check_freeze(SELECTION)
    expected = selection["expected_test_evaluation"]
    ids = expected["unique_model_ids"]
    require(ids == a["frozen_test_model_ids"] and len(ids) == len(set(ids)) == 20
            and expected["unique_models"] == 20 and len(expected["pairs"]) == 12
            and expected["examples_per_model"] == 10000, "Official scope differs")
    require({p[k] for p in expected["pairs"] for k in ("candidate_run_id", "control_run_id")} == set(ids),
            "Official pair/model scope differs")
    require({selection["selected_models"][r]["dataset"] for r in ids} == {"mnist", "fashion"},
            "Only frozen MNIST/Fashion official jobs allowed")
    return selection


def source_hashes():
    return {p: digest(ROOT / p) for p in SOURCES}


def prepare():
    require(not RAW.exists(), "One-time evaluation already claimed; refusing overwrite")
    selection = gate()
    torch.set_num_threads(1)
    for run_id in selection["expected_test_evaluation"]["unique_model_ids"]:
        load_checkpoint(selection["selected_models"][run_id], ROOT)
    # Exclusive canonical path prevents another output folder from bypassing once-only guard.
    RAW.mkdir(parents=True, exist_ok=False)
    (RAW / "sources").mkdir()
    hashes = source_hashes()
    for source in hashes:
        dest = RAW / "sources" / source
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / source, dest)
    plan = dict(schema="dec28_official_test_plan_v1", created_at_utc=now(),
                base_head=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                selection_sha256=digest(SELECTION), acceptance_sha256=digest(ACCEPTANCE),
                expected=selection["expected_test_evaluation"], resources=RESOURCES,
                resource_reference=RESOURCE_REFERENCE, sources_sha256=hashes,
                environment=dict(python=sys.version, numpy=np.__version__, torch=torch.__version__,
                                 platform=platform.platform(), device="cpu", threads=1, batch_size=256),
                policy="One inference per frozen model, no training/retuning/seed substitution. Acquisition-only retries recorded before any inference. Preserve failures; no automatic inference recovery.")
    write(RAW / "evaluation_plan.json", plan, exclusive=True)
    write(RAW / "status.json", dict(status="awaiting_acquisition", plan_sha256=digest(RAW / "evaluation_plan.json")), exclusive=True)
    event("prepared_no_official_data_opened", preflight_models=20)
    print("Prepared and source-pinned; no test inference", flush=True)


def checked_plan():
    plan, state = read(RAW / "evaluation_plan.json"), read(RAW / "status.json")
    require(digest(RAW / "evaluation_plan.json") == state["plan_sha256"], "Evaluation plan changed")
    require(plan["sources_sha256"] == source_hashes(), "Evaluation implementation changed after pinning")
    for path, sha in plan["sources_sha256"].items():
        require(digest(RAW / "sources" / path) == sha, "Archived source changed")
    selection = gate()
    require(plan["selection_sha256"] == digest(SELECTION) and plan["acceptance_sha256"] == digest(ACCEPTANCE)
            and plan["expected"] == selection["expected_test_evaluation"], "Evaluation gate changed")
    require(plan["environment"]["torch"] == torch.__version__ and plan["environment"]["numpy"] == np.__version__
            and plan["environment"]["python"] == sys.version, "Evaluation runtime changed")
    return plan, state, selection


def acquire(download=False):
    plan, state, _ = checked_plan()
    require(state["status"] in ("awaiting_acquisition", "acquisition_failed"), "Acquisition not allowed after inference/preparation")
    require(not (RAW / "models").exists(), "Inference has started; acquisition forbidden")
    state["status"] = "acquiring"
    write(RAW / "status.json", state)
    try:
        for dataset in plan["expected"]["datasets"]:
            folder = RAW / "data" / dataset
            folder.mkdir(parents=True, exist_ok=True)
            if (folder / "manifest.json").exists():
                verify_data(dataset)
                continue
            base, resources = RESOURCES[dataset]
            arrays, archives = [], {}
            for name, md5 in resources.items():
                path = folder / name
                event("archive_first_access_attempt", dataset=dataset, name=name, url=base + name, existing=path.exists())
                if not path.exists():
                    require(download, f"Missing {path}; pass --download")
                    attempt = folder / f"{name}.attempt-{time.time_ns()}"
                    with urlopen(base + name, timeout=60) as response, attempt.open("xb") as target:
                        shutil.copyfileobj(response, target)
                    require(hashlib.md5(attempt.read_bytes()).hexdigest() == md5, "Downloaded archive checksum mismatch")
                    attempt.rename(path)
                payload = path.read_bytes()
                sha = hashlib.sha256(payload).hexdigest()
                # Pin archive bytes before decoding; failed decode remains in the event log.
                event("archive_pinned_before_decode", dataset=dataset, name=name, sha256=sha)
                shape = (10000, 28, 28) if "images" in name else (10000,)
                array = decode_archive(payload, md5, shape)
                arrays.append(array)
                archives[name] = dict(url=base + name, md5=md5, sha256=sha,
                                      decoded_identity=array_identity(array), shape=list(shape))
            prepared = input_arrays(*arrays)
            identities = {}
            for name, array in prepared.items():
                path = folder / (name + ".npy")
                require(not path.exists(), "Refusing to overwrite partially prepared arrays")
                np.save(path, array)
                identities[name] = dict(identity=array_identity(array), sha256=digest(path),
                                        dtype=array.dtype.str, shape=list(array.shape))
            write(folder / "manifest.json", dict(dataset=dataset, partition="official_test", examples=10000,
                    first_prepared_at_utc=now(), archives=archives, arrays=identities,
                    encoding="uint8>=128,row-major784", order="original official order, no shuffle"), exclusive=True)
            event("dataset_prepared", dataset=dataset, manifest_sha256=digest(folder / "manifest.json"))
        state.update(status="prepared", data_manifest_sha256={d: digest(RAW / "data" / d / "manifest.json")
                                                              for d in plan["expected"]["datasets"]})
        write(RAW / "status.json", state)
    except BaseException as exc:
        state.update(status="acquisition_failed", error=repr(exc))
        write(RAW / "status.json", state)
        event("acquisition_failed_no_inference", error=repr(exc), traceback=traceback.format_exc())
        raise
    print("Both official datasets pinned; no model inference yet", flush=True)


def verify_data(dataset):
    folder = RAW / "data" / dataset
    manifest = read(folder / "manifest.json")
    for name, record in manifest["archives"].items():
        require(digest(folder / name) == record["sha256"], "Official archive changed")
    arrays = {}
    for name, record in manifest["arrays"].items():
        path = folder / (name + ".npy")
        require(digest(path) == record["sha256"], "Official prepared array changed")
        arrays[name] = np.load(path, allow_pickle=False)
        require(array_identity(arrays[name]) == record["identity"], "Official array identity changed")
    expected = input_arrays(arrays["images_uint8"], arrays["labels_uint8"])
    require(all(np.array_equal(arrays[k], v) for k, v in expected.items()), "Encoding/labels/order changed")
    require(len(arrays["labels"]) == 10000, "Official count differs")
    return arrays


def run():
    plan, state, selection = checked_plan()
    require(state["status"] == "prepared" and not (RAW / "models").exists(), "One-time inference already started or data not prepared")
    data = {}
    for dataset, sha in state["data_manifest_sha256"].items():
        require(digest(RAW / "data" / dataset / "manifest.json") == sha, "Data manifest changed")
        data[dataset] = verify_data(dataset)
    # Preflight again before any inference (no optimizer creation or steps).
    for run_id in plan["expected"]["unique_model_ids"]:
        load_checkpoint(selection["selected_models"][run_id], ROOT)
    (RAW / "models").mkdir(exist_ok=False)
    torch.set_num_threads(1)
    state["status"] = "running"
    write(RAW / "status.json", state)
    try:
        for index, run_id in enumerate(plan["expected"]["unique_model_ids"], 1):
            record = selection["selected_models"][run_id]
            folder = RAW / "models" / run_id
            folder.mkdir(exist_ok=False)
            event("model_inference_started", run_id=run_id)
            write(folder / "status.json", dict(status="running", started_at_utc=now()), exclusive=True)
            start = time.monotonic()
            model, net = load_checkpoint(record, ROOT)
            dataset = data[record["dataset"]]
            metrics, outputs = evaluate(model, net, dataset["inputs"], dataset["labels"], batch_size=256)
            metrics.update(run_id=run_id, dataset=record["dataset"], seed=record["seed"], method=record["method"],
                           coefficient=record["coefficient"], checkpoint_sha256=record["checkpoint_sha256"],
                           model_sha256=record["model_sha256"], data_manifest_sha256=state["data_manifest_sha256"][record["dataset"]],
                           runtime_s=time.monotonic() - start)
            for name, array in outputs.items():
                np.save(folder / (name + ".npy"), array)
            write(folder / "metrics.json", metrics, exclusive=True)
            write(folder / "manifest.json", {p.name: digest(p) for p in sorted(folder.iterdir()) if p.name != "status.json"}, exclusive=True)
            write(folder / "status.json", dict(status="complete", finished_at_utc=now()))
            event("model_complete", run_id=run_id, metrics_sha256=digest(folder / "metrics.json"))
            print(f"{index}/20 {run_id}: hard {metrics['hard_accuracy_pct']:.2f}% soft {metrics['soft_accuracy_pct']:.2f}% toggles {metrics['hard_total_toggles']} ({metrics['runtime_s']:.1f}s)", flush=True)
        gate()  # All872 original validation artifacts still unchanged.
        state.update(status="complete", finished_at_utc=now())
        write(RAW / "status.json", state)
        event("all_models_complete", models=20, pairs=12)
    except BaseException as exc:
        state.update(status="inference_failed", error=repr(exc))
        write(RAW / "status.json", state)
        event("inference_failed_no_automatic_retry", error=repr(exc), traceback=traceback.format_exc())
        raise


def summarize(out):
    plan, state, _ = checked_plan()
    require(state["status"] == "complete", "Incomplete one-time evaluation")
    require(state["data_manifest_sha256"] == {d: digest(RAW / "data" / d / "manifest.json")
                                              for d in plan["expected"]["datasets"]}, "Pinned test manifests changed")
    models = []
    data = {d: verify_data(d) for d in plan["expected"]["datasets"]}
    require(sorted(p.name for p in (RAW / "models").iterdir()) == plan["expected"]["unique_model_ids"], "Wrong saved model inventory")
    for run_id in plan["expected"]["unique_model_ids"]:
        folder = RAW / "models" / run_id
        require(read(folder / "status.json")["status"] == "complete", "Incomplete model")
        for name, sha in read(folder / "manifest.json").items():
            require(digest(folder / name) == sha, "Saved inference output changed")
        m = read(folder / "metrics.json")
        labels = data[m["dataset"]]["labels"]
        require(m["data_manifest_sha256"] == state["data_manifest_sha256"][m["dataset"]]
                == digest(RAW / "data" / m["dataset"] / "manifest.json"), "Summary data identity changed")
        arrays = {k: np.load(folder / f"{k}.npy", allow_pickle=False)
                  for k in ("hard_scores", "hard_classes", "soft_logits", "soft_classes")}
        require(arrays["hard_scores"].shape == arrays["soft_logits"].shape == (10000, 10)
                and arrays["hard_scores"].dtype == np.int64 and np.isfinite(arrays["soft_logits"]).all(), "Invalid saved scores")
        for mode, key, count in (("hard", "scores", "correct"), ("soft", "logits", "soft_correct")):
            classes = arrays[f"{mode}_{key}"].argmax(1)
            require(np.array_equal(classes, arrays[f"{mode}_classes"])
                    and int((classes == labels).sum()) == m[count], "Saved classes/count differ")
            require(m[f"{mode}_accuracy_pct"] == 100 * m[count] / 10000, "Saved accuracy differs")
        logits = torch.from_numpy(arrays["soft_logits"])
        loss = sum(F.cross_entropy(logits[i:i+256], torch.from_numpy(labels[i:i+256]), reduction="sum").item()
                   for i in range(0, len(labels), 256)) / len(labels)
        require(abs(loss - m["test_cross_entropy"]) < 1e-7, "Saved soft loss differs")
        require(m["eval_n"] == 10000 and m["opportunities"] == 479952000
                and m["image_pairs"] == 9999 and m["num_gates"] == 48000
                and len(m["per_layer_toggles"]) == 6
                and sum(m["per_layer_toggles"]) == m["hard_total_toggles"], "Activity denominator/count differs")
        models.append(m)
    summary = dict(schema="dec28_official_test_summary_v1", status="READY FOR INDEPENDENT VERIFICATION",
                   selection_sha256=plan["selection_sha256"], plan_sha256=state["plan_sha256"],
                   data_manifest_sha256=state["data_manifest_sha256"], **paired_summary(plan["expected"]["pairs"], models))
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    write(out / "summary.json", summary, exclusive=True)
    lines = ["# Frozen official-test evaluation", "", "READY FOR INDEPENDENT VERIFICATION. All20 models/12 pairs retained; no test-driven selection.", "",
             "| Dataset | Method / role | Accuracy loss pp (mean ± sample SD) | Logical reduction % (mean ± sample SD) | Within1pp | Failed seeds |",
             "|---|---|---:|---:|---:|---|"]
    for g in summary["groups"]:
        a, r = g["accuracy_loss_pp"], g["switching_reduction_pct"]
        lines.append(f"| {g['dataset']} | {g['method']} / {g['role']} | {a['mean']:.3f} ± {a['sd']:.3f} | {r['mean']:.3f} ± {r['sd']:.3f} | {g['within_1pp']}/4 | {g['failed_seeds']} |")
    lines += ["", summary["interpretation"], "", "Digits reserved450 not evaluated; CIFAR deferred; B and Fashion A outside accepted official scope.", ""]
    (out / "summary.md").write_text("\n".join(lines))
    import csv
    with (out / "test_registry.csv").open("x", newline="") as f:
        fields = ["run_id", "dataset", "seed", "method", "coefficient", "eval_partition", "eval_n", "soft_correct", "correct", "soft_accuracy_pct", "hard_accuracy_pct", "hard_total_toggles", "opportunities", "checkpoint_sha256", "model_sha256", "data_manifest_sha256"]
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(models)
    print(json.dumps(summary["groups"], indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--prepare", action="store_true")
    action.add_argument("--acquire", action="store_true", help="Acquisition only; retries before inference are logged")
    action.add_argument("--run", action="store_true")
    action.add_argument("--summarize", action="store_true", help="Saved-output checks/rebuild; no inference")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--out", type=Path, help="New summary folder; never overwrites")
    args = parser.parse_args()
    torch.set_num_threads(1)
    if args.prepare:
        prepare()
    elif args.acquire:
        acquire(args.download)
    elif args.run:
        run()
    else:
        require(args.out is not None, "--summarize requires --out")
        summarize(args.out)


if __name__ == "__main__":
    main()
