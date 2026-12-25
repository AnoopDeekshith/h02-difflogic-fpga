# Independent review — Dec 25 two-shell workflow documentation

Date: December 25, 2026, Pacific. Reviewer: a verifier shell launched by Anoop.

**Verdict: VERIFIED for the workflow-documentation scope only.** There are no
blocking findings. Four non-blocking findings are listed below. This report does
**not** review Method C results. The handoff correctly marks those as RUNNING:
5 of the 8 C runs are in progress and the final C review is not ready. Nothing
here completes Step 2.6.

## Scope reviewed

From `docs/AGENT_HANDOFF.md`, section "READY FOR INDEPENDENT VERIFICATION —
workflow documents only":

- **Files:** `AGENTS.md`, `docs/DLGN_Research_Execution_Plan_Dec28.md`,
  `docs/PROJECT_CONTEXT.md`, `docs/PROJECT_CHECKLIST.md`, and the untracked
  `docs/AGENT_HANDOFF.md`.
- **Base HEAD:** `8f43a8d1c611ab5ab464839f58528776bc0fcaa1`.
- **Snapshot:** `runs/research_dec28/audit/two_shell_workflow_snapshot.json`.

**Reviewer independence.** This verifier session wrote the earlier Step
2.1–2.6 A/B code and documents in commits `d2c972e`, `3d84426`, `63888d6` and
`e270ec8`. It did not write the files under review, which come from the
developer shell's `5889eb2`, `8f43a8d` and the uncommitted edits. Independence
therefore holds for this documentation scope. See finding 4 about the final
C review.

## Checks performed

Script: `runs/research_dec28/audit/dec25_workflow_review_checks.py`, run with
`.venv/bin/python -I`. Its output is in
`runs/research_dec28/audit/dec25_workflow_review_checks.log`.

| Check | Result |
|---|---|
| HEAD equals the snapshot base | pass (`8f43a8d`) |
| SHA-256 of all 5 scoped files equals the snapshot | pass, 5/5 |
| SHA-256 of `git diff HEAD --` over the 4 tracked files equals `84c7e105…37b1` | pass |
| `git diff --check` on the scoped diff | clean |
| Trailing whitespace or control characters | none in the diff. Lines 4–7 of the plan end in spaces, but those lines are already in HEAD and are Markdown line breaks |
| Local Markdown links in all 5 files resolve | pass, 0 broken |
| No code or config change in the working tree | pass. Only the scoped docs, the live `run_registry.csv`, and Anoop's own presentation, PDF, notebook and plan files are changed |
| Registry diff | 5 appended rows only, one for each running C run (status `running`). No existing row changed |
| Source freeze for active runs | pass. All 9 archived sources of each of the 5 running C jobs are byte-identical to the current tree |
| Facts stated in the handoff | pass. Commits `8f43a8d` and `5889eb2` exist with no co-author lines. `step26-C-launch-pytest.log` reads "406 passed in 42.18s". `reviews/dec28-2.6-C-launch-debug.md` exists. The queue and retry files exist, and the queue lists the 8 frozen C run IDs. 5 training processes are live |

**Not performed, by design:** no full test suite run (this is a documentation-only
scope, as the handoff specifies), no training, no test-data access, no Git
changes, and no review of C results.

## Consistency with Anoop's two-agent request and existing rules

- **Independent verification is preserved.**
  - The AGENTS.md rule still requires an independent verifier for every
    numbered step. It now says Anoop launches that verifier.
  - The states DEVELOPING / RUNNING → READY → CHANGES REQUESTED / VERIFIED →
    COMMITTED forbid self-approval.
  - "Ready" is explicitly not "complete" in AGENTS.md, the plan, PROJECT_CONTEXT,
    the checklist and the handoff.
- **Source freeze.** AGENTS.md says "Do not edit training sources or frozen
  configs while the corresponding runs are active". The handoff's reviewer
  restrictions say the same, and the live check above confirms it holds.
- **Data lock.** The handoff forbids opening locked test data. The plan's
  validation-only selection rules are unchanged.
- **Commit rules.** The AGENTS.md "Commits and step transitions" section,
  including the no-co-author rule and "do not push unless Anoop asks", is
  unchanged. The new text adds only "commit under the rules above" after
  acceptance.
- **Plan Step 9.2** already limits reviewers and sub-agents to cases Anoop
  approves. The Dec 25 update is consistent with it.
- **Unrelated user files** are preserved and stay out of scope.

## Non-blocking findings

1. **The AGENTS.md headings make ownership ambiguous** (`AGENTS.md`, the new
   subsection at the start of "## Model routing and credit use").
   - The new `### Current two-shell workflow` subsection comes first, and the
     older bullets about sub-agent models follow it with no heading of their
     own: Sol High, Luna documentation delegation, and Astra/Sol reviews.
   - A reader can take "Delegate substantial documentation drafting … to
     `gpt-6-luna`" and "Keep routine independent correctness reviews on Sol
     High" as part of the two-shell workflow.
   - The precedence sentence resolves the conflict, but the layout invites
     misreading.
   - *Suggestion:* add a heading before those bullets, such as
     `### Sub-agent model routing (only when Anoop requests delegation)`.
2. **What the reviewer may write is described differently.**
   - AGENTS.md says the reviewer "writes only its designated review report".
   - The handoff also allows "generated audit scripts/logs under
     `runs/research_dec28/audit/`", and this review relied on that.
   - *Suggestion:* add the audit-log allowance to AGENTS.md.
3. **Git limits are described differently.**
   - AGENTS.md: the reviewer does not "commit or push".
   - The handoff: no "Git mutations" at all, which is stricter.
   - *Suggestion:* use the handoff's wording in both places. This is not a
     conflict in practice, since the stricter rule applies.
4. **The final C review needs a reviewer that did not write the code** (handoff,
   "Report destination for final C review").
   - The C-result review will check `scripts/summarize_penalty_confirmatory.py`,
     `scripts/summarize_penalty_discovery.py`, `dlgn/penalties.py` and
     `scripts/run_penalty_training.py`.
   - This verifier session wrote that code and the earlier Step 2 records.
   - *Suggestion:* Anoop should launch the C-result review in a **fresh**
     session that has no history from that development work. Alternatively,
     the report should state this authorship and recompute every result with
     its own evaluator, without reusing those scripts as the oracle.
   - Minor and optional: the Dec 25 update sits under plan Step 9.3, "Conserve
     the included usage allowance", but belongs more naturally with Step 9.2,
     "Model handoff protocol".

## Bounded research assessment

These changes affect process only. No code, configuration, training source,
data split, metric or result changed, so no research claim is strengthened or
weakened. Logical-switching, mapped-proxy, power/energy and novelty
distinctions are unchanged. No Method C result exists yet. Once all 8 runs
finish, the C review must recompute everything for itself, as the handoff's
"Independent verification requirements" describe.

## Disposition

Returned to the developer. No changes are required before committing this
documentation scope. Findings 1–4 are optional improvements. If the developer
edits the scoped files, a new snapshot hash and a short recheck are needed.
This report was written by the verifier; nothing was committed.
