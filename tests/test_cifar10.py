"""CIFAR-10 protocol and native relaxation regressions. No official data."""
import numpy as np
import pytest
import torch

from dlgn.cifar10 import encode
from dlgn.cifar_cpu import CpuDLGN
from dlgn.mnist_baseline import BaselineDLGN
from dlgn.penalties import training_loss
from scripts import run_cifar10 as cifar
from scripts import run_penalty_training as trainer
from scripts import summarize_penalty_confirmatory as confirm
from tests.test_penalty_confirmatory import control, run


def test_encoding_and_config():
    data = np.zeros((1, 3072), dtype=np.uint8)
    data[0, :8] = [0, 63, 64, 127, 128, 191, 192, 255]
    bits = encode(data)
    assert bits.shape == (1, 9216)
    assert bits[0, :24].reshape(-1, 3).sum(1).tolist() == [0, 0, 1, 1, 2, 2, 3, 3]
    cfg = cifar.config(0, cifar.CONTROL, 0)
    trainer.validate_config(cfg)
    for change in (dict(epochs=60), dict(validation_n=10000), dict(width=8000),
                   dict(seed=1), dict(protocol_id=trainer.PROTOCOL)):
        with pytest.raises(ValueError):
            trainer.validate_config(dict(cfg, **change))


@pytest.mark.parametrize("method,lam", [("unregularized", 0), ("batch_mean", .1),
                                        ("direct", .03), ("gradual_batch_mean", .3)])
def test_native_logits_and_gradients(method, lam):
    args = (8, 20, 3, 10, 1/0.03)
    models = [BaselineDLGN(*args), CpuDLGN(*args)]
    inputs = torch.rand(17, 8, generator=torch.Generator().manual_seed(5))
    labels = torch.arange(17) % 10
    for model in models:
        # Exercise duplicate fan-in and a non-multiple of the SIMD width.
        model.layers[1].ib[0] = model.layers[1].ia[0]
        x = inputs.clone().requires_grad_()
        logits = model(x)
        ce = torch.nn.functional.cross_entropy(logits, labels)
        loss, _ = training_loss(ce, method, lam, [l.last_out for l in model.layers])
        loss.backward()
        actual = [logits, loss, x.grad, *(p.grad for p in model.parameters())]
        if model is models[0]:
            expected = actual
        else:
            for a, b in zip(actual, expected):
                torch.testing.assert_close(a, b, rtol=1e-4, atol=1e-7)


def test_confirmation_uses_cifar_budget():
    candidate, baseline = run(9650, 700), control()
    for item in (candidate, baseline):
        item["config"]["epochs"] = item["row"]["epochs"] = 40
        item["history"] = item["history"][:40]
    assert confirm.check_pair(candidate, baseline, "mnist", 2, "batch_mean", .1, epochs=40) == []
    assert confirm.check_pair(candidate, baseline, "mnist", 2, "batch_mean", .1)
