"""Selection-rule and matching checks for scripts/summarize_penalty_discovery.py."""
import copy

from scripts.summarize_penalty_discovery import check_discovery, fill_registry, point, select


def run(correct, toggles, lam=0.1, method="batch_mean", n=10000, epochs=3):
    hist = [dict(order_id=f"o{e}", train_loss=1.0 / (e + 1), validation_loss=0.5, correct=correct,
                 soft_correct=correct, hard_total_toggles=toggles, per_layer_toggles=[toggles],
                 lambda_epoch=0 if e < round(0.2 * epochs) else lam) for e in range(epochs)]
    row = dict(run_id=f"x-{lam}", baseline_run_id="ctrl", split_id="s", architecture_id="a",
               init_hash="i", connectivity_hash="c", eval_order_id="v", eval_n=n, num_gates=10,
               epochs=epochs, batch_size=100, learning_rate=0.01, seed=0)
    cfg = dict(run_role="discovery", seed=0, epochs=epochs, method=method, control_run_id="ctrl",
               **{"lambda": lam})
    metrics = dict(correct=correct, eval_n=n, soft_accuracy_pct=0.0, hard_total_toggles=toggles,
                   hard_toggle_rate=toggles / 1e6, toggles_per_pair=1.0, opportunities=10**6,
                   test_evaluated=False, scores_match=True, classes_match=True)
    return dict(status="complete", config=cfg, row=row, metrics=metrics, history=hist)


CTRL = run(9700, 1000)


def pts(*specs):
    return [point(run(c, t, lam), CTRL, lam) for c, t, lam in specs]


def test_exact_one_pp_boundary_uses_integer_counts():
    p_ok, p_bad = pts((9600, 900, 0.1), (9599, 800, 0.3))
    assert p_ok["within_1pp"] and not p_bad["within_1pp"]
    assert p_ok["correct_lost"] == 100 and abs(p_ok["accuracy_loss_pp"] - 1.0) < 1e-12


def test_selects_lowest_toggles_within_budget():
    p = pts((9690, 950, 0.01), (9650, 700, 0.1), (9500, 300, 0.3))
    assert select(p)["lambda"] == 0.1


def test_toggle_tie_prefers_more_correct_then_smaller_lambda():
    assert select(pts((9650, 700, 0.03), (9680, 700, 0.1)))["lambda"] == 0.1
    assert select(pts((9680, 700, 0.1), (9680, 700, 0.03)))["lambda"] == 0.03


def test_no_qualifying_point_keeps_control():
    assert select(pts((9500, 500, 0.01), (9400, 400, 0.03))) is None


def test_accuracy_gain_and_reduction_signs():
    p = pts((9710, 1100, 0.01))[0]
    assert p["accuracy_loss_pp"] < 0 and p["within_0pp"] and p["switching_reduction_pct"] < 0


def test_descriptive_half_pp_threshold():
    p = pts((9650, 900, 0.01))[0]
    assert p["within_0_5pp"] and not pts((9649, 900, 0.01))[0]["within_0_5pp"]


def test_matched_run_has_no_problems():
    assert check_discovery(run(9650, 700), CTRL, "batch_mean", 0.1, "ctrl", 3) == []


def test_detects_mismatches():
    cases = {
        "status": lambda r: r.update(status="running"),
        "init_hash": lambda r: r["row"].update(init_hash="other"),
        "data order": lambda r: r["history"][1].update(order_id="zz"),
        "test_evaluated": lambda r: r["metrics"].update(test_evaluated=True),
        "oracle": lambda r: r["metrics"].update(classes_match=False),
        "seed": lambda r: r["config"].update(seed=1),
        "lambda": lambda r: r["config"].update({"lambda": 0.3}),
        "epochs": lambda r: r["history"].pop(),
        "control id": lambda r: r["config"].update(control_run_id="other"),
        "baseline id": lambda r: r["row"].update(baseline_run_id="other"),
        "method": lambda r: r["config"].update(method="direct"),
        "missing key": lambda r: r["row"].pop("split_id"),
    }
    for name, mutate in cases.items():
        r = copy.deepcopy(run(9650, 700))
        mutate(r)
        assert check_discovery(r, CTRL, "batch_mean", 0.1, "ctrl", 3), name


def test_gradual_warmup_must_match_control():
    ctrl = run(9700, 1000, epochs=10)
    good = copy.deepcopy(ctrl)
    good["config"].update(method="gradual_batch_mean", **{"lambda": 0.3})
    assert check_discovery(good, ctrl, "gradual_batch_mean", 0.3, "ctrl", 10) == []
    bad = copy.deepcopy(good)
    bad["history"][1]["train_loss"] += 1e-9
    assert check_discovery(bad, ctrl, "gradual_batch_mean", 0.3, "ctrl", 10)
    bad = copy.deepcopy(good)
    bad["history"][0]["lambda_epoch"] = 0.01
    assert check_discovery(bad, ctrl, "gradual_batch_mean", 0.3, "ctrl", 10)


def test_missing_key_on_both_sides_is_not_a_match():
    ctrl, r = copy.deepcopy(CTRL), copy.deepcopy(run(9650, 700))
    ctrl["row"].pop("init_hash"); r["row"].pop("init_hash")
    assert check_discovery(r, ctrl, "batch_mean", 0.1, "ctrl", 3)


def test_fill_registry_changes_only_derived_columns(tmp_path):
    path = tmp_path / "reg.csv"
    path.write_text("run_id,notes,accuracy_loss_pp,switching_reduction_pct,within_1pp\n"
                    "x-0.1,\"a, b\",,,\nother,keep,,,\n")
    p = dict(point(run(9650, 700), CTRL, 0.1), run_id="x-0.1")
    s = {"datasets": {"d": {"methods": {"m": {"points": [p]}}}}}
    assert fill_registry(path, s) == 1
    assert path.read_text() == ("run_id,notes,accuracy_loss_pp,switching_reduction_pct,within_1pp\n"
                                "x-0.1,\"a, b\",0.50,30.0000,true\nother,keep,,,\n")
