# Digits seed-0 A/B/C discovery — independently verified

- `sweep_plan_v1.json`: complete twelve-run grid, source/config/control hashes,
  fixed selection and conditional weaker-grid rule, frozen before launch.
- `discovery_v1/summary.json` and `summary.md`: every point, four accuracy-budget
  failures, negative loss and provisional per-method choices (A0.3/B0.01/C0.3).
- `discovery_v1/status.json`: developer readiness and output hashes, not acceptance.

Twelve intended models complete 60 epochs. One pre-training log collision and
unchanged-config retry remain in raw launch/failure/retry manifests and registry;
original batch stays failed. All 76 earlier registry rows are unchanged.
No confirmation, final selection, official-test access, hardware or energy result.

[Walkthrough](../../../../docs/steps/dec28-2.5-digits-discovery.md),
[debug record](../../../../docs/reviews/dec28-2.5-digits-launch-debug.md),
[current handoff](../../../../docs/AGENT_HANDOFF.md).

External review accepted all points/choices with no blockers (476 tests).
`review_acceptance.json` records acceptance separately from original outputs.
A models reproduce history; A seed1–4 results are already exposed.
