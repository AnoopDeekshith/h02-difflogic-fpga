"""Live, screen-recordable view of the iCEBreaker answering images over USB.

For each image: draws the 8x8 digit (brightness = number of thermometer bits
set), sends it to the board, and shows the board's class next to the NumPy
golden model's class and the true label, plus whether ALL 10 scores match.
Uses the protocol helpers of scripts/board_client.py (independently reviewed);
the evidence run is board_client.py itself. Stops on the first mismatch.

  python scripts/board_demo_view.py --port /dev/ttyUSB1 --slow 24 --delay 0.35
"""
import argparse
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'scripts'))
from dlgn import hard  # noqa: E402
from board_client import encode_request, decode_reply  # noqa: E402

SHADES = ['  ', '░░', '▒▒', '██']
GREEN, RED, BOLD, DIM, RESET = '\033[32m', '\033[31m', '\033[1m', '\033[2m', '\033[0m'


def digit_lines(row, levels=3):
    px = np.asarray(row).reshape(64, levels).sum(1).reshape(8, 8)
    return [''.join(SHADES[int(v)] for v in r) for r in px]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--port', default='/dev/ttyUSB1')
    ap.add_argument('--model-run', default=str(ROOT/'runs/digits_w1000'))
    ap.add_argument('--slow', type=int, default=24, help='images shown one by one before the fast run')
    ap.add_argument('--delay', type=float, default=0.35, help='seconds per image in the slow part')
    a = ap.parse_args()
    import serial
    run = Path(a.model_run)
    net = hard.load(run/'model.json')
    x, y = np.load(run/'x_test_bits.npy'), np.load(run/'y_test.npy')
    scores = hard.scores(net, x)
    classes = scores.argmax(1)
    k = scores.shape[1]
    exact = correct = 0
    with serial.Serial(a.port, 115200, timeout=2.0) as link:
        time.sleep(0.5)
        link.reset_input_buffer()
        print('\033[2J', end='')
        start = time.perf_counter()
        for i, row in enumerate(x):
            link.write(encode_request(row))
            got_class, got_scores = decode_reply(link.read(k + 3), k)
            ok = got_class == int(classes[i]) and got_scores == [int(s) for s in scores[i]]
            exact += ok
            correct += got_class == int(y[i])
            if not ok:
                print(f'\n{RED}{BOLD}MISMATCH on image {i}: board {got_class} {got_scores}, '
                      f'NumPy {int(classes[i])} {[int(s) for s in scores[i]]}{RESET}')
                sys.exit(1)
            if i < a.slow or i == len(x) - 1:
                lines = digit_lines(row)
                info = [f'{BOLD}iCEBreaker (iCE40UP5K) logic-gate network{RESET}',
                        f'{DIM}image {i + 1} of {len(x)} sent over USB serial{RESET}', '',
                        f'board answer : {BOLD}{got_class}{RESET}',
                        f'Python model : {int(classes[i])}',
                        f'true label   : {int(y[i])}', '',
                        f'{GREEN}all 10 scores bit-exact ✓{RESET}']
                print('\033[H', end='')
                for left, right in zip(lines, info):
                    print(f'  {left}   {right}\033[K')
                print(f'\n  {BOLD}{exact}/{i + 1} bit-exact{RESET}   accuracy {correct}/{i + 1}\033[K\n\033[J', end='')
                if i < a.slow:
                    time.sleep(a.delay)
            elif i % 10 == 0:
                print(f'\r  {BOLD}{exact}/{i + 1} bit-exact{RESET}   accuracy {correct}/{i + 1}   '
                      f'{DIM}(fast run){RESET}\033[K', end='', flush=True)
        elapsed = time.perf_counter() - start
    print(f'\n\n  {GREEN}{BOLD}{exact}/{len(x)} replies match the Python model exactly '
          f'(class + all {k} scores){RESET}')
    print(f'  board accuracy {correct}/{len(x)} = {100*correct/len(x):.2f}%   ·   {elapsed:.1f} s\n')


if __name__ == '__main__':
    main()
