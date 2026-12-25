# A/B validation plots and diagnostics — verified subset

Accepted by the [external review](../../../../docs/reviews/dec28-3.2-ab-diagnostics-external-review.md)
and committed as `f64bb67`. See `review_acceptance.json` for acceptance of
this A/B subset only. Original data, image and render manifests are unchanged,
including the historical “review pending” footer. The reviewer reproduced
all ten images byte-for-byte and ran 426 tests in 72.34 s. C is separate.

Development output for Dec28 Step 3.2's A/B subset. Protocol
`dec28-penalty-v1`; official tests locked. No new training or C confirmation
result is included. All activity is settled logical switching, not energy.

| File | Contents |
|---|---|
| `diagnostics.json` | 24 completed model diagnostics, 16 paired comparisons, input/source hashes, and the separate seed-0 discovery snapshot |
| `layer_diagnostics.csv` | 144 model/layer rows; raw toggle counts, gate/pair opportunities, rates, observed/explicit constant counts, 16 rule counts, saved-soft minus recomputed-hard gap in pp |
| `paired_tradeoffs.csv` | All 16 A/B confirmation pairs, including accuracy-budget failures; loss in pp and relative toggle reduction in percent |
| `status.json` | Original development readiness and three data hashes; subsequent acceptance is in `review_acceptance.json` |
| `plots/manifest.json` | Rendered image hashes, renderer hash and analysis JSON hash |
| `plots/confirmation_tradeoffs.{png,svg}` | All confirmation seeds; frozen 1 pp boundary and failing points |
| `plots/discovery_accuracy_switching.{png,svg}` | All seed-0 A/B/C grid points, separate from confirmation |
| `plots/layer_activity.{png,svg}` | Six learned layers; mean ± sample SD (n=4) and faint individual seeds |
| `plots/constant_gates.{png,svg}` | Workload-observed constants versus rules 0/15, separately |
| `plots/gate_rules.{png,svg}` | Distribution of hard Boolean rule IDs over all 48,000 gates |

For each model, 10,000 saved validation images give 9,999 adjacent pairs.
Every layer has 8,000 gates: rate = changes / (8,000 × 9,999). Batch boundaries
are included. Observed constants have zero changes over this workload only;
explicit constant truth tables are IDs 0/15. No physical constant pruning is
measured. Sample SD describes four seeds, not a confidence interval.

Models: MNIST and Fashion × seeds 1–4 × own control / A λ=0.1 / B λ=0.03.
Discovery seed 0 is never included in confirmation averages. The discovered
coefficient choices and official-test lock remain unchanged.

See the [walkthrough](../../../../docs/steps/dec28-3.2-ab-plots-and-diagnostics.md)
for commands, developer checks and limitations; use the
[handoff](../../../../docs/AGENT_HANDOFF.md) for external verification.
The failed first analysis attempt is preserved in the sibling
`ab_diagnostics_v1_failed_attempt01/` folder, with its error explained in the
[debug record](../../../../docs/reviews/dec28-3.2-ab-diagnostics-debug.md).
