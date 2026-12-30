# Seed-0 schedule pilot — final validation checkpoints

Linux CPU, 60 epochs, 10,000 validation images per dataset. Both penalties sum to 10.95 across epochs.
Loss is control minus candidate accuracy in percentage points. Each reduction is relative to the local control.

| Dataset | Arm | Correct | Loss (pp) | Transitions | Reduction (%) |
|---|---|---:|---:|---:|---:|
| mnist | ctrl | 9,702 | +0.00 | 153,264,191 | 0.000 |
| mnist | fixed | 9,613 | +0.89 | 92,987,045 | 39.329 |
| mnist | gradual | 9,712 | -0.10 | 138,516,348 | 9.622 |
| fashion | ctrl | 8,400 | +0.00 | 176,215,720 | 0.000 |
| fashion | fixed | 8,366 | +0.34 | 113,648,879 | 35.506 |
| fashion | gradual | 8,422 | -0.22 | 162,754,892 | 7.639 |

## Direct comparison

- mnist: fixed minus gradual was +99 errors per 10,000 images and -4553.39 settled transitions per adjacent pair.
- fashion: fixed minus gradual was +56 errors per 10,000 images and -4911.09 settled transitions per adjacent pair.

One post hoc validation seed per dataset. This comparison is descriptive. The four-seed historical selection and official-test evaluation remain frozen. These counts measure logical activity. The independent verifier accepted the six archived fits (docs/reviews/dec28-8-schedule-pilot-external-review.md).
