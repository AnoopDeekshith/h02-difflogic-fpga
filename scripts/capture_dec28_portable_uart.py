"""Step 5.4 UART activity from hash-checked portable Step 5.1 exports."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np

import prepare_dec28_radiant_pair as pair
import capture_timed_activity as timed
import place_route_frozen_digits_pair as placement


def verify_vectors(source, record):
    files = record["export_files_sha256"]
    for name, sha in files.items():
        if name != "simv":
            pair.checked(source / name, sha)
    params = json.loads((source / "params.json").read_text())
    inputs, scores, classes, labels = [
        np.load(source / name, allow_pickle=False)
        for name in ("inputs.npy", "expected_scores.npy", "expected_classes.npy", "labels.npy")
    ]
    if (inputs.shape != (270, 192) or not np.isin(inputs, [0, 1]).all() or
            scores.shape != (270, 10) or classes.shape != (270,) or labels.shape != (270,) or
            not np.array_equal(classes, scores.argmax(axis=1)) or
            int((classes == labels).sum()) != record["correct"] or
            params["hardware_clks_per_bit"] != 104):
        raise ValueError("Unexpected frozen validation arrays")
    for filename, values in (
        ("x.hex", [sum(int(bit) << j for j, bit in enumerate(row)) for row in inputs]),
        ("exp_scores.hex", [sum(int(score) << (7*j) for j, score in enumerate(row)) for row in scores]),
        ("exp_class.hex", classes),
    ):
        if [int(line, 16) for line in (source / filename).read_text().splitlines()] != list(values):
            raise ValueError(f"Reference vector mismatch in {filename}")
    return params


def capture(out, name, record):
    source = pair.ROOT / record["export_path"]
    params = verify_vectors(source, record)
    out.mkdir(parents=True)
    for file in pair.SOURCES + pair.VECTORS:
        shutil.copyfile(source / file, out / file)
    synthesis = placement.synthesize(out, name)
    route = placement.route_seed(out, name, 1)
    if route["status"] != "validated_route_passed":
        raise ValueError(f"New placement failed for {name}")
    implementation = out / "implementation.seed1"
    routed = json.loads((implementation / "routed_uart.json").read_text())
    renamed, sdf, _, _ = timed.rename_design(routed, (implementation / "routed.sdf").read_text())
    pair.save(out / "renamed.json", renamed)
    (out / "renamed.sdf").write_text(sdf)
    entries = timed.net_ledger(renamed)
    pair.save(out / "net-ledger.json", entries)
    bench = timed.testbench(entries, 270, params, 104)
    # Progress only, with no change to the stimulus, clock or sampling window.
    marker = "wait(nout == n+1);"
    if bench.count(marker) != 1:
        raise ValueError("Unexpected UART testbench")
    bench = bench.replace(marker, marker + ' $display("reply %0d", nout); $fflush();')
    (out / "tb_timed.sv").write_text(bench)
    datdir = Path(subprocess.check_output(["yosys-config", "--datdir"], text=True).strip())
    shutil.copyfile(datdir / "ice40/cells_sim.v", out / "cells_sim.v")
    commands = [["yosys", "-Q", "-q", "-p", "read_json renamed.json; write_verilog -noattr renamed.v"]]
    timed._run(commands[0], out, "write.log", 600)
    simulate(out, name, synthesis, entries, commands)


def simulate(out, name, synthesis, entries, commands):
    implementation = out / "implementation.seed1"
    counts = {}
    for mode, flags in (("timed", ["-gspecify", "-ginterconnect", "-DTIMING", "-DSDF"]), ("untimed", [])):
        sim = f"simv_{mode}"
        build = ["iverilog", "-g2012", *flags, "-o", sim, "tb_timed.sv", "renamed.v", "cells_sim.v"]
        run = ["vvp", "-n", sim]
        commands.extend([build, run])
        pair.save(out / "simulation_commands.json", commands)
        timed._run(build, out, f"build_{mode}.log", 1800)
        print(f"{name} starting {mode} simulation", flush=True)
        with (out / f"sim_{mode}.log").open("x") as log:
            subprocess.run(run, cwd=out, stdout=log, stderr=subprocess.STDOUT, timeout=36000, check=True)
        text = (out / f"sim_{mode}.log").read_text()
        if "PASS: 270/270 timed-netlist UART replies bit-exact" not in text:
            raise ValueError("UART score/class check failed")
        if any("SDF" in line and "TIMINGCHECK not supported" not in line for line in text.splitlines()):
            raise ValueError("Unexpected SDF diagnostic")
        (out / "counts.txt").rename(out / f"counts_{mode}.txt")
        counts[mode] = timed.parse_counts(out / f"counts_{mode}.txt", len(entries))
    meta, events = counts["timed"]
    other, zero_delay = counts["untimed"]
    categories, totals, errors = timed.summarize(entries, events, zero_delay)
    if (errors or meta["late_events"] or meta["samples"] != other["samples"] or
            meta["replies"] != 270 or other["replies"] != 270 or
            any(row["unknown_changes"] or row["settled_unknown"] for row in events + zero_delay)):
        raise ValueError("Activity consistency check failed")
    pair.save(out / "result.json", dict(
        status="passed", run_id=name, n_images=270, placement_seed=1,
        scope="Fresh Linux nextpnr placement; checked against frozen Step 5.1 vectors",
        implementation=str(implementation), synthesis=synthesis,
        route_record_sha256=pair.digest(implementation / "step53_route_record.json"),
        clock=dict(nominal_hz=12_000_000, uart_clks_per_bit=104),
        window=meta, categories=categories, totals=totals,
        files_sha256={file.name: pair.digest(file) for file in out.iterdir()
                      if file.is_file() and not file.name.startswith("simv")}))
    print(name, meta, totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=pair.PAIR)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--resume-route", type=Path)
    args = parser.parse_args()
    name = pair.PAIR[args.role]
    out = args.out.resolve() / name
    record = pair.frozen()[1][name]
    if not args.resume_route:
        capture(out, name, record)
        return
    original = args.resume_route.resolve() / name
    params = verify_vectors(pair.ROOT / record["export_path"], record)
    for filename in pair.SOURCES + pair.VECTORS:
        pair.checked(original / filename, record["export_files_sha256"][filename])
    route_dir = original / "implementation.seed1"
    route = json.loads((route_dir / "step53_route_record.json").read_text())
    if route["status"] != "validated_route_passed" or route["run_id"] != name:
        raise ValueError("Invalid resume route")
    pair.checked(route_dir / "routed.sdf", route["sdf_sha256"])
    pair.checked(route_dir / "routed_uart.asc", route["routed_asc_sha256"])
    for filename, sha in route["input_sha256"].items():
        pair.checked(route_dir / filename, sha)
    manifest = json.loads((route_dir / "synth_manifest.json").read_text())
    for filename in pair.SOURCES:
        pair.checked(original / filename, manifest["files"][filename])
    out.mkdir(parents=True)
    shutil.copytree(route_dir, out / "implementation.seed1")
    for filename in pair.SOURCES + pair.VECTORS + ("cells_sim.v", "synth_manifest.json",
                                                    "synth_uart.json", "synth_uart_stat.txt"):
        shutil.copyfile(original / filename, out / filename)
    routed = json.loads((route_dir / "routed_uart.json").read_text())
    renamed, sdf, _, _ = timed.rename_design(routed, (route_dir / "routed.sdf").read_text())
    pair.save(out / "renamed.json", renamed)
    (out / "renamed.sdf").write_text(sdf)
    entries = timed.net_ledger(renamed)
    pair.save(out / "net-ledger.json", entries)
    bench = timed.testbench(entries, 270, params, 104)
    marker = "wait(nout == n+1);"
    if bench.count(marker) != 1:
        raise ValueError("Unexpected UART testbench")
    (out / "tb_timed.sv").write_text(bench.replace(marker, marker + ' $display("reply %0d", nout); $fflush();'))
    commands = [["yosys", "-Q", "-q", "-p", "read_json renamed.json; write_verilog -noattr renamed.v"]]
    timed._run(commands[0], out, "write.log", 600)
    simulate(out, name, dict(resumed_from=str(original), manifest=manifest), entries, commands)


if __name__ == "__main__":
    main()
