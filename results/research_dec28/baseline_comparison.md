# Recorded discovery baselines

Generated from `run_registry.csv` by `scripts/summarize_benchmark_baselines.py`.

| Dataset | Run | Architecture | Soft val (%) | Hard val (%) | Toggles/gate/pair | Total toggles | Runtime (s) | Status |
|---|---|---|---:|---:|---:|---:|---:|---|
| MNIST | mnist-s0-baseline01 | d6-w8000-tau10.0 | 97.12 | 97.03 | 0.31930744116078275 | 153252245 | 1953.5600550416857 | complete |
| Fashion-MNIST | fashion-s0-baseline01 | d6-w8000-tau10.0 | 84.71 | 83.97 | 0.3671565906590659 | 176217540 | 1964.1128927506506 | complete |

Missing metrics are unavailable, never zero. Completed smoke runs are excluded from baseline metrics.
Baseline rows require explicit role=baseline and 60 epochs; completion does not imply independent acceptance.
Different datasets use different examples/classes and dataset-specific split/order identities (full IDs are in the CSV/JSON).
Their accuracy/activity differences are descriptive, not paired method effects or proof that one dataset is intrinsically harder.
Logical gate transitions exclude encoder, readout, mapped routing, glitches and clocking; no power/energy comparison is established.
