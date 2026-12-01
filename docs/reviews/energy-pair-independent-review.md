# Independent and proposal-alignment reviews: energy pair (step 5.4) and step 5.3 redo

Date: December 1, 2026. Each step was checked by an independent verifier and,
where meaningful, by a separate proposal-alignment checker, before the next step.

| Step | Verifier | Proposal check |
|---|---|---|
| 1: export, 270/270 simulation, Radiant builds | PASS (re-export byte-identical, own simulation, identical build settings, plan frozen before builds) | PARTIALLY ALIGNED: one pair, no λ sweep in energy units; warned the saving mostly restates fewer nets/LUTs |
| λ trade-off figure | PASS on data; wording fixed ("zero-delay mapped core", not "on chip") | — |
| 2: GUI power projects | PASS after a mis-save was caught (both files held the λ 0.3 design; renamed `MISSAVED_…`, control re-saved); flagged the script's clock-pad row selection (blocking, fixed: clock pad = bank-0 `clk_c` input row) | n/a (file save) |
| 3: energy calculation | Numbers PASS (own parser, radiantc reruns); wording BLOCKING (single placement, decomposition, clock tree excluded) → fixed and rechecked PASS | PARTIALLY ALIGNED; asked to remove a contradictory limit (done) |
| Step 5.3 redo (routed) | Confirmed the old `base.pcf` was pre-placement-like; BLOCKING: a clock-enable global counted as a clock at 100% (+0.77 mW) → fixed; corrected UART 4.697 mW, 15.86 µJ | Sec. IV-D mostly met for the baseline; Risk (i) realised through the clock tree, not static power |

## Final numbers

- Baseline UART board: 4.697 mW (clock tree 62%, static 15%, I/O 15%, all
  logic 7%) → ≈ 15.9 µJ per prediction; streaming ≈ 5.4–12.3 nJ per inference.
- Energy pair: logic dynamic energy −2.45% (≈ 125 pJ per streamed inference)
  at 1.1-point accuracy cost; total not established (+2.15% / −1.86%).

## What the evidence supports

A vendor, per-domain estimate from simulated activity: the penalty's 16%
logical reduction becomes about 2.5% of estimated logic energy, mostly
through fewer mapped resources. Not a measurement, not a total-energy saving,
not repeatable across seeds or placements yet.
