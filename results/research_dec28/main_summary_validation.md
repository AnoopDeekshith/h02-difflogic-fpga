# Main cross-dataset summary — validation (A/B/C)

Underlying A/B and C results and this combined software presentation are independently
VERIFIED; report `docs/reviews/dec28-3.2-three-method-analysis-external-review.md`.
No new training, tuning or test evaluation.
Sources: `figures/abc_analysis_v1/combined_data.json`, the accepted A/B diagnostics and
`03_confirmatory/method_C_v1/summary.json`. Seeds 1–4 only; n=4, mean ± sample SD.
The former A/B-only table (with C then pending) is preserved byte-for-byte at
`archive/main_summary_validation_AB_v1.md`. Settled logical switching, not energy.

| Dataset | Method | Frozen λ / λ_max | Architecture | n | Control hard acc (%) | Candidate hard acc (%) | Loss (pp) | Reduction (%) | Toggles/pair control → candidate | Within 1 pp | Partition | Outcome |
|---|---|---:|---|---:|---:|---:|---:|---:|---|:---:|---|---|
| MNIST | A | 0.1 | 6×8,000, τ=10 | 4 | 96.980 | 96.418 | 0.562 ± 0.112 | 25.809 ± 0.329 | 15499.805 → 11499.610 | 4/4 | Validation | reduced activity, all seeds within accuracy budget |
| MNIST | B | 0.03 | 6×8,000, τ=10 | 4 | 96.980 | 96.178 | 0.802 ± 0.251 | 26.547 ± 0.523 | 15499.805 → 11384.947 | 3/4 | Validation | reduced activity, budget failed on some seeds: trade-off, not robust accuracy preservation |
| MNIST | C gradual | 0.3 | 6×8,000, τ=10 | 4 | 96.980 | 96.875 | 0.105 ± 0.130 | 10.179 ± 0.165 | 15499.805 → 13922.147 | 4/4 | Validation | reduced activity, all seeds within accuracy budget |
| Fashion-MNIST | A | 0.1 | 6×8,000, τ=10 | 4 | 83.998 | 83.555 | 0.443 ± 0.639 | 24.302 ± 0.661 | 17682.617 → 13385.500 | 3/4 | Validation | reduced activity, budget failed on some seeds: trade-off, not robust accuracy preservation |
| Fashion-MNIST | B | 0.03 | 6×8,000, τ=10 | 4 | 83.998 | 83.312 | 0.685 ± 0.551 | 20.306 ± 0.662 | 17682.617 → 14091.886 | 3/4 | Validation | reduced activity, budget failed on some seeds: trade-off, not robust accuracy preservation |
| Fashion-MNIST | C gradual | 0.3 | 6×8,000, τ=10 | 4 | 83.998 | 84.148 | -0.150 ± 0.260 | 7.744 ± 0.138 | 17682.617 → 16313.197 | 4/4 | Validation | reduced activity, all seeds within accuracy budget |

All 24 paired points and all three failing seeds remain in `figures/abc_analysis_v1/paired_comparisons.csv`.
Discovery seed 0 is separate. Method C uses warm-up/ramp/hold; numeric coefficients do not equate penalty strengths.

| Remaining coverage | Status |
|---|---|
| CIFAR-10 A/B/C | Deferred for compute/deadline; no result |
| New Digits A/B/C hardware anchor | Controls independently verified; twelve-point Digits discovery READY for review, confirmation pending. Historical control duplicates are not extra seeds |
| Held-out test | Locked until validation selection/hash freeze (Step 4) |
| New mapped/routed/power/energy pair | Pending Step 5 |

No final method selected here. Statistical significance, causal gains, mapped activity, energy and novelty are unestablished.
