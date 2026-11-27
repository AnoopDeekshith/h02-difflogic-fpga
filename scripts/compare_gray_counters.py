"""Step 4.11 (second part): binary vs Gray-coded UART counters on the routed board.

Read-only analysis of step 3.9-style SDF-timed captures (scripts/
capture_timed_activity.py) of two exports that differ only in counter encoding,
each routed with several nextpnr placement seeds on the same machine.

Every observed net bit is grouped by what physically drives it, not by name:
clock, I/O, global buffer, DLGN core, and for the UART interface the packed
logic-cell output kind (flip-flop output when DFF_ENABLE=1, LUT output
otherwise, or carry output). The lockstep test (tests/test_gray_counters.py)
shows that all non-counter state is identical in both designs, so interface
flip-flop differences come from the counter registers themselves.

Transition counts are not energy (no capacitance weighting). Single nextpnr
delay corner; Icarus inertial delays; 8 requests in saved order at 12 MHz.

  python scripts/compare_gray_counters.py \\
      --binary runs/step4.11-gray/captures-uart_comb_head_binary/timed-activity.* \\
      --gray runs/step4.11-gray/captures-uart_comb_head_gray/timed-activity.* \\
      --out docs/results/step-4.11-gray-counters.json
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from rank_board_activity import block as name_block  # noqa: E402

GROUPS = ('clock', 'global_buffer', 'io', 'core', 'interface_ff', 'interface_lut',
          'interface_carry')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def driver_group(entry, cells):
    if entry['category'] in ('clock', 'global_buffer', 'io', 'core'):
        return entry['category']
    cell, pin = entry['driver'].split('.')
    if entry['cell_type'] != 'ICESTORM_LC':
        raise ValueError(f'Unexpected interface driver {entry["driver"]} ({entry["cell_type"]})')
    if pin == 'COUT':
        return 'interface_carry'
    if pin != 'O':
        raise ValueError(f'Unexpected logic-cell output {entry["driver"]}')
    dff = cells[cell]['parameters'].get('DFF_ENABLE', '0')
    return 'interface_ff' if int(str(dff), 2) else 'interface_lut'


def analyse(capture):
    capture = Path(capture)
    result = json.loads((capture/'result.json').read_text())
    if result.get('status') != 'passed':
        raise ValueError(f'{capture} is not a passed capture')
    ledger = json.loads((capture/'net-ledger.json').read_text())
    cells = json.loads((capture/'renamed.json').read_text())['modules']['top']['cells']
    lines = (capture/'counts_timed.txt').read_text().splitlines()
    rows = [list(map(int, ln.split())) for ln in lines[1:]]
    if len(rows) != len(ledger) or [r[0] for r in rows] != list(range(len(ledger))):
        raise ValueError(f'{capture}: counts do not match the ledger')
    if any(r[2] or r[4] for r in rows):
        raise ValueError(f'{capture}: unknown (X/Z) transitions present')
    groups = {g: dict(nets=0, timed=0, settled=0) for g in GROUPS}
    by_name = {}
    clock_global = 0
    for entry, row in zip(ledger, rows):
        g = driver_group(entry, cells)
        groups[g]['nets'] += 1
        groups[g]['timed'] += row[1]
        groups[g]['settled'] += row[3]
        if entry['category'] == 'clock' and entry['driver'].endswith('GLOBAL_BUFFER_OUTPUT'):
            clock_global += row[1]
        if g.startswith('interface'):
            b = name_block(entry)
            slot = by_name.setdefault(b, dict(nets=0, timed=0, settled=0))
            slot['nets'] += 1
            slot['timed'] += row[1]
            slot['settled'] += row[3]
    total = sum(v['timed'] for v in groups.values())
    interface = {k: sum(groups[g][k] for g in GROUPS if g.startswith('interface'))
                 for k in ('nets', 'timed', 'settled')}
    log = (capture/'pnr.log').read_text()
    lcs = re.findall(r'ICESTORM_LC:\s+(\d+)/\s*(\d+)', log)
    return dict(
        capture=_rel(capture), counter_encoding=result['counter_encoding'],
        placement_seed=result['placement_seed'], fmax_mhz=result['reroute_fmax_mhz'],
        packed_logic_cells=int(lcs[-1][0]), n_images=result['n_images'],
        samples=result['window']['samples'],
        board_timed_clock_once=total - clock_global,
        board_timed_without_clock=total - groups['clock']['timed'],
        interface=interface, groups=groups,
        name_blocks=dict(sorted(by_name.items(), key=lambda kv: -kv[1]['timed'])),
        files_sha256={n: digest(capture/n) for n in
                      ('result.json', 'net-ledger.json', 'counts_timed.txt', 'renamed.json', 'pnr.log')})


def _rel(path):
    path = Path(path).resolve()
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def spread(values):
    return dict(mean=statistics.mean(values), min=min(values), max=max(values),
                values=values)


def compare(binary, gray):
    runs = dict(binary=[analyse(c) for c in binary], gray=[analyse(c) for c in gray])
    for enc, rs in runs.items():
        if any(r['counter_encoding'] != enc for r in rs):
            raise ValueError(f'A {enc} capture has the wrong counter encoding')
        if len({r['placement_seed'] for r in rs}) != len(rs):
            raise ValueError(f'Repeated placement seed in {enc} captures')
        if len({(r['n_images'], r['samples']) for r in rs}) != 1:
            raise ValueError(f'{enc} captures use different workloads/windows')
        if len({r['groups']['interface_ff']['settled'] for r in rs}) != 1:
            raise ValueError(f'{enc} register settled toggles differ across seeds')
    if runs['binary'][0]['samples'] != runs['gray'][0]['samples']:
        raise ValueError('Binary and Gray windows differ')
    if {r['placement_seed'] for r in runs['binary']} != {r['placement_seed'] for r in runs['gray']}:
        raise ValueError('Binary and Gray use different placement seeds')
    metrics = {
        'board_timed_clock_once': lambda r: r['board_timed_clock_once'],
        'board_timed_without_clock': lambda r: r['board_timed_without_clock'],
        'interface_timed': lambda r: r['interface']['timed'],
        'interface_ff_timed': lambda r: r['groups']['interface_ff']['timed'],
        'interface_ff_settled': lambda r: r['groups']['interface_ff']['settled'],
        'interface_lut_timed': lambda r: r['groups']['interface_lut']['timed'],
        'interface_carry_timed': lambda r: r['groups']['interface_carry']['timed'],
        'core_timed': lambda r: r['groups']['core']['timed'],
        'fmax_mhz': lambda r: r['fmax_mhz'],
        'packed_logic_cells': lambda r: r['packed_logic_cells'],
    }
    summary = {}
    for name, f in metrics.items():
        b, g = spread([f(r) for r in runs['binary']]), spread([f(r) for r in runs['gray']])
        separated = g['max'] < b['min'] or g['min'] > b['max']
        summary[name] = dict(binary=b, gray=g, gray_minus_binary_mean=g['mean'] - b['mean'],
                             relative_change=(g['mean'] - b['mean'])/b['mean'] if b['mean'] else None,
                             seed_ranges_separated=separated)
    return dict(
        scope=__doc__.strip().splitlines()[0],
        seeds=sorted(r['placement_seed'] for r in runs['binary']),
        workload=dict(n_images=runs['binary'][0]['n_images'], samples=runs['binary'][0]['samples']),
        rule='A difference is claimed only when the seed ranges do not overlap.',
        summary=summary, runs=runs)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--binary', nargs='+', required=True)
    ap.add_argument('--gray', nargs='+', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    result = compare(a.binary, a.gray)
    Path(a.out).write_text(json.dumps(result, indent=2)+'\n')
    for name, s in result['summary'].items():
        rel = s['relative_change']
        print(f"{name:28s} binary {s['binary']['mean']:12.2f} [{s['binary']['min']}-{s['binary']['max']}]  "
              f"gray {s['gray']['mean']:12.2f} [{s['gray']['min']}-{s['gray']['max']}]  "
              f"change {100*rel:+7.2f}%  {'SEPARATED' if s['seed_ranges_separated'] else 'overlap'}")


if __name__ == '__main__':
    main()
