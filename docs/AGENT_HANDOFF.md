# Shared development and verification handoff

Research plan: [December plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md).
**ACCEPTED: Dec28 Step 2.5 Digits discovery only.**
Base commit `94d6bad`; external report VERIFIED, no blockers (476 tests).
Acceptance recorded separately; next work is frozen Digits seed1–4 confirmation.
A confirmation has historical exposure and is reproducibility only.
No confirmation or final hardware pair selected. Physical board optional.

## Workflow and accepted scopes

Developer implements/tests; Anoop launches the separate verifier after READY.
No automatic sub-agents. Reviewer writes only its designated report and audit
scripts/logs; no source/config/result/registry/snapshot changes, Git mutations,
duplicate training, job control or official-test access. Preserve unrelated
presentation/PDF/notebook files. Blockers need correction/recheck. Commit only
accepted scopes on main; never push unless Anoop asks.

| Scope | Accepted evidence |
|---|---|
| Workflow | `826f170`; [report](reviews/dec25-two-shell-workflow-review.md) |
| A/B software presentation | `f64bb67`; [report](reviews/dec28-3.2-ab-diagnostics-external-review.md) |
| C confirmation | `199b1d9`; [report](reviews/dec28-2.6-C-external-review.md) |
| Three-method software presentation | `2e7f711`; [report](reviews/dec28-3.2-three-method-analysis-external-review.md) |
| Digits baseline/runner | `94d6bad`; [report](reviews/dec28-1.4-digits-baselines-external-review.md), 466 tests in 17.68 s |

All five Digits controls and validation inputs exactly reproduce historical
step 4.3/4.5 controls: reproducibility only, not extra seeds. Their accepted
source/config/numeric files remain unchanged. Reserved 450 were historically
inspected; they are not pristine held-out evidence. Official MNIST/Fashion
tests remain locked. Baseline non-blockers remain recorded in its acceptance.

## Exact current review scope

Report destination: `docs/reviews/dec28-2.5-digits-discovery-external-review.md`.
Read [walkthrough](steps/dec28-2.5-digits-discovery.md) and
[launch debug record](reviews/dec28-2.5-digits-launch-debug.md).
Snapshot: `runs/research_dec28/audit/digits_discovery_review_snapshot.json`.
Check every recorded hash and scoped diff before/after review. The snapshot
covers current source/config/results/docs, raw artifacts and protected accepted
evidence. Base HEAD must be `94d6bad`.

- New scripts: `prepare_digits_discovery.py`, `check_digits_discovery.py`,
  `run_digits_job.py` under `scripts/`; `tests/test_digits_discovery.py`.
- Twelve configs: `configs/research_dec28/digits_v1/discovery/`.
- Frozen plan/complete summary: `results/research_dec28/02_penalty_sweeps/digits_v1/`.
- Thirteen new registry rows, current status/learning docs, launch-failure debug.
- Raw models/launch manifests/logs:
  `runs/research_dec28/02_penalty_sweeps/digits_v1/`.
  Accepted control: `runs/research_dec28/01_benchmarks/digits_baseline/digits-s0-baseline01`.

Twelve models: methods A/B/C ×0.01/0.03/0.1/0.3, seed 0, all 60 epochs, the
accepted Digits split/encoder/architecture/optimizer/order. Eleven training
sources unchanged. A/B constant; C epochs 1–12 zero, 13–36 ramp, 37–60 hold.
Settings were frozen before launch. Lowest hard toggles among ≤1 pp loss;
ties prefer higher correct count, then smaller coefficient. At 270 images,
losing 2 correct passes, losing 3 fails. Keep descriptive 0.5 pp/0 pp thresholds.
Conditional 0.003/0.001 extension required if a method's 0.01 fails; none triggered.

## Independent evidence checks requested

1. Rebuild raw split/encoder and all 12 hard models independently. Match all
   3,240 candidate score rows/classes, lowest-index ties, counts and layer/total
   activity, plus 270 control rows. Denominator 4,000×269=1,076,000; same ordered
   validation workload. Reserved images must not be inferred on.
2. Check frozen source/config/control hashes, archives/manifests, every checkpoint
   against JSON/config/history and Adam 660 steps, and soft/hard inference.
   Verify matched initialization/wiring, all 60 data orders, raw/weighted/objective
   arithmetic, exact schedules and full C first 12-epoch equality except time.
   Examine positive-penalty implementation, not just saved result consistency.
3. Recompute all 12 points and selection: A0.3 (247/270,0.741pp,17.173% reduction),
   B0.01 (249/270,0pp,2.344%), C0.3 (249/270,0pp,3.764%). Retain all four failing
   points and one negative loss. Control 249/270,373910 toggles. These are
   discovery choices only; no confirmation/hardware/causal/energy claim.
4. Check original `launch01.json` remains failed, C0.03 failed before `run()`
   with no model folder/epoch, and original traceback/log remain. Failure has a
   separate no-metrics row `digits-s0-C-l0.03-launch01-failed`. Same-config retry
   through unique-log adapter completed 60 epochs; retry manifest records adapter
   hash before launch. Original trainer source stays frozen. Review deterministic
   collision reproduction and atomic unique-log prevention tests.
5. Registry audit: all 76 earlier rows/cells unchanged, exactly 13 new execution
   rows: 12 complete models and 1 pre-training failure. Derived loss/reduction/
   budget fields filled only for 12 new completed rows; original raw rows retained.
   Prior bytes/deltas are `runs/research_dec28/audit/digits_discovery_registry_*`.
6. Rebuild checker into a fresh folder (three files should reproduce byte for
   byte). Run focused/full tests once. Developer: 10 focused, **476 passed
   in 19.17 s** final suite; logs `runs/research_dec28/audit/digits_discovery_*`.
   Tests use synthetic records/stubs, not raw research-run dependencies.

```sh
.venv/bin/python scripts/check_digits_discovery.py --out runs/research_dec28/audit/digits_discovery_external_checker01
.venv/bin/python -m pytest tests/test_digits_discovery.py -q
.venv/bin/python -m pytest tests -q
```

Keep reviewer scripts/logs under `runs/research_dec28/audit/` with distinct
`digits_discovery_external_*` prefix. Do not regenerate frozen configs/plan,
retrain or alter current evidence. Record reviewer independence and limitations.

## Remaining gates — no omissions

After discovery acceptance/commit, freeze selected configs for seeds 1–4 and
confirm without retuning. Step 1.5 baseline-quality table, Step 3.1 primary-source
literature, final software selection/hash freeze and held-out evaluation remain
open. Then new Digits RTL/mapped/routed/timing/glitch and supported power-tool
checks, same-pair figures/tables/provenance and final independent audit.
CIFAR remains explicitly deferred under Anoop's prior decision. Board/electrical
measurements optional. Logical switching is not energy, significance or novelty.
See [full checklist](PROJECT_CHECKLIST.md#remaining-path-to-the-new-paper-december-plan).
