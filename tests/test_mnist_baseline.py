"""Step 1.1 checks use synthetic inputs only; they are not MNIST results."""
import importlib.util
import json
from pathlib import Path
import struct
import sys

import numpy as np
import pytest
import torch
from torch.nn import functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn import hard
from dlgn.mnist_baseline import BaselineDLGN, FactoredLogicLayer, encode, evaluate, read_idx, load_training
from dlgn.model import DLGN, LogicLayer
from dlgn.experiment import digest

spec = importlib.util.spec_from_file_location("mnist_runner", ROOT / "scripts/run_mnist_baseline.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


def test_encoding_edges_and_row_major():
    images = np.zeros((2, 28, 28), dtype=np.uint8)
    images[0, 0, :6] = [0, 63, 127, 128, 192, 255]
    images[1, 2, 3] = 128
    encoded = encode(images)
    assert encoded.dtype == bool and encoded.shape == (2, 784)
    assert encoded[0, :6].tolist() == [False, False, False, True, True, True]
    assert encoded[1].nonzero()[0].tolist() == [59]
    assert np.array_equal(encoded, np.round(images.reshape(2, -1).astype(np.float32)/255).astype(bool))
    with pytest.raises(ValueError):
        encode(images.astype(float))


def test_idx_rejects_corruption():
    payload = struct.pack(">III", 0x802, 2, 3) + bytes(range(6))
    assert np.array_equal(read_idx(payload, (2, 3)), np.arange(6).reshape(2,3))
    for bad in (payload[:-1], payload+b"x", b"", struct.pack(">III", 0x803, 2, 3)+bytes(range(6))):
        with pytest.raises(ValueError):
            read_idx(bad, (2, 3))


def test_loader_never_requests_test_and_rejects_bad_digest(tmp_path, monkeypatch):
    import dlgn.mnist_baseline as module
    calls = []
    def fake_open(url, **kwargs):
        calls.append(url)
        import io
        return io.BytesIO(b"wrong resource")
    monkeypatch.setattr(module, "urlopen", fake_open)
    with pytest.raises(ValueError, match="checksum"):
        load_training(tmp_path, download=True)
    assert len(calls) == 1 and "train-images" in calls[0]
    assert not list(tmp_path.iterdir())
    with pytest.raises(FileNotFoundError):
        load_training(tmp_path)


@pytest.mark.parametrize("seed", [0, 3])
def test_factored_forward_and_all_gradients_match_original(seed):
    old = LogicLayer(13, 20, torch.Generator().manual_seed(seed)).double()
    new = FactoredLogicLayer(13, 20, torch.Generator().manual_seed(seed)).double()
    a = torch.rand((7, 13), generator=torch.Generator().manual_seed(8), dtype=torch.double, requires_grad=True)
    b = a.detach().clone().requires_grad_()
    assert torch.equal(old.ia, new.ia) and torch.equal(old.ib, new.ib)
    ya, yb = old(a), new(b)
    torch.testing.assert_close(ya, yb, atol=1e-14, rtol=1e-14)
    upstream = torch.randn(ya.shape, dtype=torch.double)
    (ya*upstream).sum().backward()
    (yb*upstream).sum().backward()
    torch.testing.assert_close(old.weights.grad, new.weights.grad, atol=1e-13, rtol=1e-12)
    torch.testing.assert_close(a.grad, b.grad, atol=1e-13, rtol=1e-12)


def test_all_16_hard_truth_tables():
    model = FactoredLogicLayer(2, 16, torch.Generator().manual_seed(0))
    with torch.no_grad():
        model.ia.fill_(0)
        model.ib.fill_(1)
        model.weights.fill_(-100)
        model.weights[torch.arange(16), torch.arange(16)] = 100
    x = torch.tensor([[0.,0.], [0.,1.], [1.,0.], [1.,1.]])
    expected = torch.tensor([[(g >> (3-i)) & 1 for g in range(16)] for i in range(4)]).float()
    model.hard = True
    assert torch.equal(model(x), expected)
    model.hard = False
    assert torch.equal(model(x), expected)


def test_whole_network_initialization_gradients_and_scaling(tmp_path):
    old = DLGN(12, 20, 3, 10, 10, seed=2)
    new = BaselineDLGN(12, 20, 3, 10, 10, seed=2)
    assert all(torch.equal(a,b) for a,b in zip(old.state_dict().values(), new.state_dict().values()))
    x = torch.randint(2, (7, 12)).float()
    y = torch.arange(7)
    la, lb = F.cross_entropy(old(x),y), F.cross_entropy(new(x),y)
    torch.testing.assert_close(la, lb)
    la.backward()
    lb.backward()
    for a,b in zip(old.parameters(),new.parameters()):
        assert b.grad is not None and torch.isfinite(b.grad).all() and torch.count_nonzero(b.grad)
        torch.testing.assert_close(a.grad,b.grad,atol=2e-8,rtol=1e-4)
    net = new.to_json(tmp_path / "model.json")
    new.set_hard(True)
    torch.testing.assert_close(new(x)*10,torch.from_numpy(hard.scores(net,x.numpy())),atol=1e-6,rtol=0,check_dtype=False)


def test_streaming_counts_uneven_batches_and_ties(tmp_path):
    model = BaselineDLGN(12, 20, 3, 10, 10, seed=2)
    x = np.random.default_rng(1).integers(2, size=(11, 12)).astype(bool)
    y = np.arange(11)%10
    net = model.to_json(tmp_path / "model.json")
    whole, scores = evaluate(model,net,x,y,batch_size=11)
    expected = np.concatenate(hard.forward_bits(net,x),axis=1)
    assert whole["hard_total_toggles"] == np.count_nonzero(expected[1:] != expected[:-1])
    assert whole["opportunities"] == 60*10
    assert whole["correct"] == int((hard.predict(net,x)==y).sum())
    for bs in (1,2,4):
        metrics, s = evaluate(model,net,x,y,batch_size=bs)
        assert np.array_equal(s,scores)
        for key in ("correct","soft_correct","hard_total_toggles","hard_toggle_rate","per_layer_toggles"):
            assert metrics[key] == whole[key]
        assert metrics["validation_loss"] == pytest.approx(whole["validation_loss"],abs=1e-6)
    with torch.no_grad():
        for layer in model.layers:
            layer.weights.fill_(-10)
            layer.weights[:,0] = 10
    net = model.to_json(tmp_path / "zero.json")
    metrics, scores = evaluate(model,net,x,y,batch_size=4)
    assert np.all(scores == 0) and np.all(scores.argmax(1)==0)
    assert metrics["hard_total_toggles"] == 0


def test_blocked_run_record_and_no_overwrite(tmp_path, monkeypatch):
    config = json.loads((ROOT / "configs/research_dec28/mnist_baseline_v1.json").read_text())
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config))
    monkeypatch.setattr(runner,"environment",lambda: {"git_commit":"test"})
    def missing(*args, **kwargs):
        raise FileNotFoundError("train files unavailable")
    monkeypatch.setattr(runner,"load_training",missing)
    for _ in range(1):
        with pytest.raises(FileNotFoundError):
            runner.run(path,"blocked",tmp_path/"data",tmp_path/"runs",tmp_path/"ledger")
    folder = tmp_path/"runs"/"blocked"
    assert json.loads((folder/"status.json").read_text())["status"] == "blocked"
    assert "unavailable" in (folder/"error.log").read_text()
    before = digest(folder/"status.json")
    with pytest.raises(FileExistsError):
        runner.run(path,"blocked",tmp_path/"data",tmp_path/"runs",tmp_path/"ledger")
    assert digest(folder/"status.json") == before
    assert "blocked" in (tmp_path/"ledger"/"run_registry.csv").read_text()


def test_synthetic_end_to_end_resume_equivalence(tmp_path, monkeypatch):
    """Interrupt after an epoch checkpoint; resume must equal uninterrupted run."""
    config = json.loads((ROOT / "configs/research_dec28/mnist_baseline_v1.json").read_text())
    config.update(width=20,depth=2,epochs=2,batch_size=17,eval_batch_size=7,validation_n=20)
    path = tmp_path/"config.json"
    path.write_text(json.dumps(config))
    rng = np.random.default_rng(4)
    images = rng.integers(256,size=(120,28,28),dtype=np.uint8)
    labels = np.tile(np.arange(10),12).astype(np.int64)
    monkeypatch.setattr(runner,"load_training",lambda *a,**k: (images,labels,{"synthetic":True}))
    monkeypatch.setattr(runner,"environment",lambda: {"git_commit":"test"})
    real_evaluate = runner.evaluate
    calls = []
    def interrupt(*a,**k):
        calls.append(1)
        if len(calls)==2:
            raise RuntimeError("synthetic interruption")
        return real_evaluate(*a,**k)
    monkeypatch.setattr(runner,"evaluate",interrupt)
    with pytest.raises(RuntimeError,match="synthetic interruption"):
        runner.run(path,"resumed",tmp_path/"data",tmp_path/"runs",tmp_path/"ledger")
    interrupted = tmp_path/"runs"/"resumed"
    original = (interrupted/"checkpoint.pt").read_bytes()
    (interrupted/"checkpoint.pt").write_bytes(original+b"tampered")
    with pytest.raises(ValueError,match="checkpoint hash"):
        runner.run(path,"resumed",tmp_path/"data",tmp_path/"runs",tmp_path/"ledger",resume=True)
    (interrupted/"checkpoint.pt").write_bytes(original)
    changed_labels=labels.copy()
    changed_labels[0],changed_labels[1]=changed_labels[1],changed_labels[0]
    monkeypatch.setattr(runner,"load_training",lambda *a,**k: (images,changed_labels,{"synthetic":True}))
    with pytest.raises(ValueError,match="labels differ"):
        runner.run(path,"resumed",tmp_path/"data",tmp_path/"runs",tmp_path/"ledger",resume=True)
    monkeypatch.setattr(runner,"load_training",lambda *a,**k: (images,labels,{"synthetic":True}))
    monkeypatch.setattr(runner,"evaluate",real_evaluate)
    runner.run(path,"resumed",tmp_path/"data",tmp_path/"runs",tmp_path/"ledger",resume=True)
    runner.run(path,"whole",tmp_path/"data",tmp_path/"runs",tmp_path/"ledger")
    resumed,whole = [tmp_path/"runs"/name for name in ("resumed","whole")]
    assert (resumed/"model.json").read_text()==(whole/"model.json").read_text()
    assert json.loads((resumed/"metrics.json").read_text())==json.loads((whole/"metrics.json").read_text())
    for name in ("resumed","whole"):
        checkpoint=torch.load(tmp_path/"runs"/name/"checkpoint.pt",weights_only=False)
        assert checkpoint["completed_epochs"]==2
        assert all(int(s["step"])==12 for s in checkpoint["optimizer"]["state"].values())


def test_summary_never_promotes_smoke_or_legacy_runs_to_baseline(tmp_path):
    spec = importlib.util.spec_from_file_location("mnist_summary", ROOT / "scripts/summarize_mnist_baseline.py")
    summary = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(summary)
    (tmp_path/"run_registry.csv").write_text("run_id,dataset,status,epochs\nlegacy,MNIST,complete,60\n")
    assert summary.generate(tmp_path)["baseline_completed"] is False
    for name,role,epochs in (("smoke","smoke",1),("legacy","",60),("short_mislabeled","baseline",1)):
        runner.registry_update(tmp_path/"run_registry.csv",dict(run_id=name,dataset="MNIST",status="complete",run_role=role,epochs=epochs))
    result=summary.generate(tmp_path)
    assert result["baseline_completed"] is False
    assert result["status"] == "PARTIAL"
    assert result["completed_smoke_runs"]==["smoke"]
    assert "No completed MNIST baseline" in (tmp_path/"comparison_summary.md").read_text()
    runner.registry_update(tmp_path/"run_registry.csv",dict(run_id="baseline",dataset="MNIST",status="running",run_role="baseline",epochs=60))
    result=summary.generate(tmp_path)
    assert result["status"] == "RUNNING" and result["baseline_completed"] is False
    assert result["running_runs"] == ["baseline"]
    runner.registry_update(tmp_path/"run_registry.csv",dict(run_id="baseline",dataset="MNIST",status="complete",run_role="baseline",epochs=60))
    result=summary.generate(tmp_path)
    assert result["baseline_completed"] is True
    assert "No completed MNIST baseline" not in (tmp_path/"comparison_summary.md").read_text()
