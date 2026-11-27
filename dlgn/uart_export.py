"""Export a board wrapper and serial testbench around the existing DLGN core."""
import json
from pathlib import Path
import shutil

from .export_verilog import export

ROOT = Path(__file__).resolve().parents[1]
# Exported file name -> source per counter encoding. The Gray variant (step
# 4.11) renames modules so both can share one simulation; binary is unchanged.
UART_SOURCES = {
    "binary": {"uart.sv": "uart.sv", "dlgn_uart.sv": "dlgn_uart.sv"},
    "gray": {"uart.sv": "uart_gray.sv", "dlgn_uart.sv": "dlgn_uart_gray.sv"},
}
BOARD_MODULE = {"binary": "icebreaker_top", "gray": "icebreaker_top_gray"}


def export_uart(net, x_bits, outdir, pipeline=False, sim_clks_per_bit=104, head_pipeline=False,
                counter_encoding="binary"):
    if counter_encoding not in UART_SOURCES:
        raise ValueError(f"Unknown counter encoding {counter_encoding!r}")
    if sim_clks_per_bit < 8:
        raise ValueError("UART simulation requires at least 8 clocks per bit")
    # Protocol v1 carries one byte per score and one byte for the class index.
    if net["n_classes"] > 256 or net["width"] // net["n_classes"] > 255:
        raise ValueError("UART protocol requires class indices and scores to fit in a byte")
    if not len(x_bits):
        raise ValueError("At least one input vector is required")
    p = export(net, x_bits, outdir, pipeline=pipeline, head_pipeline=head_pipeline)
    out = Path(outdir)
    for name, source in UART_SOURCES[counter_encoding].items():
        shutil.copyfile(ROOT / "rtl" / source, out / name)
    board = BOARD_MODULE[counter_encoding]
    tb = (ROOT / "rtl/tb_uart.sv").read_text()
    if counter_encoding != "binary":
        old = "    icebreaker_top #("
        if tb.count(old) != 1:
            raise ValueError("tb_uart.sv board instantiation not found exactly once")
        tb = tb.replace(old, f"    {board} #(")
    (out / "tb_dlgn.sv").write_text(tb)
    shutil.copyfile(ROOT / "synth/icebreaker_uart.pcf", out / "icebreaker_uart.pcf")
    # Specialize the board top to this model; actual hardware always uses CPB=104.
    (out / "board_top.sv").write_text(
        "module board_top(input wire clk, button_n, uart_rx_pin, "
        "output wire uart_tx_pin);\n"
        f"  {board} #(.IN({p['IN']}), .K({p['K']}), "
        f".SW({p['SW']}), .CW({p['CW']})) board "
        "(.clk(clk), .button_n(button_n), .uart_rx_pin(uart_rx_pin), "
        ".uart_tx_pin(uart_tx_pin));\nendmodule\n"
    )
    (out / "uart_params.svh").write_text(
        f"localparam IN={p['IN']}, K={p['K']}, SW={p['SW']}, CW={p['CW']}, "
        f"N={len(x_bits)}, CPB={sim_clks_per_bit};\n"
    )
    p.update(clock_hz=12_000_000, baud_requested=115_200,
             hardware_clks_per_bit=104, sim_clks_per_bit=sim_clks_per_bit,
             input_bytes=(p["IN"] + 7) // 8, reply_bytes=p["K"] + 3)
    if counter_encoding != "binary":
        # Only non-default exports gain the key, so binary exports stay byte-identical.
        p.update(counter_encoding=counter_encoding)
    (out / "params.json").write_text(json.dumps(p, indent=2) + "\n")
    return p
