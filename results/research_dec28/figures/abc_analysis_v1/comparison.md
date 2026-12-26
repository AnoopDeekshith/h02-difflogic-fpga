# A/B/C validation comparison — new presentation awaiting review

Accepted source results, n=4 paired confirmation seeds. Mean ± sample SD;
settled logical transitions over 9,999 adjacent validation pairs, 48,000 gates.
No held-out evaluation, significance, energy, causal benefit or final selection.

| Dataset | Method | λ / λ_max | Loss (pp) | Reduction (%) | Toggles/pair control → candidate | ≤1 pp | Outcome |
|---|---|---:|---:|---:|---|:---:|---|
| mnist | A | 0.1 | 0.562 ± 0.112 | 25.809 ± 0.329 | 15499.805 → 11499.610 | 4/4 | reduced activity, all seeds within accuracy budget |
| mnist | B | 0.03 | 0.802 ± 0.251 | 26.547 ± 0.523 | 15499.805 → 11384.947 | 3/4 | reduced activity, budget failed on some seeds: trade-off, not robust accuracy preservation |
| mnist | C | 0.3 | 0.105 ± 0.130 | 10.179 ± 0.165 | 15499.805 → 13922.147 | 4/4 | reduced activity, all seeds within accuracy budget |
| fashion | A | 0.1 | 0.443 ± 0.639 | 24.302 ± 0.661 | 17682.617 → 13385.500 | 3/4 | reduced activity, budget failed on some seeds: trade-off, not robust accuracy preservation |
| fashion | B | 0.03 | 0.685 ± 0.551 | 20.306 ± 0.662 | 17682.617 → 14091.886 | 3/4 | reduced activity, budget failed on some seeds: trade-off, not robust accuracy preservation |
| fashion | C | 0.3 | -0.150 ± 0.260 | 7.744 ± 0.138 | 17682.617 → 16313.197 | 4/4 | reduced activity, all seeds within accuracy budget |

C is within 1 pp on every seed in both datasets. A is within on every MNIST seed;
MNIST B and Fashion A/B each fail on one seed. This describes the frozen settings,
not a universal ranking. The final method/held-out selection gate remains separate.
