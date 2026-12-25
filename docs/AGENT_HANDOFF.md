# Shared development and verification handoff

Research plan: [December plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md). **No new READY verification scope.**
Step 2.6 MNIST/Fashion confirmation is accepted. Step 3.2 C figures remain open.

## Roles and states

This shell develops, runs initial checks, records evidence and fixes findings.
Anoop launches a separate independent verifier only after a bounded scope is
marked READY FOR INDEPENDENT VERIFICATION. No automatic sub-agents.

The verifier reviews the exact snapshot and writes only the designated report
and generated audit scripts/logs under `runs/research_dec28/audit/`. No edits
to implementation/configs, no Git mutations, no training/job control, and no
locked test access. Preserve unrelated personal files. States: DEVELOPING /
RUNNING → READY → CHANGES REQUESTED or VERIFIED → COMMITTED. Initial tests do
not replace independent review; blockers must be fixed and rechecked.

## Accepted scopes

| Scope | Acceptance and status |
|---|---|
| Two-shell workflow | [Report](reviews/dec25-two-shell-workflow-review.md), committed `826f170` |
| Step 3.2 A/B plots and diagnostics only | [Report](reviews/dec28-3.2-ab-diagnostics-external-review.md), committed `f64bb67`; full Step 3.2 remains partial |
| Step 2.6 Method C confirmation on MNIST/Fashion | [Fresh report](reviews/dec28-2.6-C-external-review.md), VERIFIED with no blockers; closing commit follows this metadata update |

A/B acceptance: 24 models, 240,000 score rows/classes, exact activity/constant
counts, pairing/statistics, ten byte-identical PNG/SVG reproductions. External
suite: 426 passed in 72.34 s. Original code/data/images are preserved; their
historical pending footer is superseded by
`results/research_dec28/figures/ab_diagnostics_v1/review_acceptance.json`.
Label overlap/optional rejection-path tests remain documented non-blockers.

C acceptance: eight C λ_max=0.3 runs and eight controls, MNIST/Fashion seeds
1–4. All eight trainings completed 60 epochs, exit 0; last Dec 25 at 13:23:21
Pacific. The independent evaluator matched 160,000 score vectors/classes,
including actual ties; rebuilt the local training data and split; checked
raw pairings, all 60 orders/schedule values and exact warm-up equality.
All sixteen checkpoints were loaded and verified against saved models/configs/
histories. Corrupted-gate/swapped-input negative controls were detected.

| Dataset | Mean loss ± sample SD (pp) | Mean switching reduction ± sample SD (%) | Within 1 pp |
|---|---:|---:|---:|
| MNIST | 0.105 ± 0.130 | 10.179 ± 0.165 | 4/4 |
| Fashion | −0.150 ± 0.260 | 7.744 ± 0.138 | 4/4 |

Validation only, n=4. No significance, causal gain, held-out, mapped/routed,
power/energy or novelty claim. No final method has been selected.

C review also confirmed the exact 24 intended registry cell changes, protected
A/B hashes, byte-identical bundle reproduction, twelve focused tests and
**438 full-suite tests in 19.40 s**. Reports/audit scripts remain preserved.
Acceptance record:
`results/research_dec28/03_confirmatory/method_C_v1/review_acceptance.json`.
The original summary/model checks/status/hash artifacts are not rewritten.

## Frozen historical review evidence

- A/B snapshot: `runs/research_dec28/audit/ab_diagnostics_review_snapshot.json`.
- C snapshot: `runs/research_dec28/audit/method_C_review_snapshot.json`, base
  `f64bb67`; all 54 recorded hashes and scoped diff matched before closure.
- C raw runs: `runs/research_dec28/02_penalty_sweeps/` with
  `{mnist,fashion}-s{1,2,3,4}-C-l0.3/` and matched `-ctrl-l0/` folders.
- C review bundle: `results/research_dec28/03_confirmatory/method_C_v1/`.
- Original A/B table: `results/research_dec28/03_confirmatory/confirmatory_summary_v1.json`.
  It remains unchanged; the separate C bundle contains the verified full A/B/C
  table and supporting model checks.
- C verifier logs/scripts: `runs/research_dec28/audit/dec28_26C_verifier_*`.

Those snapshots identify pre-acceptance documents; subsequent metadata updates
record the actual verdict and checkpoint checks. Reviewed code, numerical data,
images, original manifests and registry values remain unchanged after review.

## Non-blocking dispositions

- Pair/warm-up fault-injection test coverage is deferred, not a data failure.
- MNIST 0.10 versus 0.105 pp is formatting precision; original values unchanged.
- Fashion's negative mean loss is an observed difference, not a causal benefit.
- Developer code does not deserialize checkpoints; the independent reviewer
  did, and its report closes that limitation for this accepted bundle.
- Report absolute control constant shares with penalty results. Do not infer
  hardware pruning or energy from workload-constant gates.

## Next development and next handoff

Remaining: C plots/full three-method Step 3.2 analysis, consolidated Step 2.7
interpretation, Digits anchor, final selection/held-out evaluation, literature
and matched hardware work. Optional stress tests remain deferred.

The developer must prepare the next bounded implementation, initial test logs,
exact files/commit/diff hash, input/config/checkpoint/manifest references,
known limitations and designated report destination before marking READY.
No new ready scope is claimed here and no verification rerun is requested.
Keep scientific scope and historical baselines separate. Preserve failures and
source snapshots; never edit training sources/configs during active runs.
