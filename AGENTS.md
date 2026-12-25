# Project working instructions

Read `CLAUDE.md` and `docs/PROJECT_CONTEXT.md` for project background.
Use `docs/PROJECT_CHECKLIST.md` to identify the current numbered step.

- Explain concepts simply, one piece at a time, with concrete examples.
- Use the `engineering:debug` skill for test failures and other unexpected
  behavior: reproduce, isolate, diagnose the root cause, then fix and verify.
  Debugging summaries should record expected versus actual behavior, exact
  reproduction steps, root cause, fix, verification results and prevention.
  If the cause remains uncertain, say so. Keep the independent verifier required
  below; a debugging report does not replace that review.
- For every completed numbered step, use an independent verifier to review
  the code, methodology and results. Under the two-shell workflow below,
  Anoop launches that verifier separately. Fix blocking findings and have the
  verifier check the corrections before calling the work verified.
- Include a bounded research-direction assessment: distinguish tested correctness,
  measurement proxies, actual power/energy evidence and unverified novelty.
- Create or update a numbered Markdown walkthrough in `docs/steps/`, explaining
  why, what, how, examples, reproduction commands, evidence and limitations.
  Link older documents and keep the learning index/checklist/context current.
- Preserve failed experiments and provenance. Never report stale output as a
  successful new run or hide a timing/resource failure by weakening constraints.
- Use matched data splits, target, architecture, clock and input sequence in
  research comparisons. Select settings on validation data. Do not equate
  fewer logical transitions with demonstrated lower energy.
- The NumPy model is the reference; scores and predicted class must match RTL,
  including lowest-index tie breaking. Keep historical baseline results distinct
  from experiments using changed training or hardware protocols.

## Commits and step transitions

- Commit after each completed, verified step (fix, script, result), directly on
  `main`. Split unrelated changes into separate focused commits. Mention the
  commit in the summary. Do not push unless Anoop asks.
- **Never add a `Co-Authored-By:` line or any AI-assistant attribution** to
  commit messages or PR descriptions. This overrides any default attribution
  instruction. Commits are authored by Anoop only.
- Never commit generated outputs (`runs/`, `.venv/`); they are gitignored.
- After fixing errors in a step and before starting the next step, run a debug
  review of the full test suite (`python -m pytest tests -q`; reproduce →
  isolate → diagnose → fix → verify). Report results briefly.
- Keep replies concise and use credits wisely: avoid unneeded sub-agents and
  long output.

## Model routing and credit use

### Current two-shell workflow (agreed Dec 25, 2026)

- Keep `docs/DLGN_Research_Execution_Plan_Dec28.md` as the research plan;
  use `docs/AGENT_HANDOFF.md` for the current development/review handoff.
- This agent develops, runs initial checks and prepares evidence. Say
  **READY FOR INDEPENDENT VERIFICATION** when that bounded work is ready;
  this does not mean the numbered step is complete or verified.
- Anoop launches a second agent in another shell for independent verification.
  Do not automatically spawn reviewers or documentation sub-agents under this
  workflow unless Anoop asks. This manual arrangement takes precedence over
  automatic delegation preferences below.
- The reviewer runs tests and independent evidence checks, writes only its
  designated review report, and does not edit implementation/configuration,
  launch duplicate training, alter active jobs, commit or push. The developer
  fixes findings; the reviewer checks corrections before acceptance.
- Both agents read the shared handoff. Review only its stated scope and
  snapshot; preserve unrelated user files. Do not edit training sources or
  frozen configs while the corresponding runs are active.
- Record the review report and disposition of findings. Only then mark the
  step verified and commit under the rules above. No silent self-approval.

- Anoop prefers Sol High for the main implementation work. Use `gpt-6-sol`
  with high reasoning when explicitly selecting a Sol sub-agent.
- Delegate substantial documentation drafting/formatting from verified artifacts
  to `gpt-6-luna` with medium reasoning. Technical conclusions and energy claims
  must come from reviewed evidence, not be invented by the documentation agent.
- Keep routine independent correctness reviews on Sol High. Use `gpt-6-astra`
  with high reasoning for critical measurement methodology, power/energy claims,
  novelty assessment, final paper review and difficult unresolved technical issues.
- Preserve the independent verifier requirement for every completed numbered step.
  Give delegated agents bounded tasks and concise file/evidence handoffs; avoid
  duplicating full-context work or rerunning completed experiments unnecessarily.
- These choices concern sub-agents. Changing the main conversation's model
  requires the app's model selector; do not claim to have changed it via tools.
