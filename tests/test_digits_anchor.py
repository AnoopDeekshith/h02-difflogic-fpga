"""Digits split, legacy update equivalence and resumable provenance guards."""
import copy
import json

import numpy as np
import pytest
import torch
from torch.nn import functional as F

from dlgn import data
from dlgn.experiment import digest
from dlgn.model import DLGN
import scripts.run_digits_penalty_training as runner


def config():
    return dict(copy.deepcopy(runner.FROZEN), protocol_id=runner.PROTOCOL,
                run_role="pilot", seed=0, epochs=1, method="unregularized",
                schedule="none", **{"lambda": 0.0}, control_run_id="")


def test_frozen_digits_split_and_encoder_match_historical_loader():
    c = config(); runner.validate_config(c)
    x, y, xv, yv, splits, metadata = runner.load_data(c)
    pool, labels, _, _ = data.load_digits()
    tr, va = data.validation_indices(len(pool), labels, 0.2, 0)
    np.testing.assert_array_equal(x, pool[tr]); np.testing.assert_array_equal(y, labels[tr])
    np.testing.assert_array_equal(xv, pool[va].astype(bool)); np.testing.assert_array_equal(yv, labels[va])
    assert (len(x), len(xv), len(splits['reserved']), x.shape[1]) == (1077, 270, 450, 192)
    assert len(set(splits['train']) | set(splits['validation']) | set(splits['reserved'])) == 1797
    assert not set(splits['train']) & set(splits['validation'])
    assert metadata['reserved_evaluated'] is False and metadata['historical_reserved_already_exposed'] is True


@pytest.mark.parametrize("key,value", [('width',2000),('threads',2),('thresholds',[0.5]),('epochs',2),
                                      ('seed',True),('device','mps'),('method','direct'),('lambda',float('nan'))])
def test_protocol_changes_or_invalid_controls_rejected(key,value):
    c = config(); c[key] = value
    with pytest.raises(ValueError): runner.validate_config(c)


@pytest.fixture
def single_thread():
    previous = torch.get_num_threads(); torch.set_num_threads(1)
    with torch.random.fork_rng(devices=[]):
        yield
    torch.set_num_threads(previous)


def assert_equal(left,right):
    if isinstance(left,torch.Tensor): assert torch.equal(left,right)
    elif isinstance(left,dict):
        assert left.keys()==right.keys()
        for k in left: assert_equal(left[k],right[k])
    elif isinstance(left,list):
        assert len(left)==len(right)
        for a,b in zip(left,right): assert_equal(a,b)
    else: assert left==right


def test_zero_penalty_matches_legacy_global_rng_training_step_for_step(single_thread):
    original=DLGN(4,20,2,10,10,seed=9); new=copy.deepcopy(original)
    x=torch.tensor([[0,1,0,1],[1,0,1,0],[1,1,0,0],[0,0,1,1],[1,0,0,1],[0,1,1,0],[1,1,1,0]],dtype=torch.float32)
    y=torch.tensor([0,1,2,3,4,5,6])
    old_opt=torch.optim.Adam(original.parameters(),lr=0.01)
    new_opt=torch.optim.Adam(new.parameters(),lr=0.01)
    c=config(); c.update(batch_size=3)
    gen=torch.Generator().manual_seed(17); torch.manual_seed(17)
    for epoch in (1,2):
        order=torch.randperm(len(x))
        for start in range(0,len(x),3):
            ids=order[start:start+3]; ce=F.cross_entropy(original(x[ids]),y[ids])
            old_opt.zero_grad(); ce.backward(); old_opt.step()
        runner.train_epoch(new,new_opt,x,y,gen,c,epoch)
        assert_equal(original.state_dict(),new.state_dict())
        assert_equal(old_opt.state_dict(),new_opt.state_dict())
        assert torch.equal(gen.get_state(),torch.get_rng_state())


def test_resume_after_final_epoch_seal_failure_does_not_retrain_and_keeps_failure(tmp_path,monkeypatch,single_thread):
    cfg=tmp_path/'config.json';cfg.write_text(json.dumps(config()))
    monkeypatch.setattr(runner,'environment',lambda:dict(git_commit='unit-test'))
    real_atomic=runner.atomic_json
    def fail_at_seal(path,value):
        if path.name=='manifest.json': raise RuntimeError('injected seal failure')
        return real_atomic(path,value)
    monkeypatch.setattr(runner,'atomic_json',fail_at_seal)
    out,ledger=tmp_path/'out',tmp_path/'ledger'
    with pytest.raises(RuntimeError,match='injected seal failure'):
        runner.run(cfg,'resume-test',out,ledger)
    folder=out/'resume-test';before=digest(folder/'checkpoint.pt')
    monkeypatch.setattr(runner,'atomic_json',real_atomic)
    runner.run(cfg,'resume-test',out,ledger,resume=True)
    assert digest(folder/'checkpoint.pt')==before
    assert json.loads((folder/'status.json').read_text())['status']=='complete'
    assert len(json.loads((folder/'history.json').read_text()))==1
    archived=[json.loads(p.read_text()) for p in (folder/'attempts').glob('*.json')]
    assert len(archived)==1 and archived[0]['previous_status']['status']=='failed'
    assert 'injected seal failure' in archived[0]['previous_status']['error']
    with pytest.raises(ValueError,match='completed'):
        runner.run(cfg,'resume-test',out,ledger,resume=True)
