# Energy-Aware Differentiable Logic Gate Networks
## Research execution plan — December 22–28, 2026

**Project:** `h02-difflogic-fpga`  
**Research supervisor:** Prof. Jason Eshraghian  
**Experiment and hardware results freeze:** December 28, 2026 (Pacific time)  
**Paper deadline:** December 30, 2026  
**Purpose:** Instructions for Anoop and the VS Code coding assistant. This is an execution plan and results ledger specification, not a draft of the research paper.

> Start with the standard MNIST benchmark; then evaluate Fashion-MNIST and, subject to compute and time, CIFAR-10. Establish matched unregularized reference models before testing the three requested switching penalties. Select a software method using validation data, then validate its hardware implications on the existing Lattice iCE40UP5K platform. Record every experiment, including failed or inconclusive runs.

---

## 0. Research objective and non-negotiable requirements

### 0.1 What question are we answering?

Can differentiable logic gate networks (DLGNs) be trained to reduce inference switching activity while maintaining classification accuracy, and to what extent do these reductions survive synthesis and FPGA implementation?

Separate three claims:

1. **Learning:** Does the modified training objective reduce transitions in the discretized Boolean network?
2. **Generalization:** Does it do so on more than one dataset, under controlled comparisons and acceptable accuracy loss?
3. **Hardware:** Do fewer learned-gate transitions translate into fewer mapped/routed circuit transitions and lower *estimated* dynamic energy?

Do not equate a reduction in logical gate switching with a reduction in physical power. The purpose of each subsequent step is to test these claims rather than assume them.

### 0.2 Translate Jason's feedback into engineering requirements

| Supervisor's feedback (from email and PDF annotations) | Execution requirement |
|---|---|
| The idea is strong, but the current evidence falls below publication standards. | Keep the central research question; strengthen the evidence rather than expand the paper's claims. |
| One small benchmark is easy to criticize; MNIST, Fashion-MNIST and CIFAR-10 are more desirable. | Establish standard-dataset baselines and matched comparisons. Prioritize MNIST, then Fashion-MNIST. Attempt CIFAR-10 if it can be evaluated rigorously within the time budget. Record any omitted benchmark and the reason. |
| Larger datasets need not be implemented on the FPGA; software switching estimates are acceptable. | Evaluate larger networks in software. Retain the small 8×8 digits network for hardware evaluation. State exactly which dataset is used on each platform. |
| Motivate why switching power matters and show the actual contribution. | Compare standard DLGN training against switching-aware training. Explain the link between switching and dynamic power and its limitations. |
| Read energy-aware learning work from Binh Nguyen and Jason, and relevant DLGN benchmarks. | Conduct a focused primary-paper literature review alongside implementation. Establish what is known, what differs and what remains uncertain. Do not claim novelty prematurely. |
| Too much space goes to engineering details and golden-model verification. | Keep regression tests, tool logs and exhaustive figures in the repository; summarize verification briefly in the manuscript. |
| Results are presented without context or interpretation. | For each experiment record the question, matched comparison, observation, interpretation, alternative explanations and limitations. |
| Notation and the meaning of the baseline are unclear. | Define every variable once, label each metric with a unit or denominator, and identify the baseline by dataset, architecture, seed and protocol. |
| LLM prose is unacceptable; write logically and independently. He is comfortable with AI-assisted implementations if checked. | Coding agents may implement, debug, analyze and organize artifacts. Anoop must inspect the code and results and independently write the scientific manuscript. Do not ask the agent to produce publication-ready prose or invent citations. |

Jason stopped reviewing in detail around page 4; this is not technical approval of the existing method or the remaining pages. Treat all claims as subject to verification.

### 0.3 Historical evidence to preserve (not new results)

Source: the existing seven-page class report, especially Tables I–IV and Figures 3–5. These figures are reported in that document and have not been independently reproduced for this plan.

| Item | Reported historical result | Qualification |
|---|---:|---|
| 8×8 Digits dataset | 1,797 images; 192 encoded input bits | Four layers of 1,000 learned gates, 4,000 total |
| Historical hard-model accuracy | 93.56% | 450 images; exploratory test set viewed during development |
| Logical switching, historical baseline | ~35.0% | Mean output transitions per gate per consecutive image pair |
| Matched penalty control mean accuracy | 92.41% | 270 validation images, four paired seeds; not the 93.56% historical test run |
| Original batch-mean penalty, lambda = 0.3 | −16.7% logical switching; −1.48 percentage points (pp) accuracy | Four seeds; only one met the ≤1 pp loss rule |
| Per-sample penalty ablation | −6.8% logical switching; −1.39 pp accuracy | Historical alternative, distinct from the new direct switching penalty |
| One mapped hardware diagnostic | −16.0% logical activity → −3.2% mapped core toggles → −2.45% estimated logic dynamic energy | Seed 1; accuracy loss ~1.11 pp, outside original acceptance budget; not proof of whole-board savings |
| Physical FPGA baseline fit | 4,160 / 5,280 logic cells (~78.8%) | iCE40UP5K, 12 MHz target; estimated Fmax 19.39 MHz |
| Baseline FPGA verification | 450/450 images bit-exact | Functional validation, not electrical power measurement |

Important: Do not mix the exploratory test baseline with a different validation baseline. Reproduce the historical numbers if possible, but keep any new results under a separate protocol ID. The fact that one selected penalty strength failed the accuracy constraint in three seeds does not justify assuming MNIST or other datasets will fail.

### 0.4 Decisions fixed before experiments

These are proposed experimental defaults; confirm them in the run manifest before the first sweep. Any change must be justified, versioned and applied to matched controls.

- Primary accuracy budget: **no more than 1.0 percentage-point loss** against the corresponding unregularized model. Also report results at 0.5 pp and 0 pp loss as descriptive thresholds, not post-hoc selection rules.
- Primary activity metric: mean settled logical transitions per gate per consecutive evaluated input pair, after discretization. Report absolute transition counts as well, particularly when comparing sizes.
- Primary method comparison: same dataset, split, preprocessing, architecture, connectivity seed, weight initialization, optimizer, training duration, evaluation input order and measurement routine.
- For final comparisons use at least four paired seeds if resources permit (suggested seeds 1–4, consistent with the existing study). Use a separate discovery seed (suggested 0) for pilot lambda sweeps; do not include it in confirmatory averages. If fewer seeds are feasible, state that the evidence is preliminary.
- Select configurations on validation data only, before running final held-out test evaluation. Do not repeatedly tune after seeing test performance.
- For a fair direct comparison of methods, report completed common seeds for each, retain failures, and distinguish discovery sweeps from confirmation.
- If the predefined accuracy criterion cannot be met, record the negative result. Do not silently change the rule, omit failed seeds, or claim accuracy is preserved.
- For the original claim of robust performance, require every confirmatory validation seed to meet the primary 1 pp bound. Report mean, standard deviation and fraction meeting the bound even if the strict rule fails. A mean below 1 pp alone is not sufficient for an all-seeds claim.
- Do not assume lower average activity means fewer total toggles, a smaller netlist, lower energy or improved area. Compare those separately.
- Freeze all experimental outputs by December 28; stop new experiments after the cutoff unless correcting a documented integrity error.

---

## Step 1 — Expand benchmark coverage and establish the unregularized baselines

**Goal:** Demonstrate that standard DLGNs can be trained and discretized on representative tasks and obtain a trustworthy reference for each dataset before introducing any new penalty.

### Step 1.1 — MNIST: setup, data and baseline

**Priority: mandatory; begin immediately.** This is a new benchmark for this project, not merely an expansion of the existing 8×8 digits inputs.

1. Inspect the actual repository:
   - Locate training, input encoding, architecture, loss, discretization, evaluation, RTL export and power-estimation scripts.
   - Inspect Git status; preserve existing uncommitted work and the historical results. Create a new experiment branch only if appropriate.
   - Record the Git commit, Python/PyTorch versions, package lock or environment file, GPU/CPU device, GPU memory, tool versions and reproducible seed handling.
   - Check GPU availability and estimate wall-clock runtime on a short pilot. If CUDA is unavailable, choose a feasible implementation and document the limitation; do not invent a GPU result.
2. Obtain MNIST from a verified source/package and record dataset version, transforms and split indices. Standard MNIST has 60,000 training and 10,000 official test images, 28×28 grayscale, 10 classes.
   - Propose fixed stratified 50,000 training / 10,000 validation split from the official training partition.
   - Keep the official test set locked until Step 4.
   - Record dataset/split checksums or index manifests. Save exact preprocessing.
3. Select a binary input encoding from the original DLGN benchmark implementation if available. Otherwise choose and document a fixed encoding, e.g. three thermometer thresholds (0.25, 0.5, 0.75) = 2,352 input bits for 28×28 images. This is a proposed fallback, not a claim that the published benchmark used it.
   - Test edge values and ordering. Avoid training/validation/test transform inconsistencies.
4. Review the original DLGN paper and repository for a standard MNIST architecture, training schedule, GroupSum temperature and baseline accuracy. Our class report describes a small published model with 6 layers × 8,000 learned gates and 97.69% accuracy; verify this directly before citing. Match its setup where feasible; otherwise disclose architecture/encoding/training differences and avoid claiming an exact reproduction.
5. Adapt the current DLGN to the MNIST input dimension and choose the largest feasible benchmark architecture with sufficient baseline performance. Use a small smoke test first, then freeze the main configuration.
   - Check gate indexing against truth tables, fixed two-input connections, soft/hard outputs, final GroupSum size divisible by 10, cross-entropy and argmax.
   - Test gradient propagation, finite losses, correct batch scaling and no leakage.
6. Train an unregularized model (lambda = 0). Log training and validation loss, soft/hard validation accuracy, number of gates, measured hard switching, total transitions and elapsed time.
   - Discovery seed first. If successful, run the remaining matched seeds or schedule them alongside Step 2.
   - Save checkpoints and config files so future penalty conditions can be reproduced.
7. Create a baseline summary and compare published results only after verifying the reference protocol. Explain why any gap exists or remains unexplained.
8. Save Step 1.1 results and run its acceptance checks before advancing; do not wait for every long baseline run to finish if the same reproducible configuration is already validated and other jobs can run independently.

**Expected output:** `results/01_benchmarks/mnist_baseline/`, a reproducible baseline config, checkpoint(s), raw logs, metrics, first accuracy and activity charts, benchmark comparison and step summary.

| Possible outcome | Action and interpretation |
|---|---|
| Healthy baseline with credible hard accuracy and stable evaluation | Continue to matched penalties. |
| Accuracy lower than a published DLGN result | Audit differences in architecture, encoding, training and split; reproduce or explicitly report a different reference. No direct state-of-the-art claim. |
| Large soft-to-hard accuracy gap | Investigate discretization, gate indexing and training before attributing differences to any penalty. |
| CPU/GPU memory or runtime too high | Profile, use a feasible documented architecture/batch size, or optimize implementation without changing the experimental question; rerun matched controls if config changes. |
| Training diverges or baseline is invalid | Fix implementation before using the dataset for claims. Log failed runs. |

### Step 1.2 — Fashion-MNIST: second benchmark

**Priority: high.** Use it to test whether results generalize from digit recognition to clothing classification.

1. Obtain the standard dataset (28×28 grayscale, 10 classes; 60,000 train, 10,000 test). Use a fixed stratified 50k/10k split of its official training partition and lock the official test set.
2. Reuse the MNIST input encoding and architecture for an informative matched transfer if feasible. If a different established Fashion-MNIST benchmark architecture is needed, justify it and freeze it for all Fashion-MNIST penalty conditions.
3. Train AND record lambda = 0 baselines with the matched seed protocol; compute hard activity using Fashion-MNIST evaluation order and its own reference controls.
4. Compare baseline accuracy, activity per gate, total transitions, model size, and runtime with MNIST; don't infer directly that a dataset is harder because accuracy alone differs. Look at the corresponding published benchmark when available.
5. Save `results/01_benchmarks/fashion_mnist_baseline/` and update the cross-dataset baseline table.

| Possible outcome | Action |
|---|---|
| Healthy second baseline | Proceed with all three penalties. |
| Lower baseline performance than MNIST | Report it; verify the setup and use within-dataset penalties vs control, not MNIST as the control. |
| Generalization requires a different architecture | Compare within that architecture; note dataset and architecture are jointly changing across datasets. |
| Insufficient compute | Prioritize the paired MNIST and Fashion-MNIST experiments before CIFAR-10; label incomplete experiments. |

### Step 1.3 — CIFAR-10: third benchmark, resource-dependent

**Priority: attempt after establishing MNIST and Fashion-MNIST; optional full sweep.** Jason named CIFAR-10 as desirable, not as a mandatory FPGA deployment.

1. Obtain standard CIFAR-10 (32×32 RGB, 10 classes; 50,000 training, 10,000 test); fixed stratified proposed split 45,000 training / 5,000 validation, official test locked.
2. Review published DLGN benchmarks, including convolutional variants if appropriate. Choose a supported architecture and input encoding, and record any additional preprocessing, augmentation and training differences.
3. Run a time/memory pilot to determine feasibility. If using an illustrative 3-threshold-per-channel encoding, verify 32 × 32 × 3 × 3 = 9,216 bits; this is not automatically the published benchmark protocol.
4. Establish a meaningful baseline. If a suitable full experiment can be completed by the cutoff, run all three penalty methods with matched controls under Step 2. Otherwise report a completed baseline/pilot separately and do not imply an evaluated penalty comparison.
5. Save `results/01_benchmarks/cifar10_baseline/` and mark status as complete, pilot only, blocked, or not started with reason.

| Possible outcome | Action |
|---|---|
| Valid baseline and affordable training time | Run the three software conditions. |
| Baseline viable but sweep too expensive | Run a clearly identified exploratory subset only; no final robustness claim. |
| Poor baseline or incompatible architecture | Defer instead of drawing conclusions from invalid comparisons. |
| Compute unavailable / deadline risk | Document why CIFAR-10 was deferred and retain the two stronger benchmarks. |

### Step 1.4 — Keep 8×8 Digits as the hardware anchor

1. Reproduce the existing 192-bit encoding, four 1,000-gate layers and testbench where possible.
2. Preserve the historical 1,077 training / 270 validation / 450 reserved images protocol if it is available and appropriate. Historical 450-image accuracy was already viewed; any evaluation on it must be described as exploratory, not newly untouched evidence.
3. Train matched controls under the software method-comparison protocol. Keep the architecture and hardware target fixed for later export.
4. Save `results/01_benchmarks/digits_baseline/`.
5. Optional quick diagnostic only: run 4×2,000 and 4×4,000 gates on the same split, with matched baselines and a small penalty grid; hold readout scaling and training protocol constant or document necessary adjustments. This tests network-width effects, not dataset generalization. Report absolute transitions and gate count. Do not let this delay MNIST.

### Step 1.5 — Baseline quality gate and results table

Populate the following table from actual runs. A blank or PENDING is not zero. Use one row per architecture if more than one was evaluated.

| Dataset | Split ID | Architecture/encoding | Seed count | Soft val acc (%) | Hard val acc (%) | Hard activity (toggles/gate/pair) | Total toggles per pair | Runtime | Published reference / protocol match | Status |
|---|---|---|---:|---:|---:|---:|---:|---|---|---|
| MNIST | TBD | TBD | — | — | — | — | — | — | TBD | PENDING |
| Fashion-MNIST | TBD | TBD | — | — | — | — | — | — | TBD | PENDING |
| CIFAR-10 | TBD | TBD | — | — | — | — | — | — | TBD | PENDING |
| 8×8 Digits | TBD | 4×1,000; 192 bits | — | — | — | — | — | — | Historical report | PENDING |

Step 1 is not complete for a dataset until the baseline is valid, the split and configuration are frozen, and results are logged. Other datasets may proceed independently.

---

## Step 2 — Compare the three switching-aware training methods in software

### Step 2.1 — Common mathematical and evaluation definitions

For each learned gate g in a batch of B examples, let y[g,j] be its differentiable (soft) output in [0,1]. Let p[g] be the batch mean of those soft outputs. After discretization, b[g,t] is the Boolean output of gate g on evaluation input t in a documented order.

- L_CE = classification cross-entropy.
- N = number of learned gates included in regularization/measurement (define scope; default is all learned layers, excluding encoder and readout; report per-layer metrics separately).
- lambda >= 0 = penalty coefficient.
- Overall loss = L_CE + lambda × L_activity, with the schedule specified below for Method C.
- Accuracy = correct predictions / evaluated examples × 100.
- Accuracy loss in pp = baseline accuracy − penalized accuracy; negative loss means accuracy improved.
- Hard switching rate r = sum over g and t=1..M−1 of [b[g,t] != b[g,t+1]] / (N × (M−1)).
- Total settled logical transitions per input pair = N × r.
- Relative activity reduction (%) = 100 × (r_baseline − r_penalized) / r_baseline (undefined if baseline activity is zero; report absolute difference instead).
- Never call r power or energy. The estimate excludes glitch transitions, capacitance/routing and non-DLGN logic.

Use the same evaluation order within each matched pair. Evaluate hard gates after discretization, in addition to logging soft training penalties. Do not use only the penalty value as evidence of real transitions. Count transitions across evaluation batch boundaries so r is independent of evaluation batch size. Use streaming accumulation if full gate histories are large. Report at least one fixed input order; optional sensitivity check with several predetermined permutations. If using a shuffled evaluation distribution, do not claim applicability to temporally correlated sensor workloads without further evidence.

### Step 2.2 — Method A: original batch-mean switching penalty

```math
p_g = (1/B) Σ_j y[g,j]

L_A = (1/N) Σ_g 2 p_g (1 − p_g)

L = L_CE + λ L_A
```

Why: if consecutive Boolean outputs are independent with probability p of being 1, the expected toggle probability is P(0→1)+P(1→0)=2p(1−p). During training the soft batch mean is a proxy, not an exact switching measurement. It encourages outputs biased toward 0 or 1.

Implementation: differentiable batch reduction across examples first, then average across learned gates. Keep layer weighting proportional to gate count so each gate has equal weight. Verify orientation of tensor dimensions; avoid detach or integer conversion in the training loss.

Tests:
- Constant zero / one Boolean output → penalty 0.
- Balanced binary [0,1,0,1] → batch-mean penalty 0.5.
- Balanced binary [0,0,1,1] → same batch-mean penalty 0.5, despite different actual ordered activity.
- Constant soft output of 0.5 → penalty 0.5. Check finite gradient values on nonstationary inputs.
- lambda = 0 reproduces the control objective.

Record consequences: does the method increase constant gates, change gate distributions, affect late layers more/less, cause discretization collapse, or sacrifice classification? These are hypotheses to test; do not assume causation.

### Step 2.3 — Method B: direct switching penalty

```math
L_B = (1/[N(B−1)]) Σ_g Σ_(j=1)^(B−1) |y[g,j+1] − y[g,j]|

L = L_CE + λ L_B
```

Why: penalizes differences between consecutive soft outputs directly instead of estimating them solely from the marginal batch mean. On binary outputs it equals the settled toggle indicator.

Implementation:
- Use a deterministic training sequence per seed and epoch; use the same example order for matched methods. For shuffled independent images, state that within-batch pairs represent random input transitions. Do not sort by class or manufacture favorable ordering.
- Define that training pairs are within each batch (exclude between-batch pairs consistently; skip B=1 for this term). Evaluation, however, counts across boundaries and uses identical hard metrics for all methods.
- Normalize by exactly the number of gate/pair observations. Use valid subgradients for absolute value; test backprop and device behavior.
- A constant *soft* output can yield zero direct penalty even if discretization later behaves differently. Monitor classification, soft-to-hard gap and actual binary switching.
- Do not claim this is the historical per-sample penalty. That old penalty was mean 2y(1−y) applied to individual sample outputs, not consecutive differences.

Tests:
- Constant [0,0,0,0] → 0.
- Alternating [0,1,0,1] → 1.
- Grouped [0,0,1,1] → 1/3, despite having the same mean as the alternating sequence.
- Constant soft [0.5,0.5,0.5] → 0 (illustrates limitation).
- Verify B=1 handling, boundary accounting, finite gradients and lambda=0 equivalence.

### Step 2.4 — Method C: gradually introduced batch-mean penalty

Use exactly Method A's L_A, but change the coefficient over time.

```math
L(e) = L_CE + λ(e) L_A

λ(e) = 0                           during warm-up
λ(e) = λ_max × linear ramp fraction during ramp
λ(e) = λ_max                       during remaining epochs
```

Suggested schedule (freeze before comparing; e = epoch, E = total epochs):
- First 20% of training: lambda = 0.
- Next 40%: increase linearly from 0 to lambda_max.
- Final 40%: hold lambda_max.
- For 60 epochs, example warm-up 12 epochs, ramp approximately epochs 13–36, hold approximately 37–60. Define exact discrete indexing in config and test edge values.

Why: allow a network to learn the classification task initially, then impose switching constraints. It is a training schedule variant rather than a wholly new activity equation. Compare at equal total training budgets; any extra fine-tuning must be a separate experiment with a matched control. Do not claim the schedule works until results establish it.

Log lambda at each epoch, raw activity term, weighted penalty, CE, validation hard accuracy and measured hard activity. Test lambda=0 throughout, endpoint schedule and reproducibility.

### Step 2.5 — Pilot sweep (MNIST first, then Fashion-MNIST, Digits, and viable CIFAR-10)

1. Freeze the dataset/architecture configuration from Step 1. Use the discovery seed only to screen configurations.
2. Suggested initial coefficient grid: 0, 0.01, 0.03, 0.1, 0.3. Add 0.001 or 0.003 if even the smallest penalty damages accuracy, and 1.0 only as a justified stress test if resources permit. Reuse the exact same lambda=0 reference for all three methods within a dataset/architecture/seed.
3. For Method C these nonzero values are lambda_max. Same numeric lambda does not mean the three methods exert equal pressure; raw loss scales differ, so compare the accuracy–activity trade-off, not merely matching coefficient values.
4. If pilots use shortened training, label them pilots and retrain shortlisted models at the exact reference training budget before drawing conclusions.
5. Report all discovery points, not just the best ones. Select each method's candidate on validation data by lowest switching under the ≤1 pp budget; break ties by higher hard accuracy, then smaller coefficient.
6. If none meets the rule, keep the unregularized control as the accepted reference and label penalized points as trade-offs. Optionally run the predeclared weaker grid rather than inventing an after-the-fact acceptance threshold.
7. Use measured runtimes and available devices to schedule jobs. Avoid committing to an exhaustive expensive sweep before profiling. Use resumable checkpoints, unique run IDs and no concurrent processes that overwrite artifacts.
8. Save the complete results and comparison immediately after each run. Record failed configurations and reasons.

### Step 2.6 — Repeated-seed confirmation

Train matched controls and selected candidates with the independent confirmatory seeds (1–4 suggested), using fixed configs from discovery. Each seed must share initial parameters/connectivity and data ordering between its control and candidate as applicable. Use deterministic evaluation and log any platform nondeterminism.

For each method and dataset:
- Evaluate hard accuracy and activity on validation; record paired losses and reductions for each seed.
- Compute mean and sample standard deviation of paired accuracy loss and relative activity reduction. Include individual seed points and n, not just aggregate values. With few seeds avoid overclaiming statistical significance.
- Count seeds meeting the ≤1 pp bound. Confirm that the activity reduction is positive and consistent; report regressions.
- Compare all three methods against the same corresponding controls and each other. If a coefficient was selected on discovery, do not retune it on confirmatory seeds and call the same data independent.
- For any additional exploratory experiments create a new protocol revision and clearly separate them from the main result.

### Step 2.7 — Record all outcomes (decision matrix)

| Observed result | Interpretation | Next action |
|---|---|---|
| Reduced hard activity, all seeds within accuracy budget | Promising validation evidence at that configuration | Candidate for Step 4; verify held-out test and hardware anchor |
| Reduced activity, improved accuracy | Potentially promising; does not establish causation or generalization alone | Verify repeated seeds, held-out evaluation, fair matched protocol |
| Reduced activity, modest loss that fails the budget in some seeds | Trade-off, not robust accuracy preservation | Report mean and failures; evaluate already planned weaker settings/schedule |
| Large activity reduction, large loss | Penalty may suppress useful computation | Keep in plots, inspect constant gates, layer effects, soft/hard gap |
| Lower soft penalty but no hard switching reduction | Proxy/optimization/discretization mismatch | Check direct hard measurements and code; avoid claiming success |
| Activity increases | Negative outcome in this setup | Verify implementation; retain and explain uncertainty |
| No meaningful activity or accuracy difference | No demonstrated benefit | Report null result and measurement variability |
| Different methods win on different datasets | Method effectiveness may be dataset/architecture-dependent | Report per-dataset results; distinguish general method choice from dataset-specific tuning |
| Software advantage but total toggles grow with network size | Per-gate metric is not a whole-circuit improvement | Report model size and absolute activity; do not imply lower energy |
| Training failure / unsupported hardware / timeout | No valid outcome | Keep error logs and status; retry only with documented changes |

---

## Step 3 — Literature review, interpretation and benchmark comparisons (parallel work)

### Step 3.1 — Focused primary-source review

Start this on December 22 in parallel with training so results are interpreted in context.

- Read and record the original DLGN method, published digit benchmarks and current relevant convolutional DLGN work.
- Find the energy-aware learning work Jason specifically referred to (Binh Nguyen / Jason Eshraghian). Confirm exact title, authors, venue/preprint and what energy quantity is optimized. If uncertain, ask Jason for the specific reference rather than guess.
- Review relevant work on switching-aware learning, hardware energy-aware loss functions, DLGN FPGA implementations and LUT mapping.
- For each paper record verified URL/DOI, architecture, dataset, energy metric, objective, baseline, key quantitative result and limitation. Retain a short note in Anoop's own words explaining the difference from our approach.
- Separate published accuracy results under different protocols from our matched controls. A literature benchmark is context unless matched exactly. Avoid claiming state-of-the-art or novelty without sufficient evidence.

Create `literature/references.md` and `literature/comparison.csv`. Suggested columns: verified citation, method, dataset, network architecture, train/test protocol, reported accuracy, activity/power metric, hardware, measurement type, relevance, differences.

### Step 3.2 — Interpret results, not just list measurements

Generate the following core figures only from saved data:
1. For each dataset, accuracy vs hard logical switching; unregularized baseline plus all methods and coefficients (validation discovery and confirmation visually distinguished).
2. Paired accuracy loss vs relative activity reduction, with the 1 pp acceptance boundary and all confirmatory seed points.
3. Across datasets, method-level mean activity reduction and accuracy change with seed variability and number of valid seeds.
4. If informative, distributions of learned gate types and per-layer activity for control vs candidates; explain possible links with constant gates and synthesis, not unsupported causality.
5. Later, a hardware comparison figure showing the reduction at logical, mapped, routed and estimated energy stages separately.

Use consistent axes, units, labels and baselines. Display percentage points for accuracy loss, percent for *relative* activity reduction. Include architecture and denominator in captions. Do not combine metrics from different seeds to suggest a single pipeline effect.

For each material finding, answer in notes:
- What was the hypothesis?
- What exactly was held fixed?
- What changed, quantitatively?
- Is it reproducible across seeds or datasets?
- What mechanisms are supported by evidence versus merely hypothesized?
- What could confound the result?
- What does the result not establish?

---

## Step 4 — Final software selection and held-out evaluation

### Step 4.1 — Select a candidate before opening test data

Choose based on confirmation of the validation rule, valid paired comparisons, consistency of hard activity reductions and acceptable compute/architecture size.

1. For each dataset compare each method's confirmed candidate against the matched control.
2. Prefer methods that robustly meet ≤1 pp accuracy loss and reduce activity; among them prefer stronger reduction, reporting absolute toggles as context.
3. If no method meets the requirement, report no accepted method under this protocol. A trade-off can still be useful research; clearly label it. Do not force a success claim.
4. Choose a globally promising method using cross-dataset validation evidence (not test results); preserve dataset-specific coefficients and note differences. Selection is a planned research decision, not proof that one method is universally optimal. If methods differ across datasets, report that honestly rather than cherry-pick.
5. Freeze `results/selection.json` with config IDs, checkpoint hashes, seeds, validation evidence, reason, expected test evaluation and timestamp. Keep the selected control and candidate(s).
6. For hardware, use the selected method and a validation-selected Digits coefficient/seed. Predeclare an export seed (e.g. seed 1) for matched comparison; if all-seeds criterion fails, clearly label any fixed-seed export as a diagnostic, not an accepted model. If an export fails, record it and use a documented fallback rather than selecting the best test seed.

### Step 4.2 — Run final held-out test evaluation

On the newly locked official MNIST, Fashion-MNIST and any fully evaluated CIFAR-10 test set, evaluate the frozen control and selected candidate per method/seed once. Save predictions, hard switching, paired test accuracy and activity metrics; clearly distinguish validation from test. A model selected on validation may not meet the test accuracy budget, and that must be reported.

Do not implicitly compare the historical 8×8 test figure to the standard-dataset results. Since that test split was viewed during development, report it as historical/exploratory unless independently fresh data are obtained. Do not call a re-split of already inspected data a pristine test.

**Software freeze checklist**
- [ ] Actual baseline outputs for MNIST and preferably Fashion-MNIST.
- [ ] Three penalty implementations tested and results recorded (CIFAR-10 coverage depends on feasibility).
- [ ] Discovery sweep and repeated-seed confirmation separated.
- [ ] Selected models/configurations/checkpoint hashes recorded before test evaluation.
- [ ] Test results separate from validation.
- [ ] Figures generated and verified against raw data.
- [ ] All negative findings and missing experiments explicitly stated.
- [ ] Anoop can explain how each penalty works and what the findings mean.

---

## Step 5 — Lattice hardware validation after software selection

**Target:** Existing iCEBreaker board / Lattice iCE40UP5K, with 5,280 logic cells and 12 MHz target. Do not try to fit the larger MNIST/Fashion-MNIST/CIFAR-10 networks directly on this limited FPGA for the deadline. Their evaluation is a software-level logical switching estimate. Use the 8×8 Digits hardware anchor.

### Step 5.1 — Freeze matched Digits models and export RTL

- Select the two trained hard models (lambda=0 and validation-selected penalty configuration) using Step 4. Keep their respective architecture/seed, input encoder, GroupSum/readout, register structure, UART interface and clock matched.
- Export using the existing deterministic RTL flow. Preserve model JSON, RTL, checkpoint/config hashes, input sequences, expected class scores, labels and predicted classes.
- Perform bit-exact NumPy / hard PyTorch / RTL comparison for all evaluated images and all ten class scores (including ties). Do not merely compare final accuracy.
- Reuse the existing board and toolchain. Verify the available Yosys, nextpnr, IceStorm, simulator and Lattice Radiant versions rather than assuming historic commands still work. Save actual commands and logs.
- If model fails bit-exactness, stop downstream claims and fix or flag the run.

### Step 5.2 — Measure zero-delay RTL and synthesized mapped activity

1. Simulate both models on the exact same predeclared input sequence. Align measurement windows, reset exclusion, input boundaries and clock cycles.
2. Measure RTL learned-gate transitions and check against the software metric.
3. Synthesize each design to LUTs/FFs/carry logic under the same constraints. Save synthesis reports, netlists, mapping statistics, resource utilization and where constant logic is removed.
4. Simulate the mapped netlist with zero delay; compute core net transitions per completed inference and optional fanout-weighted transitions. Define the exact scope (e.g. input registers, learned logic, GroupSum and argmax; exclude clock and unrelated UART logic consistently). Record whole-board scope separately if useful.
5. Record total and normalized activity and differences in node count. A learned Boolean gate is not one LUT: synthesis may merge logic or eliminate constants, explaining a possible gap between learned gate and mapped activity. Test rather than assume that explanation.

### Step 5.3 — Place and route, timing and glitches

- Run placement/routing with matched constraints and tool settings. Report LUT/FF/carry/packed-cell counts, clock target, Fmax or slack, whether timing passes, and inference cycles/latency. Record tool versions and placement seed.
- Use at least three paired placement seeds if time permits (same seeds/settings on the two designs), because placement variability can affect routing and energy estimates. If only one placement is possible, report that limitation.
- Run timing-annotated simulation for a feasible common input sequence, documenting the number and choice of samples, delay corner, warm-up, timing window and glitch-count method.
- Keep clock, core and UART activity separately scoped. Ensure both designs perform the same amount of work under the same conditions.
- Do not report theoretical throughput as measured throughput. Distinguish streaming assumptions from actual UART-host throughput.

### Step 5.4 — Lattice Radiant power/energy estimation and physical validation

- Use the existing supported Lattice Radiant power workflow. Keep part, voltage, frequency, temperature assumptions, measurement workload, activity-factor definition, routing constraints and throughput assumptions consistent and log them.
- Determine exactly whether the available power tool consumes per-net activity or clock-domain aggregate factors; the historical report used an aggregate AF for iCE40UP. Record how each input factor was calculated, which nets/clock domain it covers, and limitations of the model.
- Report control vs candidate estimates separately for logic dynamic, routing, clock, I/O, static and total power where available. Calculate energy per inference with a matched workload and throughput: E = power / completed inferences per second. If estimating streaming inference at 12 MHz with one accepted input per clock, state that assumption and distinguish it from UART measurement.
- Where possible, program both designs on the board and verify predictions/scores on the identical recorded sequence. Report what was actually flashed and tested (board ID, bitstream hash, accuracy, completed inferences, mismatch count). If only one or neither can be flashed, say so.
- Optional electrical power measurement only if a calibrated setup and controlled workload are actually available; identify measurement scope and static/background power. Do not describe board functional verification, VCD toggle counts or Radiant model estimates as measured electrical energy.

### Step 5.5 — Hardware results comparison

Fill only from verified same-pair measurements. Use additional rows for placements if applicable.

| Metric (units and measurement scope) | Control | Selected penalized model | Relative difference | Conditions / uncertainty |
|---|---:|---:|---:|---|
| Hard Digits accuracy (%) | — | — | pp difference | Same split/seed |
| Learned gate activity (toggles/gate/pair) | — | — | — | Same input order |
| Learned gate total transitions / inference pair | — | — | — | N × r |
| Mapped core toggles / inference | — | — | — | Zero delay |
| Fanout-weighted mapped activity | — | — | — | Proxy, not capacitance |
| Routed core toggles / inference | — | — | — | Including modeled glitches |
| Logic cells used | — | — | — | / 5,280 |
| Fmax (MHz), clock target / timing pass | — | — | — | Same constraints |
| Radiant logic dynamic power (mW) | — | — | — | Estimate |
| Radiant logic dynamic energy (nJ/inference) | — | — | — | Estimate |
| Radiant total energy (nJ or µJ/inference) | — | — | — | Same workload/scope |
| Physical board score matches | — | — | — | Number correct / number evaluated |
| Electrical energy if measured | — | — | — | Actual instrumentation only |

Interpretation paths:
- If logical, mapped and estimated energy improvements align: report extent, accuracy, resource/timing trade-offs and estimator uncertainty.
- If reductions shrink after mapping: investigate synthesis merging/constant pruning, popcount and output activity, fanout, routing, and glitches. Evidence must support any proposed mechanism.
- If mapped activity falls but total estimated energy does not: examine static, clock, interface and routing shares; do not conceal null/regression.
- If physical hardware cannot fit or meet 12 MHz: report failure, not a hardware success. Do not alter architecture for one method without corresponding control.
- If the only export candidate violates the accuracy budget: label hardware results a diagnostic illustrating transfer, not an accuracy-preserving design.
- If Radiant or the board is unavailable: retain mapped/timed simulation results as a partial hardware evaluation and list unavailable evidence.

---

## Step 6 — Result logging contract (apply after EVERY experiment and step)

### Step 6.1 — Suggested repository layout

Adapt to the real repository; do not duplicate or overwrite existing experiment infrastructure blindly.

```
h02-difflogic-fpga/
  DLGN_Research_Execution_Plan_Dec28.md
  configs/research_dec28/
    datasets/
    architectures/
    methods/
  tests/
  literature/
    references.md
    comparison.csv
  results/research_dec28/
    protocol.md
    environment.json
    run_registry.csv
    01_benchmarks/
    02_penalty_sweeps/
    03_confirmatory/
    04_heldout/
    05_hardware/
    figures/
    comparison_summary.md
    selection.json
    daily_progress.md
    step_log.md
    limitations.md
```

Paths in Steps 1–5 are logical names; place them under `results/research_dec28/` (or map them to the existing repository layout and document the mapping). Keep large generated waveforms/checkpoints outside Git if needed; store reproducible paths, hashes and metadata. Do not commit secrets or access tokens.

### Step 6.2 — Required run registry (one row per launched run)

CSV header template:

```csv
run_id,step_id,status,dataset,split_id,architecture_id,input_bits,num_gates,method,lambda,lambda_max,schedule,seed,epochs,batch_size,learning_rate,optimizer,init_hash,connectivity_hash,config_path,git_commit,device,start_time,end_time,runtime_s,eval_partition,eval_order_id,eval_n,correct,soft_accuracy_pct,hard_accuracy_pct,hard_toggle_rate,hard_total_toggles,toggles_per_pair,baseline_run_id,accuracy_loss_pp,switching_reduction_pct,within_1pp,artifact_path,error_or_notes
```

Use status values `planned`, `running`, `complete`, `failed`, `blocked`, `deferred`. Update atomically (no partial overwrite). If a run has several evaluation partitions, keep a separate per-partition metrics table keyed by run_id and partition. Never duplicate a run as an independent seed. Retain raw output and failure reason. For scheduled lambda record lambda_max and schedule, not a misleading fixed lambda.

**Per-run artifacts:** config snapshot; command; stdout/stderr; environment and commit; seed/split manifest; model checkpoint or its path/hash; train/validation curves; predictions and aggregate metrics; test and verification logs where applicable. Provide a small reproducible command or actual script entry point from the repository. Do not make up runnable commands before inspecting the repository. Protect the test partition until selection.

### Step 6.3 — Step completion log

Add this block to `step_log.md` for EVERY numbered operational substep, even if blocked.

```markdown
## Step X.Y — [name]
- Date/time (Pacific):
- Status: COMPLETE / PARTIAL / BLOCKED / DEFERRED
- Research question:
- Planned configuration / protocol revision:
- Actual commands or scripts and commit:
- Dataset / architecture / seeds:
- Controls and why the comparison is fair:
- Run IDs / artifact paths:
- Raw results table (include failures):
- Baseline comparison: accuracy loss (pp), switching reduction (%),
  absolute toggles/inference pair, gate count, sample count:
- Comparison against other methods/datasets or literature (if meaningful):
- Interpretation and limitations, in Anoop's working notes:
- Verification checks passed / not passed:
- Remaining uncertainty / errors:
- Decision and next step:
```

For non-experimental steps, fill in the relevant verification and deliverables and mark numerical fields N/A. At the end of a step, regenerate summary tables automatically from the registry instead of retyping numbers.

### Step 6.4 — Main cross-dataset summary (one row per evaluated dataset/method)

| Dataset | Method | Selected lambda / schedule | Architecture | Paired seeds n | Control hard acc (%) | Method hard acc (%) | Mean loss ± SD (pp) | Mean activity reduction ± SD (%) | Absolute toggles / pair (control → method) | Seeds within 1 pp | Partition | Status |
|---|---|---|---|---:|---:|---:|---:|---:|---|---|---|---|
| MNIST | Original | TBD | TBD | — | — | — | — | — | — | — | Validation | PENDING |
| MNIST | Direct | TBD | TBD | — | — | — | — | — | — | — | Validation | PENDING |
| MNIST | Gradual | TBD | TBD | — | — | — | — | — | — | — | Validation | PENDING |
| Fashion-MNIST | Original | TBD | TBD | — | — | — | — | — | — | — | Validation | PENDING |
| Fashion-MNIST | Direct | TBD | TBD | — | — | — | — | — | — | — | Validation | PENDING |
| Fashion-MNIST | Gradual | TBD | TBD | — | — | — | — | — | — | — | Validation | PENDING |
| CIFAR-10 | Original | TBD | TBD | — | — | — | — | — | — | — | Validation | PENDING |
| CIFAR-10 | Direct | TBD | TBD | — | — | — | — | — | — | — | Validation | PENDING |
| CIFAR-10 | Gradual | TBD | TBD | — | — | — | — | — | — | — | Validation | PENDING |
| 8×8 Digits | Original | TBD | 4×1,000 | — | — | — | — | — | — | — | Validation | PENDING |
| 8×8 Digits | Direct | TBD | 4×1,000 | — | — | — | — | — | — | — | Validation | PENDING |
| 8×8 Digits | Gradual | TBD | 4×1,000 | — | — | — | — | — | — | — | Validation | PENDING |

Maintain a second identical table for held-out testing of frozen candidates. Include baseline rows or explicit baseline run IDs. Do not mix historical exploratory, discovery, confirmation and held-out results in one aggregate. Include a separate benchmark-context table from verified literature with caveats.

### Step 6.5 — Verification checklist for the coding assistant

- [ ] Reproducible data splits and preprocessing; no test tuning.
- [ ] Measured baseline and candidate use identical measurement scope.
- [ ] All Boolean truth-table functions correct and soft/hard behavior checked.
- [ ] Penalty unit tests, batch edge cases, gradient flow and lambda=0 control equivalence.
- [ ] Same initialization/connectivity/order for matched paired seeds where applicable.
- [ ] Activity counts include evaluation batch boundaries.
- [ ] Accuracy uses number of correct examples, not unweighted average of batch percentages.
- [ ] Switching and energy units/denominators are explicit and correct.
- [ ] Paired differences computed on same seeds and split, reported with exact sample counts.
- [ ] Tables and plots generated from verified records; no invented metrics.
- [ ] Runs that failed or were deferred remain discoverable.
- [ ] Source links and citations verified against actual primary literature.
- [ ] Anoop reviews implementation and can defend formulas and result interpretation.

### Step 6.6 — Daily supervisor update

Keep a short factual note (send only after Anoop reviews; do not automatically email):
- What was completed (datasets/methods/run IDs, not vague promises).
- One or two material findings with accuracy and switching together, sample counts and partition.
- What remains uncertain or blocked.
- Next experiment and expected completion.

Keep the more detailed debugging log inside the repository, not in the supervisor email.

---

## Step 7 — Execution calendar and deadline triage

Time zone: Pacific. Today is December 22. All experimental/hardware work should be frozen by the evening of December 28, leaving December 29–30 for manuscript edits, review and submission. The table is a proposed schedule, not a guarantee: runtime and GPU availability must be checked on Day 1.

| Date | Main objective | Concrete exit criteria |
|---|---|---|
| Dec 22 | Step 1.1; repository audit, literature start; MNIST smoke test/baseline | Valid split/config/encoding; verified training + hard switching; runtime estimate; baseline jobs started |
| Dec 23 | Complete MNIST references; Fashion-MNIST baseline; Step 2 implementation tests; Digits anchor | Reproducible controls and three unit-tested penalties; baseline ledger updated |
| Dec 24 | MNIST sweeps; Fashion-MNIST sweeps; Digits fast screening; CIFAR-10 feasibility pilot | Discovery results and candidate shortlist per feasible dataset; CIFAR go/no-go |
| Dec 25 | Finish discovery; run paired confirmation on MNIST first, Fashion-MNIST next; start Digits confirmation | Matched seed jobs, all outputs logged; no official test yet |
| Dec 26 | Finish confirmation, literature comparisons and software selection; freeze models; evaluate held-out | Selection manifest, explicit losses/reductions/seed variability; software figures; export-ready Digits pair |
| Dec 27 | Steps 5.1–5.4: matched RTL/mapping/timing/Radiant; physical board validation if available | Bit-exact checks; mapped/timed evidence; same-scope power estimates; resource/timing logs |
| Dec 28 | Finish hardware comparison, rerun integrity failures only; consolidate findings and limitations | Frozen data, summary tables, figures, verified result paths and reproducibility instructions; Anoop ready to write/finish draft |

Write independent scientific notes alongside experiments from Day 1; do not leave scientific interpretation until the last day.

### Resource and scope triage

**Must attempt rigorously:** MNIST baseline and three penalties, matched validation comparisons and repeats, a defensible holdout protocol; Fashion-MNIST as the second standard benchmark; existing Digits anchor and matched hardware evaluation; honest interpretation and literature review.

**If time/compute becomes tight, cut in this order:**
1. Full CIFAR-10 sweep (retain pilot or documented deferral).
2. Optional network-width sweep, extra penalty variants, extra plots.
3. Multiple placement repetitions beyond the first matched placement, clearly disclosing uncertainty.
4. Optional physical electrical measurements (never fabricate estimates or claim measurement).
5. Reduce sweep size or confirmatory seed count only if necessary; label reduced evidence strength explicitly. Do not remove a matched baseline, test integrity, implementation checks or recordkeeping to meet the deadline.

A single well-controlled MNIST experiment and a rigorously analyzed second dataset are preferable to several invalid or cherry-picked benchmark runs. If the method cannot meet the accuracy budget, prepare an honest assessment for Jason instead of promising publication-level success.

### Final deliverables by December 28

- [ ] Code implementing three methods with passing tests.
- [ ] Dataset/architecture configs, splits, run manifests and actual reproducibility instructions.
- [ ] Baseline and method comparison tables for each feasible dataset.
- [ ] All discovery points, confirmations, held-out results and explicit omitted/failed conditions.
- [ ] Literature comparison and verified references; a precise research gap if supported.
- [ ] Software selection manifest and saved checkpoints.
- [ ] Matched hardware reports and figures with accuracy, activity, timing, resource and energy-estimate distinctions.
- [ ] Results summaries, limitations and progress notes usable for the manuscript.
- [ ] Review of equations, plots, numerical claims and scientific reasoning by Anoop.

---

## Step 8 — Scientific manuscript guardrails (December 29–30, with notes prepared earlier)

Jason's requested narrative should guide the independent rewrite:

1. Motivation: AI energy costs from computation and data movement, how learned logic addresses part of this, and why switching activity remains worth investigating.
2. Related work: what standard DLGNs, energy-aware learning and hardware implementations have already shown; which gap is genuinely supported by the literature.
3. Method: explain the regularizer and the two alternatives clearly, define variables and assumptions, and make training/inference distinctions explicit.
4. Evaluation: describe datasets, matched baselines, controls and metric definitions concisely; keep debugging details and full reproduced logs supplementary.
5. Results: present only the most informative comparisons; pair accuracy and activity, interpret results, report negative outcomes and limitations.
6. Hardware: state that only the small Digits task is mapped to iCE40UP5K; distinguish software, mapped, timed, vendor-estimated and measured quantities.
7. Conclusion: say what the evidence establishes and what it does not. Do not write a success claim in advance.

Keep unnecessary equations out of the introduction. Use short, precise table captions and accessible notation. Every factual claim must trace to a reproducible result or a verified reference. Do not invent results, claim novelty without verification, or generate prose in Anoop's voice. Anoop independently writes and owns the research argument; AI is an implementation, tutoring, checking and critique aid.

---

## Step 9 — Codex model selection and usage management (applies to every step)

Anoop is using the $20/month ChatGPT Plus plan. ChatGPT and Codex share an included usage allowance. Do not use expensive reasoning, unnecessarily long context, or multiple agents for routine work. Model availability and limits vary by account and client; verify the actual model picker.

### Step 9.1 — Choose the least expensive suitable model

Start with **GPT-6.2 Sol at Medium reasoning, Standard speed**, if available in the Codex VS Code extension. Use **GPT-6.3 Astra at Light or Medium reasoning, Standard speed** selectively for difficult decisions and independent technical review. If an option is unavailable, recommend a comparable available model. These are practical recommendations, not benchmarked model rankings for this repository.

| Research step / task | Default | Escalation when justified |
|---|---|---|
| Step 1: dataset loading, preprocessing, smoke tests and baseline setup | Sol Medium | Astra Light/Medium for difficult architecture or training issues |
| Step 2: mathematical formulation, gradients, penalty implementation and audit | Astra Light/Medium | Sol High or a higher available effort for unresolved correctness questions |
| Step 2: repeated training, sweeps, checkpointing and CSV logging | Sol Medium | Escalate only for a genuine blocker |
| Step 3: literature verification and scientific interpretation | Astra Light/Medium or Sol High | Independent high-reasoning review when needed |
| Step 4: paired seed comparisons, validation rules and test-integrity audit | Astra Light/Medium or Sol High | Escalate for difficult experimental-design questions |
| Step 5: routine RTL export, synthesis and log parsing | Sol Medium | Astra Light/Medium or Sol High for bit-exactness, timing or power discrepancies |
| Step 6: summaries, tables, tests and housekeeping | Sol Medium | Escalate only if discrepancies cannot be resolved |
| Final technical audit before December 28 freeze | A different available reasoning model, preferably Astra Medium or Sol High | Higher available effort only when warranted |
| Simple concept questions outside Codex | ChatGPT Instant | Deeper reasoning for substantial technical problems |

### Step 9.2 — Model handoff protocol: do not silently switch or spend

A Markdown plan does not itself change the active Codex session's model. The user's model selection normally governs the main agent. Some client versions support explicitly configured subagents with different models/efforts; this depends on the installed client, account access and available tools. Do not assume automatic self-switching is supported or that delegation saves credits.

- Before a numbered step, indicate the recommended model/effort and whether a switch would materially help. If the current model is appropriate, proceed without interrupting Anoop.
- For a correctness-critical issue that needs a different model/effort, first save a checkpoint: completed step, current run IDs, command/file paths, observed results, unresolved question, tests and exact next action. Ask Anoop to switch using the VS Code Codex model picker and resume. If a new thread is needed, include the checkpoint there.
- Example handoff: "Step 2.3: unit tests passed except [specific issue]. I recommend switching to Astra Medium or Sol High for [reason]. Checkpoint: [path]. After switching, resume with [exact next action]."
- Use a separately configured reviewer/subagent only if the client actually supports model assignment and Anoop explicitly approves delegation. Keep the reviewer read-only by default and provide only relevant files and a focused question. Avoid unnecessary parallel agents.
- Never claim a model has switched unless confirmed by the client. Do not change user or project Codex settings, credentials, API billing, speed tier or auto-reload settings without explicit authorization. Do not purchase credits or launch paid API calls.
- If a requested model is unavailable, ask Anoop to choose or proceed with an approved available alternative. Preserve the experimental protocol across coding-agent handoffs.

### Step 9.3 — Conserve the included usage allowance

**Dec 25 operating update — two shells:** Anoop will launch an independent
verification agent manually. The development agent implements, runs initial
checks, and marks a bounded handoff **READY FOR INDEPENDENT VERIFICATION** in
[`docs/AGENT_HANDOFF.md`](AGENT_HANDOFF.md). The reviewer checks that snapshot
and writes the designated review report; the developer fixes findings and
requests a recheck. The numbered step is complete/verified only after review,
then committed on `main`. Do not automatically spawn agents under this
arrangement. Keep this document as the research plan; the handoff supplies
current files, run IDs, commands and evidence without duplicating the plan.

- Check Settings → Usage in ChatGPT or the Codex usage display where available. Anoop should check remaining usage and reset times after Step 1.1 and before larger sweeps/final audit. Record actual displayed usage, not guessed quotas.
- Use Standard speed by default; avoid Fast or more expensive speed settings unnecessarily.
- Work one numbered step at a time. Use targeted code/log excerpts rather than repeatedly reading the entire repository, past report, raw waveforms or huge training logs.
- Persist state in the registry and step log. When a thread becomes long, start a fresh task with the plan, latest checkpoint and relevant files rather than re-explaining everything.
- Write reproducible local scripts for PyTorch training, synthesis, evaluations, plots/tables and regression tests. Launch long jobs with logs and resumable checkpoints; do not spend model turns polling every epoch. Local computation itself does not consume ChatGPT inference tokens; agent interactions to control or inspect it do.
- Batch related routine edits and use deterministic tests. Use higher reasoning for correctness-critical decisions: loss equations, controls, test leakage, uncertainty, mapping discrepancies and final interpretation.
- If allowance is low, reduce optional scope according to Step 7, safely leave local jobs running, and resume after reset or with an approved lower-cost model. Never compromise controls or hide failed results to save allowance.
- Included usage comes before eligible purchased credits. Purchased-credit rates do not specify how long the plan's included allowance lasts. Astra's purchased-credit token rates are higher than Sol's; consumption depends on task, input/output size and reasoning. Verify current availability, rates and limits rather than promising a fixed number of tasks.

Official references (checked December 22, 2026; settings and plans may change):
- Shared usage: https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-shared-usage-limits
- Managing model usage: https://help.openai.com/en/articles/20001516-managing-usage-with-gpt-6-astra-in-chatgpt-and-codex
- Codex plan and usage: https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan
- Credit rate card: https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business

---

## Copy-and-paste starting instruction for VS Code coding assistant

> Read this entire plan as the project's research instructions. Inspect the repository and the historical experiment artifacts first. Apply Step 9 (model selection and usage management) throughout. Start with Sol Medium at Standard speed if available; follow the handoff protocol before escalating or delegating. Begin only with Step 1.1 (MNIST setup and unregularized DLGN baseline). Tell me which real files you will change, which model architecture/preprocessing you recommend based on the existing code and verified benchmark reference, and what compute resources are available. Preserve existing results. Implement and test the dataset loading, hard-output evaluation and deterministic logging; run a small smoke test, then the feasible baseline. Record actual outputs in the registry, compare with verified relevant baseline evidence, and write a Step 1.1 completion note. Do not generate fake results, open the official test set for tuning, or silently change configurations. Then report the measured result, blocker/limitation and next decision before proceeding. I will review the results and the scientific interpretation at each major gate. Continue through the numbered steps, recording every outcome and comparison, and freeze the final verified experiment artifacts by December 28. Keep all scientific manuscript writing in my own words.

**Plan status:** All new result cells are intentionally PENDING. No new MNIST/Fashion-MNIST/CIFAR-10 experiments, literature audit, code audit, GPU check or FPGA runs were executed in creating this document. The proposed splits, grid, schedule, seeds and configuration choices must be validated in the real project before training.
