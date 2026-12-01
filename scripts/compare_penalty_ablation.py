"""Step 4.9: batch-mean vs per-sample switching penalty (validation only).

Compares, per model seed, the step 4.5 control (lambda 0) and batch-mean
lambda-0.3 models with per-sample lambda-0.3 models trained with the same
settings (only --act-mode differs). Reports hard validation accuracy and
settled logical switching (changes / opportunities) from each run's saved
NumPy reference metrics. Test data are never used.

  python scripts/compare_penalty_ablation.py --out docs/results/step-4.9-penalty-ablation.json
"""
import argparse
import hashlib
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]
STEP45 = ROOT/'runs/step4.5-seeds.vyq2h2nf'
ABLATION = ROOT/'runs/step4.9-ablation'
SEEDS = (1, 2, 3, 4)
SAME = ('dataset', 'pool', 'width', 'depth', 'tau', 'epochs', 'bs', 'lr', 'seed',
        'split_seed', 'val_frac', 'device', 'defer_test')


def load(path):
    m = json.loads((path/'metrics.json').read_text())
    p = json.loads((path/'protocol.json').read_text())
    if m.get('test_evaluated') is not False:
        raise ValueError(f'{path}: test was evaluated')
    v = m['validation']
    return dict(run=str(path.relative_to(ROOT)), args=m['args'],
                model_sha256=hashlib.sha256((path/'model.json').read_bytes()).hexdigest(),
                hard_correct=round(m['validation_hard_acc']*m['n_validation']),
                n_validation=m['n_validation'], changes=v['changes'],
                opportunities=v['opportunities'], rate=v['changes']/v['opportunities'],
                split=p['split_identity'], policy_sha256=p['selection_policy_sha256'])


def compare():
    rows = []
    for s in SEEDS:
        runs = dict(control=load(STEP45/f'seed_{s}_control'), batch=load(STEP45/f'seed_{s}_penalty'),
                    sample=load(ABLATION/f'seed_{s}_sample_l0p3'))
        for name, r in runs.items():
            if any(r['args'][k] != runs['control']['args'][k] for k in SAME):
                raise ValueError(f'seed {s} {name}: settings differ from control')
            if r['policy_sha256'] != runs['control']['policy_sha256']:
                raise ValueError(f'seed {s} {name}: different selection policy')
            if r['args'].get('act_layer_weights') not in (None, ''):
                raise ValueError(f'seed {s} {name}: layer weights set')
            if r['split'] != runs['control']['split'] or r['opportunities'] != runs['control']['opportunities']:
                raise ValueError(f'seed {s} {name}: different validation split')
        expect = dict(control=(0.0, 'batch'), batch=(0.3, 'batch'), sample=(0.3, 'sample'))
        for name, (lam, mode) in expect.items():
            a = runs[name]['args']
            if a['act_weight'] != lam or (lam and a['act_mode'] != mode):
                raise ValueError(f'seed {s} {name}: lambda/mode {a["act_weight"]}/{a["act_mode"]}')
        c = runs['control']
        row = dict(seed=s, runs=runs)
        for name in ('batch', 'sample'):
            r = runs[name]
            row[name] = dict(switching_reduction_percent=100*(1 - r['changes']/c['changes']),
                             accuracy_change_points=100*(r['hard_correct'] - c['hard_correct'])/c['n_validation'],
                             within_one_point=(c['hard_correct'] - r['hard_correct'])/c['n_validation'] <= 0.01)
        rows.append(row)
    summary = {}
    for name in ('batch', 'sample'):
        red = [r[name]['switching_reduction_percent'] for r in rows]
        acc = [r[name]['accuracy_change_points'] for r in rows]
        summary[name] = dict(mean_switching_reduction_percent=statistics.mean(red),
                             sd_switching_reduction_points=statistics.stdev(red),
                             mean_accuracy_change_points=statistics.mean(acc),
                             seeds_within_one_point=sum(r[name]['within_one_point'] for r in rows))
    return dict(step='4.9', scope=__doc__.strip().splitlines()[0], lambda_=0.3, seeds=list(SEEDS),
                metric='settled logical changes per gate per adjacent validation-image pair (270 images, 269 pairs)',
                limits=['Logical switching only; no mapped, routed, power or energy result',
                        'One lambda; four seeds; digits 4x1000 only; per-sample was not swept, so a '
                        'different lambda could change its trade-off',
                        'Provenance: control and batch-mean runs were trained on the Mac (Python 3.13, '
                        'pre-4.15 sources); per-sample runs on Linux (Python 3.12, torch +cpu, post-4.15 '
                        'model.py/train.py). A Linux retrain of seed-1 batch-mean reproduced the Mac '
                        'discretized model.json, validation scores and classes byte for byte; checkpoint.pt '
                        'differs slightly (max weight difference 7.7e-3). Per-sample mode was not run on the Mac.',
                        'Neither mode meets the all-four-seeds 1-point accuracy rule.'],
                summary=summary, rows=rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    result = compare()
    Path(ap.parse_args().out).write_text(json.dumps(result, indent=2) + '\n')
    for name, s in result['summary'].items():
        print(f"{name:6s} switching -{s['mean_switching_reduction_percent']:.2f}% "
              f"(sd {s['sd_switching_reduction_points']:.2f}), accuracy {s['mean_accuracy_change_points']:+.2f} pts, "
              f"{s['seeds_within_one_point']}/4 within 1 point")


if __name__ == '__main__':
    main()
