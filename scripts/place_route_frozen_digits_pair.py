"""Step 5.3: matched iCE40 UP5K placement/routing for the frozen Digits pair.

Copies accepted Step 5.1 UART exports to a new output tree, synthesizes both
with the same Yosys UltraPlus flow, and runs paired nextpnr seeds 1, 2, and 3.
No training, data inference, board programming, power or energy is performed.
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

from build_artifacts import check_synth, record_synth, validate_route  # noqa: E402
from check_waveform_recording import digest  # noqa: E402
from check_board_constraints import check as check_constraints  # noqa: E402

SELECTION = ROOT / 'results/selection.json'
STEP51 = ROOT / 'results/research_dec28/05_hardware/step51_export_evidence.json'
STEP51_ACCEPTANCE = ROOT / 'results/research_dec28/05_hardware/step51_review_acceptance.json'
STEP52 = ROOT / 'results/research_dec28/05_hardware/step52_mapped_activity_evidence.json'
PAIR_IDS = ('digits-s1-baseline01', 'digits-s1-C-l0.3')
PLACEMENT_SEEDS = (1, 2, 3)
SYNTH_COMMAND = [
    'yosys', '-Q', '-l', 'synth_uart.log', '-p',
    'read_verilog -sv dlgn_top.sv uart.sv dlgn_uart.sv board_top.sv; '
    'synth_ice40 -device u -top board_top -json synth_uart.json; '
    'tee -o synth_uart_stat.txt stat',
]


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def logged(command, cwd, logfile, timeout):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                            timeout=timeout)
    (cwd / logfile).write_text(result.stdout + result.stderr)
    return result


def copy_frozen_export(run_id, selected, export_record, export_dir):
    linked = dict(model_sha256='model_sha256', checkpoint_sha256='checkpoint_sha256',
                  config_sha256='config_sha256', eval_order_id='eval_order_id',
                  input_sha256='validation_inputs_sha256',
                  label_sha256='validation_labels_sha256')
    for evidence_key, selected_key in linked.items():
        if export_record[evidence_key] != selected[selected_key]:
            raise ValueError(f'Step 5.1 and selection differ for {run_id}/{evidence_key}')
    source_dir = ROOT / export_record['export_path']
    expected = export_record['export_files_sha256']
    export_dir.mkdir(parents=True)
    for name, sha in expected.items():
        source = source_dir / name
        if not source.is_file() or digest(source) != sha:
            raise ValueError(f'Step 5.1 export file changed: {run_id}/{name}')
        shutil.copyfile(source, export_dir / name)
    # Tie copied RTL and input sequence back to the independently accepted export.
    for name in ('inputs.npy', 'labels.npy'):
        if name not in expected:
            raise ValueError(f'Step 5.1 evidence does not hash {name}')
    return dict(source_path=str(source_dir), source_export_hashes=expected,
                copied_files_sha256={name: digest(export_dir / name) for name in sorted(expected)})


def synthesize(export_dir, run_id):
    yosys = shutil.which('yosys')
    if not yosys:
        raise RuntimeError('Yosys is required')
    command = list(SYNTH_COMMAND)
    command[0] = str(Path(yosys).resolve())
    completed = logged(command, export_dir, 'synth_stdout_stderr.log', 900)
    if completed.returncode:
        raise RuntimeError(f'Yosys synthesis failed for {run_id}; see {export_dir}/synth_uart.log')
    record_synth(export_dir)
    manifest = check_synth(export_dir)
    pcf, sdc = ROOT / 'synth/icebreaker_uart.pcf', ROOT / 'synth/icebreaker_uart.sdc'
    shutil.copyfile(pcf, export_dir / pcf.name)
    shutil.copyfile(sdc, export_dir / sdc.name)
    audit = check_constraints(json.loads((export_dir / 'synth_uart.json').read_text()),
                              pcf.read_text(), sdc.read_text())
    write_json(export_dir / 'constraint_audit.json', audit)
    return dict(command=command, synth_manifest_sha256=digest(export_dir / 'synth_manifest.json'),
                constraint_audit=audit, files_sha256={
                    name: digest(export_dir / name) for name in (
                        'synth_uart.json', 'synth_uart_stat.txt', 'synth_manifest.json',
                        'icebreaker_uart.pcf', 'icebreaker_uart.sdc', 'constraint_audit.json')},
                tool=manifest.get('tool'))


def route_seed(export_dir, run_id, seed):
    attempt = export_dir / f'implementation.seed{seed}'
    if attempt.exists():
        raise FileExistsError(f'Preserve existing placement attempt: {attempt}')
    attempt.mkdir()
    for name in ('synth_uart.json', 'synth_manifest.json', 'icebreaker_uart.pcf',
                 'icebreaker_uart.sdc'):
        shutil.copyfile(export_dir / name, attempt / name)
    nextpnr = shutil.which('nextpnr-ice40')
    if not nextpnr:
        raise RuntimeError('nextpnr-ice40 is required')
    nextpnr = str(Path(nextpnr).resolve())
    command = [nextpnr, '--up5k', '--package', 'sg48', '--freq', '12', '--seed', str(seed),
               '--json', 'synth_uart.json', '--pcf', 'icebreaker_uart.pcf', '--sdc',
               'icebreaker_uart.sdc', '--asc', 'routed_uart.asc', '--write',
               'routed_uart.json', '--report', 'timing_uart.json', '--detailed-timing-report',
               '--sdf', 'routed.sdf']
    write_json(attempt / 'commands.json', [command])
    (attempt / 'tools.txt').write_text(
        f'{nextpnr}\n{digest(nextpnr)}\n' +
        subprocess.run([nextpnr, '--version'], capture_output=True, text=True).stdout +
        subprocess.run([nextpnr, '--version'], capture_output=True, text=True).stderr)
    pnr = logged(command, attempt, 'pnr_uart.log', 3600)
    record = dict(run_id=run_id, placement_seed=seed,
                  command=command, exit_code=pnr.returncode,
                  tools_sha256=digest(attempt / 'tools.txt'),
                  input_sha256={name: digest(attempt / name) for name in (
                      'synth_uart.json', 'synth_manifest.json', 'icebreaker_uart.pcf',
                      'icebreaker_uart.sdc')})
    log = (attempt / 'pnr_uart.log').read_text()
    record['route_complete'] = (pnr.returncode == 0 and 'Routing complete.' in log and
                                'Program finished normally.' in log)
    if (attempt / 'timing_uart.json').is_file():
        report = json.loads((attempt / 'timing_uart.json').read_text())
        clocks = report.get('fmax', {})
        record['fmax'] = clocks
        record['utilization'] = report.get('utilization', {})
        record['timing_pass_12mhz'] = bool(clocks) and all(
            float(row.get('achieved', 0)) >= 12.0 and
            abs(float(row.get('constraint', 0)) - 12.0) <= .001 for row in clocks.values())
    else:
        record.update(fmax={}, utilization={}, timing_pass_12mhz=False)
    if record['route_complete'] and record['timing_pass_12mhz']:
        try:
            validated = validate_route(attempt)
            write_json(attempt / 'validated_result.json', validated)
            record.update(status='validated_route_passed',
                          validated_result_sha256=digest(attempt / 'validated_result.json'),
                          routed_asc_sha256=digest(attempt / 'routed_uart.asc'),
                          sdf_sha256=digest(attempt / 'routed.sdf') if (attempt / 'routed.sdf').is_file() else None)
        except (ValueError, KeyError, OSError) as error:
            record.update(status='route_completed_validation_rejected', validation_error=str(error))
    elif record['route_complete']:
        record['status'] = 'route_completed_timing_failed'
    else:
        record['status'] = 'route_failed'
    write_json(attempt / 'step53_route_record.json', record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    outroot = args.out if args.out.is_absolute() else ROOT / args.out
    if outroot.exists():
        parser.error(f'Preserve existing Step 5.3 output: {outroot}')
    selection = json.loads(SELECTION.read_text())
    step51 = json.loads(STEP51.read_text())
    if json.loads(STEP51_ACCEPTANCE.read_text()).get('status') != 'accepted':
        parser.error('Step 5.1 is not accepted')
    if json.loads(STEP52.read_text()).get('status') != 'accepted_within_stated_scope':
        parser.error('Step 5.2 is not accepted')
    if set(PAIR_IDS) != {selection['hardware_pair']['candidate_run_id'],
                         selection['hardware_pair']['control_run_id']}:
        parser.error('Selection no longer points to the frozen seed-1 pair')

    outroot.mkdir(parents=True)
    summary_path = outroot / 'pair_summary.json'
    summary = dict(schema='dec28_step53_frozen_digits_pair_v1', status='running',
                   base_head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
                   selection_sha256=digest(SELECTION), step51_evidence_sha256=digest(STEP51),
                   step52_evidence_sha256=digest(STEP52), placement_seeds=list(PLACEMENT_SEEDS),
                   models={})
    write_json(summary_path, summary)
    try:
        for run_id in PAIR_IDS:
            export_record = step51['models'][run_id]
            selected = selection['selected_models'][run_id]
            model_dir = outroot / run_id
            export_dir = model_dir / 'uart_export'
            copied = copy_frozen_export(run_id, selected, export_record, export_dir)
            synthesis = synthesize(export_dir, run_id)
            routes = [route_seed(export_dir, run_id, seed) for seed in PLACEMENT_SEEDS]
            summary['models'][run_id] = dict(
                export=export_record['export_path'], copied_export=copied,
                synthesis=synthesis, routes=routes,
                rtl_params=export_record['rtl_params'],
                validation_correct=export_record['correct'],
                validation_total=export_record['num_validation'])
            summary['status'] = 'running'
            write_json(summary_path, summary)
        successful = [route for model in summary['models'].values()
                      for route in model['routes'] if route['status'] == 'validated_route_passed']
        summary['status'] = 'runs_complete' if len(successful) == 6 else 'runs_complete_with_failures'
        summary['validated_route_count'] = len(successful)
        summary['limits'] = [
            'Tool-estimated placement/routing/timing only; no physical board validation',
            'Radiant power/energy and electrical power were not measured',
            'The standalone head-only synthesis in Step 5.2 is a separate scope',
            'The six jobs use a matched control/C pair and paired seeds 1, 2, and 3']
        write_json(summary_path, summary)
    except Exception as error:
        summary['status'] = 'failed'
        summary['error'] = f'{type(error).__name__}: {error}'
        write_json(summary_path, summary)
        raise
    print(f'Step 5.3 placement/routing summary: {summary_path}')
    print(f"Validated 12 MHz routes: {summary.get('validated_route_count', 0)}/6")


if __name__ == '__main__':
    main()
