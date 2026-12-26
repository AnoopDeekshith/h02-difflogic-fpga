# New Digits controls — independently VERIFIED

Protocol `dec28-digits-penalty-v1`; 192 thermometer bits, 4×1,000 gates, τ10,
CPU one thread. Split: 1,077 training / 270 validation / 450 historically
inspected reserved examples, not evaluated here. Official benchmark tests locked.

- `protocol_freeze_v1.json`: settings, six config/source hashes, target/clock
  for the future matched hardware experiment; frozen before pilot/baselines.
- `pilot_equivalence_v1.json`: new one-epoch pilot versus existing trainer,
  exact model/Adam/order/input/output agreement; auxiliary reference, not a seed.
- `baselines_v1/summary.json` / `summary.md`: five final controls, discovery
  seed 0 separate from means/sample SD over seeds 1–4.
- `baselines_v1/status.json`: original developer readiness and hashes, preserved.
- `review_acceptance.json`: external acceptance, 466 tests in 17.68 s, no blockers.

All 5 controls finished 60 epochs, no reserved inference. Developer audit
checks 1,350 score rows/classes, all activity, order, split, checkpoints and
source/data provenance. No penalty sweep, final candidate, RTL or energy result.

Raw models/checkpoints/source snapshots remain gitignored under
`runs/research_dec28/01_benchmarks/digits_baseline/`. Registry includes five
controls and the two one-epoch pilot/reference executions, never double-counted.
The legacy reference's process start/end were not captured; blank in its ledger,
with measured training time and file-time bounds in the audit. Prior rows intact.

See [walkthrough](../../../../docs/steps/dec28-1.4-digits-anchor-baselines.md)
and [current handoff](../../../../docs/AGENT_HANDOFF.md) for exact review scope.

All five model JSON files and validation inputs are byte-identical to historical
corrected-protocol step 4.3/4.5 controls, independently checked. Count these as
reproducibility checks, never as extra independent seeds. Accepted numerical
files and status remain unchanged; this README records closure only.
