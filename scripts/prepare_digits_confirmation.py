"""Freeze Digits A/B/C seeds 1–4, retaining known historical A exposure."""
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import digest  # noqa: E402
from scripts.prepare_digits_discovery import METHODS, strict_config  # noqa: E402
from scripts.run_digits_penalty_training import OUT as CONTROLS, SOURCES  # noqa: E402
from scripts.run_penalty_training import SCHEDULES, now  # noqa: E402

DISCOVERY = ROOT / 'results/research_dec28/02_penalty_sweeps/digits_v1'
RESULT = ROOT / 'results/research_dec28/03_confirmatory/digits_v1'
PLAN = RESULT / 'confirmation_plan_v1.json'
RAW = ROOT / 'runs/research_dec28/03_confirmatory/digits_v1'
SEEDS = (1, 2, 3, 4)


def main():
    if RESULT.exists() or RAW.exists():
        raise ValueError('Confirmation already prepared/launched; never overwrite')
    acceptance_path = DISCOVERY / 'review_acceptance.json'
    acceptance = json.loads(acceptance_path.read_text())
    if acceptance['status'] != 'VERIFIED' or acceptance['blocking_findings']:
        raise ValueError('Accepted discovery required')
    if digest(ROOT / acceptance['review_report']) != acceptance['review_report_sha256']:
        raise ValueError('Discovery review changed')
    for name, h in acceptance['protected_code_config_results_sha256'].items():
        if digest(ROOT / name) != h:
            raise ValueError(f'Accepted discovery changed: {name}')
    summary_path = DISCOVERY / 'discovery_v1/summary.json'
    summary = json.loads(summary_path.read_text())
    if summary['pending_extensions']:
        raise ValueError('Finish conditional discovery extension first')
    selected = {method: summary['methods'][method]['selected_lambda'] for method in METHODS.values()}
    if any(value is None for value in selected.values()):
        raise ValueError('No selected candidate')
    entries, control_hashes, historical = [], {}, {}
    for seed in SEEDS:
        folder = CONTROLS / f'digits-s{seed}-baseline01'
        if json.loads((folder / 'status.json').read_text())['status'] != 'complete':
            raise ValueError('Incomplete control')
        control_hashes.update({str(p.relative_to(ROOT)): digest(p) for p in folder.rglob('*') if p.is_file()})
        for code, method in METHODS.items():
            c = copy.deepcopy(json.loads((folder / 'config.json').read_text()))
            c.update(run_role='confirmatory', method=method, schedule=SCHEDULES[method],
                     control_run_id=folder.name, **{'lambda': selected[method]})
            strict_config(c)
            rid = f'digits-s{seed}-{code}-l{selected[method]:g}'
            path = ROOT / f'configs/research_dec28/digits_v1/confirmation/{rid}.json'
            if path.exists() or (RAW / rid).exists():
                raise ValueError(f'Existing output/config: {rid}')
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('x') as f:
                f.write(json.dumps(c, indent=2) + '\n')
            entries.append(dict(run_id=rid, seed=seed, method=method, coefficient=selected[method],
                                config=str(path.relative_to(ROOT)), config_sha256=digest(path),
                                control_folder=str(folder.relative_to(ROOT))))
        old = ROOT / f'runs/step4.5-seeds.vyq2h2nf/seed_{seed}_penalty/model.json'
        historical[str(seed)] = dict(path=str(old.relative_to(ROOT)), sha256=digest(old))
    plan = dict(scope='Dec28 Step2.6 Digits validation-only A/B/C confirmation', frozen_at=now(),
                seeds=list(SEEDS), epochs=60, selected_coefficients=selected, runs=entries,
                source_sha256={name: digest(ROOT / name) for name in SOURCES},
                adapter_sha256=digest(ROOT / 'scripts/run_digits_job.py'),
                preparation_source_sha256=digest(Path(__file__)),
                discovery_summary_sha256=digest(summary_path), discovery_acceptance_sha256=digest(acceptance_path),
                control_files_sha256=control_hashes, output_root=str(RAW.relative_to(ROOT)), max_workers=4,
                historical_A_models=historical,
                prior_exposure='A0.3 seeds1–4 already exposed in historical step4.5: lost correct counts 3,6,0,7; only seed3 passed. Fresh A runs are reproducibility checks, not blind confirmation; never pool as extra seeds. B/C have no historical counterpart.',
                decision_rule='No retuning. Pair each seed with its accepted control. Integer 1pp bound:100*(control_correct-correct)<=270. Strict robustness requires all4 seeds within budget and all4 logical reductions positive. Retain all failures/negative losses. Report mean and sample SD of paired losses/reductions; seed0 excluded. No final hardware-pair selection here.',
                limits='Validation270 only; no reserved Digits inference or official test access; logical settled toggles are a proxy, not mapped/routed/glitch/power/energy, significance or novelty evidence.')
    RESULT.mkdir(parents=True, exist_ok=False)
    with PLAN.open('x') as f:
        f.write(json.dumps(plan, indent=2) + '\n')
    print(json.dumps(dict(plan=str(PLAN.relative_to(ROOT)), sha256=digest(PLAN), runs=len(entries))))


if __name__ == '__main__':
    main()
