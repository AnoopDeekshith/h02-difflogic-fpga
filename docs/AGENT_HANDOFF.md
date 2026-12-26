# Shared development and verification handoff

Plan: [December execution plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md).

**Dec28 Step4.1 COMPLETE / independently VERIFIED; no blocking findings.**
[External review](reviews/dec28-4.1-selection-external-review.md) independently
re-derives the decision:48 models,36 pairs,nine groups,all seven failures;
all1,763 snapshot hashes and scoped diff match before/after at basefc0a908.
Focused19 /0.02 s; full526 /21.28 s. Original freeze and reviewed code/tests/
summary/debug remain unchanged; readiness labels inside them are historical.

## Authoritative acceptance and fixed scope

Acceptance: `results/research_dec28/04_selection/review_acceptance.json`.
Selection: `results/selection.json`, SHA256
`a80bf5152e35ec38410599c8be9f5450b9c4147cd7dfdb588d07718b3c296242`.
C gradual batch-mean0.3 common; MNIST A0.1 secondary. Fixed hardware pair
Digits C seed1/control1,UP5K-SG48,12MHz,head-only pipeline,all270 validation
inputs,placement1–3. No automatic fallback or substitution for weak results.

Future official scope stays exactly20 unique models/12 pairs: MNIST4 controls
+4C+4A; Fashion4 controls+4C. Shared controls evaluated once. No B/Fashion A
extension, Digits reserved450 or CIFAR job. All ten Anoop-authored literature
notes still PENDING; whole3.1 remains partial. Do not fill/accept them for him.

## Next numbered step:4.2 — pending; tests remain unopened

Commit accepted4.1 before execution. Step4.2 must validate this exact selection
and acceptance/report hashes before opening official data; pin archive/decoded
input/label/order hashes when first accessed. Keep original official order and
uint8>=128,row-major784,final60 checkpoints. Save every outcome/loss/failure
without retuning. Preserve all872 frozen inputs, including the validation
registry; use a separate held-out ledger. No evaluation occurred in4.1 closure.

The summary's fixed prose was independently checked. Hardware eligibility=true
is correct for the accepted cohort; improve derivation only under a future
reviewed version rather than editing the immutable builder. Preserve original
failed schema log and successful attempt02, plus reviewer initial/probe-recheck
logs. Raw model correctness comes from earlier reviews; no new energy claim.

Developer prepares/runs initial checks; Anoop launches independent review in a
second shell. No automatic reviewer/doc agents. Preserve unrelated presentation,
rubric, notebook, study-plan and human-note files. Commit verified scopes on
main, never push unless asked.

After4.2:matched Digits RTL/mapping/routing/timing/glitch/power5.1–5.5, same-pair
figures/archive and independent final audit/freeze. CIFAR deferred; electrical
measurement optional. No mapped or energy benefit is assumed.

Developer closure/transition debug review: `.venv/bin/python -m pytest tests -q`
passed526 tests in20.25 s, no regression failure. Read-only freeze check PASS;
logs:`runs/research_dec28/audit/selection_closure_pytest.log` and
`runs/research_dec28/audit/selection_closure_freeze_check.log`.

Final post-bookkeeping-fix full suite:526 passed in21.40 s. Log:
`runs/research_dec28/audit/selection_closure_pytest_postguard.log`.
The immutable five-path map matches; all eleven original review hashes retained.
