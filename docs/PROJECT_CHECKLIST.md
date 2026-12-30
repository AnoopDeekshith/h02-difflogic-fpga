# H02 Project Checklist

## December research continuation (separate numbering)

The [Dec28 execution plan](DLGN_Research_Execution_Plan_Dec28.md) supersedes the
historical execution order for new research. The old completed Digits 1.1 below
is preserved; **Dec28 1.1** is the new MNIST baseline.

Development/review coordination: [shared two-shell handoff](AGENT_HANDOFF.md).
An entry becomes verified only after the separately launched reviewer accepts
its evidence and any corrections.

Artifact access: at Anoop's request, both original Step5.1 portable `rtl_head`
folders are tracked under `runs/research_dec28/05_hardware/step51_digits_seed1/`.
See the [Linux access instructions](steps/dec28-5.1-digits-seed1-rtl.md#access-the-frozen-exports-on-linux).
Compiled products and other experiment output remain ignored; research status
and accepted evidence are unchanged.

| Step | Status | Evidence and next action |
|---|---|---|
| Dec28 1.1 | **COMPLETE / independently verified** | [MNIST walkthrough](steps/dec28-1.1-mnist-baseline.md): seed-0 final epoch scores 97.12% soft / 97.03% hard on validation; all 10,000 hard scores/classes and activity independently checked. Official test locked. One seed only; no MNIST RTL, hardware power/energy or novelty evidence. |
| Dec28 1.2 | **COMPLETE / independently verified** | [Fashion walkthrough](steps/dec28-1.2-fashion-mnist-baseline.md): fixed epoch-60 scores 84.71% soft / 83.97% hard; all 10,000 hard scores/classes, data/split/order, checkpoint, hashes and activity independently checked. One seed; official test locked; no Fashion RTL, hardware power/energy or novelty evidence. |
| Dec28 1.3 | **COMPLETE / independently verified for seed 0** | [CIFAR-10](steps/dec28-1.3-cifar10.md) baseline 49.62% hard validation accuracy. [Review](reviews/dec28-1.3-cifar10-external-review.md) accepted all 12 discovery runs and A 0.1, B 0.03 and C 0.3. The [separate confirmation review](reviews/dec28-2.6-cifar10-external-review.md) accepted all 16 fits, with positive reductions and 4/4 seeds within budget for each method. |
| Dec28 1.4 | **COMPLETE / baseline scope independently verified** | [New Digits controls](steps/dec28-1.4-digits-anchor-baselines.md): [External review](reviews/dec28-1.4-digits-baselines-external-review.md) accepts pilot/legacy equivalence and five 60-epoch controls; 466 tests passed in 17.68 s. Historical controls reproduced exactly, not extra seeds. Digits penalty experiments are the Step 2 extension; hardware pair is Step 5.1. |
| Dec28 1.5 | **COMPLETE / independently verified** | [Baseline quality/protocol table](steps/dec28-1.5-baseline-quality-table.md): 15 accepted controls, six separate discovery/paired cohorts, CIFAR deferred; frozen configs/metadata/denominators checked, three outputs reproducible; [external review](reviews/dec28-1.5-baseline-quality-external-review.md) accepts six checks/24 corruption probes, 507 tests /21.15 s, no blockers. No new training/inference/test access. |
| Dec28 2.1–2.4 | **COMPLETE / independently verified** | [Penalty walkthrough](steps/dec28-2.1-2.4-switching-penalties.md); A/B/C implemented, frozen plan, λ=0 equivalence supports reusing discovery controls (`d2c972e`). |
| Dec28 2.5 | **COMPLETE / independently verified for MNIST/Fashion, Digits and CIFAR-10 discovery** | [Sweep walkthrough](steps/dec28-2.5-2.6-penalty-sweep-and-confirmation.md); 24 MNIST/Fashion seed-0 runs and frozen selection (`3d84426`). [Digits discovery](steps/dec28-2.5-digits-discovery.md): twelve 60-epoch models and A0.3/B0.01/C0.3 choices independently accepted; external suite 476 passed, no blockers. A reproduces historical discovery; its confirmation is already exposed and will be labeled reproducibility. [CIFAR-10 discovery](steps/dec28-1.3-cifar10.md) independently accepted for seed 0. |
| Dec28 2.6 | **COMPLETE / independently verified for MNIST/Fashion and Digits** | [Digits confirmation](steps/dec28-2.6-digits-confirmation.md): [external review](reviews/dec28-2.6-digits-confirmation-external-review.md) accepts twelve runs, all six checks and README restoration; independent suite 492 /20.31 s; C loss −0.185 pp / reduction 3.856%, 4/4 within 1 pp; A 1/4, B 3/4. A exactly reproduces historically exposed results. No final pair selected. A/B confirmation verified (`63888d6`); eight C λ_max=0.3 runs now independently verified, including all sixteen C/control checkpoints. C: MNIST 10.179% reduction / 0.105 pp loss; Fashion 7.744% / −0.150 pp; each 4/4 within 1 pp. [C walkthrough](steps/dec28-2.6-method-c-confirmation.md), [accepted report](reviews/dec28-2.6-C-external-review.md). Independent suite 438 passed in 19.40 s. Validation logical switching only.  [CIFAR-10 four-seed validation](steps/dec28-1.3-cifar10.md#four-seed-validation-confirmation) independently accepted for all 16 fits. |
| Dec28 2.7 | **COMPLETE for MNIST/Fashion / independently verified** | [Three-method matrix](steps/dec28-3.2-three-method-analysis.md) accepted: six groups, 24 pairs, failures/negative losses retained. Final selection is Step 4.1 and is not performed here. Digits remains a separate anchor. |
| Dec28 3.1 | **PARTIAL / source evidence independently VERIFIED; Anoop notes open** | [Ten-paper primary-source review](steps/dec28-3.1-primary-source-literature.md), exact Nguyen/Eshraghian reference identified, physical quantities/limits separated, unresolved source conflict retained. [External source review](reviews/dec28-3.1-literature-external-review.md) accepts ten papers and1,232 hashes,507 tests /21.62 s; source archives hashed and locator corrected. Anoop-authored notes still required before whole-step completion. |
| Dec28 3.2 | **PARTIAL / software presentation independently verified** | Six [three-method figures](steps/dec28-3.2-three-method-analysis.md), 32 unique models, C constants/rules and 24 pairs accepted in the [external report](reviews/dec28-3.2-three-method-analysis-external-review.md); independent suite 455 passed in 18.99 s. Future hardware-chain figure remains open. |
| Dec28 4.1 | **COMPLETE / independently verified** | [Validation selection/hash freeze](steps/dec28-4.1-validation-selection-freeze.md): C common method, MNIST A secondary, Digits C seed1 pair;48 reviewed models/36 pairs,28 selected,20 planned official-test models;872 input hashes; [external review](reviews/dec28-4.1-selection-external-review.md) accepts all six checks/1,763 hashes,526 tests /21.28 s, no blockers. Freeze a80bf515…6242 unchanged; separate exact-hash acceptance recorded. Official tests remained unopened at4.1 closure. |
| Dec28 4.2 | **COMPLETE / independently VERIFIED within stated scope** | [Official-test walkthrough](steps/dec28-4.2-official-test-evaluation.md), [external review](reviews/dec28-4.2-official-test-external-review.md): all1,467 hashes,20 models/12 pairs, saved outputs/statistics accepted;542 tests /20.36 s; three-file rebuild identical. Switching counts were not independently replayed;24/24 synthetic oracle cases and layer6 consistency checks support the method, with no analogous layers1–5 check. No energy/significance/novelty claim. |
| Dec29 4.2 extension | **COMPLETE / independently verified** ([review](reviews/dec29-4.2-cifar10-official-test-external-review.md)) | [CIFAR-10 official test](steps/dec29-4.2-cifar10-official-test.md), four shared controls and eight frozen comparisons under the 40-epoch protocol. |
| Dec28 5.1 | **COMPLETE / independently verified for fixed validation workload** | [Seed1 Digits RTL walkthrough](steps/dec28-5.1-digits-seed1-rtl.md), [external review](reviews/dec28-5.1-digits-seed1-rtl-external-review.md): control and C each pass270/270 scores/classes in Icarus and Verilator; independent scalar oracle and gate checks pass; 542 tests /19.64 s. No proof over all inputs, synthesis/routing/timing, board, power or energy claim. |
| Dec28 5.2 | **COMPLETE / independently accepted within scope** | [Matched mapped activity walkthrough](steps/dec28-5.2-mapped-activity.md), [external review](reviews/dec28-5.2-mapped-activity-external-review.md), [tracked evidence](../results/research_dec28/05_hardware/step52_mapped_activity_evidence.json): same 270-vector order/12 MHz/II=1; RTL/NumPy states and transition masks match; both mapped netlists pass 270 score/class rows. Logical changes −3.660%; total mapped changes −1.132%, with per-net averages unchanged. No physical power/energy claim. |
| Dec28 5.3 | **COMPLETE / independently accepted within stated scope** | [Place/route/timing walkthrough](steps/dec28-5.3-place-route-timing.md), [external review](reviews/dec28-5.3-place-route-external-review.md), and [tracked evidence](../results/research_dec28/05_hardware/step53_place_route_evidence.json): all six 12 MHz routes pass; seed1 timed captures pass 8/8. Correction review accepts the core/UART/clock/total breakdown, latency and reviewer replay context; 542 tests pass. No physical timing, power or energy measurement. |
| Dec28 5.4 | **COMPLETE / independently accepted within scope** | [Walkthrough](steps/dec28-5.4-radiant-power.md), [review](reviews/dec28-5.4-radiant-external-review.md) and [handoff](AGENT_HANDOFF.md). Both designs pass 12 MHz and 270/270 UART replies. Radiant estimates 15.263 vs 14.489 µJ per inference, dominated by the 17-tap gap. The 100% clock row includes static reset. Delay sensitivity gives 15.609 vs 14.866 µJ. Logic direction unresolved. No electrical measurement. [Acceptance record](../results/research_dec28/05_hardware/step54_radiant_review_acceptance.json). |
| Dec28 5.5 | Next | Consolidate accuracy/activity/resources/timing/energy for the same hardware pair, preserving negative/missing results. |

## Remaining path to the new paper (December plan)

Current position: MNIST/Fashion baseline/discovery/four-seed A/B/C confirmation
are independently verified. Step4.2 all20 models/12 pairs are independently
accepted for saved-output and methodology scope; switching counts were not
independently replayed. Software
figures/interpretation are independently accepted (`2e7f711`); new Digits
controls are independently accepted (`94d6bad`). The twelve-point Digits
discovery grid is independently accepted; fixed per-method choices are
A0.3/B0.01/C0.3 (`dba8258`). Twelve Digits confirmation runs are independently accepted: C passes the frozen all-seeds rule (3.856% mean logical reduction, −0.185 pp loss); A/B fail that rule. A exactly reproduces historical results. Step4.1 now independently accepts C as common method, MNIST A secondary, and the fixed Digits C seed1/control1 hardware pair; Steps 5.1–5.4 are accepted within scope. The matched hardware comparison is next.

Execution order: matched Digits
anchor and baseline gate → validation selection/hash freeze → held-out
evaluation → new matched hardware comparison → final evidence freeze.
Literature work can run alongside these steps.

| Remaining stage | Required finish |
|---|---|
| Steps 2.5–2.7 / 3.2 | MNIST/Fashion software and Digits discovery accepted; Digits confirmation/outcomes accepted; add same-pair hardware-chain figure |
| Step 1.5 | Baselines accepted; consolidated table/protocol differences independently accepted |
| Step 3.1 | Ten-paper source evidence independently accepted; Anoop-authored notes pending; no novelty claim |
| Steps 4.1–4.2 | Both independently accepted;4.2 covers saved outputs/methodology, not independent activity replay. Frozen selections and all raw evidence retained; no test retuning |
| Steps 5.1–5.5 | Matched Digits RTL/mapping/routing/activity/power comparison; board functional checks where available |
| Step 6 (ongoing) | Final registry/tables, checkpoint/data/source provenance, reproducible artifact archive and limitations; supervisor-update notes for Anoop to review |
| Step 7 | Independent final audit and experiment/hardware freeze by Dec 28; explicitly document omissions |
| Step 8 | [Seed-0 schedule follow-up](steps/dec28-8-seed0-schedule-pilot.md) accepted after [independent replay and manuscript review](reviews/dec28-8-schedule-pilot-external-review.md). [Revised working draft and review disposition](steps/dec28-8-manuscript-revision.md) ready for independent verification. Anoop writes/revises the manuscript in his own words; technical/numerical audit, citations/figures, professor review, venue/template/deadline checks and submission preparation |

The working plan reserves Dec 29–30 for manuscript work; actual venue
requirements must be verified before submission. Sending to the professor or
submitting requires Anoop's explicit authorization. Extra stress/
width sweeps and calibrated electrical energy measurements remain deferred
or optional. The single Radiant placement per model and the grouped clock/reset row limit the hardware interpretation.
Historical Digits results are not a substitute for the new matched comparison.

Historical checklist follows unchanged except for this current-status preface.

Saved from Anoop's supplied checklist on November 13, 2026. Initially a snapshot;
items 2.5–2.7 were subsequently updated after tool, UART and constraint checks.
Completed-step explanations start at [the learning index](steps/README.md).

We have completed the toy model, functional verification, synthesis, a routed timing/performance report for the feasible candidate, waveform/NumPy activity checks, mapped activity, a bounded timing-aware glitch assessment and independently verified validation-only experiment preparation. The first matched 60-epoch pair is independently verified; the eight-point, seed-0 penalty sweep is independently verified. The full pipeline remains over capacity. The repeated-seed study is independently verified: switching falls in all four new pairs, but lambda 0.3 meets the accuracy allowance in only one. Selected-model hardware checks, energy experiments and physical deployment remain.

This checklist reflects the code and saved results as of November 18, 2026.
New steps require an independent verification sub-agent and a recorded review.

The [November 18 research discussion](discussions/2026-11-18-switching-versus-energy.md)
records concern that weaker penalties may yield too little useful energy
benefit. The revised recommendation is to assess a supported power flow and a
bounded matched hardware-energy pilot before more tuning. This is a proposed
priority change; no experiment was launched and no task status changed by
recording the discussion.

On November 18 Anoop approved four added steps (3.11, 4.12, 4.13, 4.14; see
[pilot plan discussion](discussions/2026-11-18-small-saving-publication-and-pilot-plan.md)),
bringing the checklist to 65 tasks; 4.15 was added the same day after the 4.13 probe (66 tasks; [discussion](discussions/2026-11-18-layer-targeted-penalty.md)). Lambda 0.3 enters hardware as an
accuracy-failed diagnostic, not a selected model. Steps 4.6–4.7 use saved
validation images, never test data, while selection is open.

## Professor-feedback additions (November 16)

Continue the original plan; do not restart step 1.1. Digits images are already
grayscale and currently use three-threshold thermometer encoding. Gray coding
is a different bit representation, to be investigated separately in 4.11.
Preserve the historical baseline and all failed implementation attempts.

Feedback recovered from conversation `01a1e2b2-7d25-7680-95f3-94ff4ccff21d`:
evaluate multiple switching metrics, investigate Gray coding where relevant,
and send a manuscript draft to Professor Eshraghian before submission. This is
the prior conversation's summary of feedback, not a verbatim professor quote.

Execution order: finish recording/activity checks **3.2–3.7**, with metric
reporting in **3.10**; complete the validation-only preparation **4.10 before
4.3–4.5**; retrain a matched unpenalized control and penalized models. Carry
selected models through 4.6–4.8 and mapped activity 3.8. Treat **4.11** as a
separate encoding experiment after baseline activity is understood. Retain
power/energy steps 5.x and deployment 6.x. Start writing in parallel and use
**7.6** for professor review before submission. No original task is removed.

Status: ✅ Completed · ◐ Partially complete; validation or feasibility remains · ☐ Pending

The first part establishes that the trained network works and that its Verilog implementation computes the same result.

| ID | Task | Status | Specific result or remaining work |
|---|---|---|---|
| 1.1 | [Prepare the toy dataset](steps/1.1-prepare-the-digits-data.md) | ✅ | 8×8 handwritten digits; each pixel encoded using three thresholds, giving 192 input bits per image. |
| 1.2 | [Implement the 16 two-input logic gates](steps/1.2-implement-the-logic-gates.md) | ✅ | Truth tables, differentiable formulas, and Verilog expressions implemented. Gate tests pass. |
| 1.3 | [Implement the trainable network](steps/1.3-build-the-trainable-network.md) | ✅ | Soft gate selection, fixed connections, and class-score calculation implemented. |
| 1.4 | [Train the baseline](steps/1.4-train-the-baseline.md) | ✅ | 4 layers × 1,000 gates, 60 epochs, seed 0, switching penalty disabled. |
| 1.5 | [Lock each gate to one rule](steps/1.5-lock-the-gates.md) | ✅ | Discretized network saved in runs/digits_w1000/model.json. |
| 1.6 | [Measure recognition accuracy](steps/1.6-measure-recognition-accuracy.md) | ✅ | Soft: 93.78%; hard: 93.56%; loss from discretization: 0.22 percentage points. |
| 1.7 | [Build the independent Python reference](steps/1.7-build-the-python-reference.md) | ✅ | NumPy implementation computes gate outputs, integer class scores, and predictions. Hard PyTorch scores match it. |
| 1.8 | [Export the original Verilog design](steps/1.8-export-the-verilog-core.md) | ✅ | Input/output registers, logic layers, score calculation, predicted class, and valid signals generated. |
| 1.9 | [Generate reference vectors and a self-checking testbench](steps/1.9-generate-reference-vectors.md) | ✅ | Testbench compares every class score and the predicted class against Python. |
| 1.10 | [Verify the trained model in simulation](steps/1.10-verify-the-core-bit-for-bit.md) | ✅ | 450/450 images match exactly. This covers those inputs; it is not formal verification over every possible input. |
| 1.11 | [Run the existing regression tests](steps/1.11-run-the-regression-tests.md) | ✅ | Latest Nov 18 full run: 285 tests pass, no skips (19.18 s). Includes 255 pre-change cases, 23 validation-selection cases and 7 independent step 4.10 review cases. Earlier per-step totals remain historical. |

The second part establishes the FPGA resource cost and achievable performance.

| ID | Task | Status | Specific result or remaining work |
|---|---|---|---|
| 2.1 | [Synthesize the original design for iCE40](steps/2.1-synthesize-the-original-core.md) | ✅ | 2,929 LUT4s, 268 flip-flops, 123 carry cells. Two register stages; one elapsed clock from input capture to output availability. |
| 2.2 | [Export the pipelined design](steps/2.2-add-pipeline-registers.md) | ✅ | Added registers after each of the four logic layers. Six register stages; five elapsed clocks from input capture to output availability. |
| 2.3 | [Verify the pipelined design](steps/2.3-verify-the-pipelined-core.md) | ✅ | 450/450 images match exactly, including scores and predictions. |
| 2.4 | [Synthesize the pipelined design](steps/2.4-synthesize-the-pipelined-core.md) | ✅ | 4,528 LUT4s, 3,523 flip-flops, 123 carry cells. |
| 2.5 | [Establish the timing-analysis flow](steps/2.5-establish-the-fpga-tool-flow.md) | ✅ | Selected iCE40UP5K/SG48 and Yosys → nextpnr-ice40 → IceStorm. Installed nextpnr/IceStorm; counter check passed synthesis, placement/routing, 12 MHz timing, and bitstream generation. Run `bash synth/check_ice40_flow.sh`. This does not establish DLGN timing or board operation. |
| 2.6 | [Prepare a usable top-level interface](steps/2.6-build-the-uart-interface.md) | ✅ | Four-pin UART board top implemented. Each request carries 24 encoded image bytes; each reply carries the class and 10 scores. Both architectures pass 450/450 serial images and synthesize. See `docs/UART_INTERFACE.md`. Physical fit/timing are pending. |
| 2.7 | [Add clock and implementation constraints](steps/2.7-clock-and-pin-constraints.md) | ✅ | Explicit 12 MHz SDC clock plus all four PCF pins accepted by nextpnr. Mapped RX/reset synchronizer connections checked; no timing exceptions. Packing checked for both versions. See step 2.7 learning note for scope and capacity result. |
| 2.8 | [Place and route both architectures](steps/2.8-place-and-route.md) | ◐ | Original routed but failed 12 MHz (7.26 MHz estimate). Corrected head-only pipeline/atomic-input candidate routes at 12 MHz using 4,160/5,280 cells; independently reproduced. Current full-layer+head candidate needs 6,575 cells and cannot fit. |
| 2.9 | [Read and verify maximum-clock timing](steps/2.9-read-and-verify-clock-timing.md) | ◐ | Hash-checked archived report: 19.3858566 MHz estimated Fmax, 51.584 ns synchronous path, passes fixed 12 MHz. Independent archive agrees. Full-layer candidate is oversized and has no routed Fmax; no physical frequency measurement. |
| 2.10 | [Compare latency and throughput](steps/2.10-compare-latency-and-throughput.md) | ◐ | Feasible core: 2 clocks to output, 3 to downstream capture, initiation interval 1 at qualified 12 MHz. UART simulation: 3.377375 ms per request/reply, about 296.08 images/s with an ideal host. Full pipeline: 6/7-cycle behavior checked, but no timing-qualified rate because it cannot fit. |

The third part measures switching before we claim any energy improvement.

| ID | Task | Status | Specific result or remaining work |
|---|---|---|---|
| 3.1 | [Count logical gate changes in Python](steps/3.1-measure-python-switching.md) | ✅ | Baseline average: 0.34976 changes per gate per image transition, using the saved test order. |
| 3.2 | [Verify waveform recording](steps/3.2-verify-waveform-recording.md) | ✅ | Fresh Icarus recording-on/off runs pass 8/8 exact score/class vectors for original and feasible head-only cores; required input/layer/output signals recorded. Independently reproduced; 14 focused tests pass. Short nominal-100-MHz mechanism check only; full baseline capture is documented in 3.3. |
| 3.3 | [Capture full baseline waveforms](steps/3.3-capture-the-baseline-waveform.md) | ✅ | Independently reproduced full capture: 450/450 scores/classes. Historical unpenalized model, feasible head-only core, all saved inputs in original order, standalone streaming at nominal 12 MHz (83,334 ps simulation period). Full VCD input/output/marker decoding and provenance checked; raw reset/fill/drain preserved. |
| 3.4 | [Implement waveform activity analysis](steps/3.4-count-waveform-transitions.md) | ✅ | Digital VCD bit counter groups true aliases by ID, excludes initialization from toggles and separates X/Z changes. 35 independent tests pass; separate per-ID oracle agrees on both full captures. Whole-file diagnostic: 1,843,155 known bit flips; includes markers/control/copies/startup/drain, not a validated useful-work network total or energy result. |
| 3.5 | [Define and verify measurement windows](steps/3.5-define-activity-windows.md) | ✅ | Stage-aligned windows retain 450 known states/449 image pairs each, shifted for register availability; initialization excluded and final outputs retained. Clock/reset/valid/data schedule and held drain verified on both captures. Independent review rechecked the off-phase/drain pulse fix; 22 focused tests pass. These are not one global energy interval; categories and NumPy comparisons are documented in 3.6–3.7. |
| 3.6 | [Separate activity categories](steps/3.6-separate-activity-categories.md) | ✅ | Independently verified exclusive whole-trace ID categories and 14 aligned observations. Canonical settled layers: 628,169 changes / 1,796,000 bit-pair opportunities = 0.34976002; copies excluded. Twenty focused tests pass; separate raw/settled oracles agree on both captures. RTL proxy only; direct NumPy comparison documented in 3.7, no energy claim. |
| 3.7 | [Cross-check Python and RTL activity](steps/3.7-cross-check-numpy-and-rtl-activity.md) | ✅ | Independently verified exact values, transition masks and per-gate counts: 14 observations × 450 images, zero discrepancies, including six tied-score images. Canonical 628,169 changes / 1,796,000 opportunities = 0.34976002, matching fresh NumPy toggle_rate. Twenty-two focused tests pass; fixture-only tie assumption corrected and preserved. No mapped/glitch/power/energy claim. |
| 3.8 | [Measure mapped hardware activity](steps/3.8-measure-mapped-activity.md) | ✅ | Independently verified zero-delay iCE40UP mapped sim: 3,569 net bits, 450/450 exact, 667,463 known whole-trace flips (LUT 569,566), 0 X/Z. Not glitches or energy. |
| 3.9 | [Assess glitch activity](steps/3.9-assess-glitch-activity.md) | ✅ | Independently verified SDF-timed routed UART board, 8 images: core 1.68 extra transitions per settled change (20,402/12,178); interface 0.70. Inertial Icarus model, one delay corner; not energy. |
| 3.10 | [Report complementary switching metrics](steps/3.10-report-complementary-switching-metrics.md) | ✅ | 2p(1−p) 0.3466 vs saved-order 0.3498 vs random-order 0.3473 per gate pair; per-layer 0.28→0.42; 499 constant gates; RTL/mapped/timed views tabled with populations and denominators. |
| 3.11 | Generalize mapped and timed activity tools | ☐ | Added Nov 18; built only if the 4.13 probe says CONTINUE. Accept any model plus its ordered validation workload; consolidate the shared VCD parser/validator; add routed-board core-net classification (exactly category 'core') and reuse the 4.13 standalone M1/M2 code unchanged. Proxy only. |

The fourth part is your switching-aware training extension.

| ID | Task | Status | Specific result or remaining work |
|---|---|---|---|
| 4.1 | Implement the training penalty | ◐ | Code supports λ × mean[2p(1−p)], an IID zero-delay surrogate. Repeated λ=0.3 runs reduce settled validation switching in all four new pairs (mean 16.71%), but only one meets the frozen accuracy allowance; mean loss 1.48 pp. Consistently acceptable accuracy, energy benefit and generality remain unestablished. |
| 4.2 | [Preserve the unpenalized baseline](steps/4.2-preserve-the-unpenalized-baseline.md) | ✅ | Existing run uses λ = 0 and has saved accuracy, model, and logical switching results. |
| 4.3 | [Run an initial penalized experiment](steps/4.3-run-the-initial-penalty-experiment.md) | ✅ | Independently verified fresh matched 60-epoch seed-0 pair. Control: 249/270 hard validation correct, 0.347500 switching. λ=0.1: 245/270, 0.322456 switching (7.21% lower), but 1.48 pp accuracy loss exceeds the frozen 1 pp allowance, so control is retained. Test remains deferred; no energy claim. |
| 4.4 | [Sweep penalty strengths](steps/4.4-sweep-penalty-strengths.md) | ✅ | Independently verified eight-point seed-0 grid. Six new 60-epoch runs plus two explicitly reused 4.3 runs. λ=0.3 selected: 247/270 correct (91.48%) vs control 249/270 (92.22%); 17.17% fewer settled changes with 0.74 pp accuracy loss. Test deferred; one-seed validation choice, not energy evidence. |
| 4.5 | [Repeat selected experiments across seeds](steps/4.5-repeat-the-selected-penalty-across-seeds.md) | ✅ | Eight new 60-epoch runs form paired seeds 1–4 with fixed λ=0.3, plus explicitly reused discovery seed 0. Independently verified methodology, artifacts and aggregation. Primary mean switching reduction 16.71%; mean accuracy loss 1.48 pp; only 1/4 new pairs passes the unchanged allowance. All-pairs consistency fails; no seed discarded or λ retuned. Test deferred; no energy claim. |
| 4.6 | Verify each selected model | ☐ | Export each model and repeat score-and-class comparisons against its own Python reference. |
| 4.7 | Measure each model’s hardware cost and activity | ☐ | Compare accuracy, switching, LUTs, registers, and timing using a consistent procedure. |
| 4.8 | [Plot the tradeoffs](steps/4.8-plot-the-tradeoffs.md) | ✅ | Accuracy versus switching first; accuracy versus estimated or measured energy once available. **Dec 1 (independently verified):** `scripts/make_figures.py` → `docs/figures/`: accuracy vs logical switching, how much survives (16.0% → 3.2% → ≈0.025% estimate), board breakdown (clock once), Gray counters. Accuracy vs energy not plotted: no per-model energy. |
| 4.9 | [Run the optional penalty ablation](steps/4.9-run-the-penalty-ablation.md) | ✅ | Per-sample penalty mode exists, but no experiment has compared it with the batch-mean switching penalty. **Dec 1 (independently verified):** per-sample λ 0.3, seeds 1–4, matched to 4.5 → [results](results/step-4.9-penalty-ablation.json): −6.76% switching (2/4 within 1 pt) vs batch-mean −16.71% (1/4). Logical only; one λ. |
| 4.10 | [Prepare validation-only experiment selection](steps/4.10-prepare-validation-only-selection.md) | ✅ | Independently verified deferred test mode, ordered validation data/reference scores/activity, frozen accuracy-budget policy, matched within-seed selector and checkpoint-based final evaluation. Two one-epoch mechanism runs passed; full suite 285 passes. No useful penalty result claimed; the already inspected digits test remains exploratory. |
| 4.11 | [Assess Gray coding in a separate experiment](steps/4.11-assess-gray-coding.md) | ✅ | First identify candidate pixel/score/counter signals and actual transitions. Current pixel encoding is thermometer. Gray-coded pixel inputs require retraining and explicit input-width/quantization controls; register/counter recoding requires score/class equivalence and area/timing/activity accounting. Separate interface savings from learned-network savings; no automatic benefit is assumed. **Nov 19 first part (independently verified):** routed-board ranking `scripts/rank_board_activity.py` → [results](results/step-4.11-board-activity-ranking.json): UART counters ~69% of board transitions (registers 21.7%), clock 27.2%, core 0.7%. Gray counters could at most ~halve register toggles; next-state effect unknown; pixel recoding touches <1% of board transitions but would shorten requests ~20%. Untested; no recoding implemented. **Nov 26 second part (independently verified):** Gray-coded UART bit timers and idle timeout counter (`--gray-counters`), lockstep-equivalent to binary every clock; both boards synthesized and routed on Linux, seeds 1–3, SDF-timed 8-image captures → [results](results/step-4.11-gray-counters.json): counter flip-flop toggles −48.2% but converter LUT transitions ×11.5, so routed-board transitions (clock once) **+52.8%**; +85 LUT4, +88 packed cells, Fmax unchanged. Negative result for this decode/±1/encode implementation; transitions, not energy. Pixel Gray coding deliberately not implemented (thermometer already one bit per step; needs retraining; <1% of board transitions). Mac step 3.9 design does not reproduce on Linux (synthesis 3,444 vs 3,449 LUT4; placement diverges). |
| 4.12 | [Freeze the hardware-switching stop rule](steps/4.12-freeze-the-hardware-stop-rule.md) | ✅ | Added Nov 18. Policy `docs/experiments/hardware-switching-stop-rule-v3.json` (v1 amended twice before measurement after independent review; 2% core-level threshold, M1 raw / M2 fanout-weighted core transitions, STOP/INCONCLUSIVE/PROCEED, PAUSE/CONTINUE probe) frozen before any hardware measurement of the new models; independently verified (three review rounds; v1/v2 kept in git). |
| 4.13 | [Run the screening probe](steps/4.13-run-the-screening-probe.md) | ✅ | Independently verified (rerun hash-identical; separate oracle exact). Seed 1, 270/270 RTL and mapped exact. Logical 16.0% → mapped M1 **3.2%**, M2 **3.9%** (2.37% without input-register load difference). **CONTINUE**, thin margin. Popcount/adders ≈60% of mapped toggles, nearly unchanged; layer-4 logical reduction only 3.6%. Not energy. |
| 4.14 | Run the hardware switching pilot | ☐ | Added Nov 18; only after CONTINUE. Seeds 1–4 primary, seed 0 secondary, routed SDF-timed core activity, placement seeds 1–3, noise check, final STOP/INCONCLUSIVE/PROCEED. Not an energy result. |
| 4.15 | [Test a layer-targeted switching penalty](steps/4.15-test-a-layer-targeted-penalty.md) | ✅ | Independently verified. Frozen plan followed; 28 models. Seed 1: T* RAMP λ0.3 (2.41% mapped), U* uniform λ0.2 (2.64%); last-layer-only < 1%. Seeds 2–4: **TARGETING_NOT_SHOWN** (RAMP fails accuracy on seeds 2 and 4). Within 1 pp, mapped core-toggle reduction ≤ ~3.6% in every model. Layer-4 resistance mechanism unestablished. Not energy. |

The fifth part turns activity measurements into power and energy evidence.

| ID | Task | Status | Specific result or remaining work |
|---|---|---|---|
| 5.1 | Select a supported power-analysis flow | ☐ | Confirm the FPGA target, software, and activity-file format. The notes propose Vivado for detailed power analysis, but this is not configured. |
| 5.2 | Supply representative switching activity | ☐ | Import simulation activity and check which implemented signals receive it and which use tool defaults. |
| 5.3 | Estimate baseline power | ◐ | Record operating conditions and report static and dynamic power separately, including the tool’s component breakdown. **Dec 1, redone from the routed database (verified):** [walkthrough](steps/5.3-estimate-baseline-power-with-radiant.md): UART board 4.70 mW, ≈15.9 µJ per prediction (clock tree 62%, static 15%, all logic 7%); streaming ≈5.4–12.3 nJ. Earlier 0.52 µJ / 2.9 µJ versions superseded (pre-placement database). Vendor estimate; Vivado per-net flow still open. |
| 5.4 | [Estimate optimized-model power](steps/5.4-compare-model-energy-with-radiant.md) | ◐ | Use the same target, clock, workload, and analysis settings as the baseline. **Dec 1 (verified, proposal-checked):** seed-1 pair (predeclared), Radiant, same flow: −2.45% logic dynamic energy (≈125 pJ per streamed inference) at 1.1 pt validation cost; total energy not established (one placement). [results](results/energy-pair-v1.json). |
| 5.5 | Calculate energy per prediction | ◐ | Divide the stated power quantity by sustained predictions per second; distinguish total energy from dynamic-only energy. Dec 1: energy per prediction from the routed Radiant estimate: UART ≈15.9 µJ; streaming ≈5.4–12.3 nJ; seed-1 λ 0.3 logic energy −2.45%. Not measured. |
| 5.6 | Establish whether the extension succeeds | ☐ | Quantify energy reduction alongside accuracy, area, and performance changes. No energy reduction has been demonstrated yet. |

Physical deployment is a separate branch. It is not required to continue simulation, but it is needed for an actual FPGA demo and electrical measurements.

| ID | Task | Status | Specific result or remaining work |
|---|---|---|---|
| 6.1 | Confirm the available board | ✅ | Notes list an iCEBreaker/iCE40 UP5K; physical availability and connection have not been checked in this session. Dec 1: iCEBreaker V1.1b connected (FTDI 0403:6010, serial `/dev/ttyUSB1`, udev rule for user access). |
| 6.2 | Implement host-to-board communication | ✅ | FPGA UART adapter and packet format implemented; a serial host client and live connection remain pending. Dec 1: `scripts/board_client.py` (pyserial) host client; independently reviewed. |
| 6.3 | Verify the complete board design | ✅ | UART pins, board reset, image assembly, core inference, and serial results pass end-to-end simulation. Host integration and physical-board checks remain pending. Dec 1: complete board design verified on hardware (6.5). |
| 6.4 | Generate and program a bitstream | ✅ | Complete board-specific constraints, placement/routing, timing checks, and programming. Dec 1: step 2.8 validated route packed and programmed with iceprog: VERIFY OK, CDONE high. |
| 6.5 | [Compare board predictions against Python](steps/6.5-run-on-the-icebreaker.md) | ✅ | Send known test images and record exact prediction agreement. **Dec 1 (independently verified):** 450/450 replies equal NumPy, class and all 10 scores incl. 6 ties; 93.56% accuracy; 62.5 images/s wall (host-limited). [results](results/step-6.5-board-demo.json). |
| 6.6 | Set up electrical power measurement | ☐ | Identify measurement equipment and whether we can measure an FPGA supply rail or only whole-board power. |
| 6.7 | Compare physical energy consumption | ☐ | Run identical workloads and record power, runtime, and predictions for baseline and optimized designs. |

Finally, we need a reproducible experiment package and the course deliverables.

| ID | Task | Status | Specific result or remaining work |
|---|---|---|---|
| 7.1 | [Maintain current project notes](steps/7.1-maintain-project-notes.md) | ✅ | Project context (docs/PROJECT_CONTEXT.md) contains the verified baseline and architecture comparison. |
| 7.2 | Automate experiment summaries | ☐ | Collect configuration, seed, accuracy, switching, resources, timing, and power into a consistent results table. |
| 7.3 | Preserve reproducible artifacts | ◐ | Local models and logs exist, but runs/ is gitignored. Decide how final artifacts will be archived. |
| 7.4 | Expand beyond the toy dataset | ◐ | MNIST loading and training support exist; no saved MNIST experiment was found. Larger experiments follow the working baseline. |
| 7.5 | [Prepare the final report, plots, slides, and demo](steps/7.5-prepare-the-final-report.md) | ✅ | Slides and live board demo done Dec 1–4. **Dec 7:** 7-page IEEE two-column report `docs/report/h02_final_report.pdf` (6 figures, 5 tables, 12 references), every number from verified results; independently proofread and fact-checked ([review](reviews/step-7.5-report-review.md)). |
| 7.6 | Send manuscript draft for professor review | ☐ | Write alongside experiments; send Professor Eshraghian a concrete draft with figures, measurement definitions, limitations and open questions before submission. Prior discussion targeted MCSoC 2027/November 30; independently verify venue dates before submission. Sending requires explicit user authorization. |
