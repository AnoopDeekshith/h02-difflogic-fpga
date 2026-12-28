"""Simulate the fixed Step 5.4 placements using the exported nextpnr delays."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess

import numpy as np

import capture_timed_activity as timed
import prepare_dec28_radiant_pair as pair
from capture_dec28_portable_uart import verify_vectors

PINS = ("I0", "I1", "I2", "I3", "CIN", "CLK", "CEN", "SR")
ARCS = tuple((pin, "O") for pin in PINS[:4]) + tuple((pin, "COUT") for pin in ("I1", "I2", "CIN")) + (("CLK", "O"),)


def delay_table(sdf):
    wires, paths = {}, {}
    instance = None
    for line in sdf.splitlines():
        if "(INSTANCE " in line:
            instance = line.split()[1].rstrip(")")
        if "(INTERCONNECT " not in line and "(IOPATH " not in line:
            continue
        match = re.fullmatch(r"\s*\((INTERCONNECT|IOPATH) (\S+) (\S+) \((\d+):\4:\4\) \(\4:\4:\4\)\)", line)
        if not match:
            raise ValueError(f"Unexpected delay {line}")
        kind, source, target, delay = match.groups()
        table = wires if kind == "INTERCONNECT" else paths
        key = (source, target) if table is wires else (instance, source, target)
        if key in table:
            raise ValueError(f"Duplicate delay {key}")
        table[key] = int(delay)
    return wires, paths


def design(top, ledger, sdf):
    wires, paths = delay_table(sdf)
    ids = {entry["driver"].replace(".", "/"): i for i, entry in enumerate(ledger)}
    bits = {entry["bit_id"]: entry["driver"].replace(".", "/") for entry in ledger}
    if len(ids) != len(ledger) or len(bits) != len(ledger):
        raise ValueError("Duplicate net")
    ports = {v["bits"][0]: k for k, v in top["ports"].items()}
    cells, links, pads = [], [], {}
    clocks = [i for i, row in enumerate(ledger) if row["category"] == "clock"]
    if "(TIMESCALE 1ps)" not in sdf or len(clocks) != 2:
        raise ValueError("Expected pad and global clocks")
    for name, cell in top["cells"].items():
        pins = cell["connections"]
        params = cell["parameters"]
        def connection(pin):
            if not pins.get(pin):
                return None
            bit, = pins[pin]
            source = bits[bit]
            return ids[source], wires.pop((source, name + "/" + pin))
        if cell["type"] == "SB_IO":
            port = ports[pins["PACKAGE_PIN"][0]]
            mode = int(params["PIN_TYPE"], 2)
            if mode == 1:
                pads[port] = ids[name + "/D_IN_0"]
            elif mode == 25 and port == "uart_tx_pin":
                net, delay = connection("D_OUT_0")
                links.append((net, -1, -2, delay))
            else:
                raise ValueError("Unsupported pad")
        elif cell["type"] == "SB_GB":
            net, delay = connection("USER_SIGNAL_TO_GLOBAL_BUFFER")
            dest = ids[name + "/GLOBAL_BUFFER_OUTPUT"]
            delay += paths.pop((name, "USER_SIGNAL_TO_GLOBAL_BUFFER", "GLOBAL_BUFFER_OUTPUT"))
            if dest in clocks:
                if delay != 3336:
                    raise ValueError("Unexpected clock path")
            else:
                links.append((net, dest, -1, delay))
        elif cell["type"] == "ICESTORM_LC":
            flags = sum(int(params[key], 2) << i for i, key in enumerate(
                ("DFF_ENABLE", "SET_NORESET", "CIN_CONST", "CIN_SET")))
            if int(params["NEG_CLK"], 2) or pins["LO"]:
                raise ValueError("Unsupported logic cell")
            out = ids.get(name + "/O", -1)
            carry = ids.get(name + "/COUT", -1)
            delays = [paths.pop((name, *arc), 0) for arc in ARCS]
            if flags & 1 and (delays[7] != 1390 or out < 0):
                raise ValueError("Unexpected register output")
            for i, pin in enumerate(PINS):
                edge = connection(pin)
                if edge is not None:
                    net, delay = edge
                    if pin == "CLK":
                        if delay != 927 or net not in clocks or not flags & 1:
                            raise ValueError("Unexpected clock distribution")
                    else:
                        links.append((net, len(cells), i, delay))
            cells.append((int(params["LUT_INIT"], 2), flags, out, carry, *delays))
        else:
            raise ValueError("Unsupported primitive")
    if wires or paths:
        raise ValueError("Unused SDF arcs")
    header = (len(ledger), len(cells), len(links), pads["uart_rx_pin"],
              pads["button_n"], pads["clk"], next(i for i in clocks if i != pads["clk"]))
    return "\n".join(" ".join(map(str, row)) for row in [header, *cells, *links]) + "\n"


def run(name, out, count):
    root = pair.ROOT / "runs/research_dec28/05_hardware"
    source = root / "step54_uart01" / name
    record = pair.frozen()[1][name]
    verify_vectors(pair.ROOT / record["export_path"], record)
    for file in pair.SOURCES + pair.VECTORS:
        pair.checked(source / file, record["export_files_sha256"][file])
    route_dir = source / "implementation.seed1"
    receipt = json.loads((route_dir / "step53_route_record.json").read_text())
    if (receipt["status"] != "validated_route_passed" or receipt["run_id"] != name or
            receipt["placement_seed"] != 1 or not receipt["timing_pass_12mhz"]):
        raise ValueError("Unexpected placement")
    pair.checked(route_dir / "routed_uart.asc", receipt["routed_asc_sha256"])
    validated = json.loads(pair.checked(route_dir / "validated_result.json", receipt["validated_result_sha256"]).read_text())
    original = json.loads(pair.checked(route_dir / "routed_uart.json", validated["files"]["routed_uart.json"]).read_text())
    renamed, sdf, _, _ = timed.rename_design(original, pair.checked(route_dir / "routed.sdf", receipt["sdf_sha256"]).read_text())
    ledger = timed.net_ledger(renamed)
    if ledger != json.loads((source / "net-ledger.json").read_text()):
        raise ValueError("Ledger changed")
    out.mkdir(parents=True)
    pair.save(out / "net-ledger.json", ledger)
    (out / "design.txt").write_text(design(renamed["modules"]["top"], ledger, sdf))
    frames = []
    inputs = np.load(source / "inputs.npy", allow_pickle=False)
    scores = np.load(source / "expected_scores.npy", allow_pickle=False)
    classes = np.load(source / "expected_classes.npy", allow_pickle=False)
    for row, cls, score in zip(np.packbits(inputs, axis=1, bitorder="little"), classes, scores):
        frames.append(" ".join(map(str, [165, 90, *row, 90, 165, cls, *score])))
    (out / "frames.txt").write_text(str(count) + "\n" + "\n".join(frames[:count]) + "\n")
    cpp = Path(__file__).with_name("dec28_sdf_uart.cpp").resolve()
    commands = [["g++", "-O3", "-std=c++17", str(cpp), "-o", "simulate"], ["./simulate"]]
    pair.save(out / "commands.json", commands)
    for command, file in zip(commands, ("compile.log", "sim.log")):
        with (out / file).open("x") as log:
            subprocess.run(command, cwd=out, stdout=log, stderr=subprocess.STDOUT, check=True)
    meta, events = timed.parse_counts(out / "counts.txt", len(ledger))
    if meta["replies"] != count or meta["samples"] != 40710 * count or meta["late_events"]:
        raise ValueError("Window mismatch")
    # Reuse the existing category and parity checks. No separate untimed
    # simulator run takes place here, so omit that field from the summary.
    categories, totals, errors = timed.summarize(ledger, events, events)
    for group in [*categories.values(), totals]:
        group.pop("untimed_events")
        group.pop("timed_unknown_changes")
    clocks = categories.pop("clock")
    if clocks["timed_transitions"] != 4 * meta["samples"] or clocks["settled_changes"]:
        raise ValueError("Clock count mismatch")
    if count == 270:
        reference = root / "step54_settled05" / name
        settled = json.loads((reference / "result.json").read_text())
        pair.board_proxy(reference / "result.json", record, name)
        if (settled["samples"] != meta["samples"] or
                {k: v["settled_changes"] for k, v in categories.items()} !=
                {k: v for k, v in settled["changes"].items() if k != "clock"}):
            raise ValueError("Settled counts differ from Verilator")
    else:
        reference = root / "step54_timed_ref01" / name
        ref_meta, ref_rows = timed.parse_counts(reference / "counts.txt", len(ledger))
        if (ref_meta != meta or any(a["settled"] != b["settled"] or b["unknown_changes"] or
                                    b["settled_unknown"] for a, b in zip(events, ref_rows))):
            raise ValueError("Icarus prefix check failed")
    if errors:
        raise ValueError(errors[:5])
    pair.save(out / "result.json", dict(run_id=name, scope="Two-state SDF-derived sensitivity",
              samples=meta["samples"], window=meta, clock_edges=clocks["timed_transitions"],
              source_sha256={p.name: pair.digest(p) for p in (cpp, Path(__file__))},
              reference_sha256=pair.digest(reference / ("result.json" if count == 270 else "counts.txt")),
              categories=categories, totals=totals, route_sha256=pair.digest(route_dir / "step53_route_record.json"),
              files_sha256={p.name: pair.digest(p) for p in out.iterdir() if p.is_file()}))
    print(name, meta, totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=pair.PAIR)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--count", type=int, choices=(1, 270), required=True)
    args = parser.parse_args()
    name = pair.PAIR[args.role]
    run(name, args.out / name, args.count)
