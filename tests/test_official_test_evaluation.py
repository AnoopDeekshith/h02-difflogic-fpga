import gzip
import hashlib
import json
import struct

import numpy as np
import pytest
import torch

from dlgn import hard
from dlgn.mnist_baseline import BaselineDLGN
from dlgn.official_test import decode_archive, evaluate, input_arrays, load_checkpoint, paired_summary, digest
from scripts import evaluate_frozen_official_tests as runner


def archive(array):
    header = struct.pack(">" + "I" * (array.ndim + 1), 0x800 + array.ndim, *array.shape)
    payload = gzip.compress(header + array.tobytes())
    return payload, hashlib.md5(payload).hexdigest()


def test_official_idx_checksum_and_exact_payload():
    x = np.arange(12, dtype=np.uint8).reshape(3, 2, 2)
    payload, md5 = archive(x)
    assert np.array_equal(decode_archive(payload, md5, x.shape), x)
    with pytest.raises(ValueError, match="checksum"):
        decode_archive(payload + b"x", md5, x.shape)
    with pytest.raises(ValueError, match="dimensions"):
        decode_archive(payload, md5, (2, 2, 3))
    payload = gzip.compress(gzip.decompress(payload) + b"x")
    with pytest.raises(ValueError, match="length"):
        decode_archive(payload, hashlib.md5(payload).hexdigest(), x.shape)


def test_official_encoding_labels_and_original_order():
    images = np.zeros((3, 28, 28), dtype=np.uint8)
    images[0, 0, :4] = [0, 127, 128, 255]
    images[2, 27, 27] = 255
    a = input_arrays(images, np.array([9, 0, 3], dtype=np.uint8))
    assert a["inputs"][0, :4].tolist() == [False, False, True, True]
    assert a["inputs"][2, 783]
    assert a["order"].tolist() == [0, 1, 2]
    assert a["labels"].dtype == np.int64 and a["labels"].tolist() == [9, 0, 3]
    with pytest.raises(ValueError, match="labels"):
        input_arrays(images, np.array([0, 1, 10], dtype=np.uint8))


def small_model(tied=False):
    m = BaselineDLGN(2, 4, 2, 2, 3, seed=7)
    if tied:
        with torch.no_grad():
            for layer in m.layers:
                layer.weights.fill_(-2)
                layer.weights[:, 0] = 2  # constant0: every class tied
    net = dict(m.cfg, layers=[dict(ia=l.ia.tolist(), ib=l.ib.tolist(), gates=l.gate_ids().tolist()) for l in m.layers])
    return m, net


@pytest.mark.parametrize("batch", [1, 2, 3, 7])
def test_streaming_scores_counts_boundaries_and_no_training(batch):
    m, net = small_model()
    x = np.array([[0, 0], [0, 1], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]], dtype=bool)
    y = np.arange(7, dtype=np.int64) % 2
    before = {k: v.clone() for k, v in m.state_dict().items()}
    metrics, outputs = evaluate(m, net, x, y, batch)
    states = hard.forward_bits(net, x)
    scores = states[-1].reshape(7, 2, 2).sum(-1)
    assert np.array_equal(outputs["hard_scores"], scores)
    assert np.array_equal(outputs["hard_classes"], scores.argmax(1))
    assert metrics["per_layer_toggles"] == [int(np.count_nonzero(s[1:] != s[:-1])) for s in states]
    assert metrics["opportunities"] == 8 * 6
    assert metrics["correct"] == int((scores.argmax(1) == y).sum())
    assert metrics["test_evaluated"] and metrics["eval_partition"] == "official_test"
    assert "validation_loss" not in metrics
    assert all(torch.equal(v, m.state_dict()[k]) for k, v in before.items())
    assert all(p.grad is None for p in m.parameters())


def test_lowest_class_on_tie_and_score_mismatch_is_fatal(monkeypatch):
    m, net = small_model(tied=True)
    x = np.zeros((3, 2), dtype=bool)
    metrics, outputs = evaluate(m, net, x, np.array([0, 1, 0], dtype=np.int64), 2)
    assert outputs["hard_classes"].tolist() == [0, 0, 0]
    assert metrics["hard_tied_rows"] == 3 and metrics["correct"] == 2
    original = hard.forward_bits
    def damaged(net, x):
        states = original(net, x)
        states[-1][:, 0] = True
        return states
    monkeypatch.setattr(hard, "forward_bits", damaged)
    with pytest.raises(ValueError, match="mismatch"):
        evaluate(m, net, x, np.zeros(3, dtype=np.int64), 2)
    assert not m.layers[0].hard


def fixture_pairs():
    pairs, models = [], []
    for seed in range(1, 5):
        common = dict(dataset="mnist", seed=seed, data_manifest_sha256="same", eval_n=10000, opportunities=479952000)
        ctrl = dict(common, run_id=f"ctrl{seed}", correct=9700, hard_total_toggles=1000)
        models.append(ctrl)
        for method in ("A", "C"):
            name = f"{method}{seed}"
            # Exactly1pp passes; negative accuracy losses are preserved.
            models.append(dict(common, run_id=name, correct=9600 if seed == 1 else 9710,
                               hard_total_toggles=900 if seed != 4 else 1001))
            pairs.append(dict(dataset="mnist", seed=seed, method=method, role="test",
                              candidate_run_id=name, control_run_id=ctrl["run_id"]))
    return pairs, models


def test_paired_statistics_budget_failures_and_control_dedup():
    pairs, models = fixture_pairs()
    summary = paired_summary(pairs, models)
    assert len(summary["models"]) == 12  # shared controls counted once
    for g in summary["groups"]:
        assert g["within_1pp"] == 4 and g["failed_seeds"] == [4]
        assert g["accuracy_loss_pp"]["mean"] == pytest.approx(.175)
        assert g["accuracy_loss_pp"]["sd"] == pytest.approx(.55)
    assert any(p["accuracy_loss_pp"] < 0 for p in summary["pairs"])
    models[1]["correct"] = 9599
    assert paired_summary(pairs, models)["groups"][0]["within_1pp"] == 3


@pytest.mark.parametrize("damage", ["duplicate", "missing", "order", "seeds"])
def test_paired_summary_rejects_inconsistency(damage):
    pairs, models = fixture_pairs()
    if damage == "duplicate":
        models.append(models[0])
    elif damage == "missing":
        models.pop()
    elif damage == "order":
        models[1]["data_manifest_sha256"] = "different"
    else:
        pairs[-1]["seed"] = 1
    with pytest.raises(ValueError):
        paired_summary(pairs, models)


def test_checkpoint_reconstruction_and_epoch_guard(tmp_path):
    # A synthetic784-input model exercises real strict checkpoint and JSON loading.
    folder = tmp_path / "raw"
    folder.mkdir()
    # Production loader requires10 classes; use a minimal10-wide model.
    m = BaselineDLGN(784, 10, 2, 10, 3, seed=7)
    cfg = dict(device="cpu", threads=1, eval_batch_size=256)
    (tmp_path / "config.json").write_text(json.dumps(cfg))
    net = dict(m.cfg, layers=[dict(ia=l.ia.tolist(), ib=l.ib.tolist(), gates=l.gate_ids().tolist()) for l in m.layers])
    (folder / "model.json").write_text(json.dumps(net))
    ck = dict(config=cfg, completed_epochs=60, split_id="split", model=m.state_dict(), history=[dict(epoch=i) for i in range(1, 61)])
    torch.save(ck, folder / "checkpoint.pt")
    r = dict(source_directory="raw", config_id="config.json", split_id="split", width=10, depth=2, tau=3, seed=7,
             checkpoint_sha256=digest(folder / "checkpoint.pt"), model_sha256=digest(folder / "model.json"))
    assert load_checkpoint(r, tmp_path)[1] == net
    ck["completed_epochs"] = 59
    torch.save(ck, folder / "checkpoint.pt")
    r["checkpoint_sha256"] = digest(folder / "checkpoint.pt")
    with pytest.raises(ValueError, match="epoch60"):
        load_checkpoint(r, tmp_path)


def test_once_only_guards_before_data_or_model_access(tmp_path, monkeypatch):
    raw = tmp_path / "once"
    raw.mkdir()
    monkeypatch.setattr(runner, "RAW", raw)
    with pytest.raises(ValueError, match="claimed"):
        runner.prepare()
    monkeypatch.setattr(runner, "checked_plan", lambda: ({}, {"status": "complete"}, {}))
    with pytest.raises(ValueError, match="already started"):
        runner.run()
    with pytest.raises(ValueError, match="Acquisition not allowed"):
        runner.acquire(True)


def test_acquisition_failure_retained_without_inference(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "RAW", tmp_path)
    state = dict(status="awaiting_acquisition", plan_sha256="unchanged")
    monkeypatch.setattr(runner, "checked_plan", lambda: ({"expected": {"datasets": ["mnist"]}}, state, {}))
    def failed(*a, **kw):
        raise OSError("synthetic network failure")
    monkeypatch.setattr(runner, "urlopen", failed)
    with pytest.raises(OSError, match="synthetic"):
        runner.acquire(True)
    assert runner.read(tmp_path / "status.json")["status"] == "acquisition_failed"
    assert not (tmp_path / "models").exists()
    assert "acquisition_failed_no_inference" in (tmp_path / "events.jsonl").read_text()


def test_gate_requires_accepted_committed_hashes_before_freeze(tmp_path, monkeypatch):
    selection, acceptance = tmp_path / "selection.json", tmp_path / "acceptance.json"
    selection.write_text("{}")
    monkeypatch.setattr(runner, "SELECTION", selection)
    monkeypatch.setattr(runner, "ACCEPTANCE", acceptance)
    acceptance.write_text(json.dumps(dict(schema="dec28_selection_acceptance_v1", status="PENDING")))
    with pytest.raises(ValueError, match="independently accepted"):
        runner.gate()
    acceptance.write_text(json.dumps(dict(schema="dec28_selection_acceptance_v1", status="VERIFIED", selection_sha256="bad")))
    with pytest.raises(ValueError, match="acceptance hash"):
        runner.gate()
