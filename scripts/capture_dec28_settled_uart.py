"""Settled routed activity for the full matched validation UART sequence."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import prepare_dec28_radiant_pair as pair
import capture_timed_activity as timed
from capture_dec28_portable_uart import verify_vectors


def benchmark(ledger, params):
    # Keep the same response checker, input driver and window as the timed capture.
    original = timed.testbench(ledger, 270, params, 104)
    start = original.index("  integer tr [")
    end = original.index("  task automatic send_byte")
    signals = "\n".join(f'  assign observed[{i}] = dut.{e["driver"]};' for i, e in enumerate(ledger))
    categories = sorted({entry["category"] for entry in ledger})
    counters = ["  wire [M-1:0] observed;", "  reg [M-1:0] previous;", signals]
    results = []
    sample = []
    for category in categories:
        mask = sum(1 << i for i, row in enumerate(ledger) if row["category"] == category)
        counters.append(f"  longint unsigned changes_{category} = 0;")
        sample.append(f"        changes_{category} += $countones((previous ^ observed) & {len(ledger)}'h{mask:x});")
        results.append(f'    $display("changes {category} %0d", changes_{category});')
    for i, row in enumerate(ledger):
        if row["category"] == "io":
            counters.append(f"  integer pad_{i} = 0;")
            sample.append(f"        if (previous[{i}] != observed[{i}]) pad_{i}++;")
            results.append(f'    $display("pad {row["names"][0]} %0d", pad_{i});')
    text = original[:start] + "\n".join(counters) + "\n" + original[end:]
    text = text.replace("    for (k=0; k<M; k=k+1) begin tr[k]=0; unk[k]=0; st[k]=0; stunk[k]=0; end", "")
    text = text.replace("wait(nout == n+1);", 'wait(nout == n+1); $display("reply %0d", nout); $fflush();')
    text = text[:text.index('    f = $fopen("counts.txt"')] + "\n".join(results) + """
    if (nout != NREQ) $fatal(1, "Wrong reply count");
    $display("PASS: %0d/%0d settled UART replies bit-exact, samples %0d", nout, NREQ, samples);
    $finish;
  end
  always @(posedge clk) begin
    #(2*HALF-1);
    if (win) begin
      samples++;
""" + "\n".join(sample) + """
      previous = observed;
      if (close_req) begin
        win = 0;
        closed = 1;
      end
    end else if (open_req && !closed) begin
      previous = observed;
      win = 1;
    end
  end
endmodule
"""
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=pair.PAIR)
    parser.add_argument("--routes", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    name = pair.PAIR[args.role]
    source = args.routes.resolve() / name
    out = args.out.resolve() / name
    record = pair.frozen()[1][name]
    params = verify_vectors(pair.ROOT / record["export_path"], record)
    for filename in pair.SOURCES + pair.VECTORS:
        pair.checked(source / filename, record["export_files_sha256"][filename])
    route_dir = source / "implementation.seed1"
    route = json.loads((route_dir / "step53_route_record.json").read_text())
    if route["status"] != "validated_route_passed" or route["run_id"] != name:
        raise ValueError("Unvalidated placement")
    validated = json.loads(pair.checked(route_dir / "validated_result.json", route["validated_result_sha256"]).read_text())
    routed = json.loads(pair.checked(route_dir / "routed_uart.json", validated["files"]["routed_uart.json"]).read_text())
    renamed, _, _, _ = timed.rename_design(routed, pair.checked(route_dir / "routed.sdf", route["sdf_sha256"]).read_text())
    ledger = timed.net_ledger(renamed)
    if ledger != json.loads((source / "net-ledger.json").read_text()):
        raise ValueError("Ledger mismatch")
    out.mkdir(parents=True)
    shutil.copytree(route_dir, out / "implementation.seed1")
    for file in pair.SOURCES + pair.VECTORS + ("cells_sim.v",):
        shutil.copyfile(source / file, out / file)
    pair.save(out / "net-ledger.json", ledger)
    # Verilator uses two-state logic. Make disconnected primitive defaults explicit.
    # The four board pads use only simple input (1) and output (25) modes.
    for cell in renamed["modules"]["top"]["cells"].values():
        connections = cell["connections"]
        if cell["type"] == "ICESTORM_LC":
            for pin in ("I0", "I1", "I2", "I3", "CIN", "CLK", "CEN", "SR"):
                if not connections.get(pin):
                    connections[pin] = ["1" if pin == "CEN" else "0"]
                    cell["port_directions"][pin] = "input"
        elif cell["type"] == "SB_IO":
            mode = int(cell["parameters"]["PIN_TYPE"], 2)
            if mode not in (1, 25):
                raise ValueError("Unsupported pad mode")
            cell["type"] = "simple_input" if mode == 1 else "simple_output"
            cell["parameters"] = {}
            cell["port_directions"]["PACKAGE_PIN"] = "input" if mode == 1 else "output"
        elif cell["type"] != "SB_GB":
            raise ValueError("Unexpected primitive")
    (out / "pads.sv").write_text("""module simple_input(input wire PACKAGE_PIN, output wire D_IN_0);
  assign D_IN_0 = PACKAGE_PIN;
endmodule
module simple_output(output wire PACKAGE_PIN, input wire D_OUT_0);
  assign PACKAGE_PIN = D_OUT_0;
endmodule
""")
    models = (out / "cells_sim.v").read_text()
    primitives = []
    for module in ("SB_GB", "ICESTORM_LC"):
        start = models.index("module " + module + " (")
        body = models[start:models.index("endmodule", start) + len("endmodule")]
        for pin in ("I0", "I1", "I2", "I3", "SR", "CEN"):
            default = 1 if pin == "CEN" else 0
            body = body.replace(f"({pin} === 1'bz) ? 1'b{default} : {pin}", pin)
        if "1'bz" in body:
            raise ValueError("Unexpected high impedance logic")
        primitives.append(body)
    (out / "cells_settled.v").write_text("`timescale 1ps/1ps\n" + "\n".join(primitives) + "\n")
    pair.save(out / "renamed.json", renamed)
    (out / "tb.sv").write_text(benchmark(ledger, params))
    root = Path(sys.prefix) / "lib/python3.12/site-packages/verilator"
    compiler = root / "bin/verilator_bin"
    commands = [
        ["yosys", "-Q", "-q", "-p", "read_json renamed.json; write_verilog -noattr renamed.v"],
        [str(compiler), "--cc", "--main", "--exe", "--timing", "-Wno-fatal", "-Wno-PINMISSING", "--top-module", "tb_timed",
         "--output-split", "15000", "tb.sv", "renamed.v", "pads.sv", "cells_settled.v"],
        ["make", "-C", "obj_dir", "-f", "Vtb_timed.mk", "-j2", "CXXFLAGS=-std=c++20", f"VERILATOR_ROOT={root}"],
        ["obj_dir/Vtb_timed"],
    ]
    pair.save(out / "commands.json", commands)
    for command, stage in zip(commands, ("netlist", "compile", "build", "simulation")):
        print(name, stage, flush=True)
        with (out / f"{stage}.log").open("x") as log:
            subprocess.run(command, cwd=out, stdout=log, stderr=subprocess.STDOUT, check=True,
                           env=dict(os.environ, VERILATOR_ROOT=str(root)))
    summarize(out, name, ledger, route_dir)


def summarize(out, name, ledger, route_dir):
    log = (out / "simulation.log").read_text().splitlines()
    passed, = [line for line in log if line.startswith("PASS: 270/270 settled UART replies bit-exact, samples ")]
    cycles = int(passed.split()[-1])
    changes = {line.split()[1]: int(line.split()[2]) for line in log if line.startswith("changes ")}
    pads = {line.split()[1]: int(line.split()[2]) for line in log if line.startswith("pad ")}
    nets = Counter(entry["category"] for entry in ledger)
    if set(changes) != set(nets) or nets["clock"] != 2 or changes["clock"] != 0:
        raise ValueError("Clock or coverage mismatch")
    if [int(line.split()[1]) for line in log if line.startswith("reply ")] != list(range(1, 271)):
        raise ValueError("Reply count mismatch")
    if (out / "result.json").exists():
        raise FileExistsError("Preserve previous summary")
    pair.save(out / "result.json", dict(
        run_id=name, scope="Settled cycle-boundary changes, zero delay, no glitches",
        samples=cycles, changes=changes, pads=pads, nets=nets, n_images=270, placement_seed=1,
        route_record_sha256=pair.digest(route_dir / "step53_route_record.json"),
        files_sha256={file.name: pair.digest(file) for file in out.iterdir() if file.is_file()}))
    print(name, cycles, changes, pads)


if __name__ == "__main__":
    main()
