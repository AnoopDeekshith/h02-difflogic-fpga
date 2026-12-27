"""Step 5.2: matched zero-delay RTL and iCE40 mapped activity for frozen pair.

Uses the Step 4.1 selected seed-1 control/C pair, Step 5.1 validation inputs,
standalone head-only core, and matched 12 MHz/II=1 schedules. Outputs are
digital activity and resource proxies, not timing, power, or energy results.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))

import numpy as np
from dlgn import hard
from dlgn.export_verilog import emit_rtl, write_vectors
from capture_baseline_waveform import validate_events, write_parameters
import capture_mapped_activity
import compare_activity_numpy

SELECTION = ROOT / 'results/selection.json'
STEP51_EVIDENCE = ROOT / 'results/research_dec28/05_hardware/step51_export_evidence.json'
STEP51_ACCEPTANCE = ROOT / 'results/research_dec28/05_hardware/step51_review_acceptance.json'
RUN_IDS = ('digits-s1-baseline01', 'digits-s1-C-l0.3')
HALF_PERIOD_PS = 41667
BASELINE_FILES = capture_mapped_activity.BASELINE_FILES


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def run_logged(command, cwd, log_name, timeout=300):
    completed = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                               timeout=timeout)
    (cwd / log_name).write_text(completed.stdout + completed.stderr)
    if completed.returncode:
        raise RuntimeError(f'{command[0]} failed ({completed.returncode}); see {cwd/log_name}')


def prepare_rtl_capture(capture_dir, run_id, record):
    capture_dir.mkdir(parents=True)
    source = ROOT / record['source_directory']
    config = ROOT / record['config_id']
    expected = {
        'model.json': record['model_sha256'],
        'checkpoint.pt': record['checkpoint_sha256'],
        'x_validation_bits.npy': record['validation_inputs_sha256'],
        'y_validation.npy': record['validation_labels_sha256'],
    }
    for name, want in expected.items():
        if digest(source / name) != want:
            raise ValueError(f'Frozen Step 4.1 hash changed: {run_id}/{name}')
    if digest(config) != record['config_sha256']:
        raise ValueError(f'Frozen Step 4.1 config changed: {run_id}')

    net = hard.load(source / 'model.json')
    x = np.load(source / 'x_validation_bits.npy', allow_pickle=False)
    labels = np.load(source / 'y_validation.npy', allow_pickle=False)
    if x.shape != (270, 192) or labels.shape != (270,) or not np.isin(x, (0, 1)).all():
        raise ValueError(f'Unexpected frozen workload shape or contents: {run_id}')
    rtl, params = emit_rtl(net, pipeline=False, head_pipeline=True)
    if params['LAT'] != 3:
        raise ValueError('Expected the Step 5.1 head-only three-stage core')

    (capture_dir / 'dlgn_top.sv').write_text(rtl)
    (capture_dir / 'params.json').write_text(json.dumps(params, indent=2) + '\n')
    shutil.copyfile(source / 'model.json', capture_dir / 'model.json')
    np.save(capture_dir / 'x_test_bits.npy', x)
    (capture_dir / 'input_indices.json').write_text(json.dumps(list(range(len(x)))) + '\n')
    write_vectors(net, x, capture_dir, params)
    write_parameters(capture_dir, params, len(x), HALF_PERIOD_PS)
    shutil.copyfile(ROOT / 'rtl/tb_activity_capture.sv', capture_dir / 'tb_activity_capture.sv')

    iverilog = shutil.which('iverilog')
    vvp = shutil.which('vvp')
    if not iverilog or not vvp:
        raise RuntimeError('Icarus iverilog and vvp are required')
    iverilog, vvp = str(Path(iverilog).resolve()), str(Path(vvp).resolve())
    commands = [[iverilog, '-g2012', '-s', 'tb_capture', '-o', 'simv',
                 'tb_activity_capture.sv', 'dlgn_top.sv'], [vvp, 'simv']]
    (capture_dir / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    run_logged(commands[0], capture_dir, 'build.log')
    run_logged(commands[1], capture_dir, 'sim.log')
    if f'PASS: {len(x)}/{len(x)} baseline vectors bit-exact (scores + class)' not in (
            capture_dir / 'sim.log').read_text():
        raise ValueError(f'RTL capture did not pass all vectors: {run_id}')

    events = validate_events(capture_dir / 'events.csv', len(x), params, HALF_PERIOD_PS)
    source_hashes = {str(path): digest(path) for path in (
        source / 'model.json', config, source / 'checkpoint.pt',
        source / 'x_validation_bits.npy', source / 'y_validation.npy',
        ROOT / 'rtl/tb_activity_capture.sv', Path(__file__).resolve())}
    clock = dict(nominal_hz=12_000_000, half_period_ps=HALF_PERIOD_PS,
                 simulated_period_ps=2 * HALF_PERIOD_PS, precision_ps=1)
    result = dict(schema='dec28_step52_frozen_digits_rtl_capture_v1', status='passed',
                  run_id=run_id, params=params, n_images=len(x), clock=clock, events=events,
                  workload=dict(initiation_interval_cycles=1,
                                interface='standalone head-only core; UART excluded',
                                input_order='all 270 frozen validation rows in original order'),
                  sources_sha256=source_hashes,
                  tied_rows=int(((hard.scores(net, x) == hard.scores(net, x).max(
                      axis=1, keepdims=True)).sum(axis=1) > 1).sum()),
                  correct=int((hard.predict(net, x) == labels).sum()),
                  simulator_commands=commands,
                  files_sha256={name: digest(capture_dir / name) for name in sorted(BASELINE_FILES)})
    (capture_dir / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def summarize(out_root, selection):
    summaries = {}
    for run_id in RUN_IDS:
        run_record = selection['selected_models'][run_id]
        capture_dir = out_root / run_id / 'rtl_capture'
        rtl_manifest = prepare_rtl_capture(capture_dir, run_id, run_record)
        mapped_manifest = capture_mapped_activity.capture(
            capture_dir,
            comparison_note='Matched Step 4.1 control/candidate pair; same frozen validation order and synthesis settings')
        mapped_dir = Path(mapped_manifest['directory'])
        mapped_analysis = capture_mapped_activity.analyze(mapped_dir)
        rtl_analysis = compare_activity_numpy.compare_activity(capture_dir)
        logical = rtl_analysis['logical_gate_output_metric']
        burst = mapped_analysis['activity']['complete_burst']
        n = rtl_manifest['n_images']
        category_toggles = sum(category['known_toggles']
                               for category in burst['categories'].values())
        if category_toggles != burst['totals']['known_toggles']:
            raise ValueError(f'Mapped activity categories do not reconcile: {run_id}')
        summaries[run_id] = dict(
            rtl_capture=str(capture_dir),
            rtl_capture_manifest_sha256=digest(capture_dir / 'result.json'),
            rtl_activity_analysis=str(rtl_analysis['directory']),
            rtl_activity_analysis_manifest_sha256=digest(Path(rtl_analysis['directory']) / 'result.json'),
            mapped_capture=str(mapped_dir),
            mapped_capture_manifest_sha256=digest(mapped_dir / 'result.json'),
            mapped_analysis=str(mapped_analysis['directory']),
            mapped_analysis_manifest_sha256=digest(Path(mapped_analysis['directory']) / 'result.json'),
            accuracy=dict(correct=rtl_manifest['correct'], total=n),
            tied_rows=rtl_manifest['tied_rows'],
            logical_gate_rtl_vs_numpy=dict(
                known_bit_toggles=logical['known_bit_toggles'],
                bit_pair_opportunities=logical['bit_pair_opportunities'],
                changes_per_gate_per_image_pair=logical['changes_per_gate_per_image_pair'],
                all_observation_values_and_transition_masks_match=(
                    rtl_analysis['checks']['all_observation_values_and_transition_masks_match'])),
            mapped=dict(
                primitives=mapped_manifest['mapping']['primitive_counts'],
                unique_net_bits=mapped_manifest['mapping']['net_bit_count'],
                net_bits_by_driver_category=mapped_manifest['mapping']['category_bit_counts'],
                complete_burst_known_toggles=burst['totals']['known_toggles'],
                complete_burst_unknown_changes=burst['totals']['unknown_changes'],
                complete_burst_known_toggles_by_category={
                    name: category['known_toggles']
                    for name, category in burst['categories'].items()},
                complete_burst_toggles_per_completed_inference=(
                    burst['totals']['known_toggles'] / n),
                complete_burst_categories=burst['categories'],
                all_score_and_class_rows_match=(
                    mapped_manifest['simulation']['ports']['score_class_checks'] == n),
                zero_delay=True,
                window='(first input drive - 1 ps, final output check]; includes pipeline fill/drain'))
    if any(not row['logical_gate_rtl_vs_numpy']['all_observation_values_and_transition_masks_match']
           or not row['mapped']['all_score_and_class_rows_match'] for row in summaries.values()):
        raise ValueError('A frozen RTL or mapped comparison did not pass')
    control = summaries[RUN_IDS[0]]['mapped']
    candidate = summaries[RUN_IDS[1]]['mapped']
    pair = dict(control=RUN_IDS[0], candidate=RUN_IDS[1],
                control_to_candidate_toggles_per_inference=(
                    control['complete_burst_toggles_per_completed_inference'],
                    candidate['complete_burst_toggles_per_completed_inference']),
                mapped_toggles_reduction_pct=(
                    100 * (control['complete_burst_known_toggles'] -
                           candidate['complete_burst_known_toggles']) /
                    control['complete_burst_known_toggles']),
                interpretation='Zero-delay unique mapped net-bit changes; activity proxy, not power or energy')
    return dict(schema='dec28_step52_frozen_digits_mapped_pair_v1', status='passed',
                pair=pair, models=summaries,
                limits=['Fixed workload of 270 validation images; not all possible inputs',
                        'Standalone core mapping excludes UART/board-level implementation',
                        'Zero-delay simulation omits physical timing hazards and glitches',
                        'Transition counts and primitive counts are proxies, not power or energy',
                        'No novelty or significance claim'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out_root = args.out if args.out.is_absolute() else ROOT / args.out
    if out_root.exists():
        parser.error(f'Preserve existing Step 5.2 output: {out_root}')
    selection = json.loads(SELECTION.read_text())
    acceptance = json.loads(STEP51_ACCEPTANCE.read_text())
    step51_evidence = json.loads(STEP51_EVIDENCE.read_text())
    if acceptance.get('status') != 'accepted':
        parser.error('Step 5.1 acceptance is missing or incomplete')
    if step51_evidence.get('selection_sha256') != digest(SELECTION):
        parser.error('Step 5.1 evidence does not bind the current selection hash')
    if set(RUN_IDS) != {selection['hardware_pair']['candidate_run_id'],
                        selection['hardware_pair']['control_run_id']}:
        parser.error('Selection no longer points to the fixed seed-1 pair')
    records = [selection['selected_models'][run_id] for run_id in RUN_IDS]
    if len({record['eval_order_id'] for record in records}) != 1 or len(
            {record['validation_inputs_sha256'] for record in records}) != 1:
        parser.error('Frozen pair does not share one validation sequence/order')
    out_root.mkdir(parents=True)
    result_path = out_root / 'pair_summary.json'
    result_path.write_text(json.dumps(dict(status='running'), indent=2) + '\n')
    try:
        result = summarize(out_root, selection)
        result['selection_sha256'] = digest(SELECTION)
        result['step51_evidence_sha256'] = digest(STEP51_EVIDENCE)
        result['step51_acceptance_sha256'] = digest(STEP51_ACCEPTANCE)
        result['runner_sha256'] = digest(Path(__file__).resolve())
        result['result_path'] = str(result_path)
        result_path.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    except Exception as error:
        result_path.write_text(json.dumps(dict(status='failed', error=str(error)), indent=2) + '\n')
        raise
    print(f'Step 5.2 matched mapped activity: {result_path}')
    print(f"Zero-delay mapped activity reduction: {result['pair']['mapped_toggles_reduction_pct']:.3f}%")


if __name__ == '__main__':
    main()
