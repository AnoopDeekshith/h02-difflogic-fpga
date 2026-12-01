"""Course item B / step 5.x (partial): Radiant static/dynamic power and energy per prediction.

Reads Radiant Power Calculator CSV reports for the routed head-only UART board
(`runs/radiant-power/board_head`, Radiant 2026.1.1 LSE, iCE40UP5K-SG48I,
12 MHz). Each scenario is a copy of the Calculation-mode project `base.pcf`
with explicit frequency and activity factor (AF% = state changes per clock
x 100; Radiant's convention gives a clock 100% and rejects values above 100):

* UART board as used: logic and data pads at the measured average AF of the
  routed Yosys/nextpnr board capture (step 4.11 binary, seeds 1-3, glitches
  included, 0.24%); the clock input pad at 100%. One request per 3.377375 ms
  (step 2.10). Which structurally identical input row is the clock pad was
  checked both ways: identical results.
* Streaming one image per clock (12 M/s, calculated, not demonstrated):
  logic at the zero-delay mapped standalone-core AF (step 3.8, 42.3%, settled)
  and at 100% as the upper end; clock pad 100%; other pads 0%.

Vendor per-clock-domain estimate (power model status "Preliminary"); not a
measurement. The activity comes from a different netlist (Yosys/nextpnr) than
the one Radiant analyses (LSE). Supersedes the Dec 1 first version, which left
the clock pad at the data AF (independent review, blocking).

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
STREAM_PREDICTIONS_PER_SECOND = 12e6           # step 2.10, initiation interval 1 at 12 MHz (calculated)
SCENARIOS = {
    'uart_as_used': 'v_uart_clk100_r2',
    'uart_clock_row_check': 'v_uart_clk100_r4',
    'streaming_logic_42': 'v_stream_clk100',
    'streaming_logic_100': 'v_stream100_clk100',
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def section_rows(path):
    sections, current = {}, None
    for line in Path(path).read_text().splitlines():
        s = line.strip()
        if (s.startswith('[') and s.endswith(']')) or s.startswith('==='):
            current = s.strip('[]= ')
            sections[current] = []
        elif current and s:
            sections[current].append(next(csv.reader([s])))
    return sections


def read_report(name):
    sec = section_rows(DESIGN/f'{name}.csv')
    total = next(r for r in sec['Power by Power Supply'] if r[0] == 'Total Power')
    def rows(key):
        return [dict(clock=r[0], freq_mhz=float(r[1] if key == 'Logic' else r[3]),
                     af_percent=float(r[2] if key == 'Logic' else r[4]), dynamic_w=float(r[-1]))
                for r in sec[key] if r and r[0] != 'Clock Name']
    return dict(pcf=f'{name}.pcf', pcf_sha256=digest(DESIGN/f'{name}.pcf'),
                static_w=float(total[1]), dynamic_w=float(total[2]), total_w=float(total[3]),
                logic_dynamic_w=float(sec['Total Logic Block'][-1][0]),
                io_dynamic_w=float(sec['Total I/O'][-1][0]),
                clocks_dynamic_w=float(sec['Total Clocks'][-1][0]),
                logic_rows=rows('Logic'), io_rows=rows('Input Output'))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    reports = {k: read_report(v) for k, v in SCENARIOS.items()}
    if reports['uart_as_used']['total_w'] != reports['uart_clock_row_check']['total_w']:
        raise ValueError('Clock-pad row choice changes the result; identify the clock pad explicitly')
    u, lo, hi = reports['uart_as_used'], reports['streaming_logic_42'], reports['streaming_logic_100']
    for r in reports.values():
        if any(row['af_percent'] > 100 for row in r['logic_rows'] + r['io_rows']):
            raise ValueError('AF above 100% is rejected by Radiant')
    result = dict(
        scope=__doc__.strip().splitlines()[0],
        status='revised after independent review (clock pad now at 100%)',
        design=dict(folder=str(DESIGN.relative_to(ROOT)), device='iCE40UP5K-SG48I', clock_mhz=12,
                    synthesis='Radiant 2026.1.1 LSE: 4,792 LUT4, 903 registers, 16.516 MHz estimate',
                    base_pcf_sha256=digest(DESIGN/'base.pcf'), power_model_status='Preliminary'),
        reports=reports,
        uart_workload=dict(
            seconds_per_prediction=UART_SECONDS_PER_PREDICTION,
            energy_per_prediction_j=u['total_w']*UART_SECONDS_PER_PREDICTION,
            dynamic_energy_per_prediction_j=u['dynamic_w']*UART_SECONDS_PER_PREDICTION,
            static_fraction=u['static_w']/u['total_w'],
            io_dynamic_fraction_of_total_mostly_clock_pad=u['io_dynamic_w']/u['total_w'],
            logic_dynamic_fraction_of_total=u['logic_dynamic_w']/u['total_w']),
        streaming=dict(
            predictions_per_second=STREAM_PREDICTIONS_PER_SECOND,
            energy_per_prediction_j=lo['total_w']/STREAM_PREDICTIONS_PER_SECOND,
            energy_per_prediction_at_logic_af_100_j=hi['total_w']/STREAM_PREDICTIONS_PER_SECOND,
            static_fraction=lo['static_w']/lo['total_w']),
        limits=[
            'Vendor per-clock-domain estimate, power model status Preliminary; not a measurement',
            'One AF per logic clock-domain row; Radiant extracted zero routing-resource counts and no '
            'clock-tree rows for this design, so interconnect and internal clock-tree power appear to be '
            'omitted (dynamic power likely underestimated)',
            'Clock input pad at 100% (Radiant convention for clocks); a clock changes twice per cycle, so '
            'by the changes-per-clock definition it would be 200%, which Radiant rejects: the clock-pad '
            'figure is a lower end',
            'UART AF includes glitches (timed); streaming 42.3% is settled (zero-delay); 100% is the '
            'upper end tested, not a bound (settled x 2.68 glitch ratio would exceed 100%)',
            'Streaming applies the core AF to the whole board netlist, including idle UART logic, and is '
            'a calculated rate (one image per clock), not demonstrated on the board',
            'Streaming keeps the I/O supply static power but sets data pads to 0% activity',
            'Activity comes from the Yosys/nextpnr netlist (historical model, 8 UART requests; step 3.8 '
            'standalone core), not from Radiant\'s LSE netlist; the LSE netlist was not simulated',
            'CSV values are rounded to 1 microwatt',
            'No per-model comparison: Radiant scales dynamic power with the average AF only'])
    Path(a.out).write_text(json.dumps(result, indent=2) + '\n')
    s = result['streaming']
    print(f"UART: {u['total_w']*1e3:.3f} mW, {1e6*result['uart_workload']['energy_per_prediction_j']:.2f} uJ/prediction, "
          f"static {100*result['uart_workload']['static_fraction']:.0f}%, logic dynamic "
          f"{100*result['uart_workload']['logic_dynamic_fraction_of_total']:.1f}%; streaming "
          f"{1e12*s['energy_per_prediction_j']:.0f}-{1e12*s['energy_per_prediction_at_logic_af_100_j']:.0f} pJ")


if __name__ == '__main__':
    main()
