# Main cross-dataset summary — validation (plan Step 6.4)

Built from `03_confirmatory/confirmatory_summary_v1.json` (verified). Repeated-seed
confirmation only: seeds 1–4, each paired with its own λ=0 control. Seed-0 discovery
points are kept separately in `02_penalty_sweeps/discovery_summary_v1.md` and are not
combined with these. Settled logical toggles; not power or energy. A held-out test
table will be added in Step 4.

| Dataset | Method | Selected λ / schedule | Architecture | Paired seeds n | Control hard acc (%) | Method hard acc (%) | Mean loss ± SD (pp) | Mean activity reduction ± SD (%) | Toggles / pair (control → method) | Seeds within 1 pp | Partition | Status |
|---|---|---|---|---:|---:|---:|---:|---:|---|---|---|---|
| MNIST | A batch-mean | 0.1 (constant) | 6×8,000, τ 10 | 4 | 96.98 | 96.42 | 0.56 ± 0.11 | 25.81 ± 0.33 | 15500 → 11500 | 4/4 | Validation | VERIFIED |
| MNIST | B direct | 0.03 (constant) | 6×8,000, τ 10 | 4 | 96.98 | 96.18 | 0.80 ± 0.25 | 26.55 ± 0.52 | 15500 → 11385 | 3/4 | Validation | VERIFIED (trade-off) |
| MNIST | C gradual | λ_max 0.3 (warmup20-ramp40-hold40) | 6×8,000, τ 10 | — | — | — | — | — | — | — | Validation | PENDING (confirmation not run) |
| Fashion-MNIST | A batch-mean | 0.1 (constant) | 6×8,000, τ 10 | 4 | 84.00 | 83.56 | 0.44 ± 0.64 | 24.30 ± 0.66 | 17683 → 13385 | 3/4 | Validation | VERIFIED (trade-off) |
| Fashion-MNIST | B direct | 0.03 (constant) | 6×8,000, τ 10 | 4 | 84.00 | 83.31 | 0.69 ± 0.55 | 20.31 ± 0.66 | 17683 → 14092 | 3/4 | Validation | VERIFIED (trade-off) |
| Fashion-MNIST | C gradual | λ_max 0.3 (warmup20-ramp40-hold40) | 6×8,000, τ 10 | — | — | — | — | — | — | — | Validation | PENDING (confirmation not run) |
| CIFAR-10 | A batch-mean | — | — | — | — | — | — | — | — | — | Validation | OMITTED (deferred, compute) |
| CIFAR-10 | B direct | — | — | — | — | — | — | — | — | — | Validation | OMITTED (deferred, compute) |
| CIFAR-10 | C gradual | — | — | — | — | — | — | — | — | — | Validation | OMITTED (deferred, compute) |
| 8×8 Digits | A batch-mean | TBD | 4×1,000 | — | — | — | — | — | — | — | Validation | PENDING (Step 1.4) |
| 8×8 Digits | B direct | TBD | 4×1,000 | — | — | — | — | — | — | — | Validation | PENDING (Step 1.4) |
| 8×8 Digits | C gradual | TBD | 4×1,000 | — | — | — | — | — | — | — | Validation | PENDING (Step 1.4) |

Control runs: `{mnist,fashion}-s{1..4}-ctrl-l0`. VERIFIED (trade-off): toggles fell on every
seed but at least one seed exceeded the 1 pp budget (Step 2.7: trade-off, not robust accuracy
preservation). Toggles/pair are means of the per-seed values.
