"""Steps 6.2/6.5: send images to the programmed iCEBreaker and check every reply.

Protocol (docs/UART_INTERFACE.md, rtl/dlgn_uart.sv), 115200 baud 8N1:
  request  A5 5A, then ceil(IN/8) image bytes, lowest input bits first
  reply    5A A5, class byte, then K score bytes (class 0 first)
Every reply's class AND all K integer scores must equal a fresh NumPy
computation from the model (dlgn/hard.py, ties to the lowest class index).
Wall-clock throughput includes the host, USB and the UART; it is not the core's
throughput.

  python scripts/board_client.py --model-run runs/digits_w1000 \
      --inputs runs/digits_w1000/x_test_bits.npy --port /dev/ttyUSB1 \
      --out runs/board-demo
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn import hard  # noqa: E402

HEADER_REQUEST = bytes([0xA5, 0x5A])
HEADER_REPLY = bytes([0x5A, 0xA5])


def encode_request(row):
    """Request bytes for one 0/1 input row (bit j of the image -> bit j of the payload)."""
    row = np.asarray(row)
    if not np.isin(row, (0, 1)).all():
        raise ValueError('Inputs must be 0/1')
    value = 0
    for j in np.flatnonzero(row):
        value |= 1 << int(j)
    return HEADER_REQUEST + value.to_bytes((len(row) + 7)//8, 'little')


def decode_reply(data, k):
    if len(data) != k + 3:
        raise ValueError(f'Short reply: {len(data)} of {k + 3} bytes')
    if data[:2] != HEADER_REPLY:
        raise ValueError(f'Bad reply header {data[:2].hex()}')
    return data[2], list(data[3:])


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(port, model_run, inputs, n, out_root, baud=115200, timeout=2.0, bitstream=None):
    import serial
    net = hard.load(Path(model_run)/'model.json')
    x = np.load(inputs)
    if x.ndim != 2 or x.shape[1] != net['in_dim']:
        raise ValueError(f'Inputs have shape {x.shape}; model expects {net["in_dim"]} bits per image')
    if n:
        x = x[:n]
    scores = hard.scores(net, x)
    classes = scores.argmax(1)
    k = scores.shape[1]
    Path(out_root).mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='board-run.', dir=out_root))
    result = dict(status='running', port=port, baud=baud, model=str(Path(model_run)/'model.json'),
                  model_sha256=digest(Path(model_run)/'model.json'), inputs=str(inputs),
                  inputs_sha256=digest(inputs), n_images=len(x),
                  bitstream=str(bitstream) if bitstream else None,
                  bitstream_sha256=digest(bitstream) if bitstream else None)
    rows, mismatches, error = [], [], None
    start = time.perf_counter()
    with serial.Serial(port, baud, timeout=timeout) as link:
        # Longer than the adapter's receive timeout (250 ms at 12 MHz), so any
        # partial request left in the board is discarded before request 0.
        time.sleep(0.5)
        link.reset_input_buffer()
        start = time.perf_counter()
        for i, row in enumerate(x):
            link.write(encode_request(row))
            reply = link.read(k + 3)
            try:
                got_class, got_scores = decode_reply(reply, k)
            except ValueError as exc:
                error = f'image {i}: {exc}; raw {reply.hex()}'
                break
            ok = got_class == int(classes[i]) and got_scores == [int(s) for s in scores[i]]
            rows.append(dict(index=i, reply=reply.hex(), match=ok))
            if not ok:
                mismatches.append(dict(index=i, got_class=got_class, got_scores=got_scores,
                                       expected_class=int(classes[i]),
                                       expected_scores=[int(s) for s in scores[i]]))
        elapsed = time.perf_counter() - start
        time.sleep(0.1)
        leftover = link.in_waiting
    ok = error is None and not mismatches and leftover == 0 and len(rows) == len(x)
    result.update(status='passed' if ok else 'failed', error=error, leftover_bytes=leftover,
                  replies_received=len(rows),
                  matched=len(rows) - len(mismatches), mismatches=mismatches[:20],
                  wall_seconds=elapsed, images_per_second=len(rows)/elapsed if elapsed else None,
                  note='Wall clock includes host, USB (FTDI latency timer) and UART; not the core throughput.')
    (folder/'replies.json').write_text(json.dumps(rows) + '\n')
    (folder/'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(f"{result['matched']}/{len(x)} replies match NumPy (class + all {k} scores); "
          f"status {result['status']}; {result['images_per_second'] or 0:.1f} images/s wall clock"
          f"{'; ' + error if error else ''} -> {folder/'result.json'}")
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', required=True)
    ap.add_argument('--model-run', required=True)
    ap.add_argument('--inputs', required=True, help='0/1 .npy array, one image per row')
    ap.add_argument('--n', type=int, default=0, help='first N images, 0 = all')
    ap.add_argument('--out', default=str(ROOT/'runs/board-demo'))
    ap.add_argument('--bitstream', help='programmed .bin, recorded by hash')
    a = ap.parse_args()
    r = run(a.port, a.model_run, a.inputs, a.n, a.out, bitstream=a.bitstream)
    sys.exit(0 if r['status'] == 'passed' else 1)


if __name__ == '__main__':
    main()
