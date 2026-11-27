"""Step 4.11: Gray-coded UART counters must not change board behaviour.

Lockstep simulation compares the binary and Gray boards every clock (TX pin,
decoded counters, all other state); a planted counter bug must be caught.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.uart_export import export_uart, UART_SOURCES  # noqa: E402
from test_uart import make_net  # noqa: E402

LOCKSTEP_FILES = ("uart.sv", "dlgn_uart.sv", "uart_gray.sv", "dlgn_uart_gray.sv",
                  "tb_gray_lockstep.sv")


def need_icarus():
    if not shutil.which("iverilog"):
        pytest.skip("Icarus required for Gray-counter regression")


def inputs():
    x = np.random.default_rng(18).integers(2, size=(4, 13)).astype(bool)
    x[0] = False
    x[1] = True
    return x


def lockstep(folder, mutate=None):
    export_uart(make_net(), inputs(), folder)  # binary export provides x.hex/dlgn_top.sv
    for name in LOCKSTEP_FILES:
        shutil.copyfile(ROOT/"rtl"/name, folder/name)
    if mutate:
        path = folder/"uart_gray.sv"
        text = path.read_text()
        assert text.count(mutate[0]) == 2
        path.write_text(text.replace(mutate[0], mutate[1]))
    subprocess.run(["iverilog", "-g2012", "-o", "lockstep", "tb_gray_lockstep.sv", "dlgn_top.sv"],
                   cwd=folder, check=True, capture_output=True, text=True, timeout=120)
    return subprocess.run(["vvp", "lockstep"], cwd=folder, capture_output=True, text=True,
                          timeout=300)


def test_gray_export_files_and_binary_default_unchanged(tmp_path):
    binary, gray = tmp_path/"binary", tmp_path/"gray"
    export_uart(make_net(), inputs(), binary)
    export_uart(make_net(), inputs(), gray, counter_encoding="gray")
    for name, source in UART_SOURCES["gray"].items():
        assert (gray/name).read_bytes() == (ROOT/"rtl"/source).read_bytes()
    for name in UART_SOURCES["binary"]:
        assert (binary/name).read_bytes() == (ROOT/"rtl"/name).read_bytes()
    assert (binary/"tb_dlgn.sv").read_bytes() == (ROOT/"rtl/tb_uart.sv").read_bytes()
    assert "counter_encoding" not in json.loads((binary/"params.json").read_text())
    assert json.loads((gray/"params.json").read_text())["counter_encoding"] == "gray"
    assert "icebreaker_top_gray #(" in (gray/"board_top.sv").read_text()
    assert "icebreaker_top_gray #(" in (gray/"tb_dlgn.sv").read_text()
    with pytest.raises(ValueError, match="Unknown counter encoding"):
        export_uart(make_net(), inputs(), tmp_path/"bad", counter_encoding="onehot")


def test_gray_board_end_to_end(tmp_path):
    need_icarus()
    export_uart(make_net(), inputs(), tmp_path, counter_encoding="gray")  # real 104 divider
    r = subprocess.run(["bash", str(ROOT/"sim/run_sim.sh"), str(tmp_path)],
                       env={**os.environ, "SIM": "iverilog"},
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout[-4000:] + r.stderr[-4000:]
    assert "4/4 UART images bit-exact" in r.stdout


def test_lockstep_binary_and_gray_identical(tmp_path):
    need_icarus()
    r = lockstep(tmp_path)
    assert r.returncode == 0, r.stdout[-4000:] + r.stderr[-4000:]
    assert "PASS: lockstep" in r.stdout and "timeouts 2/2" in r.stdout


def test_lockstep_catches_planted_counter_bug(tmp_path):
    need_icarus()
    r = lockstep(tmp_path, mutate=("b = b - 1'b1;", "b = b - 2'b10;"))
    assert "PASS" not in r.stdout
    assert "rx timer" in r.stdout + r.stderr or "tx timer" in r.stdout + r.stderr


def test_synthesis_check_rejects_mismatched_counter_sources(tmp_path):
    sys.path.insert(0, str(ROOT/"scripts"))
    from build_artifacts import SYNTH_FILES, record_synth, check_synth
    export_uart(make_net(), inputs(), tmp_path, counter_encoding="gray")
    for name in SYNTH_FILES:
        if not (tmp_path/name).exists():
            (tmp_path/name).write_text("fixture")
    record_synth(tmp_path)
    check_synth(tmp_path)                                    # consistent Gray export
    for name in ("uart.sv", "dlgn_uart.sv"):                 # binary files, Gray declared
        shutil.copyfile(ROOT/"rtl"/name, tmp_path/name)
    record_synth(tmp_path)
    with pytest.raises(ValueError, match="declares gray"):
        check_synth(tmp_path)
    shutil.copyfile(ROOT/"rtl/uart_gray.sv", tmp_path/"uart.sv")  # mixed pair
    record_synth(tmp_path)
    with pytest.raises(ValueError, match="outdated"):
        check_synth(tmp_path)
