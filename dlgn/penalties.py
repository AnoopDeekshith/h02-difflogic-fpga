"""Dec-28 Step 2 switching penalties (plan Sections 2.1-2.4).

Every function takes `outputs`: a list with one tensor per learned logic
layer, shape (B, width_l), holding that layer's *soft* outputs y[g, j] in
[0, 1] for the B training examples of one batch, in the order the batch was
drawn. N is the total number of learned gates over all layers, so each gate
has equal weight no matter which layer it is in. The readout (GroupSum) and
input encoder are not included.

These are training surrogates only. The evaluation metric is always the
measured hard toggle count in `dlgn.mnist_baseline.evaluate`, never these.
"""
import math

import torch

METHODS = ("unregularized", "batch_mean", "direct", "gradual_batch_mean")


def _check(outputs):
    if not outputs:
        raise ValueError("Need at least one layer output")
    batch = outputs[0].shape[0]
    if any(o.ndim != 2 or o.shape[0] != batch for o in outputs):
        raise ValueError("Each layer output must be (B, width) with one shared B")
    return batch, sum(o.shape[1] for o in outputs)


def batch_mean_penalty(outputs):
    """Method A: L_A = (1/N) sum_g 2 p_g (1 - p_g), p_g = batch mean of y[g, :].

    Expected toggle probability if consecutive inputs were independent.
    """
    _, n = _check(outputs)
    total = sum((2 * o.mean(0) * (1 - o.mean(0))).sum() for o in outputs)
    return total / n


def direct_penalty(outputs):
    """Method B: L_B = (1/[N(B-1)]) sum_g sum_j |y[g, j+1] - y[g, j]|.

    Consecutive pairs are taken inside the batch only, in its drawn order.
    Returns None when B = 1 (no pair exists; the term is skipped).
    """
    batch, n = _check(outputs)
    if batch < 2:
        return None
    total = sum((o[1:] - o[:-1]).abs().sum() for o in outputs)
    return total / (n * (batch - 1))


def gradual_lambda(epoch, epochs, lambda_max, warmup_frac=0.2, ramp_frac=0.4):
    """Method C coefficient for 1-based `epoch` out of `epochs`.

    W = round(warmup_frac * E) warm-up epochs at 0; then R = round(ramp_frac * E)
    ramp epochs with lambda = lambda_max * (e - W) / R, so the last ramp epoch
    reaches lambda_max; then hold lambda_max. For E = 60: epochs 1-12 -> 0,
    13-36 -> lambda_max * (e-12)/24, 37-60 -> lambda_max.
    """
    if type(epoch) is not int or type(epochs) is not int or not 1 <= epoch <= epochs:
        raise ValueError("epoch must be an int in 1..epochs")
    if not math.isfinite(lambda_max) or lambda_max < 0:
        raise ValueError("lambda_max must be finite and >= 0")
    warmup, ramp = round(warmup_frac * epochs), round(ramp_frac * epochs)
    if ramp < 1 or warmup + ramp > epochs:
        raise ValueError("Schedule does not fit the epoch budget")
    if epoch <= warmup:
        return 0.0
    if epoch <= warmup + ramp:
        return lambda_max * (epoch - warmup) / ramp
    return float(lambda_max)


def epoch_lambda(method, lam, epoch, epochs):
    """Coefficient actually applied in `epoch` for a method/config lambda."""
    if method not in METHODS:
        raise ValueError(f"Unknown method {method!r}")
    if method == "unregularized":
        if lam != 0:
            raise ValueError("Unregularized control must use lambda 0")
        return 0.0
    if method == "gradual_batch_mean":
        return gradual_lambda(epoch, epochs, lam)
    return float(lam)


def penalty_term(method, outputs):
    """Raw (unweighted) penalty for the method, or None if it does not apply."""
    if method in ("batch_mean", "gradual_batch_mean"):
        return batch_mean_penalty(outputs)
    if method == "direct":
        return direct_penalty(outputs)
    return None


def training_loss(ce, method, lam_e, outputs):
    """Return (loss, raw_penalty). When lam_e == 0 the loss *is* `ce`, with no
    penalty graph attached, so lambda 0 is exactly the control objective."""
    if lam_e == 0:
        return ce, None
    raw = penalty_term(method, outputs)
    if raw is None:
        return ce, None
    return ce + lam_e * raw, raw
