# Shared development and verification handoff

Research plan: [December plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md). **No new READY review scope.**
Three-method software presentation is accepted. Next development: Step 1.4
matched Digits baseline for tool-based FPGA analysis; physical board optional.

## Workflow

This shell develops/tests and records evidence. Anoop launches the independent
verifier in a second shell after READY FOR INDEPENDENT VERIFICATION is stated.
No automatic sub-agents. Reviewer writes only the designated report and audit
scripts/logs under `runs/research_dec28/audit/`; no source/config edits, Git
mutations, training/job control or official-test access. Preserve user files.
Blockers return to the developer and require recheck. Commit only accepted
scopes on main; never push without Anoop asking.

## Accepted scopes

| Scope | Evidence |
|---|---|
| Workflow | `826f170`; [report](reviews/dec25-two-shell-workflow-review.md) |
| A/B presentation | `f64bb67`; [report](reviews/dec28-3.2-ab-diagnostics-external-review.md) |
| C confirmation | `199b1d9`; [report](reviews/dec28-2.6-C-external-review.md), sixteen checkpoints checked |
| Three-method software matrix/figures | [Report](reviews/dec28-3.2-three-method-analysis-external-review.md), VERIFIED with no blockers; closure commit follows |

The latest reviewer authored none of the new scripts/tests/bundle; it was the
same session that reviewed C and disclosed this. It independently rebuilt all
32 models, matched 320,000 score rows/classes, layer transitions and explicit/
observed constant/rule counts, including controls and C. Eight shared controls
count once; all 24 pairs, six groups, CSVs and tables match. All three budget
failures and six observed accuracy gains remain. Twelve images/data reproduce
byte-for-byte. Independent suite: **455 passed in 18.99 s**, seventeen focused.

Latest acceptance manifest:
`results/research_dec28/figures/abc_analysis_v1/review_acceptance.json`.
Original code/data/images/status/hash manifests remain unchanged; only closure
metadata records this acceptance. The old A/B-only main summary is archived.

## Limits and deferred notes

Validation-only logical switching, n=4: no final method selection, held-out,
hardware, energy, significance, causal gain or novelty claim. Observed constants
apply to the saved workload, not all inputs or physical pruning. Soft gaps reuse
archived soft accuracy. Fixed closing prose is valid for this immutable bundle
and must be reconsidered if inputs change. Marker overlap is presentation-only;
exact values remain in the tables. Future hardware-chain figures keep full
Step 3.2 open.

## Next development: Step 1.4 Digits anchor

Preserve the historical 192-bit encoder, 4×1,000 architecture and 1,077/270/450
train/validation/reserved split. New controls/candidates need their own frozen
protocol, provenance, deterministic order, scores/activity and seed matching.
Do not reuse historical exploratory metrics as new matched results. The 450
reserved Digits images were previously inspected and are not pristine test data.
MNIST/Fashion official tests stay locked.

The developer will prepare/test the runner and frozen controls, run a short
pilot/equivalence check, then feasible baselines. No sweep, final method or
hardware pair is selected in this closed software-presentation scope.
A new handoff must specify exact files/hashes, commands, artifacts, initial
checks/limitations and report destination before review. Do not launch a
verifier for a merely planned scope.

Full remaining-paper path: [checklist](PROJECT_CHECKLIST.md#remaining-path-to-the-new-paper-december-plan).
Simulation/synthesis/routing/vendor power estimates run on a computer; physical
board/electrical measurement are optional and never implied by proxy results.
