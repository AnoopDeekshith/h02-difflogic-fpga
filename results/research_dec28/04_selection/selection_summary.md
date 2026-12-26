# Step4.1 — validation selection and hash freeze

**READY FOR INDEPENDENT VERIFICATION; official tests remain locked.**

Freeze: `results/selection.json`; SHA-256 `a80bf5152e35ec38410599c8be9f5450b9c4147cd7dfdb588d07718b3c296242`.
Created `2026-12-26T04:57:39.255553+00:00` at base `fc0a908`.

| Dataset | Method | Frozen coefficient | Loss (pp), mean ±SD | Logical reduction (%), mean ±SD | All-seeds eligible | Failing seeds |
|---|---|---:|---:|---:|:---:|---|
| mnist | A | 0.1 | 0.562 ±0.112 | 25.809 ±0.329 | yes | — |
| mnist | B | 0.03 | 0.802 ±0.251 | 26.547 ±0.523 | no | 2 |
| mnist | C | 0.3 | 0.105 ±0.130 | 10.179 ±0.165 | yes | — |
| fashion | A | 0.1 | 0.443 ±0.639 | 24.302 ±0.661 | no | 1 |
| fashion | B | 0.03 | 0.685 ±0.551 | 20.306 ±0.662 | no | 1 |
| fashion | C | 0.3 | -0.150 ±0.260 | 7.744 ±0.138 | yes | — |
| digits | A | 0.3 | 1.481 ±1.171 | 16.715 ±0.806 | no | 1,2,4 |
| digits | B | 0.01 | 0.093 ±1.224 | 1.620 ±0.631 | no | 2 |
| digits | C | 0.3 | -0.185 ±0.642 | 3.856 ±0.404 | yes | — |

Primary common method: **C, gradual batch-mean, lambda_max0.3**, uniquely eligible on all three datasets.
Dataset-specific winners: **MNIST A0.1; Fashion C0.3; Digits C0.3**. MNIST A is retained as a secondary endpoint; C is not claimed best on every dataset.
All36 paired points, seven failed-budget outcomes and negative losses retained. Seed0 excluded; sample SD over seeds1–4; Digits historical A/control repeats are never extra seeds.

Frozen inventory:48 unique reviewed confirmation/control models. Selected:28 unique models, with model/config/checkpoint hashes.
Future official tests:20 unique models (MNIST4 controls+4C+4A; Fashion4 controls+4C), twelve pairs. Evaluate each reused control once. No Digits reserved or CIFAR test jobs.
Future test order: original official order; uint8>=128,row-major784; final epoch60; no retuning/selection after test. Save every loss/failure.
Freeze remains pending independent acceptance; opening tests requires a separate acceptance record matching the immutable selection hash.

Hardware pair: **digits-s1-C-l0.3 vs digits-s1-baseline01**, fixed seed1 rather than best seed. iCE40UP5K-SG48,12MHz, head pipeline only, all270 validation inputs in frozen order, placement seeds1–3. No automatic fallback.

This selects on validation; it does not produce new held-out, RTL/mapped/routed/power/energy evidence or establish significance, causal gains or novelty.
Step3.1 source evidence accepted; all ten Anoop-authored difference notes remain open.
