"""Energy pair (docs/experiments/energy-pair-v1.json): control vs lambda-0.3, seed 1.

For each model: take its Calculation-mode Radiant power project
(`runs/energy-pair/radiant_<model>/power_<model>.pcf`, saved from the
standalone Power Calculator), write a copy with explicit 12 MHz and activity
factors (logic = the model's own step 4.13 zero-delay mapped core activity,
clock pad 100%, data pads 0%), calculate it with radiantc, and report static,
logic dynamic and total power, energy per inference at one image per clock
(12 M/s, calculated), and the penalty's relative saving. Vendor per-domain
estimate from simulated activity; not a measurement.

  python scripts/report_energy_pair.py --out docs/results/energy-pair-v1.json
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT/'docs/experiments/energy-pair-v1.json'
PROBE = ROOT/'runs/step4.13-probe.nakln11l/result.json'
RADIANTC = Path.home()/'lscc/radiant/2026.1.1/bin/lin64/radiantc'
PERIOD_PS = 83334
STREAM_RATE = 12e6
UART_ENERGY_J = 2.898e-6    # step 5.3 UART energy per prediction of the HISTORICAL-model board (4,792 LUT4), as the frozen plan specifies; not this control


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def explicit_project(base, logic_af):
    out, sec, clock_done = [], None, False
    for line in Path(base).read_text().split('\n'):
        if line.startswith('[['):
            sec = line
        if sec in ('[[Logic]]', '[[Input Output]]') and ' = ' in line and not line.startswith('Clock Name'):
            name, vals = line.split(' = ', 1)
            f = [v.strip() for v in vals.split(',')]
            if sec == '[[Logic]]':
                f[0], f[1] = '12', f'{logic_af:.4f}'
            else:
                af = 0
                if name == 'clk_c' and f[4] == '1' and f[5] == '0':
                    if clock_done:
                        raise ValueError('More than one clk_c input row')
                    # The clock pad: the only bank-0 pad (pin 35); the button and UART RX share the
                    # COMBINATORIAL input row (bank 1); the TX pad is the output row. Verified per project.
                    af, clock_done = 100, True
                f[2], f[3] = '12', str(af)
            line = f'{name} = ' + ', '.join(f)
        out.append(line)
    if not clock_done:
        raise ValueError('No clk_c input row for the clock pad')
    return '\n'.join(out)


def sections(path):
    secs, cur = {}, None
    for line in Path(path).read_text().splitlines():
        s = line.strip()
        if (s.startswith('[') and s.endswith(']')) or s.startswith('==='):
            cur = s.strip('[]= ')
            secs[cur] = []
        elif cur and s:
            secs[cur].append(next(csv.reader([s])))
    return secs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    plan = json.loads(PLAN.read_text())
    probe = json.loads(PROBE.read_text())
    models = {}
    for name in ('control', 'penalty'):
        run = ROOT/plan['models'][name]['run']
        if digest(run/'model.json') != plan['models'][name]['model_sha256']:
            raise ValueError(f'{name}: model hash differs from the frozen plan')
        m = probe['models'][name]
        win = m['window']
        clocks = (win['end_inclusive_ps'] - win['start_exclusive_ps'])/PERIOD_PS
        af = 100*m['metrics']['M1']/(m['metrics']['core_nets']*clocks)
        folder = ROOT/f'runs/energy-pair/radiant_{name}'
        base = folder/f'power_{name}.pcf'
        if 'SoftwareMode: Calculation' not in base.read_text():
            raise ValueError(f'{base} is not in Calculation mode')
        variant = folder/f'stream_{name}.pcf'
        variant.write_text(explicit_project(base, af))
        tcl = folder/'calc.tcl'
        tcl.write_text(f'pwc_open_project {variant.name}\npwc_calculate\n'
                       f'pwc_gen_csvreport stream_{name}.csv\npwc_close_project\n')
        log = subprocess.run([str(RADIANTC), tcl.name], cwd=folder, capture_output=True, text=True, timeout=900)
        (folder/'calc.log').write_text(log.stdout + log.stderr)
        sec = sections(folder/f'stream_{name}.csv')
        total = next(r for r in sec['Power by Power Supply'] if r[0] == 'Total Power')
        logic_rows = [r for r in sec['Logic'] if r and r[0] != 'Clock Name']
        if any(abs(float(r[2]) - round(af, 4)) > 1e-3 for r in logic_rows):
            raise ValueError(f'{name}: Radiant did not keep the logic AF {af:.4f}')
        mrp = next(folder.glob('impl_1/*.mrp')).read_text()
        twr = next(folder.glob('impl_1/*.twr')).read_text()
        lut = int(mrp.split('Number of LUT4s:')[1].split()[0])
        regs = int(mrp.split('Number of slice registers:')[1].split()[0])
        fmax = float(twr.split('Actual (all paths)')[1].split('|')[2].split()[0])
        metrics = json.loads((run/'metrics.json').read_text())
        models[name] = dict(
            run=plan['models'][name]['run'], validation_correct=round(metrics['validation_hard_acc']*270),
            mapped_core=dict(nets=m['metrics']['core_nets'], M1=m['metrics']['M1'], window_clocks=clocks),
            logic_af_percent=af, radiant=dict(lut4=lut, registers=regs, fmax_mhz=fmax,
                                              pcf_sha256=digest(base), variant_sha256=digest(variant)),
            static_w=float(total[1]), dynamic_w=float(total[2]), total_w=float(total[3]),
            logic_dynamic_w=float(sec['Total Logic Block'][-1][0]),
            io_dynamic_w=float(sec['Total I/O'][-1][0]),
            energy_per_inference_j=float(total[3])/STREAM_RATE,
            logic_dynamic_energy_per_inference_j=float(sec['Total Logic Block'][-1][0])/STREAM_RATE)
    c, p = models['control'], models['penalty']
    result = dict(
        plan=str(PLAN.relative_to(ROOT)), plan_sha256=digest(PLAN), models=models,
        comparison=dict(
            logic_dynamic_energy_saving_percent=100*(1 - p['logic_dynamic_w']/c['logic_dynamic_w']),
            total_streaming_energy_saving_percent=100*(1 - p['total_w']/c['total_w']),
            logic_energy_saved_per_inference_j=c['logic_dynamic_energy_per_inference_j'] - p['logic_dynamic_energy_per_inference_j'],
            uart_view_percent_of_prediction_energy=100*(c['logic_dynamic_energy_per_inference_j'] -
                                                        p['logic_dynamic_energy_per_inference_j'])/UART_ENERGY_J,
            accuracy_cost_points=100*(c['validation_correct'] - p['validation_correct'])/270,
            mapped_core_toggle_reduction_percent=100*(1 - p['mapped_core']['M1']/c['mapped_core']['M1'])),
        deviations=['2026-12-01, after the step 2 review: these GUI-saved projects include routing-resource '
                    'columns and clock rows, unlike the step 5.3 project, so the frozen plan limit "Radiant omits '
                    'routing and internal clock-tree power" does not apply here; absolute power is not comparable '
                    'with step 5.3. The clock pad is the clk_c input row (bank 0); data pads at 0%.'],
        limits=plan['limits'] + ['CSV values rounded to 1 microwatt',
                                 'The saving mostly reflects fewer mapped nets / LUTs (per-net activity 42.08% vs 41.71%); '
                                 'it restates the step 4.13 mapped reduction through Radiant resource counts and is not independent evidence',
                                 'UART view divides by the historical-model board energy (step 5.3), not this control',
                                 'One Radiant placement per model (stop-rule v3 asks for three for routed decisions); Radiant LSE netlist not simulated',
                                 'Accuracy is validation (270 images); test evaluation remains deferred',
                                 'Lambda 0.3 seed 1 fails the 1-point accuracy rule; diagnostic only'])
    Path(a.out).write_text(json.dumps(result, indent=2) + '\n')
    k = result['comparison']
    print(f"logic dynamic energy saving {k['logic_dynamic_energy_saving_percent']:.2f}%, total streaming "
          f"{k['total_streaming_energy_saving_percent']:.2f}%, {1e12*k['logic_energy_saved_per_inference_j']:.2f} pJ "
          f"per inference = {k['uart_view_percent_of_prediction_energy']:.4f}% of a UART prediction; "
          f"accuracy cost {k['accuracy_cost_points']:.2f} pt")


if __name__ == '__main__':
    main()
