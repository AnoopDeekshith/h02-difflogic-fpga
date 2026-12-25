"""Guards against accepting partial confirmation or an incorrect C schedule."""
import copy

import pytest

from scripts.check_method_c_confirmation import check_schedule, require_full_summary


def history():
    return [dict(epoch=e, lambda_epoch=0.0 if e <= 12 else 0.3 * (e - 12) / 24 if e <= 36 else 0.3)
            for e in range(1, 61)]


def test_full_discrete_schedule_accepted():
    check_schedule(history(), 0.3)


@pytest.mark.parametrize("epoch,value", [(12, 0.01), (13, 0), (36, 0.29), (60, 0)])
def test_wrong_warmup_ramp_or_hold_rejected(epoch, value):
    h = history()
    h[epoch - 1]["lambda_epoch"] = value
    with pytest.raises(ValueError, match=f"epoch {epoch}"):
        check_schedule(h, 0.3)


def test_missing_or_misordered_epoch_rejected():
    for h in (history()[:-1], list(reversed(history()))):
        with pytest.raises(ValueError, match="ordered epochs"):
            check_schedule(h, 0.3)


def full_summary():
    methods = {m: dict(n=4, points=[dict(seed=s) for s in (1, 2, 3, 4)])
               for m in ("batch_mean", "direct", "gradual_batch_mean")}
    return dict(partition="validation", protocol_id="dec28-penalty-v1", pending=[], problems=[],
                datasets={ds: dict(methods=copy.deepcopy(methods)) for ds in ("mnist", "fashion")})


def test_complete_summary_accepted():
    require_full_summary(full_summary())


@pytest.mark.parametrize("case", ["pending", "problem", "missing C", "duplicate seed", "wrong partition"])
def test_partial_invalid_or_test_summary_rejected(case):
    s = full_summary()
    if case == "pending": s["pending"] = ["fashion C"]
    if case == "problem": s["problems"] = ["control mismatch"]
    if case == "missing C": del s["datasets"]["fashion"]["methods"]["gradual_batch_mean"]
    if case == "duplicate seed": s["datasets"]["mnist"]["methods"]["direct"]["points"][3]["seed"] = 1
    if case == "wrong partition": s["partition"] = "test"
    with pytest.raises(ValueError):
        require_full_summary(s)
