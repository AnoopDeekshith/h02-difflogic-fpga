"""Protect frozen pairing, selection boundaries and parallel invocation logging."""
import copy
import sys

import pytest

from scripts import run_digits_job as job
from scripts import run_digits_penalty_training as trainer
from scripts.check_digits_discovery import pairing, summarize
from dlgn.penalties import epoch_lambda
from scripts.prepare_digits_discovery import METHODS, strict_config
from scripts.summarize_penalty_discovery import MATCH_KEYS, point, select


def valid_config():
    return dict(copy.deepcopy(trainer.FROZEN), protocol_id=trainer.PROTOCOL,
                run_role='discovery', seed=0, epochs=60, method='batch_mean',
                schedule=trainer.SCHEDULES['batch_mean'], **{'lambda': 0.01},
                control_run_id='digits-s0-baseline01')


@pytest.mark.parametrize('key,value', [('threads', True), ('tau', 10), ('width', 1000.0),
                                      ('partition_seed', False), ('thresholds', [0.25, 0.5, True])])
def test_launch_requires_frozen_types(key, value):
    config = valid_config()
    config[key] = value
    with pytest.raises(ValueError):
        strict_config(config)


def test_integer_budget_and_selection_ties_keep_negative_losses_and_failures():
    def p(correct, toggles, coefficient):
        run = dict(row=dict(run_id=str(coefficient)), metrics=dict(eval_n=270, correct=correct,
                   soft_accuracy_pct=90, hard_total_toggles=toggles, hard_toggle_rate=toggles/1076000,
                   toggles_per_pair=toggles/269))
        return point(run, dict(metrics=dict(correct=249, hard_total_toggles=373910)), coefficient)
    passes, fails, gain = p(247, 300000, 0.1), p(246, 200000, 0.3), p(250, 300000, 0.03)
    smaller = p(250, 300000, 0.01)
    assert passes['within_1pp'] and not fails['within_1pp'] and gain['accuracy_loss_pp'] < 0
    assert select([passes, fails, gain, smaller]) is smaller
    assert select([fails]) is None


def test_summary_refuses_missing_grid_and_flags_conditional_extension():
    plan = dict(grid=[0.01, 0.03])
    pts = [dict(run_id=f'{method}{c}', method=method, **{'lambda': c}, correct=246,
                hard_total_toggles=300000, within_1pp=False, within_0_5pp=False, within_0pp=False)
           for method in METHODS.values() for c in plan['grid']]
    assert all(g['extension_required'] and g['accepted_reference'] == 'control' for g in summarize(plan, pts).values())
    with pytest.raises(ValueError, match='grid'):
        summarize(plan, pts[:-1])


def test_pairing_rejects_wrong_order_stale_coefficient_and_warmup():
    expected = valid_config()
    expected.update(method='gradual_batch_mean', schedule=trainer.SCHEDULES['gradual_batch_mean'], **{'lambda': 0.1})
    cfg = dict(expected, run_role='baseline', method='unregularized', schedule='none', control_run_id='', **{'lambda': 0.0})
    row = {key: 'matched' for key in MATCH_KEYS}
    metric = dict(test_evaluated=False, scores_match=True, classes_match=True, opportunities=1076000)
    history = [dict(epoch=e, order_id=f'order{e}', lambda_epoch=0.0, train_loss=1.0,
                    train_objective=1.0, weighted_penalty=0.0, raw_batch_mean_penalty=0.4,
                    raw_direct_penalty=0.2, validation_loss=1.0, correct=249, soft_correct=249,
                    hard_total_toggles=373910, per_layer_toggles=[1, 2, 3, 4]) for e in range(1, 61)]
    control = dict(config=cfg, row=row, status='complete', metrics=metric, history=history)
    run = copy.deepcopy(control)
    run['config'] = expected
    run['row']['baseline_run_id'] = 'digits-s0-baseline01'
    for h in run['history']:
        lam = epoch_lambda('gradual_batch_mean', 0.1, h['epoch'], 60)
        h.update(lambda_epoch=lam, weighted_penalty=lam*0.4, train_objective=1+lam*0.4)
    pairing(run, control, expected)
    for key, value in [('order_id', 'changed'), ('lambda_epoch', 0.2), ('raw_direct_penalty', -1)]:
        damaged = copy.deepcopy(run)
        damaged['history'][0][key] = value
        with pytest.raises(ValueError):
            pairing(damaged, control, expected)


def test_old_cli_clock_collision_reproduced_without_training(tmp_path, monkeypatch):
    monkeypatch.setattr(trainer.time, 'time_ns', lambda: 123)
    calls = []
    monkeypatch.setattr(trainer, 'run', lambda *args: calls.append(args))
    monkeypatch.setattr(sys, 'argv', ['trainer', '--config', 'unused', '--run-id', 'unused', '--output-root', str(tmp_path)])
    trainer.main()
    with pytest.raises(FileExistsError):
        trainer.main()
    assert len(calls) == 1


def test_unique_log_adapter_preserves_arguments_even_with_frozen_clock(tmp_path, monkeypatch):
    monkeypatch.setattr(trainer.time, 'time_ns', lambda: 123)
    calls = []
    monkeypatch.setattr(job, 'run', lambda *args: calls.append(args))
    for _ in range(2):
        job.invoke('frozen.json', 'candidate', tmp_path, tmp_path/'ledger', False)
    assert len(list((tmp_path/'invocations').glob('candidate-*.log'))) == 2
    assert calls == [('frozen.json', 'candidate', tmp_path, tmp_path/'ledger', False)] * 2
