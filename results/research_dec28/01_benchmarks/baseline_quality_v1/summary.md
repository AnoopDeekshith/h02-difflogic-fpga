# Step 1.5 — baseline quality and protocol table

**READY FOR INDEPENDENT VERIFICATION.** Accepted controls; this new aggregation is pending review.

Mean ± sample SD for seeds 1–4; seed 0 separate. — means unavailable SD, never zero.

| Dataset | Cohort (n) | Architecture / encoding | Soft val (%) | Hard val (%) | Soft−hard (pp) | Toggles/gate/pair | Total toggles/pair | Runtime/run (s) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| MNIST | discovery (1) | 6x8000; tau10; 784 binary bits | 97.120 (SD —) | 97.030 (SD —) | 0.090 (SD —) | 0.319307 (SD —) | 15326.757 (SD —) | 1953.56 (SD —) |
| MNIST | paired controls (4) | 6x8000; tau10; 784 binary bits | 97.060 ±0.050 | 96.980 ±0.092 | 0.080 ±0.061 | 0.322913 ±0.001264 | 15499.805 ±60.675 | 5635.17 ±1777.76 |
| Fashion-MNIST | discovery (1) | 6x8000; tau10; 784 binary bits | 84.710 (SD —) | 83.970 (SD —) | 0.740 (SD —) | 0.367157 (SD —) | 17623.516 (SD —) | 1964.11 (SD —) |
| Fashion-MNIST | paired controls (4) | 6x8000; tau10; 784 binary bits | 84.567 ±0.221 | 83.998 ±0.136 | 0.570 ±0.254 | 0.368388 ±0.000494 | 17682.617 ±23.716 | 8289.80 ±77.63 |
| Digits-sklearn-bundled | discovery (1) | 4x1000; tau10; 192 thermometer bits | 92.222 (SD —) | 92.222 (SD —) | 0.000 (SD —) | 0.347500 (SD —) | 1390.000 (SD —) | 33.54 (SD —) |
| Digits-sklearn-bundled | paired controls (4) | 4x1000; tau10; 192 thermometer bits | 92.593 ±0.741 | 92.407 ±0.882 | 0.185 ±0.882 | 0.351584 ±0.001512 | 1406.337 ±6.050 | 33.51 ±0.15 |
| CIFAR-10 | DEFERRED (0) | — | — | — | — | — | — | — |

Full split IDs, evaluation-order IDs, individual counts, absolute sequence toggles, denominators and input hashes are in JSON/CSV.

| Dataset | Split ID | Train / validation / reserved or locked official test | Published reference / protocol match | Baseline status |
|---|---|---|---|---|
| MNIST | `304f5841af63455ab01e3fca2b3984344777438dae168fee95e6a6221d7e6fdd` | 50,000 /10,000 /10,000 official locked | Petersen2022 MNIST small: 97.69% +/-0.11% in published test context; architecture/tau match only; encoding, split, budget, connectivity and reporting differ | Accepted reference; derived table pending review |
| Fashion-MNIST | `f8fbcef248f70411317304b97bb6121cda8dc915115c5d9f610e9c85ada02721` | 50,000 /10,000 /10,000 official locked | Matched local MNIST transfer; no matched published numerical Fashion reference established | Accepted reference; derived table pending review |
| Digits-sklearn-bundled | `32cda77fef5b43f60b516578467380c704249082c8619a4948f17f6faed3a38a` | 1,077 /270 /450 historically exposed | Historical corrected-protocol controls reproduced exactly; not additional independent seeds | Accepted reference; derived table pending review |
| CIFAR-10 | — | — | No experiment/reference quality gate performed | DEFERRED |

All controls: Adam 0.01, batch100, final epoch60, tau10, CPU one thread. Frozen protocol IDs differ between discovery and standard-dataset confirmation; see JSON.
Different dataset examples, targets, architectures and evaluation orders prevent causal cross-dataset comparisons.
Digits controls reproduce historical models; count once. Historical 93.56% on450 images is a different, exposed exploratory evaluation and is excluded.
Accuracy resolution: 0.01 pp per image for MNIST/Fashion validation; 100/270=0.37037 pp for Digits. No new minimum accuracy threshold or superiority claim is introduced.
Published-reference context is inherited from reviewed Step1.1/1.2 notes, not a new literature audit or exact published reproduction. Step3.1 remains open.
Runtime is recorded wall time, includes overhead and varies with concurrency; no dataset or method speedup comparison.
Learned-gate settled activity excludes encoder/readout/routing/glitches/clocks. No new RTL, power/energy, significance or verified novelty evidence.
