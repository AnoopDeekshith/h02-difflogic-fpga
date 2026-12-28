# Shared development and verification handoff

Plan: [December execution plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md).

## Step5.1 artifact access for Linux

At Anoop's explicit request, Git now includes both portable `rtl_head`
folders under `runs/research_dec28/05_hardware/step51_digits_seed1/`.
All34 included source/vector/parameter/log files match the original accepted
export hashes. `simv` and `obj_dir/` remain ignored; rebuild simulator products
in a scratch copy on Linux. Other runs, source checkpoints and transfer
archives remain local. See the [access instructions](steps/dec28-5.1-digits-seed1-rtl.md#access-the-frozen-exports-on-linux).
This distributes existing accepted artifacts; it does not advance Step5.4
or represent a new review, simulation, power/energy result, or novelty claim.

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

## Dec28 Step5.2 — matched mapping/activity accepted

Base: `57bc004`. Fixed pair remains `digits-s1-baseline01` and
`digits-s1-C-l0.3`, seed1. Run the 270 validation vectors in original order at
12MHz and initiation interval1 through the standalone head-only core. Do not
read reserved or official-test data, change the pair, or retrain.

Developer runner: `scripts/capture_frozen_digits_mapped_pair.py`. It checks the
Step4.1 model/checkpoint/config/input/label hashes and the Step5.1 accepted
selection/evidence, runs self-checking zero-delay RTL, verifies layer states
and transition masks against NumPy, maps with Yosys `synth_ice40 -device u`,
and checks mapped scores/classes and unique-net-bit activity. It refuses to
overwrite an output folder.

Independently reviewed output:
`runs/research_dec28/05_hardware/step52_mapped_pair_repro03/pair_summary.json`.
Tracked evidence:
`results/research_dec28/05_hardware/step52_mapped_activity_evidence.json`.
Walkthrough: `docs/steps/dec28-5.2-mapped-activity.md`. Control/C RTL layer changes are
379,602/365,710 over 1,076,000 opportunities (−3.660%). Mapped resources are
2,908/2,867 LUT4, 339/338 FF, 123/123 carry, and 3,565/3,523 unique net bits.
The common burst has 398,626/394,112 known net-bit changes (−1.132%);
unknown changes are zero. This is zero-delay activity and resource evidence,
not timing, physical glitches, power or energy. Yosys0.63 and Icarus13.0 paths,
versions, commands and hashes are in per-model manifests.
The review report accepts the run within this scope with no blockers:
`docs/reviews/dec28-5.2-mapped-activity-external-review.md`. It reports 542
tests passed, 152 snapshot hashes matched, zero RTL-layer state mismatches,
and zero mapped-net toggle mismatches.

The first runner attempt stopped at report summarization after a good control
map because the script read `known_toggles` from the wrong JSON level. Root
cause/fix are recorded in `pair_summary.json`; the failed attempt is preserved
in `runs/research_dec28/05_hardware/step52_mapped_pair/`. The accepted report
has four findings: N1 is resolved by the tracked evidence file; N2 is explained
in the walkthrough with per-net and per-LUT averages; N3 is resolved by moving
debug history to the step log and removing the fixed note from pair summaries;
N4 is resolved with pair-specific matched-control text in new manifests.
Correction run `repro04` produced byte-identical mapped netlists and identical
counts to the reviewed `repro03` run.

Reproduction command (choose a fresh output folder):

```bash
.venv/bin/python -u scripts/capture_frozen_digits_mapped_pair.py \
  --out runs/research_dec28/05_hardware/step52_mapped_pair_external01
```

Do not rerun into any existing folder. Step5.1 remains independently accepted
and committed.

## Dec27 — Step5.3 independently accepted

The frozen seed1 Digits control/C board-top pair was routed with nextpnr-ice40
0.11.1_2 on iCE40UP5K-SG48 at12MHz for placement seeds1–3. All six route
checks pass. The seed1 SDF captures reroute to bit-identical archives and pass
8/8 UART replies in both timed and zero-delay modes. Details and hashes are in
`results/research_dec28/05_hardware/step53_place_route_evidence.json`; the
walkthrough is `docs/steps/dec28-5.3-place-route-timing.md`.

The review is in `docs/reviews/dec28-5.3-place-route-external-review.md`.
The initial review accepted routes, timing, resources and raw counts, and held
closure for text findings B1/B2. The correction recheck accepted the core,
UART, clock and total breakdown, core/UART latency scopes, clearer route
estimates and the reviewer one-image placement replay with its limit. The
reviewer checked all corrected counts and percentages against existing raw
captures/replay logs; all542 tests pass. No code, configuration, routes or
captures changed for the text corrections, and no rerun was needed.

The reviewer snapshot is `runs/research_dec28/audit/step53_external_hash_before.txt`
(SHA256 `9a1d08dda1afacab6679b728a2f3917bce11fe38f5e6b89bbd3f8d1883be47f5`);
`step53_external_hash_after.log` records that all196 hashes matched. Future
handoffs should provide the before/after snapshot paths and hashes up front.
For this text-only correction review, the developer scope snapshot is
`runs/research_dec28/audit/step53_correction_snapshot_before.json`. It lists
the corrected walkthrough/evidence and existing review report, and explicitly
excludes the unrelated user presentation/rubric/notebook/study-plan files.
Step5.3 is accepted within this scope. Next: Step5.4, check Radiant access and
prepare a matched power/energy estimate with core and full-board scopes kept
separate. Do not call activity counts energy measurements. Preserve the
unrelated presentation, rubric, notebook and study-plan files listed by
`git status`; no changes to them belong in any Step5.3 commit. CIFAR-10 remains
deferred and separate from Step5.3.

## Bounded direction and remaining work

Accepted4.2 evidence concerns software held-out accuracy and saved ordered
logical switching, with the activity-replay limitation above. No mapped/glitch
activity, power/energy measurement, statistical significance, causal accuracy
improvement or verified novelty is established. Shared controls are not extra
seed observations. The ten Anoop-authored literature notes remain PENDING;
whole3.1 stays partial. Preserve presentation/rubric/notebook/study-plan files.
