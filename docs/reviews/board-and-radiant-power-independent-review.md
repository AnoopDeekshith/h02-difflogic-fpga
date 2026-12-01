# Independent review: iCEBreaker run (6.1–6.5) and Radiant power estimate (5.x partial)

> **Radiant numbers below are SUPERSEDED (Dec 1).** `base.pcf` was built from a pre-placement database; the redo from the routed database gives 4.697 mW, ≈ 15.9 µJ per UART prediction. See [energy-pair review](energy-pair-independent-review.md) and [step 5.3](../steps/5.3-estimate-baseline-power-with-radiant.md). The iCEBreaker findings are unaffected.

Date: December 1, 2026. Verifier: independent sub-agent, separate context.
Scratch evidence: `runs/verifier-dec1b/`.

## iCEBreaker run: PASS

- Routed `.asc` hash `dcbc3c66…` equals its validation record; the
  verifier's own `icepack` reproduces the programmed `.bin` (`476acc49…`);
  `iceprog` log shows VERIFY OK and CDONE high.
- Own decoding of all 450 raw replies against its own truth-table evaluator:
  0 mismatches in header, class and all 10 scores; the 6 ties (images 0, 28,
  37, 96, 244, 309) go to the lowest class index. Accuracy 421/450 = 93.556%.
- Re-sent 11 images (the ties plus 1, 100, 200, 333, 449) with its own
  pyserial code: all exact, no leftover bytes.
- Wording: say the 12 M images/s core rate is calculated; the 62.5 images/s
  wall rate matches the 16 ms FTDI latency timer, so it is host-limited. Applied.

## Radiant estimate: FAIL, fixed, PASS on recheck

- **Blocking (first version, commit c996218):** the clock input pad was given
  the data activity factor (0.24%). With the clock pad at 100% the UART total
  is 0.858 mW, not 0.153 mW: 2.90 µJ per prediction with 16% static, not
  0.517 µJ with 92% static.
- **Fix (commit 2d7d8d2):** explicit per-scenario projects (logic and data
  pads at the measured 0.24%, clock pad at 100%, checked in either identical
  input row with identical results; streaming logic at 42.3% and 100%, clock
  pad 100%, other pads 0%); calculated without any global AF command. Radiant
  rejects AF above 100% (warning 8083014); those variants were discarded.
- **Recheck: PASS.** Variant files and CSVs hold the stated values; UART
  0.858 mW × 3.377375 ms = 2.898 µJ, static 16.3%, logic dynamic 0.47%, I/O
  (mostly the clock pad) 83%; streaming 126.5–203.9 pJ; the script reproduces
  the JSON exactly; all earlier notes are in the limits list.
- Applied wording: the 100% clock pad is a lower end (a clock changes twice
  per cycle); the slide says the activity is simulated on the nextpnr netlist
  and that Radiant analyses its own LSE build (4,792 LUT4).

## What it supports

The hard model runs bit-exactly on real iCE40 silicon. The Radiant numbers
support only an order-of-magnitude vendor estimate (about 1 mW, a few µJ per
UART prediction), in which the network's logic is a negligible share; not a
measurement, a "static dominates" claim, or any model-versus-model comparison.
