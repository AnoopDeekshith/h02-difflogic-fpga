# Shared development and verification handoff

Plan: [December execution plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md).

**Dec28 Step4.2 COMPLETE / independently VERIFIED within its saved-output and
methodology scope; no blocking findings.**
[Fresh external review](reviews/dec28-4.2-official-test-external-review.md)
recommends ACCEPT. All1,467 hashes/scoped diff match before/after at baseb53f7ff;
focused16 /1.38 s and full542 /20.36 s; three summary files rebuild identically.
Developer closure full542 /21.39 s. No official inference was repeated during
review or closure. No push.

## Authoritative acceptance and limits

Acceptance: `results/research_dec28/04_heldout/review_acceptance.json`.
Report SHA256:
`e5e4d3cd97127ba16d476f988cc652153e6cd3d29da9d4b84179b8294f365428`.
Original review snapshot:
`runs/research_dec28/audit/official_test_results_review_snapshot.json`, SHA256
`eb6e99337d9d78bfb11f91f352ed9988a565e2819c33dbd72215e4addc8e194c`.
Original code/tests, debug, execution/setup/acquisition records and all three
summary files retain reviewed bytes. Their historical READY/PENDING/blocked
labels describe creation stage; separate acceptance records the current verdict.

**Per-layer switching totals were not independently replayed.** Reductions are
computed from the saved original-run counts. The reviewer independently
checked counting methodology with a scalar oracle in24/24 synthetic cases.
All20 layer6 score-derived bounds/parity checks pass, but these are wide
consistency checks; layers1–5 have no corresponding saved-score check.
Do not describe accepted counts as independently regenerated.

Nonblocking findings/disposition:

- A consistently changed/rehashed switching count can pass --summarize. Actual
  files match event-log metrics hashes and the review snapshot. Comparing
  event hashes belongs in a future runner version; do not edit pinned code.
- Historical DNS error stays in status.json alongside status:complete; both
  failed attempts are preserved. The underlying earlier DNS cause is uncertain.
- Quote means0.4775 and−0.0625 at four decimals. Keep three-decimal reviewed
  Markdown unchanged. The4.1 freeze check's "held-out remains locked" line is
  historical wording, not current data status.
- Logs/exclusive folder/hashes support one recorded evaluation but cannot
  exclude an unlogged run elsewhere. No significance or novelty established.

## Accepted official-test evidence

Selection `results/selection.json` SHA256:
`a80bf5152e35ec38410599c8be9f5450b9c4147cd7dfdb588d07718b3c296242`.
Plan SHA256:
`64e50d43bf471cb946e2f8b9ca3b4653a8fa79f9b1d8a91f96fd064fa24a60e5`.
All872 selection inputs and nine pinned sources remain unchanged.

Attempt03 acquisition was performed by the earlier reviewer session on direct
user instruction. A different session performed final independent review.
Transfer provenance is retained in `acquisition_record.json`. Both official
10,000-example datasets have published-MD5/recorded-SHA256 checks, strict IDX,
threshold>=128,row-major784 and original order confirmed from raw bytes.

Exactly20 recorded starts/completions, once each in frozen order: MNIST four
controls+C+A; Fashion four controls+C, seeds1–4. Controls counted once. Final60
checkpoints; CPU one thread/batch256; no training. Saved200,000 hard and200,000
soft rows;971 hard ties use the lowest class. Original-run hard NumPy/PyTorch
agreement was inspected, not replayed by the reviewer. Per-model denominator
48,000×9,999=479,952,000; six layer totals retained.

| Cohort | Accuracy loss pp, mean ±sample SD | Logical reduction %, mean ±sample SD | Within1pp / failures |
|---|---:|---:|---|
| MNIST C primary | 0.1100 ±0.1564 | 10.159 ±0.138 | 4/4; none |
| MNIST A secondary | 0.4775 ±0.1778 | 25.814 ±0.301 | 4/4; none |
| Fashion C primary | −0.0625 ±0.2043 | 7.732 ±0.140 | 4/4; none |

All12 pairs pass based on saved counts. All four negative losses and all
positive losses remain. Eight copied-output corruptions rejected; seven code
mutations caught. No B/Fashion A expansion, held-out Digits or CIFAR result.

Evidence: `results/research_dec28/04_heldout/`,
`runs/research_dec28/04_heldout/official_test_v1/`,
`runs/research_dec28/audit/official_test_*`; independent audits use
`official_test_external_*`. All failed acquisitions, archived sources, original
snapshots and result hashes retained. [Walkthrough](steps/dec28-4.2-official-test-evaluation.md).
Closure logs: `official_test_closure_before.json`, `official_test_closure_full.log`,
`official_test_closure_preservation.json` under the audit directory.

## Next numbered step:5.1 — pending, after acceptance commit

Use the unchanged validation-frozen Digits pair:
`digits-s1-C-l0.3` against `digits-s1-baseline01`, seed1. Same4×1000
architecture, encoder, GroupSum, UART/interface/register structure; target
UP5K-SG48 at12MHz, head pipeline only (no layer pipeline), all270 ordered
validation inputs, no reserved450. Placement seeds1–3 stay fixed for later5.3.
Seed1 is predeclared, not the best seed; its3.66% logical margin may disappear
after mapping. Preserve weak/negative results; never substitute a seed or reuse
historical hardware as new evidence.

Step5.1 must preserve checkpoint/model/config/input/order identities, export
with the existing deterministic RTL flow, and compare every one of ten integer
scores plus predicted class across NumPy, hard PyTorch and RTL, including ties.
Verify installed toolchain versions and save actual commands/logs. Stop
downstream claims if bit-exactness fails. No new RTL/mapping/routing/timing/
power result has been produced in4.2 closure;5.2–5.5 remain pending.

Use the manual two-shell workflow: developer prepares/checks evidence, Anoop
launches an independent verifier. No automatic reviewers or documentation
sub-agents. After review, record findings/dispositions and commit on main;
never push unless asked. No official-test inference replay or --prepare/
--acquire/--run reset under the completed4.2 claim.

## Dec28 Step5.1 — accepted; next numbered step is5.2

Fixed hardware pair is unchanged: `digits-s1-C-l0.3` vs
`digits-s1-baseline01`, seed1, iCE40UP5K-SG48 at12MHz, head pipeline only,
all270 ordered validation vectors. Both frozen source model/config/checkpoint
and input/label hashes pass. `scripts/export_frozen_digits_pair.py` regenerates
the export to a new `runs/` path and refuses overwrite. Both control and C pass
270/270 scores/classes under Icarus13.0 and Verilator (developer logs5.38;
reviewer used5.49); independently
regenerated NumPy score/class vectors match the expected RTL files. Control
has1 tied row and C5; lowest class wins. No held-out/reserved image was opened.

Evidence summary: `results/research_dec28/05_hardware/step51_export_evidence.json`.
Walkthrough: `steps/dec28-5.1-digits-seed1-rtl.md`. Independent full suite542 /19.64 s.
Simulator logs point to `step51_digits_seed1`; evidence paths/hash inventory now
match that export. Reviewer confirms relevant RTL/vector files equal repro02.
The developer Verilator executable path was not captured. Raw outputs/logs are
under `runs/research_dec28/05_hardware/` and `runs/research_dec28/audit/step51_*`.
Tool availability checked: Icarus,
Verilator, Yosys, nextpnr-ice40 and icepack present; Radiant absent. The
independent reviewer accepted every RTL score/class and hash after correction
recheck. Acceptance record:
`results/research_dec28/05_hardware/step51_review_acceptance.json`. No mapped
activity, timing, board, power or energy measurement has been made here.

Review report:
`docs/reviews/dec28-5.1-digits-seed1-rtl-external-review.md`.
The independent reviewer checked sources/config/checkpoints/270-input order,
RTL+expected vectors for both models, simulator PASS logs and score/class ties.
Do not retrain or open held-out/reserved data; acceptance does not include
mapping, routing, timing, board tests or physical power/energy.

Read-only reproduction:

```bash
.venv/bin/python -m pytest tests -q
.venv/bin/python scripts/export_frozen_digits_pair.py \
  --out runs/research_dec28/05_hardware/step51_digits_seed1_external01
SIM=iverilog bash sim/run_sim.sh runs/research_dec28/05_hardware/step51_digits_seed1_external01/digits-s1-baseline01/rtl_head
SIM=iverilog bash sim/run_sim.sh runs/research_dec28/05_hardware/step51_digits_seed1_external01/digits-s1-C-l0.3/rtl_head
```

Use an unused export path. These are validation-only vectors. The historical
selection freeze and4.2 test acceptance stay unchanged.

## Bounded direction and remaining work

Accepted4.2 evidence concerns software held-out accuracy and saved ordered
logical switching, with the activity-replay limitation above. No mapped/glitch
activity, power/energy measurement, statistical significance, causal accuracy
improvement or verified novelty is established. Shared controls are not extra
seed observations. The ten Anoop-authored literature notes remain PENDING;
whole3.1 stays partial. Preserve presentation/rubric/notebook/study-plan files.
