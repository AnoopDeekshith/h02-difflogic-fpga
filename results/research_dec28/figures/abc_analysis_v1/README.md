# A/B/C validation analysis — independently verified software presentation

Accepted by the [external review](../../../../docs/reviews/dec28-3.2-three-method-analysis-external-review.md)
with no blockers; see `review_acceptance.json`. The reviewer independently
rebuilt all 32 models, including C constant/rule counts; all tables/data and
twelve images reproduced byte-for-byte. Full suite: 455 passed in 18.99 s.
Original data/images/readiness manifests are preserved after acceptance.
No training, test evaluation or final selection was performed.

- `combined_data.json`: 32 unique models, 24 pairs, six groups, source hashes.
- `paired_comparisons.csv`: every confirmation pair, including three failures.
- `layer_diagnostics.csv`: 192 model/layer rows, counts/rates/constants/rules.
- `comparison.md`: paired means/sample SD and frozen outcome labels.
- `status.json`: generated data hashes and developer readiness.
- `plots/`: six PNG/SVG pairs and a manifest with renderer/data/image hashes.

Shared controls count once; all means use seeds 1–4, n=4. SD is descriptive,
not a confidence interval. Seed-0 discovery remains in the unchanged older
`../ab_diagnostics_v1/plots/discovery_accuracy_switching.*` figure.

Scores, transitions and pairing were accepted in earlier reviews. This review
also independently certified C workload-constant/rule fields and new plots.
Observed constants are workload-specific; no hardware
pruning or energy evidence is inferred.

Developer: 17 focused tests, 455 full-suite tests in 19.36 s. All six PNGs
inspected; all twelve images reproduce byte-for-byte. See
[walkthrough](../../../../docs/steps/dec28-3.2-three-method-analysis.md) and
[review handoff](../../../../docs/AGENT_HANDOFF.md). Future hardware-chain figures and
final software selection are separate work.
