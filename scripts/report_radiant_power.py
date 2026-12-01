"""Course item B / step 5.x (partial): Radiant static/dynamic power and energy per prediction.

Reads Radiant Power Calculator CSV reports for the routed head-only UART board
(`runs/radiant-power/board_head`, Radiant 2026.1.1 LSE, iCE40UP5K-SG48I,
12 MHz). Each scenario is generated from `board_power_routed.pcf`, saved on
Dec 1 from the ROUTED database (impl_1/board_impl_1.udb), with explicit
frequency and activity factor (AF% = state changes per clock x 100; Radiant
gives a clock 100% and rejects values above 100). Clock-tree rows at 12 MHz /
100% (also reported without them):

* UART board as used: logic and data pads at the measured average AF of the
  routed Yosys/nextpnr board capture (step 4.11 binary, seeds 1-3, glitches
  included, 0.24%); the clock pad (bank-0 clk_c input row) at 100%. One
  request per 3.377375 ms (step 2.10).
* Streaming one image per clock (12 M/s, calculated, not demonstrated):
  logic at the zero-delay mapped standalone-core AF (step 3.8, 42.3%, settled)
  and at 100% as the upper end; clock pad 100%; other pads 0%.

Vendor per-clock-domain estimate (power model status "Preliminary"); not a
measurement. The activity comes from a different netlist (Yosys/nextpnr) than
the one Radiant analyses (LSE). Supersedes two earlier Dec 1 versions built on
`base.pcf`, which came from a pre-placement database (no routing columns, no
clock rows, all pads in bank 0): the first also left the clock pad at the data
AF. Both are kept in git history (c996218, 2d7d8d2).

  python scripts/report_radiant_power.py --out docs/results/radiant-power-estimate.json
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DESIGN = ROOT/'runs/radiant-power/board_head'
UART_SECONDS_PER_PREDICTION = 40528.5/12e6      # step 2.10, first request start to reply stop
STREAM_PREDICTIONS_PER_SECOND = 12e6           # step 2.10, initiation interval 1 at 12 MHz (calculated)
ROUTED_PCF = 'board_power_routed.pcf'   # saved Dec 1 from impl_1/board_impl_1.udb (routed)
UART_AF = 0.24          # step 4.11 binary captures, routed, timed, non-clock
STREAM_AF = 42.3        # step 3.8 mapped core, settled
SCENARIOS = {           # name: (logic AF, data-pad AF, clock tree at 12 MHz)
    'uart_as_used': (UART_AF, UART_AF, True),
    'uart_as_used_excluding_clock_tree': (UART_AF, UART_AF, False),
    'streaming_logic_42': (STREAM_AF, 0, True),
    'streaming_logic_100': (100, 0, True),
}


def write_variant(name, logic_af, data_af, clock_tree):
    out, sec, clock_pad = [], None, 0
    for line in (DESIGN/ROUTED_PCF).read_text().split('\n'):
        if line.startswith('[['):
            sec = line
        if ' = ' in line and not line.startswith('Clock Name') and sec in ('[[Logic]]', '[[Clocks]]', '[[Input Output]]'):
            n, vals = line.split(' = ', 1)
            f = [v.strip() for v in vals.split(',')]
            if sec == '[[Logic]]':
                f[0], f[1] = '12', str(logic_af)
            elif sec == '[[Clocks]]':
                # Only clk_c is the clock tree (100%). The COMBINATORIAL global is a LUT-driven clock-enable
                # net (board.adapter.n27480, 96 CE loads; .par report), so it gets the interface data AF.
                af = '100' if n == 'clk_c' else str(data_af)
                f[0], f[1] = ('12', af) if clock_tree else ('0', '10')
            else:
                is_clock_pad = n == 'clk_c' and f[4] == '1' and f[5] == '0' and f[7] == '0'
                clock_pad += is_clock_pad
                f[2], f[3] = '12', ('100' if is_clock_pad else str(data_af))
            line = f'{n} = ' + ', '.join(f)
        out.append(line)
    if clock_pad != 1:
        raise ValueError('Expected exactly one bank-0 clk_c input row (the clock pad)')
    path = DESIGN/f'routed_{name}.pcf'
    path.write_text('\n'.join(out))
    tcl = DESIGN/f'routed_{name}.tcl'
    tcl.write_text(f'pwc_open_project {path.name}\npwc_calculate\npwc_gen_csvreport routed_{name}.csv\npwc_close_project\n')
    subprocess.run([str(Path.home()/'lscc/radiant/2026.1.1/bin/lin64/radiantc'), tcl.name], cwd=DESIGN,
                   capture_output=True, text=True, timeout=900, check=True)
    return f'routed_{name}'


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
    reports = {k: read_report(write_variant(k, *v)) for k, v in SCENARIOS.items()}
    u, lo, hi = reports['uart_as_used'], reports['streaming_logic_42'], reports['streaming_logic_100']
    for r in reports.values():
        if any(row['af_percent'] > 100 for row in r['logic_rows'] + r['io_rows']):
            raise ValueError('AF above 100% is rejected by Radiant')
    result = dict(
        scope=__doc__.strip().splitlines()[0],
        status='redone from the routed database (Dec 1); earlier base.pcf versions were pre-placement and are superseded',
        design=dict(folder=str(DESIGN.relative_to(ROOT)), device='iCE40UP5K-SG48I', clock_mhz=12,
                    synthesis='Radiant 2026.1.1 LSE: 4,792 LUT4, 903 registers, 16.516 MHz estimate',
                    routed_pcf=ROUTED_PCF, routed_pcf_sha256=digest(DESIGN/ROUTED_PCF),
                    routed_udb_sha256=digest(DESIGN/'impl_1/board_impl_1.udb'), power_model_status='Preliminary'),
        reports=reports,
        uart_workload=dict(
            seconds_per_prediction=UART_SECONDS_PER_PREDICTION,
            energy_per_prediction_j=u['total_w']*UART_SECONDS_PER_PREDICTION,
            dynamic_energy_per_prediction_j=u['dynamic_w']*UART_SECONDS_PER_PREDICTION,
            static_fraction=u['static_w']/u['total_w'],
            io_dynamic_fraction_of_total_mostly_clock_pad=u['io_dynamic_w']/u['total_w'],
            clock_tree_fraction_of_total=u['clocks_dynamic_w']/u['total_w'],
            energy_per_prediction_excluding_clock_tree_j=reports['uart_as_used_excluding_clock_tree']['total_w']*UART_SECONDS_PER_PREDICTION,
            logic_dynamic_fraction_of_total=u['logic_dynamic_w']/u['total_w']),
        streaming=dict(
            predictions_per_second=STREAM_PREDICTIONS_PER_SECOND,
            energy_per_prediction_j=lo['total_w']/STREAM_PREDICTIONS_PER_SECOND,
            energy_per_prediction_at_logic_af_100_j=hi['total_w']/STREAM_PREDICTIONS_PER_SECOND,
            static_fraction=lo['static_w']/lo['total_w']),
        limits=[
            'Vendor per-clock-domain estimate, power model status Preliminary; not a measurement',
            'One AF per logic clock-domain row, applied to all logic and routing elements of that row',
            'Routing elements dominate logic power in this model; one placement; values not calibrated',
            'Clock pad and clk_c clock tree at 100%, Radiant\'s own convention for clocks (its help: clock '
            'signals change once per cycle, default 100%)',
            'Radiant\'s clk_c clock row also carries the fabric-driven reset_pipe[1] global at 100% (a small '
            'overestimate not sized); the COMBINATORIAL global is a clock-enable net, set to the interface data AF',
            'UART AF includes glitches (timed); streaming 42.3% is settled (zero-delay); 100% is the '
            'upper end tested, not a bound (settled x 2.68 glitch ratio would exceed 100%)',
            'Streaming applies the core AF to the whole board netlist, including idle UART logic, and is '
            'a calculated rate (one image per clock), not demonstrated on the board',
            'Streaming keeps the I/O supply static power but sets data pads to 0% activity',
            'Activity comes from the Yosys/nextpnr netlist (historical model, 8 UART requests; step 3.8 '
            'standalone core), not from Radiant\'s LSE netlist; the LSE netlist was not simulated',
            'CSV values are rounded to 1 microwatt',
            'This file has no per-model comparison (see docs/results/energy-pair-v1.json for the seed-1 pair); '
            'Radiant scales dynamic power with one average AF per domain'])
    Path(a.out).write_text(json.dumps(result, indent=2) + '\n')
    s = result['streaming']
    print(f"UART: {u['total_w']*1e3:.3f} mW, {1e6*result['uart_workload']['energy_per_prediction_j']:.2f} uJ/prediction, "
          f"static {100*result['uart_workload']['static_fraction']:.0f}%, logic dynamic "
          f"{100*result['uart_workload']['logic_dynamic_fraction_of_total']:.1f}%; streaming "
          f"{1e12*s['energy_per_prediction_j']:.0f}-{1e12*s['energy_per_prediction_at_logic_af_100_j']:.0f} pJ")


if __name__ == '__main__':
    main()
