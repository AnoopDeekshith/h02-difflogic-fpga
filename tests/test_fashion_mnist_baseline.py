"""Step 1.2 synthetic correctness checks; these are not Fashion-MNIST results."""
import csv
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

import numpy as np
import pytest
import torch

from dlgn import fashion_mnist_baseline as data
from dlgn.experiment import digest
from dlgn.mnist_baseline import TRAIN_RESOURCES as MNIST_RESOURCES


ROOT = Path(__file__).resolve().parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


fashion = module("fashion_runner_test", "scripts/run_fashion_mnist_baseline.py")
mnist = module("mnist_runner_for_parity", "scripts/run_mnist_baseline.py")
report = module("fashion_report_test", "scripts/report_fashion_mnist_baseline.py")
summary = module("benchmark_summary_test", "scripts/summarize_benchmark_baselines.py")


def config():
    return json.loads((ROOT / "configs/research_dec28/fashion_mnist_baseline_v1.json").read_text())


def test_training_resources_distinct_from_mnist_and_never_request_test(tmp_path, monkeypatch):
    assert set(data.TRAIN_RESOURCES) == set(MNIST_RESOURCES)
    assert all(data.TRAIN_RESOURCES[k] != MNIST_RESOURCES[k] for k in MNIST_RESOURCES)
    # Synthetic all-zero images with valid full IDX dimensions, never real data.
    payloads = {
        "train-images-idx3-ubyte.gz": gzip.compress(struct.pack(">IIII", 0x803, 60000, 28, 28) + bytes(60000 * 784)),
        "train-labels-idx1-ubyte.gz": gzip.compress(struct.pack(">II", 0x801, 60000) + bytes(range(10)) * 6000),
    }
    monkeypatch.setattr(data, "TRAIN_RESOURCES", {k: hashlib.md5(v).hexdigest() for k, v in payloads.items()})
    calls = []
    def fake_open(url, **kwargs):
        import io
        name = url.rsplit("/", 1)[1]
        calls.append(name)
        return io.BytesIO(payloads[name])
    monkeypatch.setattr(data, "urlopen", fake_open)
    x, y, manifest = data.load_training(tmp_path, download=True)
    assert x.shape == (60000, 28, 28) and x.dtype == np.uint8
    assert y.shape == (60000,) and y.dtype == np.int64
    assert calls == list(payloads) and all(name.startswith("train-") for name in calls)
    assert set(manifest) == set(payloads)
    for name, payload in payloads.items():
        assert manifest[name]["sha256"] == hashlib.sha256(payload).hexdigest()
    assert not list(tmp_path.glob("*.partial"))
    (tmp_path / "train-images-idx3-ubyte.gz").write_bytes(b"wrong dataset or corrupt archive")
    with pytest.raises(ValueError, match="checksum"):
        data.load_training(tmp_path)


def test_wrong_download_never_installs_partial_archive(tmp_path, monkeypatch):
    import io
    monkeypatch.setattr(data, "urlopen", lambda *a, **k: io.BytesIO(b"invalid archive"))
    with pytest.raises(ValueError, match="checksum"):
        data.load_training(tmp_path, download=True)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("field,value", [("dataset", "MNIST-official-training-only"),
                                         ("protocol_id", "dec28-mnist-baseline-v1")])
def test_rejects_mnist_configuration(field, value):
    c = config(); c[field] = value
    with pytest.raises(ValueError):
        fashion.validate_config(c)


@pytest.mark.parametrize("role,epochs", [("baseline", 1), ("baseline", 2), ("smoke", 2)])
def test_budget_labels_are_enforced_by_runner_and_report(tmp_path, role, epochs):
    c = config(); c.update(run_role=role, epochs=epochs)
    with pytest.raises(ValueError, match="epoch"):
        fashion.validate_config(c)
    (tmp_path / "config.json").write_text(json.dumps(c))
    (tmp_path / "dataset.json").write_text(json.dumps(dict(dataset="Fashion-MNIST", protocol_id=c["protocol_id"], train_n=50000, validation_n=10000, official_test_accessed=False)))
    fashion.atomic_json(tmp_path / "manifest.json",dict(files={p.name:digest(p) for p in tmp_path.iterdir() if p.is_file()}))
    fashion.atomic_json(tmp_path / "status.json",dict(status="complete",manifest_sha256=digest(tmp_path / "manifest.json")))
    with pytest.raises(ValueError, match="epoch"):
        report.generate(tmp_path, tmp_path / "report")


def test_shared_registry_preserves_mnist_run(tmp_path):
    ledger = tmp_path / "ledger"
    registry = ledger / "run_registry.csv"
    mnist.registry_update(registry, dict(run_id="existing-mnist", dataset="MNIST", step_id="dec28:1.1", status="complete"))
    before = digest(registry)
    path = tmp_path / "config.json"; path.write_text(json.dumps(config()))
    with pytest.raises(ValueError, match="already exists"):
        fashion.run(path, "existing-mnist", tmp_path / "data", tmp_path / "runs", ledger)
    assert digest(registry) == before and not (tmp_path / "runs").exists()
    with pytest.raises(ValueError, match="another dataset"):
        fashion.registry_update(registry, dict(run_id="existing-mnist", dataset="Fashion-MNIST", step_id="dec28:1.2"))
    assert digest(registry) == before


def test_resume_matches_frozen_mnist_training_algorithm(tmp_path, monkeypatch):
    rng = np.random.default_rng(4)
    images = rng.integers(256, size=(120, 28, 28), dtype=np.uint8)
    labels = np.tile(np.arange(10), 12).astype(np.int64)
    for runner in (mnist, fashion):
        monkeypatch.setattr(runner, "load_training", lambda *a, **k: (images, labels, {"synthetic": True}))
        monkeypatch.setattr(runner, "environment", lambda: {"git_commit": "synthetic-test"})
    fc = config()
    fc.update(width=20, depth=2, epochs=60, batch_size=17, eval_batch_size=7, validation_n=20)
    mc = dict(fc, dataset="MNIST-official-training-only", protocol_id="dec28-mnist-baseline-v1")
    fp = tmp_path / "fashion.json"; fp.write_text(json.dumps(fc))
    mp = tmp_path / "mnist.json"; mp.write_text(json.dumps(mc))
    real = fashion.evaluate
    calls = []
    def interrupt(*args, **kwargs):
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("synthetic interruption")
        return real(*args, **kwargs)
    monkeypatch.setattr(fashion, "evaluate", interrupt)
    with pytest.raises(RuntimeError, match="synthetic interruption"):
        fashion.run(fp, "fashion-synthetic", tmp_path / "data", tmp_path / "runs", tmp_path / "ledger")
    folder = tmp_path / "runs/fashion-synthetic"
    state_bytes = (folder / "checkpoint.pt").read_bytes()
    (folder / "checkpoint.pt").write_bytes(state_bytes + b"corrupt")
    with pytest.raises(ValueError, match="checkpoint hash"):
        fashion.run(fp, "fashion-synthetic", tmp_path / "data", tmp_path / "runs", tmp_path / "ledger", resume=True)
    (folder / "checkpoint.pt").write_bytes(state_bytes)
    changed = labels.copy(); changed[0], changed[1] = changed[1], changed[0]
    monkeypatch.setattr(fashion, "load_training", lambda *a, **k: (images, changed, {"synthetic": True}))
    with pytest.raises(ValueError, match="labels differ"):
        fashion.run(fp, "fashion-synthetic", tmp_path / "data", tmp_path / "runs", tmp_path / "ledger", resume=True)
    monkeypatch.setattr(fashion, "load_training", lambda *a, **k: (images, labels, {"synthetic": True}))
    monkeypatch.setattr(fashion, "evaluate", real)
    fashion.run(fp, "fashion-synthetic", tmp_path / "data", tmp_path / "runs", tmp_path / "ledger", resume=True)
    mnist.run(mp, "mnist-synthetic", tmp_path / "data", tmp_path / "runs", tmp_path / "ledger")
    reference = tmp_path / "runs/mnist-synthetic"
    for name in ("model.json", "metrics.json"):
        assert json.loads((folder / name).read_text()) == json.loads((reference / name).read_text())
    for name in ("split_indices.npz", "validation_scores.npy", "validation_classes.npy"):
        assert (folder / name).read_bytes() == (reference / name).read_bytes()
    checkpoint = torch.load(folder / "checkpoint.pt", weights_only=False)
    assert checkpoint["completed_epochs"] == 60
    assert all(int(s["step"]) == 360 for s in checkpoint["optimizer"]["state"].values())
    rows = list(csv.DictReader((tmp_path / "ledger/run_registry.csv").open()))
    assert {(r["dataset"], r["step_id"]) for r in rows} == {("Fashion-MNIST", "dec28:1.2"), ("MNIST", "dec28:1.1")}
    assert json.loads((folder / "dataset.json").read_text())["dataset"] == "Fashion-MNIST"
    with pytest.raises(ValueError, match="training split"):
        report.generate(folder, tmp_path / "reports")  # Synthetic 120-row pool is never reportable as real 60k data.


def test_cross_dataset_table_never_uses_smoke_or_other_step(tmp_path):
    registry = tmp_path / "run_registry.csv"
    for row in (
        dict(run_id="mnist",dataset="MNIST",step_id="dec28:1.1",status="complete",run_role="baseline",epochs=60,hard_accuracy_pct=97.03),
        dict(run_id="fashion-smoke",dataset="Fashion-MNIST",step_id="dec28:1.2",status="complete",run_role="smoke",epochs=1,hard_accuracy_pct=99),
        dict(run_id="wrong-step",dataset="Fashion-MNIST",step_id="dec28:9.9",status="complete",run_role="baseline",epochs=60,hard_accuracy_pct=100),
    ):
        fashion.registry_update(registry,row)
    result, rows = summary.generate(tmp_path)
    assert result["baseline_completed"] is False
    fm = next(r for r in rows if r["dataset"] == "Fashion-MNIST")
    assert fm["status"] == "PILOT_ONLY" and fm["hard_accuracy_pct"] is None
    fashion.registry_update(registry,dict(run_id="fashion-baseline",dataset="Fashion-MNIST",step_id="dec28:1.2",status="complete",run_role="baseline",epochs=60,hard_accuracy_pct=80))
    result, rows = summary.generate(tmp_path)
    assert result["baseline_completed"] is True
    assert [r["run_id"] for r in rows] == ["mnist", "fashion-baseline"]
