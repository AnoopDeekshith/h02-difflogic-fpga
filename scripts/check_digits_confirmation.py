"""Audit frozen Digits confirmation; validation only and no model selection."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import array_identity, digest  # noqa: E402
from dlgn.mnist_baseline import evaluate  # noqa: E402
from dlgn.model import DLGN  # noqa: E402
from dlgn.penalties import epoch_lambda  # noqa: E402
from scripts.analyze_penalty_models import stream_diagnostics, verify_artifacts  # noqa: E402
from scripts.check_digits_baselines import check_run  # noqa: E402
from scripts.prepare_digits_confirmation import DISCOVERY, METHODS, PLAN, RAW, RESULT, SEEDS, strict_config  # noqa: E402
from scripts.summarize_penalty_discovery import MATCH_KEYS, check_common, load_run, point  # noqa: E402
from scripts.summarize_penalty_confirmatory import describe, outcome  # noqa: E402


def pairing(run, control, expected):
    """Require each seed's exact control and every frozen training order."""
    strict_config(run['config'])
    if run['config'] != expected or expected['run_role'] != 'confirmatory' or expected['seed'] not in SEEDS:
        raise ValueError('Wrong frozen confirmation config')
    seed, cid = expected['seed'], expected['control_run_id']
    if cid != f'digits-s{seed}-baseline01':
        raise ValueError('Wrong seed control')
    cc = control['config']
    if (cc['run_role'], cc['seed'], cc['method'], cc['lambda']) != ('baseline', seed, 'unregularized', 0):
        raise ValueError('Invalid matched control config')
    if control['row']['run_id'] != cid or run['row']['baseline_run_id'] != cid:
        raise ValueError('Control identity differs')
    errors = check_common(run, 60) + check_common(control, 60)
    for k in MATCH_KEYS:
        if run['row'].get(k) in (None, '') or run['row'].get(k) != control['row'].get(k):
            errors.append(f'{k} missing or differs')
    allowed = {'run_role', 'method', 'schedule', 'lambda', 'control_run_id'}
    if {k:v for k,v in expected.items() if k not in allowed} != {k:v for k,v in cc.items() if k not in allowed}:
        errors.append('Unmatched training config')
    if run['metrics']['opportunities'] != control['metrics']['opportunities']:
        errors.append('Activity denominator differs')
    if errors:
        raise ValueError(str(errors))
    for e, (h, ch) in enumerate(zip(run['history'], control['history']), 1):
        if h['epoch'] != e or ch['epoch'] != e or h['order_id'] != ch['order_id']:
            raise ValueError('Epoch/data order differs')
        lam = epoch_lambda(expected['method'], expected['lambda'], e, 60)
        if h['lambda_epoch'] != lam:
            raise ValueError('Coefficient schedule differs')
        raw = h['raw_direct_penalty'] if expected['method'] == 'direct' else h['raw_batch_mean_penalty']
        if not math.isclose(h['weighted_penalty'], lam*raw, abs_tol=1e-7, rel_tol=1e-6):
            raise ValueError('Weighted penalty differs')
        if not math.isclose(h['train_objective'], h['train_loss']+h['weighted_penalty'], abs_tol=1e-6, rel_tol=1e-6):
            raise ValueError('Objective differs')
        if expected['method'] == 'gradual_batch_mean' and e <= 12:
            strip = lambda h: {k:v for k,v in h.items() if k != 'seconds'}
            if strip(h) != strip(ch):
                raise ValueError('C warm-up differs')


def audit_run(entry, control, plan):
    folder = RAW / entry['run_id']
    hashes = verify_artifacts(folder)
    path = ROOT / entry['config']
    if digest(path) != entry['config_sha256']:
        raise ValueError('Frozen config changed')
    expected = json.loads(path.read_text())
    run = load_run(folder)
    pairing(run, control, expected)
    if run['row']['run_id'] != entry['run_id'] or run['row']['status'] != 'complete':
        raise ValueError('Wrong run identity/status')
    if (expected['seed'], expected['method'], expected['lambda']) != (entry['seed'], entry['method'], entry['coefficient']):
        raise ValueError('Plan metadata differs')
    prov = json.loads((folder/'provenance.json').read_text())
    if prov['sources'] != plan['source_sha256'] or prov['config_sha256'] != entry['config_sha256']:
        raise ValueError('Provenance differs from freeze')
    for name,h in plan['source_sha256'].items():
        if digest(folder/'sources'/name) != h:
            raise ValueError('Archived training source differs')
    cf = ROOT / entry['control_folder']
    for name in ('x_validation_bits.npy', 'y_validation.npy', 'dataset.json'):
        if digest(folder/name) != digest(cf/name):
            raise ValueError(f'Mismatched workload: {name}')
    with np.load(cf/'split_indices.npz', allow_pickle=False) as a, np.load(folder/'split_indices.npz', allow_pickle=False) as b:
        if set(a.files) != set(b.files):
            raise ValueError('Split fields differ')
        for name in a.files:
            np.testing.assert_array_equal(a[name], b[name])
    x = np.load(folder/'x_validation_bits.npy', allow_pickle=False)
    y = np.load(folder/'y_validation.npy', allow_pickle=False)
    net = json.loads((folder/'model.json').read_text())
    diagnostic, scores = stream_diagnostics(net, x, 256)
    np.testing.assert_array_equal(scores, np.load(folder/'validation_scores.npy', allow_pickle=False))
    np.testing.assert_array_equal(scores.argmax(1), np.load(folder/'validation_classes.npy', allow_pickle=False))
    m = run['metrics']
    want = dict(correct=int(np.count_nonzero(scores.argmax(1)==y)), eval_n=270,
                opportunities=1076000, hard_total_toggles=diagnostic['hard_total_toggles'],
                per_layer_toggles=[l['toggles'] for l in diagnostic['layers']])
    if any(m[k] != v for k,v in want.items()) or any(run['history'][-1].get(k) != v for k,v in m.items()):
        raise ValueError('Saved hard metrics/history differ')
    checkpoint_hash = digest(folder/'checkpoint.pt')
    manifest = json.loads((folder/'checkpoint_manifest.json').read_text())
    if manifest != dict(epoch=60, sha256=checkpoint_hash):
        raise ValueError('Checkpoint manifest differs')
    state = torch.load(folder/'checkpoint.pt', weights_only=True, map_location='cpu')
    if state['completed_epochs'] != 60 or state['config'] != expected or state['history'] != run['history'] or state['split_id'] != run['row']['split_id']:
        raise ValueError('Checkpoint state differs')
    gen = torch.Generator().manual_seed(expected['seed'])
    for h in run['history']:
        if h['order_id'] != array_identity(torch.randperm(1077, generator=gen).numpy()):
            raise ValueError('Data order differs from seed generator')
    if not torch.equal(state['order_rng'], gen.get_state()):
        raise ValueError('Checkpoint RNG differs')
    if len(state['optimizer']['state']) != 4 or any(p['step'].item()!=660 for p in state['optimizer']['state'].values()):
        raise ValueError('Adam updates differ')
    for group in state['optimizer']['param_groups']:
        if group['lr'] != 0.01:
            raise ValueError('Adam learning rate differs')
    model = DLGN(192, 1000, 4, 10, 10.0, seed=expected['seed'])
    for i, layer in enumerate(net['layers']):
        for field in ('ia', 'ib'):
            np.testing.assert_array_equal(getattr(model.layers[i],field).numpy(), layer[field])
            np.testing.assert_array_equal(state['model'][f'layers.{i}.{field}'].numpy(), layer[field])
        np.testing.assert_array_equal(state['model'][f'layers.{i}.weights'].argmax(-1).numpy(), layer['gates'])
    model.load_state_dict(state['model'])
    recomputed, torch_scores = evaluate(model, net, x, y, 256)
    if recomputed != m:
        raise ValueError('Checkpoint inference differs')
    np.testing.assert_array_equal(torch_scores, scores)
    if any(digest(folder/name)!=h for name,h in hashes.items()):
        raise ValueError('Artifacts changed during audit')
    cm = control['metrics']
    p = dict(point(run, control, expected['lambda']), seed=expected['seed'], method=expected['method'],
             control_run_id=expected['control_run_id'], control_correct=cm['correct'],
             control_hard_total_toggles=cm['hard_total_toggles'], layers=diagnostic['layers'],
             checkpoint_sha256=checkpoint_hash, input_sha256=hashes)
    if expected['method'] == 'batch_mean':
        old = plan['historical_A_models'][str(expected['seed'])]
        if digest(ROOT/old['path']) != old['sha256']:
            raise ValueError('Historical A reference changed')
        p['historical_model_identical'] = digest(folder/'model.json') == old['sha256']
    return p


def aggregate(points):
    groups = {}
    for method in METHODS.values():
        pts = sorted((p for p in points if p['method']==method), key=lambda p:p['seed'])
        if [p['seed'] for p in pts] != list(SEEDS) or len({p['lambda'] for p in pts}) != 1:
            raise ValueError('Missing/duplicate seeds or retuned coefficient')
        groups[method] = dict(points=pts, n=4, coefficient=pts[0]['lambda'],
            accuracy_loss_pp=describe([p['accuracy_loss_pp'] for p in pts]),
            switching_reduction_pct=describe([p['switching_reduction_pct'] for p in pts]),
            seeds_within_1pp=sum(p['within_1pp'] for p in pts),
            all_reductions_positive=all(p['switching_reduction_pct']>0 for p in pts),
            strict_rule_pass=all(p['within_1pp'] and p['switching_reduction_pct']>0 for p in pts),
            prior_exposure='Historical A reproducibility' if method=='batch_mean' else 'No historical counterpart',
            outcome=outcome(pts))
    return groups


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=RESULT/'confirmation_v1')
    args = ap.parse_args(); args.out.mkdir(parents=True, exist_ok=False)
    status = args.out/'status.json'; status.write_text('{"status":"running"}\n')
    try:
        torch.set_num_threads(1); torch.use_deterministic_algorithms(True)
        plan = json.loads(PLAN.read_text())
        for name,h in {**plan['source_sha256'], **plan['control_files_sha256']}.items():
            if digest(ROOT/name)!=h:
                raise ValueError(f'Frozen source/control changed: {name}')
        for path,key in [(DISCOVERY/'review_acceptance.json','discovery_acceptance_sha256'),
                         (DISCOVERY/'discovery_v1/summary.json','discovery_summary_sha256'),
                         (ROOT/'scripts/run_digits_job.py','adapter_sha256'),
                         (ROOT/'scripts/prepare_digits_confirmation.py','preparation_source_sha256')]:
            if digest(path)!=plan[key]:
                raise ValueError(f'Freeze input changed: {path}')
        entries=plan['runs']
        if len(entries)!=12 or {(e['method'],e['seed']) for e in entries}!={(m,s) for m in METHODS.values() for s in SEEDS}:
            raise ValueError('Incomplete/duplicated plan')
        launch=json.loads((RAW/'launch01.json').read_text())
        if launch['status']!='complete' or launch['plan_sha256']!=digest(PLAN) or launch['adapter_sha256']!=plan['adapter_sha256']:
            raise ValueError('Launch did not complete with frozen plan/adapter')
        if not launch['sources_unchanged'] or not launch['controls_unchanged']:
            raise ValueError('Launch source/control freeze failed')
        if len(launch['jobs'])!=12 or {j['run_id'] for j in launch['jobs']}!={e['run_id'] for e in entries}:
            raise ValueError('Missing/duplicate launched jobs')
        jobs={j['run_id']:j for j in launch['jobs']}
        for e in entries:
            j=jobs[e['run_id']]
            if j['returncode']!=0 or j['config_sha256']!=e['config_sha256']:
                raise ValueError('Failed job or mismatched launch config')
        controls={}; checks={}
        for seed in SEEDS:
            folders={e['control_folder'] for e in entries if e['seed']==seed}
            if len(folders)!=1:
                raise ValueError('Conflicting control folders')
            folder=ROOT/folders.pop(); checks[str(seed)]=check_run(folder,seed); controls[seed]=load_run(folder)
        rows=list(csv.DictReader((ROOT/'results/research_dec28/run_registry.csv').open()))
        if len({r['run_id'] for r in rows})!=len(rows):
            raise ValueError('Duplicate registry identity')
        registry={r['run_id']:r for r in rows}; points=[]
        for e in entries:
            if e['coefficient'] != plan['selected_coefficients'][e['method']]:
                raise ValueError('Retuned coefficient')
            p=audit_run(e, controls[e['seed']], plan)
            raw=load_run(RAW/e['run_id'])['row']; shared=registry[e['run_id']]
            if any(shared[k]!=str(v) for k,v in raw.items() if k in shared):
                raise ValueError('Shared registry differs from raw run')
            points.append(p)
            print(f"checked {p['run_id']}: {p['correct']}/270, loss {p['accuracy_loss_pp']:.3f}pp, reduction {p['switching_reduction_pct']:.3f}%",flush=True)
        groups=aggregate(points)
        result=dict(status='ready_for_independent_verification', partition='validation', seeds=list(SEEDS),
                    methods=groups, controls=checks, plan_sha256=digest(PLAN),
                    analysis_source_sha256=digest(Path(__file__)), prior_exposure=plan['prior_exposure'],
                    note='Seed0 excluded. Descriptive mean/sample SD, no significance claim. No retuning/final selection, reserved/test inference, RTL, power/energy or novelty evidence.')
        (args.out/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        lines=['# Digits A/B/C confirmation — awaiting independent verification','',plan['prior_exposure'],'',
               'Validation only; settled logical activity, not energy. n=4, mean ± sample SD.','',
               '| Method | Coefficient | Loss (pp) | Reduction (%) | Seeds ≤1 pp | Strict rule |',
               '|---|---:|---:|---:|:---:|:---:|']
        for code,method in METHODS.items():
            g=groups[method]; a=g['accuracy_loss_pp']; b=g['switching_reduction_pct']
            lines.append(f"| {code} | {g['coefficient']:g} | {a['mean']:.3f} ± {a['sd']:.3f} | {b['mean']:.3f} ± {b['sd']:.3f} | {g['seeds_within_1pp']}/4 | {g['strict_rule_pass']} |")
        lines+=['','| Method | Seed | Control correct | Candidate correct | Loss (pp) | Reduction (%) | ≤1 pp |',
                '|---|---:|---:|---:|---:|---:|:---:|']
        for code,method in METHODS.items():
            for p in groups[method]['points']:
                lines.append(f"| {code} | {p['seed']} | {p['control_correct']} | {p['correct']} | {p['accuracy_loss_pp']:.3f} | {p['switching_reduction_pct']:.3f} | {p['within_1pp']} |")
        lines+=['','No method or final hardware pair selected. All failures and negative losses retained.']
        (args.out/'summary.md').write_text('\n'.join(lines)+'\n')
        status.write_text(json.dumps(dict(status=result['status'],files_sha256={p.name:digest(p) for p in args.out.iterdir() if p!=status}),indent=2)+'\n')
    except BaseException as exc:
        status.write_text(json.dumps(dict(status='failed',error=f'{type(exc).__name__}: {exc}'))+'\n'); raise


if __name__ == '__main__':
    main()
