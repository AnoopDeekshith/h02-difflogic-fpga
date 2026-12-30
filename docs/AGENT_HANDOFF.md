# Shared development and verification handoff

Plan: [December execution plan](DLGN_Research_Execution_Plan_Dec28.md).
Rules: [AGENTS.md](../AGENTS.md).

## Dec29 — CIFAR-10 official-test extension

**ACCEPT.** Anoop completed all five [independent checks](reviews/dec29-4.2-cifar10-official-test-external-review.md). His independent replay matched 1.2 million integer scores and all 48 layer transition counts. All eight pairs passed. The [walkthrough](steps/dec29-4.2-cifar10-official-test.md) records the readout clarification (N1), status updates (N2), and the reproduction commands.

| Artifact | SHA-256 |
|---|---|
| [Pre-test freeze](../results/research_dec28/04_heldout/cifar10_v1/freeze.json) | `5226eb9e9e64da7b6dd2c0b967ebc7cd216c5070f6ef4ab83400fb15b5dfe3ed` |
| [Official-test results](../results/research_dec28/04_heldout/cifar10_v1/results.json) | `7f69a9d7aaf34c198c32a3d7ba278edba24f114005be4d0e86097cfa9a69acb6` |
| Independently reviewed PDF, archived under `runs/research_dec28/cifar10_official_v1/reviewed_paper/` | `fff1772e979ef641f7c6612917f606a103edddb84e0030080d7dc3fd68eda43f` |
| [PDF with the readout clarification](manuscript/gate_selection_review.pdf) | `b1d6414d3b6f4cf0f15d5628c0440cc98cf17bd1f8b0a24a88f0386adb6107ab` |

## Dec28 — Writing-reference feedback and seed-0 schedule pilot

**ACCEPT.** Anoop independently verified all six seed-0 validation fits and the writing reference on December 29. All 185 independent checks and 548 tests passed. The [report](reviews/dec28-8-schedule-pilot-external-review.md) records five completed checks and four nonblocking findings. The [walkthrough](steps/dec28-8-seed0-schedule-pilot.md#independent-review-and-disposition) records the wording and record updates. The author rewrite, byline and final disclosure remain with the contributors.

| Artifact | SHA-256 |
|---|---|
| Independently reviewed ZIP, saved under `runs/research_dec28/schedule_pilot_v1/reviewed_package/writing_reference.zip` | `48a4f79584b4f17fa1e5182c5358eb9ee9451c6596692f5845285b0f76380488` |
| [Rebuilt ZIP](manuscript/writing_reference.zip) after N1–N4 | `68a631712fc2d95a097d6e802e95675682df5fd3de9a2ca1d7787e2a3ec4c412` |
| [Paired validation CSV](../results/research_dec28/schedule_pilot_v1/paired_validation.csv) in both versions | `ee18c9c3bc0e8ff9c15c5edaa94c9ef233345dc1bdb1ac3c0ad55cb24feb6e57` |

## Dec28 — Step 8 manuscript revision for independent verification

Review the working draft against the [20 comments](reviews/DLGN_Manuscript_Review.pdf) and [revision disposition](steps/dec28-8-manuscript-revision.md). Snapshot is the uncommitted manuscript package on base `10180c6`. SHA-256 of `docs/manuscript/overleaf.zip` is `68d024d6b6994d2c5567408169a407484ec493d4bda3397762e4dd04a3e0ba9a`. The ZIP contains the manuscript sources, PDFs, generators and three evidence tables.

Rebuild in a scratch folder, visually inspect the compiled figures and check Table I (including Digits), the selection claims and seed-0 schedule comparison against the registries. Recalculate the MNIST error trade-off and silent-gate decomposition. Cross-check the hardware counts and clock sensitivity against Steps 5.2 and 5.4. Verify the 36 grid points, 36 validation pairs and 12 official-test comparisons in the package. Record findings only in `docs/reviews/dec28-8-manuscript-revision-external-review.md`. See the separate CIFAR handoff below for that work. Author rewrite, byline, professor review and submission remain open.

## Dec28 — CIFAR-10 Step 1.3 and validation extension

**ACCEPT — seed-0 discovery and four-seed confirmation evidence.** The [independent review](reviews/dec28-1.3-cifar10-external-review.md)
reported no blockers. Logs are under `runs/research_dec28/audit/cifar10_external.7LvunR/`.
All 16 four-seed confirmation fits finished on the Linux checkout on Dec 28. The [confirmation review](reviews/dec28-2.6-cifar10-external-review.md) accepted the 16 fits. The [reviewed counts](../results/research_dec28/03_confirmatory/cifar10_v2/confirmation.json) and [walkthrough](steps/dec28-1.3-cifar10.md#four-seed-validation-confirmation) record the outcomes and seed-2 resumes in this checkout.
The [walkthrough](steps/dec28-1.3-cifar10.md) records pilot
v1 and the separately frozen v2 study. Use the Linux checkout at
`~/h02-difflogic-fpga-dec27`. The original seed-0 runs used base commit
`bd6869d` with the frozen source hashes below. The plan SHA-256 is
`1e1f0d4a24568c8a434ebb1e3c1ddf7652fa222df9a42a1270361a044af67534`.
The completed discovery record has SHA-256
`3286e6e6eed61435032b1a915765735007a7bd97bcc0be8a53ed8a28e24ecb46`.
The 13 accepted seed-0 models include the control with 2,481/5,000 correct
and 92,919,809 transitions. The verifier confirmed selection of A 0.1,
B 0.03 and C 0.3 under the 50-image loss limit. The developer
logs are under `runs/research_dec28/audit/cifar10_discovery.f7dskggu/`.
Do not edit training sources or start duplicate jobs. The official test
set stays locked.

### Seed-0 review commands and confirmation follow-up

Review the training-only loader, split and threshold encoding, C++ gate
formula and gradients, source snapshots, per-epoch order and final checkpoint.
Check that all hard predictions and settled transitions reproduce with an
independent batch size. Check the first eight warm-up epochs of Method C
against each corresponding control. For the completed comparison, recompute
the discovery choices, four-seed changes and per-seed 1 pp decisions.
Separate the pilot, validation evidence and earlier held-out results.

```bash
cd ~/h02-difflogic-fpga-dec27
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
r=runs/research_dec28/cifar10_v2
cat "$r/cifar10-s0-ctrl-l0/status.json"
tail -n 10 "$r/comparison.log"
sha256sum "$r/plan.json" results/research_dec28/01_benchmarks/cifar10_baseline/protocol_v2.json
SIM=iverilog python -m pytest tests -q -rs --ignore=tests/test_official_test_evaluation.py
python scripts/audit_cifar10.py discovery
python -c 'from scripts.compare_cifar10 import discovery; print(discovery(False))'
```

After `confirmation.json` exists, also run

```bash
python scripts/compare_cifar10.py verify
python scripts/audit_cifar10.py all
```

Before and after review, check the frozen source files and completed run
directories only. The developer's 410-entry snapshot can be checked from
the repository root with `sha256sum -c runs/research_dec28/audit/cifar10_discovery.f7dskggu/before.sha256`.
Leave active files out of the snapshot. For confirmation, take a new snapshot
covering the completed runs and both summaries. Write the follow-up report
to `docs/reviews/dec28-2.6-cifar10-external-review.md` and logs to a new
directory beneath `runs/research_dec28/audit/`. Record ACCEPT or HOLD
with evidence and any blockers. The developer handles corrections, the
disposition and commit after independent acceptance.

## Dec27 — Step 5.4 Linux comparison

**Step 5.4 independently accepted within the stated scope.** The verifier
in Anoop's second shell appended ACCEPT to the [review](reviews/dec28-5.4-radiant-external-review.md).
The original HOLD and its corrections are preserved. The [walkthrough](steps/dec28-5.4-radiant-power.md)
and [acceptance record](../results/research_dec28/05_hardware/step54_radiant_review_acceptance.json)
document the results. Review and recheck logs are under
`runs/research_dec28/audit/step54_external.3LXX4b/` and
`runs/research_dec28/audit/step54_recheck.poKbTD/`.

### Accepted corrections

- **B1**. Activating the venv exposes the pip Verilator wrapper, which
  fails before simulation because Perl FindBin is missing. The corrected
  command explicitly selects Icarus. The developer reproduced both failures
  and reran the command below with 520 passed and six historical fixtures
  skipped in 70.27 s. The reviewer confirmed the same result in 52.19 s. See `step54_corrections01/rtl_failure.log` and
  `step54_corrections01/pytest.log` under the audit directory.
- **B2**. The 100% `clk_c` row bills the pad-driven clock and the static
  fabric-fed reset. The reset has zero transitions in the capture. The
  saved PCFs cannot separate its taps and spines. This biases each total
  upward by an unknown amount. The reviewer's variants in `pwc/summary.txt`
  show 13 µW per design for the fabric feed and one trunk. The 221 vs 204
  tap counts explain the entire 206 µW clock difference at about 12.12 µW
  per tap in these placements. This is a preliminary vendor-model coefficient.
- **N1–N7**. The sign of the logic difference remains unresolved. The
  settled −2 µW is near the 1 µW report resolution. The sensitivity +6 µW
  is comparable to the first-image asymmetric simulator discrepancy.
  The walkthrough records the UART carry-chain differences, ignored helper
  hashes, global mapping, static contribution, asynchronous-reset assumption
  and Lattice AF examples. The reviewer could not check the external guide
  offline.

```bash
cd ~/h02-difflogic-fpga-dec27
source .venv/bin/activate
SIM=iverilog python -m pytest tests -q -rs --ignore=tests/test_official_test_evaluation.py
```

### Evidence and limits

Both designs passed 270/270 settled and C++ UART replies against the
accepted arrays. All 34 portable Step 5.1 files from `7971906` matched
their hashes. The fresh Linux nextpnr placements in `step54_uart01` and
Radiant 2026.1.1.229.0 builds in `step54_build01` passed at 12 MHz.
The accepted Step 5.3 placements are separate. The streaming core AF
values of 42.076601% and 42.108032% are activity proxies.

At 294.767870 simulated inferences/s, the primary settled estimate
(`step54_settled05`, `step54_power01`) gives 4.499 versus 4.271 mW and
15.26286 versus 14.48937 µJ per UART inference (−5.07%). The 17-tap gap
accounts for 206 of 228 µW, with 20 µW from static and 2 µW from logic.
The separate two-state sensitivity (`step54_sdf09`, `step54_power02`)
gives 15.60889 versus 14.86594 µJ (−4.76%). The first image agrees on
all settled net counts, with timed differences on 147 and 108 nets
between `step54_timed_ref01` and `step54_sdf08`. The cause remains
unresolved. The six-reply partial runs in `step54_uart02` are excluded.

The estimates cover one Radiant placement per model and the FPGA board
top only. No electrical measurement, core energy claim or novelty claim.

### Preservation and next step

The recheck verified all 275 hashes before and after with no diff.
The reviewed snapshot is `runs/research_dec28/audit/step54_corrections_before.sha256`.
The six pre-correction documents are archived in
`runs/research_dec28/audit/step54_corrections01/original/`. The developer
updated the project records after acceptance. The six scripts and experiment
outputs retain the reviewed hashes.

**Next is Dec28 Step 5.5.** Consolidate the fixed pair's accuracy, activity,
resources, timing and vendor energy estimates in the [hardware comparison](DLGN_Research_Execution_Plan_Dec28.md#step-55--hardware-results-comparison).
Keep streaming core activity, the eight-image SDF diagnostic and the
270-image UART estimates separately labeled. Show the placement-dependent
tap gap, the reset bias and the unresolved logic direction. Mark unavailable
fanout-weighted activity, physical board checks and electrical energy explicitly.
Prepare the hardware figure and a separate two-shell review before freezing
the evidence. Keep the frozen pair and preserve both Linux checkouts.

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
