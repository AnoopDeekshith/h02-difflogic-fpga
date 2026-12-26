"""Guard paired-seed confirmation, no retuning, warm-up and all-seeds rules."""
import copy

import pytest

from dlgn.penalties import epoch_lambda
from scripts.check_digits_confirmation import aggregate, pairing
from scripts.prepare_digits_discovery import METHODS
from scripts.run_digits_penalty_training import FROZEN, PROTOCOL, SCHEDULES
from scripts.summarize_penalty_discovery import MATCH_KEYS


def matched(method='gradual_batch_mean', seed=2):
    config = dict(copy.deepcopy(FROZEN), protocol_id=PROTOCOL, run_role='confirmatory',
                  seed=seed, epochs=60, method=method, schedule=SCHEDULES[method],
                  control_run_id=f'digits-s{seed}-baseline01', **{'lambda':0.3})
    cc = dict(config, run_role='baseline', method='unregularized', schedule='none',
              control_run_id='', **{'lambda':0.0})
    row = {k:'matched' for k in MATCH_KEYS}
    row.update(run_id=config['control_run_id'])
    history = [dict(epoch=e, order_id=f'order{e}', lambda_epoch=0.0, train_loss=1.0,
                    train_objective=1.0, weighted_penalty=0.0, raw_batch_mean_penalty=0.4,
                    raw_direct_penalty=0.2, correct=249, seconds=1.0) for e in range(1,61)]
    control = dict(config=cc, row=row, status='complete', history=history,
                   metrics=dict(test_evaluated=False, scores_match=True, classes_match=True, opportunities=1076000))
    run = copy.deepcopy(control); run['config']=config
    run['row'].update(run_id='candidate', baseline_run_id=config['control_run_id'])
    for h in run['history']:
        lam=epoch_lambda(method,0.3,h['epoch'],60)
        raw=h['raw_direct_penalty'] if method=='direct' else h['raw_batch_mean_penalty']
        h.update(lambda_epoch=lam,weighted_penalty=lam*raw,train_objective=1+lam*raw,seconds=2.0)
    return run,control,config


@pytest.mark.parametrize('method', list(METHODS.values()))
def test_accept_exact_seed_pair(method):
    pairing(*matched(method))


@pytest.mark.parametrize('damage', ['seed_control','initialization','order','coefficient','objective','warmup','test_access','stale_role'])
def test_reject_unmatched_or_changed_protocol(damage):
    run,control,config=matched()
    if damage=='seed_control':
        run['row']['baseline_run_id']='digits-s1-baseline01'
    elif damage=='initialization':
        run['row']['init_hash']='wrong'
    elif damage=='order':
        run['history'][59]['order_id']='changed'
    elif damage=='coefficient':
        run['history'][12]['lambda_epoch']=0.3
    elif damage=='objective':
        run['history'][20]['train_objective']=100
    elif damage=='warmup':
        run['history'][0]['correct']=248
    elif damage=='test_access':
        run['metrics']['test_evaluated']=True
    else:
        run['config']=dict(config,run_role='discovery')
    with pytest.raises(ValueError):
        pairing(run,control,config)


def points():
    return [dict(method=method, seed=seed, **{'lambda':0.3}, accuracy_loss_pp=loss,
                 switching_reduction_pct=10.0, within_1pp=loss<=1.0)
            for method in METHODS.values() for seed,loss in enumerate([-0.37,0,0.74,1.11],1)]


def test_robustness_cannot_hide_a_failed_seed_behind_mean_or_drop_negative_loss():
    groups=aggregate(points())
    for group in groups.values():
        assert group['accuracy_loss_pp']['mean'] < 1
        assert group['seeds_within_1pp']==3 and not group['strict_rule_pass']
        assert group['points'][0]['accuracy_loss_pp']==-0.37
        assert group['n']==4 and group['accuracy_loss_pp']['sd']>0


@pytest.mark.parametrize('damage',['missing','duplicate','retuned'])
def test_reject_incomplete_or_retuned_seed_groups(damage):
    pts=points()
    if damage=='missing': pts.pop()
    elif damage=='duplicate': pts[-1]['seed']=3
    else: pts[-1]['lambda']=0.1
    with pytest.raises(ValueError): aggregate(pts)


def test_activity_must_drop_on_every_seed_even_when_accuracy_passes():
    pts=points()
    for p in pts: p.update(accuracy_loss_pp=0,within_1pp=True)
    pts[-1]['switching_reduction_pct']=-0.1
    groups=aggregate(pts)
    assert groups['batch_mean']['strict_rule_pass']
    assert groups['direct']['strict_rule_pass']
    assert groups['gradual_batch_mean']['seeds_within_1pp']==4
    assert not groups['gradual_batch_mean']['strict_rule_pass']
