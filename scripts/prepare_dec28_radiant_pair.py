"""Dec28 Step 5.4. Prepare matched Radiant builds and calculate UART FPGA estimates."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
EVIDENCE = ROOT / "results/research_dec28/05_hardware"
RADIANT = Path.home() / "lscc/radiant/2026.1.1/bin/lin64/radiantc"
VERSION = "2026.1.1.229.0"
PAIR = {"control": "digits-s1-baseline01", "candidate": "digits-s1-C-l0.3"}
SOURCES = ("dlgn_top.sv", "uart.sv", "dlgn_uart.sv", "board_top.sv")
VECTORS = ("x.hex", "inputs.npy", "exp_scores.hex", "exp_class.hex",
           "expected_scores.npy", "expected_classes.npy", "params.json", "icebreaker_uart.pcf")
BUILD = """prj_create -name board -impl impl_1 -dev iCE40UP5K-SG48I -performance High-Performance_1.2V -synthesis lse
prj_add_source dlgn_top.sv
prj_add_source uart.sv
prj_add_source dlgn_uart.sv
prj_add_source board_top.sv
prj_add_source board.pdc
prj_set_top_module board_top
prj_save
prj_run Synthesis -impl impl_1
prj_run Map -impl impl_1
prj_run PAR -impl impl_1
prj_run Export -impl impl_1
prj_save
prj_close
"""
PDC = """ldc_set_location -site {35} [get_ports clk]
ldc_set_location -site {10} [get_ports button_n]
ldc_set_location -site {6} [get_ports uart_rx_pin]
ldc_set_location -site {9} [get_ports uart_tx_pin]
create_clock -name {clk12} -period 83.333333333333 [get_ports clk]
"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked(path, expected):
    if not path.is_file() or digest(path) != expected:
        raise ValueError(f"Missing or mismatched frozen artifact {path}")
    return path


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def frozen():
    routes = json.loads(checked(EVIDENCE / "step53_place_route_evidence.json",
        "ef2473d7b97a632d3aa3b223d9a7bfc5a95c47bac5e3b26643158cef302ac927").read_text())
    pins = routes["frozen_inputs"]
    checked(ROOT / pins["selection"], pins["selection_sha256"])
    exports = json.loads(checked(EVIDENCE / "step51_export_evidence.json",
                                pins["step51_evidence_sha256"]).read_text())
    mapped = json.loads(checked(EVIDENCE / "step52_mapped_activity_evidence.json",
                               pins["step52_evidence_sha256"]).read_text())
    if any(pins[role] != name for role, name in PAIR.items()):
        raise ValueError("Wrong pair")
    return routes, exports["models"], mapped["results"]["models"]


def core_proxy(model):
    # First drive minus 1 ps through final output check. See capture_mapped_activity.py.
    duration_ps = 271 * 83334 + 41667 + 2
    cycles = duration_ps / 83334
    categories = ("lut", "ff", "carry")
    nets = sum(model["mapped_net_bits_by_driver_category"][key] for key in categories)
    changes = sum(model["mapped_changes_by_driver_category"][key] for key in categories)
    if model["mapped_burst_unknown_changes"] or not model["all_270_mapped_score_class_rows_match"]:
        raise ValueError("Invalid mapped burst")
    return dict(nets=nets, changes=changes, duration_ps=duration_ps, cycles=cycles,
                af_pct=100 * changes / (nets * cycles), assumed_inferences_per_s=12_000_000)


def run(folder, script):
    command = [str(RADIANT), script]
    with (folder / (script + ".log")).open("x") as log:
        subprocess.run(command, cwd=folder, stdout=log, stderr=subprocess.STDOUT,
                       timeout=3600, check=True)
    if VERSION not in (folder / (script + ".log")).read_text():
        raise ValueError("Unexpected Radiant version")


def check_route(prefix):
    par = prefix.with_suffix(".par").read_text()
    twr = prefix.with_suffix(".twr").read_text()
    if ("PAR_SUMMARY::Number of errors = 0" not in par or
            "PAR_SUMMARY::Number of unrouted conns = 0" not in par or
            not re.search(r"From clk12\s+\|\s+Target\s+\|.*12\.000 MHz", twr) or
            re.findall(r"Timing Errors: (\d+) endpoints", twr) != ["0", "0"]):
        raise ValueError(f"Route or timing check failed for {prefix}")
    clocks = [line.strip() for line in par.splitlines() if 'PRIMARY "' in line]
    if not any('"clk_c"' in line and 'site "35 ' in line for line in clocks):
        raise ValueError("Clock pad mismatch")
    if any('clk load = 0,' not in line for line in clocks if '"clk_c"' not in line):
        raise ValueError("Unexpected additional clock domain")
    utilization = re.search(r"^\s*SLICE\s+(\d+)/2640", par, re.MULTILINE)
    if not utilization or not 0 < int(utilization.group(1)) <= 2640:
        raise ValueError("Missing or invalid packed SLICE count")
    return dict(udb_sha256=digest(prefix.with_suffix(".udb")), clocks=clocks,
                packed_slices=int(utilization.group(1)),
                par_sha256=digest(prefix.with_suffix(".par")), twr_sha256=digest(prefix.with_suffix(".twr")))


def build(out, exports):
    sources = {}
    for name in PAIR.values():
        record = exports[name]
        folder = ROOT / record["export_path"]
        sources[name] = [checked(folder / f, record["export_files_sha256"][f])
                         for f in SOURCES + VECTORS]
    out.mkdir(parents=True)
    for name, files in sources.items():
        folder = out / name
        folder.mkdir()
        for source in files:
            shutil.copyfile(source, folder / source.name)
        (folder / "board.pdc").write_text(PDC)
        (folder / "build.tcl").write_text(BUILD)
        run(folder, "build.tcl")
        route = check_route(folder / "impl_1/board_impl_1")
        save(folder / "route.json", dict(run_id=name, route=route, version=VERSION,
              command=[str(RADIANT), "build.tcl"], inputs={p.name: digest(p) for p in files},
              pdc_sha256=digest(folder / "board.pdc"), tcl_sha256=digest(folder / "build.tcl")))


def uart_transitions(frames):
    """Count transitions including start/stop bits. Both pins idle high."""
    changes = 0
    for frame in frames:
        for byte in frame:
            bits = [1, 0] + [(byte >> i) & 1 for i in range(8)] + [1]
            changes += sum(a != b for a, b in zip(bits, bits[1:]))
    return int(changes)


def board_proxy(report, record, name):
    result = json.loads(report.read_text())
    files = result["files_sha256"]
    settled = "samples" in result
    names = ("simulation.log", "tb.sv", "pads.sv", "cells_settled.v", "commands.json") if settled else (
        "counts_timed.txt", "sim_timed.log", "sim_untimed.log", "renamed.sdf", "tb_timed.sv")
    for filename in names + ("net-ledger.json", "renamed.json", "cells_sim.v", "renamed.v"):
        checked(report.parent / filename, files[filename])
    implementation = report.parent / "implementation.seed1"
    route_record = checked(implementation / "step53_route_record.json", result["route_record_sha256"])
    route = json.loads(route_record.read_text())
    if (route["run_id"] != name or route["status"] != "validated_route_passed" or
            route["placement_seed"] != 1 or not route["timing_pass_12mhz"]):
        raise ValueError("Unvalidated Linux placement")
    checked(implementation / "routed_uart.asc", route["routed_asc_sha256"])
    checked(implementation / "validated_result.json", route["validated_result_sha256"])
    for filename, sha in route["input_sha256"].items():
        checked(implementation / filename, sha)
    for filename in SOURCES + VECTORS:
        checked(report.parent / filename, record["export_files_sha256"][filename])
    checked(implementation / "routed.sdf", route["sdf_sha256"])
    validated = json.loads((implementation / "validated_result.json").read_text())
    checked(implementation / "routed_uart.json", validated["files"]["routed_uart.json"])
    checked(implementation / "timing_uart.json", validated["files"]["timing_uart.json"])
    from capture_timed_activity import parse_counts, summarize
    ledger = json.loads((report.parent / "net-ledger.json").read_text())
    if len({row["bit_id"] for row in ledger}) != len(ledger):
        raise ValueError("Duplicate net IDs")
    if settled:
        from collections import Counter
        log = (report.parent / "simulation.log").read_text().splitlines()
        cycles = result["samples"]
        if (f"PASS: 270/270 settled UART replies bit-exact, samples {cycles}" not in log or
                [int(line.split()[1]) for line in log if line.startswith("reply ")] != list(range(1, 271)) or
                result["run_id"] != name or result["placement_seed"] != 1 or result["n_images"] != 270):
            raise ValueError("Unverified settled UART simulation")
        nets = Counter(entry["category"] for entry in ledger)
        changes = {line.split()[1]: int(line.split()[2]) for line in log if line.startswith("changes ")}
        io = {line.split()[1]: int(line.split()[2]) for line in log if line.startswith("pad ")}
        if (nets != result["nets"] or changes != result["changes"] or io != result["pads"] or
                set(changes) != set(nets) or nets["clock"] != 2 or changes["clock"] != 0 or
                cycles < 270 * 40560 or any(not 0 <= n <= nets[k] * cycles for k, n in changes.items())):
            raise ValueError("Settled count mismatch")
        totals = dict(nets=len(ledger) - 2, changes=sum(changes.values()) - changes["clock"])
        return board_factors(report, totals, cycles, io, route_record, route, "zero-delay settled")
    checked(report.parent / "counts_untimed.txt", files["counts_untimed.txt"])
    meta, timed = parse_counts(report.parent / "counts_timed.txt", len(ledger))
    other, untimed = parse_counts(report.parent / "counts_untimed.txt", len(ledger))
    categories, totals, errors = summarize(ledger, timed, untimed)
    if (errors or meta["late_events"] or meta["replies"] != 270 or other["replies"] != 270 or
            meta["samples"] != other["samples"] or meta["samples"] != result["window"]["samples"] or
            categories != result["categories"] or totals != result["totals"]):
        raise ValueError("UART raw counts disagree with capture summary")
    for mode in ("timed", "untimed"):
        if "PASS: 270/270 timed-netlist UART replies bit-exact" not in (
                report.parent / f"sim_{mode}.log").read_text():
            raise ValueError("Missing UART score/class checks")
    cycles = result["window"]["samples"]
    clock = result["categories"]["clock"]
    if (result["status"] != "passed" or result["n_images"] != 270 or
            result["placement_seed"] != 1 or result["run_id"] != name or
            result["clock"]["nominal_hz"] != 12_000_000 or result["clock"]["uart_clks_per_bit"] != 104 or
            clock["nets"] != 2 or clock["timed_transitions"] != 4 * cycles or
            totals["timed_unknown_changes"] or clock["timed_unknown_changes"] or cycles < 270 * 40560):
        raise ValueError(f"Invalid UART capture {report}")
    io = {entry["names"][0]: row["transitions"] for entry, row in zip(ledger, timed)
          if entry["category"] == "io"}
    totals["changes"] = totals["timed_transitions"]
    return board_factors(report, totals, cycles, io, route_record, route, "SDF timed")


def board_factors(report, totals, cycles, io, route_record, route, method):
    import numpy as np
    inputs = np.load(report.parent / "inputs.npy", allow_pickle=False)
    scores = np.load(report.parent / "expected_scores.npy", allow_pickle=False)
    classes = np.load(report.parent / "expected_classes.npy", allow_pickle=False)
    rx = uart_transitions([[0xa5, 0x5a, *row] for row in np.packbits(inputs, axis=1, bitorder="little")])
    tx = uart_transitions([[0x5a, 0xa5, int(c), *row] for c, row in zip(classes, scores)])
    if io != {"uart_rx_pin$SB_IO_IN": rx, "button_n$SB_IO_IN": 0}:
        raise ValueError(f"RX or reset activity differs from expected {io}")
    return dict(method=method, nets=totals["nets"], changes=totals["changes"], cycles=cycles,
                rx_transitions=rx, tx_transitions=tx, rx_and_button_af_pct=100 * rx / (2 * cycles),
                tx_af_pct=100 * tx / cycles,
                af_pct=100 * totals["changes"] / (totals["nets"] * cycles),
                completed_inferences=270, inferences_per_s=270 * 12_000_000 / cycles,
                capture_sha256=digest(report), nextpnr_route_sha256=digest(route_record),
                nextpnr_bitstream_sha256=route["routed_asc_sha256"])


def configure(text, af, board=True, pads_af=None):
    """Edit only frequency and AF. Preserve routed resource and load columns."""
    required = ("SoftwareMode: Calculation", "PartName: iCE40UP5K-SG48I",
                "Performance: High-Performance_1.2V", "ProcessType: Typical",
                "AmbientTemperature: 25", "Vcc = 1.2000, 1.00", "Vccio 3.3 = 3.3000, 1.00",
                "thetaBoard: Medium Board", "thetaHeatSink: No Heat Sink", "Airflow: 200 LFM")
    if not 0 <= af <= 100 or not all(item in text.splitlines() for item in required):
        raise ValueError("Unexpected PCF settings")
    rows = {"Logic": [], "Clocks": [], "Input Output": []}
    section = ""
    lines = []
    for line in text.splitlines():
        if line.startswith("[["):
            section = line[2:-2]
        if section in rows and " = " in line and not line.startswith("Clock Name"):
            name, values = line.split(" = ", 1)
            fields = [value.strip() for value in values.split(",")]
            index = 2 if section == "Input Output" else 0
            if name not in ("clk_c", "COMBINATORIAL"):
                raise ValueError(f"Unexpected domain {name}")
            if section == "Logic" and len(fields) < 26:
                raise ValueError("Missing routing columns")
            if section == "Input Output":
                rows[section].append((name, *fields[4:6], fields[7]))
            else:
                rows[section].append(name)
            factor = 100 if section != "Logic" and name == "clk_c" else af
            if pads_af and section == "Input Output" and name == "COMBINATORIAL":
                factor = pads_af["tx_af_pct" if fields[5] == "1" else "rx_and_button_af_pct"]
            fields[index:index+2] = ["12", f"{factor:.8f}"]
            line = name + " = " + ", ".join(fields)
        lines.append(line)
    pads = [("clk_c", "1", "0", "0"), ("COMBINATORIAL", "0", "1", "1")]
    if board:
        pads.append(("COMBINATORIAL", "2", "0", "1"))
    if (sorted(rows["Input Output"]) != sorted(pads) or
            sorted(rows["Logic"]) != ["COMBINATORIAL", "clk_c"] or
            rows["Clocks"].count("clk_c") != 1 or (board and "COMBINATORIAL" not in rows["Clocks"])):
        raise ValueError(f"Unexpected domain or pad rows {rows}")
    return "\n".join(lines) + "\n"


def read_power(path, af, pads_af=None):
    text = path.read_text()
    for token in (VERSION, "Power Model Status: Preliminary", "Part Name: iCE40UP5K-SG48I",
                  "Ambient Temperature: 25 C",
                  "Process Type: Typical", "Vcc,1.2000,1.00", "Vccio 3.3,3.3000,1.00"):
        if token not in text:
            raise ValueError(f"Missing report setting {token}")
    sections = {}
    for row in csv.reader(text.splitlines()):
        if not row:
            continue
        if row[0].startswith(("[", "===")):
            section = row[0].strip("[]= ")
            sections[section] = []
        elif row[0] in ("clk_c", "COMBINATORIAL", "Total Power") or row[0].startswith("0."):
            sections[section].append(row)
    if not all(sections[key] for key in ("Logic", "Clocks", "Input Output")):
        raise ValueError("Missing domain activity report")
    if pads_af and [len(sections[key]) for key in ("Logic", "Clocks", "Input Output")] != [2, 2, 3]:
        raise ValueError("Incomplete board domain report")
    for section in ("Logic", "Clocks", "Input Output"):
        index = 3 if section == "Input Output" else 1
        for row in sections[section]:
            expected = 100 if row[0] == "clk_c" and section != "Logic" else af
            if pads_af and section == "Input Output" and row[0] == "COMBINATORIAL":
                expected = pads_af["tx_af_pct" if row[6] == "1" else "rx_and_button_af_pct"]
            if float(row[index]) != 12 or not math.isclose(float(row[index+1]), expected, abs_tol=0.0001):
                raise ValueError(f"Report activity mismatch {row}")
    static, dynamic, total = map(float, sections["Power by Power Supply"][0][1:4])
    if not all(math.isfinite(value) and value >= 0 for value in (static, dynamic, total)):
        raise ValueError("Invalid supply totals")
    if abs(total - static - dynamic) > 0.0000015:
        raise ValueError("Inconsistent power totals")
    return dict(static_w=static, dynamic_w=dynamic, total_w=total,
                logic_including_routing_dynamic_w=float(sections["Total Logic Block"][0][0]),
                clocks_dynamic_w=float(sections["Total Clocks"][0][0]),
                io_dynamic_w=float(sections["Total I/O"][0][0]))


def calculate(out, builds, captures, exports):
    inputs = {}
    for name in PAIR.values():
        folder = builds / name
        route = check_route(folder / "impl_1/board_impl_1")
        if route != json.loads((folder / "route.json").read_text())["route"]:
            raise ValueError("Route changed")
        for filename in SOURCES:
            checked(folder / filename, exports[name]["export_files_sha256"][filename])
        report = captures / name / "result.json"
        activity = board_proxy(report, exports[name], name)
        if (folder / "board.pdc").read_text() != PDC or (folder / "build.tcl").read_text() != BUILD:
            raise ValueError("Build settings changed")
        base = folder / "routed.pcf"
        receipt = json.loads((folder / "pcf_source.json").read_text())
        if (receipt["udb_sha256"] != route["udb_sha256"] or receipt["design"] != name or
                receipt["pcf_sha256"] != digest(base)):
            raise ValueError("PCF provenance mismatch")
        text = configure(base.read_text(), activity["af_pct"], pads_af=activity)
        logic = text.split("[[Logic]]", 1)[1].split("[[Clocks]]", 1)[0]
        rows = [line.split(" = ")[1].split(", ") for line in logic.splitlines()
                if line.startswith(("clk_c = ", "COMBINATORIAL = "))]
        if sum(int(row[2]) for row in rows) < 1000 or not any(
                int(value) for row in rows for value in row[5:]):
            raise ValueError("Missing routed board logic or interconnect")
        inputs[name] = (route, activity, digest(base), text)
    if len({(data[1]["method"], data[1]["cycles"], data[1]["rx_transitions"])
            for data in inputs.values()}) != 1:
        raise ValueError("UART windows differ")
    out.mkdir(parents=True)
    results = {}
    for name, (route, activity, base_hash, text) in inputs.items():
        folder = out / name
        folder.mkdir()
        (folder / "uart.pcf").write_text(text)
        (folder / "power.tcl").write_text("pwc_open_project uart.pcf\npwc_calculate\n"
                                         "pwc_gen_csvreport uart.csv\npwc_close_project\n")
        run(folder, "power.tcl")
        power = read_power(folder / "uart.csv", activity["af_pct"], pads_af=activity)
        energy = {key.replace("_w", "_j_per_inference"): watts / activity["inferences_per_s"]
                  for key, watts in power.items()}
        results[name] = dict(run_id=name, route=route, activity=activity,
             scope="FPGA board top, UART activity proxy, preliminary vendor model", power=power,
             energy=energy, base_pcf_sha256=base_hash, command=[str(RADIANT), "power.tcl"],
             files={p.name: digest(p) for p in folder.iterdir() if p.is_file()})
        save(folder / "estimate.json", results[name])
    control, candidate = (results[name] for name in PAIR.values())
    change = {}
    for group in ("power", "energy"):
        change[group] = {key: 100 * (candidate[group][key] / value - 1) if value else None
                         for key, value in control[group].items()}
    save(out / "pair_summary.json", dict(models=results, candidate_vs_control_pct=change))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("inspect", "build", "calculate"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--builds", type=Path)
    parser.add_argument("--captures", type=Path)
    args = parser.parse_args()
    _, exports, mapped = frozen()
    if args.stage == "inspect":
        for name in PAIR.values():
            folder = ROOT / exports[name]["export_path"]
            print(name, json.dumps(core_proxy(mapped[name])))
            print(folder, "present" if folder.is_dir() else "missing")
        return
    if not args.out or args.out.exists():
        parser.error("Use a fresh --out directory")
    if args.stage == "build":
        build(args.out, exports)
    else:
        if not args.builds or not args.captures:
            parser.error("Provide --builds and --captures")
        calculate(args.out, args.builds, args.captures, exports)


if __name__ == "__main__":
    main()
