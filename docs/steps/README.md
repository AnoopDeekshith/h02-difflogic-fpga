# Project learning notes

Current continuation: [Dec28 Steps 2.5–2.6 — discovery sweep and confirmation](dec28-2.5-2.6-penalty-sweep-and-confirmation.md), following [Steps 2.1–2.4 — switching penalties](dec28-2.1-2.4-switching-penalties.md) and the verified [Step 1.1](dec28-1.1-mnist-baseline.md) and [Step 1.2](dec28-1.2-fashion-mnist-baseline.md) baselines.
This belongs to the [December execution plan](../DLGN_Research_Execution_Plan_Dec28.md),
whose numbering is separate from the historical Digits steps below. The
MNIST Step 1.1 and Fashion-MNIST Step 1.2 are complete and independently
verified within their one-seed software discovery-baseline scopes. Official
test data stayed locked; no Fashion RTL, hardware energy or novelty claim is
implied. Step 1.3 (CIFAR-10) was reopened on Dec 28 after the Dec 23 deferral.

Start at step 1.1 and follow the previous/next links, or jump to a topic below.
These notes explain completed work and remaining limitations;
the [project checklist](../PROJECT_CHECKLIST.md) records exact status.

Each note covers why, what, how, a small example, evidence, code and limitations.
A completed learning note does not imply hardware deployment or energy reduction.

December manuscript work is tracked in the [Step 8 revision walkthrough](dec28-8-manuscript-revision.md).

The [seed-0 schedule pilot](dec28-8-seed0-schedule-pilot.md) includes the independent review and the disposition of its four findings.

The [CIFAR-10 official-test walkthrough](dec29-4.2-cifar10-official-test.md) covers the separate freeze and all eight pairs.

## Documented steps

| Dec28 step | Walkthrough |
|---|---|
| 1.1 | [MNIST baseline](dec28-1.1-mnist-baseline.md) — verified software discovery baseline |
| 1.2 | [Fashion-MNIST baseline](dec28-1.2-fashion-mnist-baseline.md) — verified fixed epoch-60 software baseline |
| 1.3 | [CIFAR-10](dec28-1.3-cifar10.md) — baseline and seed-0 discovery independently accepted, four-seed confirmation running |
| 1.4 | [New Digits baseline controls](dec28-1.4-digits-anchor-baselines.md) — five controls/pilot equivalence independently verified; historical controls reproduced exactly, no penalty/hardware result |
| 1.5 | [Baseline quality/protocol table](dec28-1.5-baseline-quality-table.md) — 15 controls, six discovery/paired cohorts independently verified (507 tests /21.15 s); no new inference |
| 2.6 Digits | [Digits A/B/C confirmation](dec28-2.6-digits-confirmation.md) — twelve models independently verified (492 tests /20.31 s); C 4/4 within budget, A 1/4, B 3/4; A is historical reproducibility; no hardware/energy result |
| 2.5 Digits | [Digits A/B/C discovery](dec28-2.5-digits-discovery.md) — twelve models, choices and launch-retry debug independently accepted; A historical identity/exposure recorded |
| 2.1–2.4 | [Switching penalties A/B/C](dec28-2.1-2.4-switching-penalties.md) — implemented and verified; λ=0 bit-identical to controls |
| 2.5–2.6 | [Discovery/A-B confirmation](dec28-2.5-2.6-penalty-sweep-and-confirmation.md) and [C confirmation](dec28-2.6-method-c-confirmation.md) independently verified for MNIST/Fashion; C checkpoints also checked |
| 3.1 | [Primary-source literature evidence](dec28-3.1-primary-source-literature.md) — ten papers, source/metric limits; source evidence independently verified (507 tests /21.62 s); Anoop-authored notes pending |
| 4.1 | [Validation selection and hash freeze](dec28-4.1-validation-selection-freeze.md) — C common, MNIST A secondary, fixed Digits C seed1 pair independently verified (526 tests /21.28 s); official tests unopened |
| 4.2 | [Frozen official-test evaluation](dec28-4.2-official-test-evaluation.md) — independently accepted:20 models/12 pairs,1,467 hashes,542 tests /20.36 s and byte-identical rebuild. Activity counts not independently replayed;24/24 synthetic oracle cases and layer6 consistency checks support method; no energy claim |
| 5.1 | [Matched Digits seed1 RTL export](dec28-5.1-digits-seed1-rtl.md) — independently accepted for the fixed270-vector workload in Icarus and Verilator; no physical energy claim |
| 5.2 | [Matched RTL and mapped activity](dec28-5.2-mapped-activity.md) — independently accepted fixed-workload comparison; 3.660% logical and 1.132% total mapped changes, per-net activity unchanged; no energy claim |
| 5.3 | [Matched placement, timing, and timed activity](dec28-5.3-place-route-timing.md) — independently accepted within scope after corrections; six routes and two 8-image captures pass; core/UART/clock/total separated; no energy claim |
| 5.4 | [Matched Radiant power estimation](dec28-5.4-radiant-power.md) — Both routed projects pass at 12 MHz. The combined clock/reset tap count dominates both UART estimates. Logic direction remains unresolved. Independently accepted within scope after correction recheck. |
| 3.2 | [A/B subset](dec28-3.2-ab-plots-and-diagnostics.md) verified (`f64bb67`); [full A/B/C software presentation](dec28-3.2-three-method-analysis.md) independently accepted, including C constants/rules; hardware-chain figure remains open |

Dec 25 [continuation audit](../reviews/dec28-2.6-continuation-audit.md): 406
tests pass; A/B summary reproduces exactly; current pending work is Method C
confirmation, not a restart of the standard-dataset baselines.

| Step | Read this note |
|---|---|
| 1.1 | [Prepare the digits data](1.1-prepare-the-digits-data.md) |
| 1.2 | [Implement the 16 logic gates](1.2-implement-the-logic-gates.md) |
| 1.3 | [Build the trainable network](1.3-build-the-trainable-network.md) |
| 1.4 | [Train the baseline](1.4-train-the-baseline.md) |
| 1.5 | [Lock the gates to fixed rules](1.5-lock-the-gates.md) |
| 1.6 | [Measure recognition accuracy](1.6-measure-recognition-accuracy.md) |
| 1.7 | [Build the independent Python reference](1.7-build-the-python-reference.md) |
| 1.8 | [Export the Verilog core](1.8-export-the-verilog-core.md) |
| 1.9 | [Generate reference vectors and a testbench](1.9-generate-reference-vectors.md) |
| 1.10 | [Verify the core bit for bit](1.10-verify-the-core-bit-for-bit.md) |
| 1.11 | [Run the regression tests](1.11-run-the-regression-tests.md) |
| 2.1 | [Synthesize the original core](2.1-synthesize-the-original-core.md) |
| 2.2 | [Add pipeline registers](2.2-add-pipeline-registers.md) |
| 2.3 | [Verify the pipelined core](2.3-verify-the-pipelined-core.md) |
| 2.4 | [Synthesize the pipelined core](2.4-synthesize-the-pipelined-core.md) |
| 2.5 | [Establish the FPGA tool flow](2.5-establish-the-fpga-tool-flow.md) |
| 2.6 | [Build the UART board interface](2.6-build-the-uart-interface.md) |
| 2.7 | [Clock and pin constraints](2.7-clock-and-pin-constraints.md) |
| 2.8 | [Placement/routing, timing fix and independent research review](2.8-place-and-route.md) — feasible candidate passes; full layer pipeline remains oversized |
| 2.9 | [Read and verify the maximum-clock estimate](2.9-read-and-verify-clock-timing.md) — feasible candidate's timing audited; full layer alternative remains unavailable |
| 2.10 | [Compare latency and throughput](2.10-compare-latency-and-throughput.md) — core/UART report verified; full layer physical rate unavailable |
| 3.1 | [Measure logical switching in Python](3.1-measure-python-switching.md) |
| 3.2 | [Verify waveform recording](3.2-verify-waveform-recording.md) — short Icarus recording check; full capture is documented in 3.3 |
| 3.3 | [Capture the full baseline waveform](3.3-capture-the-baseline-waveform.md) — all 450 ordered images, head-only core, nominal 12 MHz |
| 3.4 | [Count waveform transitions](3.4-count-waveform-transitions.md) — verified raw bit counter; categories and settled logical comparison are documented in 3.6–3.7 |
| 3.5 | [Define and verify measurement windows](3.5-define-activity-windows.md) — stage-aligned 450 known states/449 adjacent pairs, with input protocol/fill/drain checks |
| 3.6 | [Separate activity categories](3.6-separate-activity-categories.md) — exclusive raw-ID categories and canonical settled layer activity; direct NumPy comparison is documented in 3.7 |
| 3.7 | [Cross-check NumPy and RTL activity](3.7-cross-check-numpy-and-rtl-activity.md) — independently verified exact settled states, transition masks and per-gate counts across all 450 images |
| 3.8 | [Measure mapped hardware activity](3.8-measure-mapped-activity.md) — independently verified mapped net-bit activity, zero-delay |
| 3.9 | [Assess glitch activity](3.9-assess-glitch-activity.md) — SDF-timed routed board, 8 images; core glitch ratio 1.68 |
| 3.10 | [Report complementary switching metrics](3.10-report-complementary-switching-metrics.md) — surrogate vs measured, per layer, RTL/mapped/timed views |
| 4.2 | [Preserve the unpenalized baseline](4.2-preserve-the-unpenalized-baseline.md) |
| 4.3 | [Run the initial matched penalty experiment](4.3-run-the-initial-penalty-experiment.md) — independently verified 60-epoch pair; lower logical switching but accuracy-budget rejection |
| 4.4 | [Sweep penalty strengths](4.4-sweep-penalty-strengths.md) — independently verified eight-point seed-0 grid; lambda 0.3 meets the validation accuracy allowance with lower logical switching |
| 4.5 | [Repeat the selected penalty across seeds](4.5-repeat-the-selected-penalty-across-seeds.md) — independently verified four-new-pair repeat; lower logical switching but only one meets accuracy allowance |
| 4.8 | [Plot the trade-offs](4.8-plot-the-tradeoffs.md) — four figures from verified results; accuracy vs switching, how much survives, board breakdown, Gray counters; independently verified |
| 4.9 | [Run the penalty ablation](4.9-run-the-penalty-ablation.md) — per-sample −6.8% vs batch-mean −16.7% switching at λ 0.3; independently verified |
| 4.10 | [Prepare validation-only selection](4.10-prepare-validation-only-selection.md) — independently verified deferred test mode, frozen selection policy, provenance and separate final evaluation |
| 4.11 | [Assess Gray coding](4.11-assess-gray-coding.md) — Gray-coded UART counters halve register toggles but raise routed-board transitions 52.8% (converter logic ×11.5); independently verified |
| 4.12 | [Freeze the hardware-switching stop rule](4.12-freeze-the-hardware-stop-rule.md) — 2% core-level PAUSE/CONTINUE and STOP/PROCEED/INCONCLUSIVE rule, frozen and twice amended before any measurement; independently verified |
| 4.13 | [Run the screening probe](4.13-run-the-screening-probe.md) — seed-1 mapped core toggles fall 3.2% (logical 16.0%); CONTINUE with thin margin; independently verified |
| 4.15 | [Test a layer-targeted penalty](4.15-test-a-layer-targeted-penalty.md) — targeting layers does not reliably beat uniform; chip-level reduction ≤ ~3.6% within accuracy rule; independently verified |
| 5.3 | [Estimate baseline power with Radiant](5.3-estimate-baseline-power-with-radiant.md) — redone from the routed database: UART board 4.70 mW, ≈15.9 µJ per prediction (clock tree 62%); streaming ≈5.4–12.3 nJ; verified |
| 5.4 | [Compare model energy with Radiant](5.4-compare-model-energy-with-radiant.md) — seed-1 λ 0.3: −2.45% logic dynamic energy (≈125 pJ per streamed inference) at 1.1 pt; total not established; verified + proposal check |
| 6.5 | [Run on the iCEBreaker](6.5-run-on-the-icebreaker.md) — 450/450 replies bit-exact on the real board (class + all scores); independently verified |
| 7.1 | [Maintain project and learning notes](7.1-maintain-project-notes.md) |
| 7.5 | [Prepare the final report](7.5-prepare-the-final-report.md) — 7-page IEEE paper, 6 figures, 5 tables; independently proofread and fact-checked |

## Older documents

- [November 19 discussion about paper direction, power tools and the professor update](../discussions/2026-11-19-paper-direction-power-tools-and-professor-update.md).
- [November 18 layer-targeted penalty discussion](../discussions/2026-11-18-layer-targeted-penalty.md) and
  [small saving and pilot plan](../discussions/2026-11-18-small-saving-publication-and-pilot-plan.md).
- [November 18 discussion about switching versus energy](../discussions/2026-11-18-switching-versus-energy.md):
  Anoop's questions, the limits of the weak-penalty result and the revised
  recommendation to assess energy benefit before more tuning.

- [PROJECT_CONTEXT.md](../PROJECT_CONTEXT.md): background, goals, results and decisions.
- [PROJECT_CHECKLIST.md](../PROJECT_CHECKLIST.md): completed, partial and pending tasks.
- [UART_INTERFACE.md](../UART_INTERFACE.md): detailed protocol, pins and serial verification.
- [Repository README](../../README.md): setup and quick commands.

## What is not complete

Step 2.8 now has a routed, timing-valid head-pipelined candidate. The full layer
pipeline still exceeds UP5K capacity. Step 2.9 now audits the saved feasible
candidate's timing. Step 2.10 documents cycle latency, core interface capacity
and ideal-host UART performance. The full candidate's physical rate is still
unavailable; it is a capacity failure, not a second implemented benchmark.
Waveform recording has independently checked short Icarus smoke runs and a
full 450-image capture. Raw waveform counting and stage-aligned windows are
verified, including independently reviewed categories and exact settled NumPy/RTL
value/activity agreement. Mapped activity and a scoped timing-aware glitch
assessment are complete. Validation-only training/selection preparation and
its mechanism checks are independently verified. The first matched 60-epoch
penalty pair is independently verified; lambda 0.1 does not meet the accuracy
allowance. The eight-point seed-0 sweep is independently verified;
lambda 0.3 meets that allowance in the discovery seed. The four-new-pair
repeat is independently verified: only one meets the allowance,
so lambda 0.3 is not a robust default. The subsequent discussion linked above
recommends assessing energy benefit before more tuning; that pilot remains
a proposal, not a completed experiment. Selected-model
RTL/hardware checks, power estimates, board programming and electrical
measurements remain pending. The November 16
checklist additions cover complementary metrics (3.10), validation-only
selection (4.10, before the sweep), a separate Gray-coding experiment (4.11)
and professor draft review (7.6). They continue the original plan.
Partial implementation such as the penalty code does not establish an experimental result.

## Keep these notes current

After completing a checklist step, add or update its numbered Markdown note.
Explain what changed, why it matters, how it was checked, the saved evidence,
and what the result does not establish. Link older notes by filename.
Update this index and PROJECT_CHECKLIST.md together.
Every completed step now also needs independent sub-agent verification of code,
methodology, evidence and bounded research relevance. Fix blocking findings and
record the review; see [the step 2.8 review](../reviews/step-2.8-independent-review.md).
