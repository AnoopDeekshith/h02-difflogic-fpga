# Shared development and verification handoff

Research plan: [December plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md). **No new READY scope.**
Step 1.4 Digits baseline/runner is independently VERIFIED; closure commit follows.
Next development: frozen validation-only Digits A/B/C discovery (Step 2.5).

## Workflow

Developer implements/tests and prepares evidence. Anoop launches the independent
verifier in another shell only after READY FOR INDEPENDENT VERIFICATION.
No automatic sub-agents. Reviewer writes only its report and audit scripts/logs;
no source/config/result/registry or Git changes, duplicate training, job control
or official-test access. Blockers require developer correction and recheck.
Commit accepted scopes on main; never push unless Anoop asks. Preserve user files.

## Accepted scopes

| Scope | Evidence |
|---|---|
| Workflow | `826f170`; [report](reviews/dec25-two-shell-workflow-review.md) |
| A/B software presentation | `f64bb67`; [report](reviews/dec28-3.2-ab-diagnostics-external-review.md) |
| C confirmation | `199b1d9`; [report](reviews/dec28-2.6-C-external-review.md) |
| Three-method software presentation | `2e7f711`; [report](reviews/dec28-3.2-three-method-analysis-external-review.md) |
| Digits baseline/runner | [Report](reviews/dec28-1.4-digits-baselines-external-review.md), VERIFIED with no blockers; closure commit follows |

## Latest acceptance: Digits controls

Five 60-epoch controls, actual pilot/legacy equivalence, six frozen configs,
runner/checker/tests and seven registry rows accepted. All 296 snapshot hashes
and scoped diff matched before/after. Independent raw evaluator matches 1,350
score rows/classes and every layer toggle count, split and encoder. Checkpoints,
Adam state, all 60 orders and initialization/wiring match; no test inference.
Eleven focused tests; **466 passed in 17.68 s** independently.

Seeds 1–4: hard accuracy 92.407 ±0.882%, logical activity
0.351584 ±0.001512 (sample SD); seed 0 separate. All five model JSON files
and validation inputs are byte-identical to historical corrected-protocol
step4.3/4.5 controls. These are reproducibility checks, never extra seeds.
Reserved Digits images were inspected historically and are not pristine tests.

Acceptance: `results/research_dec28/01_benchmarks/digits_baseline/review_acceptance.json`.
Original reviewed code/config/data/status preserved. Minor notes retained:
pilot JSON has no generator but every claim was independently reproduced;
config equality accepts some alternate equal Python types, while shipped
configs are correct. Future launches must check frozen types explicitly.
Spacing/historical-identity wording corrected in closure docs only.
The unrelated presentation and user PDFs/notebook are excluded from the commit.

## Current development and gates

Next freeze the four-coefficient seed-0 grid separately for A/B/C, reuse the
accepted seed-0 control, train all meaningful runs for 60 epochs and preserve
all outcomes. Select lowest hard switching under ≤1 pp loss; ties: higher
accuracy, then smaller coefficient. With 270 images, at most two lost correct
predictions pass. Do not retune on confirmation seeds or official tests.
Review discovery before the next confirmation gate; seeds 1–4 remain separate.
No final hardware pair is chosen. Physical board is optional.

Do not skip Step 1.5 baseline-quality table, Step 3.1 literature, final software
selection/hash freeze and held-out evaluation, RTL/mapped/routed/timed checks,
power-estimator availability, same-pair figures/provenance or final independent
audit. Existing CIFAR deferral remains explicit. Current software switching is
not energy evidence; novelty, significance and causal gains remain unestablished.
See [full checklist](PROJECT_CHECKLIST.md#remaining-path-to-the-new-paper-december-plan).
