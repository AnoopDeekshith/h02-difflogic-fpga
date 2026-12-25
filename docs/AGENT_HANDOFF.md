# Shared development and verification handoff

Research plan: [December 28 execution plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md). Current step: **Dec28 2.6**, Method C
confirmation. This file coordinates two shells; it does not replace the plan.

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

- Recorded Dec 25, 2026. Last committed development checkpoint: `8f43a8d`
  (launch record), following `5889eb2` (reviewed C configs).
- C λ_max=0.3, MNIST/Fashion seeds 1–4, 60 epochs, five CPU workers. All
  eight configs are frozen. Optional λ_max=1.0 stress tests deferred.
- Five jobs launched, three queued at launch; inspect live status for current
  progress. Final C result review is **not ready** until all eight complete.
- Prior initial full suite: **406 passed in 42.18 s**;
  `runs/research_dec28/audit/step26-C-launch-pytest.log`. Prior launch-only
  independent review is in [the debug record](reviews/dec28-2.6-C-launch-debug.md).
  It is not a review of final C results.
- This workflow-documentation change is uncommitted and awaiting external
  review; no numbered research step is completed by creating this handoff.

Active batch evidence, under `runs/research_dec28/02_penalty_sweeps/`:

- `queue_batch3_C.txt`, `batch3_C_launch_retry01.json`,
  `queue_batch3_C_retry01.log`, `queue_logs/<run_id>.out`;
- `{mnist,fashion}-s{1,2,3,4}-C-l0.3/`: status, config/source snapshots,
  history, checkpoint, validation scores/classes and eventual manifest;
- matched controls: `{mnist,fashion}-s{1,2,3,4}-ctrl-l0/`.

Check every run status; the queue wrapper does not propagate worker failure.
Do not treat the old A/B-only summary as a completed C summary.

## READY FOR INDEPENDENT VERIFICATION — workflow documents only

This bounded scope is ready now: `AGENTS.md`,
`docs/DLGN_Research_Execution_Plan_Dec28.md`, `docs/PROJECT_CONTEXT.md`,
`docs/PROJECT_CHECKLIST.md`, and this handoff file. Base HEAD: `8f43a8d`.
Exact file hashes and scoped diff hash are recorded in
`runs/research_dec28/audit/two_shell_workflow_snapshot.json`.
Initial checks: scoped diff whitespace and local Markdown links. No code,
experiment configuration, training source or result was changed for this
workflow update. Reviewer acceptance is still pending; do not commit yet.
Review consistency with Anoop's manual two-agent request and preservation of
independent verification, source freeze, data lock and commit rules.
Write `docs/reviews/dec25-two-shell-workflow-review.md`.

## Developer checklist before changing status to READY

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
For this initial workflow-documentation review only, use
`docs/reviews/dec25-two-shell-workflow-review.md`.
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
scope. If final C results are still RUNNING, say they are not ready; you may
review the initial workflow documentation separately and label that limited
scope explicitly. Do not call Step 2.6 complete based on a launch review.
```

## Review return

No external report received under this workflow yet. Anoop can give this
shell the report path after the second agent finishes; the developer will
read it, fix findings, and provide a correction handoff for recheck as needed.
