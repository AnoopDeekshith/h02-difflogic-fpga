# Shared development and verification handoff

Research plan: [December 28 execution plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md). Current work: **Dec28 3.2 A/B plots and
diagnostics ready for review**; Step 2.6 C confirmation trains separately.
This file coordinates two shells; it does not replace the plan.

## Ownership and acceptance

| Role | Work | Writes |
|---|---|---|
| Developer (this shell) | Implement, debug, run initial tests/experiments, prepare evidence, fix review findings | Implementation, configs, summaries, walkthroughs and this handoff |
| Independent verifier (Anoop's second shell) | Review code/methodology, run tests and independent result checks; recheck corrections | Only the designated review report; generated audit scripts/logs under `runs/research_dec28/audit/` |

No automatic sub-agent launches under this manual workflow. The developer
does not accept its own work as independently verified. Reviewer test runs
must not change implementation or frozen configs, relaunch training, stop
jobs, open locked test data, or perform Git mutations. Preserve unrelated
presentation, PDF, notebook and study-plan files.

Use these states: **DEVELOPING / RUNNING → READY FOR INDEPENDENT VERIFICATION
→ CHANGES REQUESTED or VERIFIED → COMMITTED**. Findings return to the
developer; the verifier rechecks fixes. Do not mark a whole numbered step
complete merely because a launch or part of the implementation passed.

## Current handoff: RUNNING — final C results not ready

- Recorded Dec 25, 2026. Last committed checkpoint: `826f170` (externally
  verified workflow), after `8f43a8d` (launch) and `5889eb2` (C configs).
- C λ_max=0.3, MNIST/Fashion seeds 1–4, 60 epochs, five CPU workers. All
  eight configs are frozen. Optional λ_max=1.0 stress tests deferred.
- Five jobs launched, three queued at launch; inspect live status for current
  progress. Final C result review is **not ready** until all eight complete.
- Prior initial full suite: **406 passed in 42.18 s**;
  `runs/research_dec28/audit/step26-C-launch-pytest.log`. Prior launch-only
  independent review is in [the debug record](reviews/dec28-2.6-C-launch-debug.md).
  It is not a review of final C results.
- The initial workflow scope was accepted in
  [the external report](reviews/dec25-two-shell-workflow-review.md) and
  committed as `826f170`. Its four optional suggestions remain recorded;
  no blocking finding was raised. The current uncommitted work is the new
  plots/diagnostics scope below, not an accepted C result.

Active batch evidence, under `runs/research_dec28/02_penalty_sweeps/`:

- `queue_batch3_C.txt`, `batch3_C_launch_retry01.json`,
  `queue_batch3_C_retry01.log`, `queue_logs/<run_id>.out`;
- `{mnist,fashion}-s{1,2,3,4}-C-l0.3/`: status, config/source snapshots,
  history, checkpoint, validation scores/classes and eventual manifest;
- matched controls: `{mnist,fashion}-s{1,2,3,4}-ctrl-l0/`.

Check every run status; the queue wrapper does not propagate worker failure.
Do not treat the old A/B-only summary as a completed C summary.

## READY FOR INDEPENDENT VERIFICATION — Step 3.2 A/B subset

Base HEAD: `826f170`. Exact file hashes (including untracked code/results),
scoped diff hash and reference hashes are in
`runs/research_dec28/audit/ab_diagnostics_review_snapshot.json`.
Freeze this scope while review runs; live C progress is outside the snapshot.

Implementation and tests:
- `scripts/analyze_penalty_models.py` — streamed golden NumPy diagnostics,
  input/provenance validation, exact comparisons and CSV/JSON export;
- `scripts/plot_penalty_diagnostics.py` — five PNG/SVG figures;
- `tests/test_penalty_diagnostics.py` — twenty focused cases.

Results: `results/research_dec28/figures/ab_diagnostics_v1/`, including
`diagnostics.json`, `layer_diagnostics.csv`, `paired_tradeoffs.csv`,
`status.json`, and `plots/` with ten image files plus their manifest.
The preserved failed attempt is
`results/research_dec28/figures/ab_diagnostics_v1_failed_attempt01/status.json`.
Documentation: this handoff, context, checklist, learning index,
`docs/steps/dec28-3.2-ab-plots-and-diagnostics.md`,
`docs/reviews/dec28-3.2-ab-diagnostics-debug.md`, and the appended Step 3.2
entry in `results/research_dec28/step_log.md`.

Scope: **24 completed confirmation models**, MNIST/Fashion × seeds 1–4 ×
control/A/B. Candidates remain A λ=0.1 and B λ=0.03. Recomputed all 240,000
validation score vectors/classes, exact per-layer/total toggles, correct
counts, denominators and sixteen paired trade-offs. Constant-gate and rule
diagnostics are new. Discovery figure separately uses all 24 existing
seed-0 A/B/C grid points; those model outputs were previously independently
verified, not re-evaluated by this script. No C confirmation, test evaluation,
mapping, power, energy, causality or novelty claim is included.

Developer checks:
- Focused: twenty passed in 1.15 s.
- Full suite: **426 passed in 98.93 s**;
  `runs/research_dec28/audit/ab_diagnostics_full_pytest.log`.
- Successful diagnostic log:
  `runs/research_dec28/audit/ab_diagnostics_developer_attempt02.log`.
- Environment: `runs/research_dec28/audit/ab_diagnostics_environment.json`.
- All five final PNGs inspected; discovery/constants inspected again after
  aligning axes and moving a legend. The full suite preceded those layout-only
  changes. Final rendering completed without warnings:
  `runs/research_dec28/audit/ab_diagnostics_render_attempt02.log`.
- Debug record preserves the failed API-integration attempt and first layout;
  no original training source/config or completed artifact was modified.

Verifier tasks:
1. Check snapshot hashes and the bounded scope. Review both new scripts/tests.
2. Run `.venv/bin/python -m pytest tests -q` once; independently reconstruct
   the 24 models' scores, classes, per-gate changes, constants and rule counts
   from saved model JSON and ordered validation inputs. Use your own NumPy
   evaluator, not `stream_diagnostics` or the golden helper as the sole oracle.
3. Verify all 16 pairs, every plotted seed and failed budget point; recompute
   sample means/SD, units and denominators. Compare CSV/JSON to PNG/SVG plots.
   Check the discovery plot retains all grid points and selection is unchanged.
4. Check observed constants are workload-specific; IDs 0/15 count only explicit
   constant truth tables. Reused soft-correct counts are not a new soft-model
   evaluation. No synthesis pruning or energy inference is justified.
5. Check input hashes, archived provenance and failure preservation. Do not
   open locked test data or touch running C sources, configs or jobs.
6. Report blockers with reproduction/evidence or VERIFIED for this A/B subset.
   Full Step 3.2 and Step 2.6 remain incomplete. A verifier should not have
   authored the new scripts under review; disclose any relevant prior role.

Report destination: `docs/reviews/dec28-3.2-ab-diagnostics-external-review.md`.
Only write that report and generated audit scripts/logs under
`runs/research_dec28/audit/`; no implementation/config or Git mutations.
No commit of this new scope before acceptance and recheck of blocking fixes.

## Developer checklist for eventual C-result handoff (separate scope)

1. Confirm all eight runs complete at 60 epochs; preserve any failed attempt.
2. Run `scripts/summarize_penalty_confirmatory.py` after completion; resolve
   matching/protocol problems. Keep validation and held-out data separate.
3. Run appropriate regression tests; record exact commands, counts and logs.
4. Update results, numbered walkthrough, context, checklist and step ledger.
5. Record exact review scope: base/head commit, relevant uncommitted files
   and diff SHA-256, config/checkpoint/manifest hashes, run IDs, expected
   outputs and remaining limitations. HEAD alone is insufficient for dirty
   work. Do not require the reviewer to rediscover the whole project.
6. Freeze the review scope while verification runs. Active training may
   continue outside that scope; it does not supply final evidence for review.
7. Set READY and tell Anoop to invoke the second agent with the prompt below.

Current code/evidence relevant to eventual C review:
`dlgn/penalties.py`, `scripts/run_penalty_training.py`,
`scripts/summarize_penalty_confirmatory.py`,
`scripts/summarize_penalty_discovery.py`, `tests/test_penalties.py`,
`tests/test_penalty_confirmatory.py`, frozen C configs and per-run artifacts.
Review the new C results; prior A/B verification remains documented separately.

## Independent verification requirements

- Review only the declared snapshot. If handoff is RUNNING, report that final
  result verification is pending; do not label it a pass or rerun training.
- Run `.venv/bin/python -m pytest tests -q` once for a ready code/result
  handoff; add focused independent checks where useful, rather than repeating
  completed long experiments. Documentation-only scope needs consistency,
  link and diff checks, not a new full training or test run.
- Check paired controls, split/preprocessing, initialization/connectivity,
  every epoch's data order, evaluation order, C schedule and warm-up identity,
  source/config/checkpoint provenance, final-epoch rule and official-test lock.
- Independently reconstruct NumPy hard scores/classes (lowest-index ties),
  correct counts and settled transitions for the declared models/workload;
  do not merely trust metrics or reuse the same aggregation as the only oracle.
- Recompute paired accuracy loss, toggle reduction, sample mean/SD and
  all-seeds ≤1 pp verdict, retaining failing seeds and negative findings.
- Keep logical switching, mapped proxies, vendor power estimates, electrical
  energy measurements and novelty claims distinct. No C energy claim exists.
- Report blockers with file/line or artifact references, exact reproduction,
  expected/actual behavior, and checks performed versus not performed.

Report destination for final C review:
`docs/reviews/dec28-2.6-C-external-review.md`.
The initial workflow-documentation report is already accepted/committed;
do not overwrite it. A fresh C reviewer session is preferred because the
workflow reviewer disclosed authoring earlier penalty code.
Reviewer verdicts: **CHANGES REQUESTED** or **VERIFIED for [explicit scope]**.
The developer records the accepted report and closes/commits the step after
all blocking findings have been rechecked. Do not invent a verdict if review
has not happened.

## Prompt for the second shell

```text
Work in /Users/anoopdeekshithr/h02-difflogic-fpga as the independent verifier.
Read AGENTS.md and docs/AGENT_HANDOFF.md first. Review only the ready scope
and exact snapshot recorded there. Keep implementation/configs and Git
read-only; write only the designated review report and generated audit logs.
Do not relaunch training, alter active jobs or open locked official test data.
Check code, methodology and results independently, run the appropriate tests,
and report blockers with reproduction/evidence or VERIFIED for the bounded
scope. Current ready work is the Step 3.2 A/B plots/diagnostics subset; use
the report destination given there. Final C results are a separate running
scope, not ready for review. Do not call Step 2.6 complete from this review.
```

## Review return

Workflow documentation: accepted and committed as `826f170`. New Step 3.2
A/B diagnostics: external report pending. Anoop can give this shell the report
path after the second agent finishes; the developer will read it, fix
findings, and provide a correction handoff for recheck as needed.
