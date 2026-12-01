"""Course item B / step 5.x (partial): Radiant static/dynamic power and energy per prediction.

Reads Radiant Power Calculator CSV reports produced from the routed head-only
UART board (`runs/radiant-power/board_head`, LSE synthesis, iCE40UP5K-SG48I,
12 MHz) at several global activity factors (AF% = state changes per clock x
100; clocks kept at their defaults), and converts them to energy per
prediction for two workloads:

* UART board as used: measured average AF of the routed Yosys/nextpnr board
  capture (step 4.11 binary, seeds 1-3), one request per 3.377375 ms (step 2.10).
* Streaming core: one image per clock (12 M images/s); logic AF from the
  zero-delay mapped standalone core (step 3.8) and a glitch-adjusted upper bound.

Vendor per-clock-domain estimate (power model status "Preliminary"); not a
measurement. The activity comes from a different netlist (Yosys/nextpnr) than
the one Radiant analyses (LSE).

  python scripts/report_radiant_power.py --out docs/results/radiant-power-estimate.json
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT/'runs/radiant-power/board_head'
UART_SECONDS_PER_PREDICTION = 40528.5/12e6      # step 2.10, first request start to reply stop
STREAM_PREDICTIONS_PER_SECOND = 12e6           # step 2.10, initiation interval 1 at 12 MHz


def section_rows(path):
    """Map '[Section]' / '=== Title ===' headers to their CSV rows."""
    sections, current = {}, None
    for line in Path(path).read_text().splitlines():
        s = line.strip()
        if s.startswith('[') and s.endswith(']') or s.startswith('==='):
            current = s.strip('[]= ')
            sections[current] = []
        elif current and s:
            sections[current].append(next(csv.reader([s])))
    return sections


def read_report(path):
    sec = section_rows(path)
    total = next(r for r in sec['Power by Power Supply'] if r[0] == 'Total Power')
    logic = sec['Total Logic Block'][-1]
    io = sec['Total I/O'][-1]
    clocks = sec['Total Clocks'][-1]
    info = {r[0].split(':')[0]: r[0].split(':', 1)[1].strip() for r in sec.get('Power Model Information', [])
            if ':' in r[0]}
    return dict(static_w=float(total[1]), dynamic_w=float(total[2]), total_w=float(total[3]),
                logic_dynamic_w=float(logic[0]), io_dynamic_w=float(io[0]),
                clocks_dynamic_w=float(clocks[0]), power_model_status=info.get('Power Model Status'),
                logic_rows=[r for r in sec['Logic'] if r and r[0] != 'Clock Name'])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    gray = json.loads((ROOT/'docs/results/step-4.11-gray-counters.json').read_text())
    afs = []
    for r in gray['runs']['binary']:
        g = r['groups']
        nets = sum(v['nets'] for k, v in g.items() if k != 'clock')
        afs.append(dict(seed=r['placement_seed'],
                        timed=100*sum(v['timed'] for k, v in g.items() if k != 'clock')/(nets*r['samples']),
                        settled=100*sum(v['settled'] for k, v in g.items() if k != 'clock')/(nets*r['samples'])))
    mapped = json.loads((ROOT/'docs/results/step-3.8-mapped-activity.json').read_text())
    cats, burst = mapped['mapping']['category_bit_counts'], mapped['activity']['complete_burst']['categories']
    core_nets = cats['lut'] + cats['carry'] + cats['ff']
    win = mapped['activity']['complete_burst']['window']
    cycles = (win['end_inclusive_tick'] - win['start_exclusive_tick'])/83334   # ps window / clock period (step 3.8)
    stream_af = 100*(burst['lut'] + burst['carry'] + burst['ff'])/(core_nets*cycles)
    glitch = json.loads((ROOT/'docs/results/step-3.9-timed-activity.json').read_text())
    reports = {af: read_report(DESIGN/f'power_af_{af}.csv') for af in ('0.16', '0.24', '12.5', '42', '100')}
    uart = reports['0.24']
    stream_lo, stream_hi = reports['42'], reports['100']
    result = dict(
        scope=__doc__.strip().splitlines()[0],
        design=dict(folder=str(DESIGN.relative_to(ROOT)), device='iCE40UP5K-SG48I', clock_mhz=12,
                    synthesis='Radiant 2026.1.1 LSE', pcf_sha256=hashlib.sha256((DESIGN/'base.pcf').read_bytes()).hexdigest(),
                    logic_rows=uart['logic_rows'],
                    power_model_status=uart['power_model_status']),
        activity=dict(uart_measured_af_percent=afs, uart_af_used=0.24,
                      stream_settled_af_percent=stream_af, stream_af_used=42,
                      stream_upper_bound_af_used=100,
                      glitch_note='step 3.9 routed core: timed/settled transitions ratio; capped at AF 100%'),
        reports=reports,
        uart_workload=dict(seconds_per_prediction=UART_SECONDS_PER_PREDICTION,
                           energy_per_prediction_j=uart['total_w']*UART_SECONDS_PER_PREDICTION,
                           dynamic_energy_per_prediction_j=uart['dynamic_w']*UART_SECONDS_PER_PREDICTION,
                           static_fraction=uart['static_w']/uart['total_w']),
        streaming_core=dict(predictions_per_second=STREAM_PREDICTIONS_PER_SECOND,
                            energy_per_prediction_j=(stream_lo['static_w'] + stream_lo['logic_dynamic_w'])/STREAM_PREDICTIONS_PER_SECOND,
                            energy_per_prediction_upper_j=(stream_hi['static_w'] + stream_hi['logic_dynamic_w'])/STREAM_PREDICTIONS_PER_SECOND,
                            note='Static + logic dynamic only; I/O excluded because a uniform I/O AF is not meaningful when streaming.'),
        limits=['Vendor per-clock-domain estimate, power model status Preliminary; not a measurement',
                'One global AF applied to every logic and I/O resource; clocks at defaults',
                'Radiant extracted zero routing-resource counts and no clock-tree rows for this design, so '
                'interconnect and clock-tree power appear to be omitted; dynamic power is likely underestimated',
                'Activity comes from the Yosys/nextpnr netlist (historical model, 8 UART requests; step 3.8 '
                'standalone core), not from Radiant\'s LSE netlist (4,792 LUT4 vs 3,449)',
                'No per-model comparison: Radiant scales dynamic power with the average AF only'])
    Path(a.out).write_text(json.dumps(result, indent=2) + '\n')
    u, s = result['uart_workload'], result['streaming_core']
    print(f"UART: {1e6*u['energy_per_prediction_j']:.3f} uJ/prediction ({100*u['static_fraction']:.0f}% static); "
          f"streaming: {1e12*s['energy_per_prediction_j']:.0f}-{1e12*s['energy_per_prediction_upper_j']:.0f} pJ; "
          f"stream settled AF {stream_af:.1f}%")


if __name__ == '__main__':
    main()
