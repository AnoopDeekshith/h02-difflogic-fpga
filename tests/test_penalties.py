"""Dec-28 plan Sections 2.2-2.4: the listed penalty test cases."""
import pytest
import torch

from dlgn.mnist_baseline import BaselineDLGN
from dlgn.penalties import (batch_mean_penalty, direct_penalty, epoch_lambda,
                            gradual_lambda, training_loss)


def col(values):
    """One gate observed over a batch: shape (B, 1)."""
    return [torch.tensor(values, dtype=torch.float64)[:, None]]


# ---- Method A ---------------------------------------------------------------
@pytest.mark.parametrize("seq", [[0, 0, 0, 0], [1, 1, 1, 1]])
def test_a_constant_is_zero(seq):
    assert batch_mean_penalty(col(seq)).item() == 0


@pytest.mark.parametrize("seq", [[0, 1, 0, 1], [0, 0, 1, 1], [.5, .5, .5, .5]])
def test_a_balanced_is_half(seq):
    # Same value for alternating, grouped and constant-0.5: A ignores order.
    assert batch_mean_penalty(col(seq)).item() == pytest.approx(0.5)


def test_a_matches_existing_model_penalty():
    torch.manual_seed(0)
    model = BaselineDLGN(20, 30, 3, 10, 10.0, seed=1)
    model(torch.randint(0, 2, (7, 20)).float())
    outs = [l.last_out for l in model.layers]
    assert torch.allclose(batch_mean_penalty(outs), model.activity_penalty("batch"))


def test_a_equal_weight_per_gate_across_layers():
    # Layer 1: 1 gate at p=.5 (alpha .5); layer 2: 3 constant gates (alpha 0).
    outs = [torch.tensor([[0.], [1.]]), torch.zeros(2, 3)]
    assert batch_mean_penalty(outs).item() == pytest.approx(0.5 / 4)


# ---- Method B ---------------------------------------------------------------
@pytest.mark.parametrize("seq,expected", [([0, 0, 0, 0], 0), ([0, 1, 0, 1], 1),
                                          ([0, 0, 1, 1], 1 / 3), ([.5, .5, .5], 0)])
def test_b_plan_cases(seq, expected):
    assert direct_penalty(col(seq)).item() == pytest.approx(expected)


def test_b_batch_of_one_is_skipped():
    assert direct_penalty(col([1.])) is None
    ce = torch.tensor(2.0)
    loss, raw = training_loss(ce, "direct", 0.3, col([1.]))
    assert loss is ce and raw is None


def test_b_normalizes_by_gate_pairs():
    # 2 gates x 3 pairs: one gate alternates (3 changes), other constant.
    outs = [torch.tensor([[0., 1.], [1., 1.], [0., 1.], [1., 1.]])]
    assert direct_penalty(outs).item() == pytest.approx(3 / (2 * 3))


def test_b_binary_equals_settled_toggle_indicator():
    g = torch.Generator().manual_seed(3)
    bits = torch.randint(0, 2, (9, 5), generator=g).double()
    toggles = (bits[1:] != bits[:-1]).sum().item()
    assert direct_penalty([bits]).item() == pytest.approx(toggles / (5 * 8))


# ---- gradients --------------------------------------------------------------
@pytest.mark.parametrize("method", ["batch_mean", "direct", "gradual_batch_mean"])
def test_penalties_give_finite_weight_gradients(method):
    torch.manual_seed(0)
    model = BaselineDLGN(16, 20, 2, 10, 10.0, seed=2)
    x = torch.randint(0, 2, (6, 16)).float()
    model(x)
    outs = [l.last_out for l in model.layers]
    raw = direct_penalty(outs) if method == "direct" else batch_mean_penalty(outs)
    raw.backward()
    grads = [p.grad for p in model.parameters()]
    assert all(g is not None and torch.isfinite(g).all() for g in grads)
    assert any(g.abs().sum() > 0 for g in grads)


# ---- lambda = 0 equivalence ----------------------------------------------------
@pytest.mark.parametrize("method", ["unregularized", "batch_mean", "direct"])
def test_lambda_zero_is_control_objective(method):
    ce = torch.tensor(1.25, requires_grad=True)
    loss, raw = training_loss(ce, method, 0.0, col([0, 1, 0, 1]))
    assert loss is ce and raw is None


def test_lambda_zero_training_step_identical():
    def step(method):
        model = BaselineDLGN(16, 20, 2, 10, 10.0, seed=4)
        opt = torch.optim.Adam(model.parameters(), lr=0.01)
        x = torch.randint(0, 2, (8, 16), generator=torch.Generator().manual_seed(5)).float()
        y = torch.arange(8) % 10
        for _ in range(3):
            ce = torch.nn.functional.cross_entropy(model(x), y)
            loss, _ = training_loss(ce, method, epoch_lambda(method, 0.0, 1, 60),
                                    [l.last_out for l in model.layers])
            opt.zero_grad(); loss.backward(); opt.step()
        return [p.detach().clone() for p in model.parameters()]
    ref = step("unregularized")
    for m in ("batch_mean", "direct", "gradual_batch_mean"):
        assert all(torch.equal(a, b) for a, b in zip(ref, step(m)))


# ---- Method C schedule -----------------------------------------------------------
def test_c_schedule_endpoints_60_epochs():
    lam = [gradual_lambda(e, 60, 0.3) for e in range(1, 61)]
    assert lam[:12] == [0.0] * 12                      # epochs 1-12 warm-up
    assert lam[12] == pytest.approx(0.3 / 24)          # epoch 13 first ramp step
    assert lam[35] == pytest.approx(0.3)               # epoch 36 reaches max
    assert lam[36:] == [0.3] * 24                      # epochs 37-60 hold
    assert all(b >= a for a, b in zip(lam, lam[1:]))   # monotone


def test_c_zero_max_is_zero_throughout():
    assert all(gradual_lambda(e, 60, 0.0) == 0 for e in range(1, 61))


@pytest.mark.parametrize("bad", [(0, 60, .1), (61, 60, .1), (1, 60, -1.), (1, 60, float("nan"))])
def test_c_rejects_bad_inputs(bad):
    with pytest.raises(ValueError):
        gradual_lambda(*bad)


def test_epoch_lambda_methods():
    assert epoch_lambda("batch_mean", 0.1, 1, 60) == 0.1
    assert epoch_lambda("direct", 0.1, 60, 60) == 0.1
    assert epoch_lambda("gradual_batch_mean", 0.1, 5, 60) == 0.0
    with pytest.raises(ValueError):
        epoch_lambda("unregularized", 0.1, 1, 60)
    with pytest.raises(ValueError):
        epoch_lambda("per_sample", 0.1, 1, 60)
