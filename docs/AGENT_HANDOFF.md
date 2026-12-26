# Shared development and verification handoff

Plan: [December execution plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md).

**Dec28 Step 2.6 Digits independently VERIFIED; no blocking findings.**
[External review](reviews/dec28-2.6-digits-confirmation-external-review.md):
all six checks accepted; 1,170 hashes and scoped diff match before/after review
at base `dba8258`. Independent focused16 /0.52 s; full492 /20.31 s.
Acceptance: `results/research_dec28/03_confirmatory/digits_v1/review_acceptance.json`.
Original plan/config/numeric artifacts and protected readiness labels preserved.

C:3.856 ±0.404% learned-gate reduction, loss−0.185 ±0.642 pp,4/4 budget.
A:16.715% /1.481 pp,1/4; B:1.620% /0.093 pp,3/4. All failures/gains retained.
C loses +1,+1,−2,−2 predictions out of270; budget coarse, no significance.
A/control reproduce historical step4.5; never pool as extra seeds.
README restoration accepted; original hashes and discovery acceptance intact.

## Next bounded work

Step1.5 baseline-quality/protocol table from accepted controls only. Keep seed0
discovery separate from paired seeds1–4; CIFAR explicitly deferred. No training,
selection, reserved/official-test inference or hardware/energy claim here.

Developer implements and checks; Anoop launches reviewer in second shell.
No automatic reviewers. Commit verified scope on main, never push unless asked.
Preserve unrelated presentation/rubric/notebook/study-plan files.

After Step1.5 review: primary literature3.1, validation selection/hash freeze4.1,
locked official tests4.2, matched Digits hardware5.1–5.5, archive/final audit.

Developer transition/debug review: `.venv/bin/python -m pytest tests -q`
passed **492 tests in 20.70 s**; no failure to reproduce/isolate or fix.
Log: `runs/research_dec28/audit/digits_confirmation_closure_pytest.log`.
