# Method C confirmation — independently verified

Accepted by the [fresh external review](../../../../docs/reviews/dec28-2.6-C-external-review.md)
with no blockers. See `review_acceptance.json`. The original summary, model
checks and status/hash files remain byte-identical to the reviewed bundle.
The reviewer independently rebuilt all sixteen models and loaded all sixteen
checkpoints; 438 tests passed in 19.40 s. This accepts Step 2.6 Method C on
MNIST/Fashion, not C figures, held-out performance or energy claims.

Eight C λ_max=0.3 models and eight matched controls, MNIST/Fashion seeds 1–4,
60 epochs, validation only. No training or official-test access by this checker.

- `summary.json` / `summary.md`: complete A/B/C confirmation table. A/B values
  exactly match the unchanged historical `../confirmatory_summary_v1.json`;
  the C entries were accepted by the separate review above.
- `model_checks.json`: sixteen golden score/class/activity checks, per-layer
  supporting counts and input/source hashes. This does not complete C figures.
- `status.json`: original developer readiness and output hashes; subsequent
  acceptance is in `review_acceptance.json`.

Developer suite: 438 passed in 20.64 s. All 160,000 image/model score vectors
and classes match, as do correct counts, per-layer/total transitions, warm-up
history, pairings and full coefficient schedules. These checks reuse the
committed golden path; the fresh reviewer subsequently confirmed them with
its own evaluator, including independent checkpoint and data reconstruction.

Reproduce with `scripts/check_method_c_confirmation.py --out <fresh-folder>`.
See [walkthrough](../../../../docs/steps/dec28-2.6-method-c-confirmation.md)
and [handoff](../../../../docs/AGENT_HANDOFF.md). All measurements are settled
logical activity, not power/energy. No final method selection or novelty claim.
