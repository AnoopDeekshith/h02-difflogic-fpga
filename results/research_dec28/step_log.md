# Step log — Dec 28 research execution

## Step 1.1 — MNIST setup, data and unregularized baseline
- Date/time (Pacific): 2026-12-23 00:16 and 10:31 (registry UTC timestamps converted to Pacific; distinct recorded timestamps).
- Status: BLOCKED
- Research question: Can the existing DLGN train/evaluate path support a deterministic MNIST baseline with a locked official test partition?
- Planned configuration / protocol revision: `dec28-mnist-baseline-v1`, proposed in `configs/research_dec28/mnist_baseline_v1.json`; 50k/10k stratified split of official training data, seed 0; 784-bit row-major ≥128 encoding; depth 6, width 8,000, τ=10; Adam 0.01, batch 100, 60 epochs, λ=0. Not frozen pending a real-data pilot.
- Actual commands or scripts and commit: Runner `scripts/run_mnist_baseline.py`; config above; base Git HEAD `9b23d070af1350b57a9a13eacaf1adc668b50e30` plus uncommitted source snapshots and hashes (see evidence; this HEAD alone does not contain the new runner). Both invocations requested `--download`; exact invocation transcripts are in `runs/research_dec28/01_benchmarks/mnist_baseline/invocations/`.
- Dataset / architecture / seeds: No MNIST archive available; no real split, architecture run, or seed outcome. Only deterministic synthetic fixtures were used in tests; the separate exploratory timing probe used unseeded synthetic inputs.
- Controls and why the comparison is fair: No baseline comparison yet. Future conditions must share the exact data split, encoding, architecture, initialization, seed, evaluation order, and training budget; official test stays locked.
- Run IDs / artifact paths: `mnist-s0-download-attempt01` and `mnist-s0-download-attempt02`; `runs/research_dec28/01_benchmarks/mnist_baseline/<run_id>/`; registry `run_registry.csv`.
- Raw results table (include failures):

  | Run ID | Status | Runtime (s) | Outcome |
  |---|---|---:|---|
  | `mnist-s0-download-attempt01` | blocked | 2.3892475832253695 | DNS resolution failed while retrieving verified IDX archive |
  | `mnist-s0-download-attempt02` | blocked | 1.387597874738276 | Same reported DNS resolution failure; cause beyond DNS unavailable |

- Baseline comparison: accuracy loss, switching reduction, toggles/inference pair, gate count and sample count are not measured; corresponding metrics remain blank/null in registry. Configuration proposes 48,000 gates, not a trained-model result.
- Comparison against other methods/datasets or literature (if meaningful): Petersen et al. report 97.69% for the small 6×8,000 MNIST model (Table 4); Table 6 gives 6×8,000 and τ=10; Appendix A describes up to 200 epochs, batch 100, Adam .01; Table 8 reports ±.11 across ten runs in official-test context. Reference setup is not matched: upstream trains on grayscale `ToTensor` and applies `round()` at evaluation, whereas this proposed path uses binary ≥128 inputs and a fixed 50k/10k training/validation split. Context only; no direct comparison.
- Interpretation and limitations, in Anoop's working notes: Expected verified data and pilot; actual download attempts stopped at DNS resolution. `torchvision` is absent and historical loader reads both partitions, motivating the train-only verified IDX loader. Exact cause of DNS failure is uncertain. Keep both failures and do not treat any as a training run. Synthetic timing (12 updates, 6×8,000, batch 100, one CPU thread) was 0.4020454157143831 s but is not a measured real-data runtime. No files in `runs/digits_w1000` were changed; historical model hash remains `e41fff60d1d77688291053b507b874c7c98e18120089d8b9a0096f83c3f45c96`.
- Verification checks passed / not passed: Independent code/method review passed deterministic encoding/splits, factored soft outputs and input/weight gradients, hard scores/classes and tie-breaking, streaming cross-batch transition counts, and synthetic interruption/resume. Focused suite: 11 passed. Final full suite: **353 passed in 15.74 s**, including resume label identity and corrupt-checkpoint rejection; 342 passed before changes. Final focused suite: 11 passed (accepted focused rerun; see evidence). Real-data loading/training and expected dataset checksum: not passed/not available.
- Remaining uncertainty / errors: Network DNS problem persists despite approved outside retry. No successful real-data loader evidence, pilot, baseline metrics, or frozen config. The sandbox environment reported MPS unavailable and denied host RAM query; the approved outside-sandbox attempt captured 16 GiB RAM and MPS available. Runner was intentionally exercised on CPU; MPS training and timing remain untested. The two timestamps are recorded above without attributing their difference to a clock issue.
- Decision and next step: Step remains blocked. Restore network access or obtain verified official training IDX gzip files, run a real-data smoke pilot under a fresh run ID, inspect runtime and validation behavior, then freeze config and train the discovery baseline. Do not advance to Step 1.2 before the Step 1.1 gate is met. Deadline for experimental freeze: Dec 28 Pacific.

Initial direct acquisitions and the synthetic timing probe are also retained in the [generated registry summary](comparison_summary.md), with unrecorded timestamps left blank. Canonical-source connectivity (`yann.lecun.com`) failed DNS both inside and outside the sandbox too. No further acquisition retries were hidden. Training/validation charts are unavailable because no genuine epoch ran.

## Step 1.1 continuation — real-data pilot and frozen baseline (Dec 23)

- Status: **IN PROGRESS**. The earlier blocked record above remains intact as the history of the initial attempts. A genuine one-epoch smoke later completed under fresh run ID `mnist-s0-realpilot01`; independent review passed. Step 1.1 is not yet verified complete.
- Data/provenance: official training IDX gzip files were later downloaded by the user after a terminal SSL issuer error; expected checksums match. The earlier DNS attempts' underlying cause remains uncertain. Only the official training pool was used; official test files remain untouched.
- Pilot outcome: on the fixed 10,000-image validation order, soft accuracy 89.24%, hard accuracy 88.52%, and 33.9586 seconds per epoch. Independent streamed oracle matched all 10,000 hard score rows and classes, including 35 ties resolved to the lowest class index. Checkpoint, manifest, 14 artifact hashes and seven source hashes matched the review record.
- Activity proxy: 128,532,134 hard logical toggles over 479,952,000 adjacent-pair opportunities = 0.2678020594 per gate per pair. This is zero-delay logical activity, not mapped switching, physical power or energy.
- Frozen protocol: `dec28-mnist-baseline-v1`, 6×8,000, τ=10, binary uint8 ≥128 row-major inputs, stratified 50k/10k official-training split seed 0, model seed 0, Adam 0.01, batch 100, 60 epochs, one CPU thread, λ=0, final epoch selected without test access. Freeze is documented in `01_benchmarks/mnist_baseline/protocol_freeze.json`.
- Current run: fresh `mnist-s0-baseline01` is running under the frozen config. No final baseline metrics are accepted yet. Do not use pilot values as the 60-epoch baseline or advance to Step 1.2.
- Evidence/review: [pilot review](../../docs/reviews/dec28-1.1-realdata-review.md), [walkthrough](../../docs/steps/dec28-1.1-mnist-baseline.md), and [benchmark context](01_benchmarks/mnist_baseline/benchmark_context.md).
- Bounded interpretation: pilot correctness is software score/class agreement, not RTL equivalence. Toggle count is an activity proxy only. No new power/energy evidence or novelty claim is established.

## Step 1.1 final continuation — accepted discovery baseline (Dec 23)

- Status: **COMPLETE / independently verified** for the one-seed software discovery-baseline scope. This is the final continuation; earlier blocked acquisition and pilot entries above are preserved as dated history.
- Run/protocol: `mnist-s0-baseline01`, frozen `dec28-mnist-baseline-v1`; 6×8,000 gates, τ=10, binary uint8 ≥128 row-major inputs, stratified 50k/10k split seed 0, model seed 0, Adam 0.01, batch 100, 60 epochs, one CPU thread, λ=0. The final-epoch checkpoint rule was fixed before training.
- Final validation outcome: soft 9,712/10,000 = 97.12%; hard 9,703/10,000 = 97.03%; gap 0.09 percentage points. Online training CE 0.0204314261; epoch-end validation CE 0.0975513711. Runtime 1,953.560055 s (32.5593 min).
- Independent oracle/activity: all 10,000 integer score rows and classes matched in an independent batch-73 pass; ten tied rows used lowest-index prediction. Per-layer toggles: 16,251,390; 19,357,759; 23,185,965; 27,533,880; 31,896,133; 35,027,118. Total 153,252,245 / 479,952,000 opportunities (48,000 gates × 9,999 adjacent validation pairs) = 0.3193074412 per gate per pair; 15,326.7572 per pair.
- Integrity/method: verifier checked config freeze preceded training, exact data/split identities and order, all 60 finite epochs and order IDs, checkpoint at epoch 60/30,000 Adam updates, 14 artifact hashes, seven source hashes, output CSV/chart/report hashes, and checkpoint soft-correct count 9,712. Recomputed soft CE differed by 1.54e-9, a negligible floating point difference. Full regression log: 353 passed in 30.15 s. See [independent review](../../docs/reviews/dec28-1.1-realdata-review.md) and `runs/research_dec28/audit/baseline-final-pytest.log`.
- Repro/report: frozen runner command and report-generation command are in the [walkthrough](../../docs/steps/dec28-1.1-mnist-baseline.md). Generated outputs: `01_benchmarks/mnist_baseline/mnist-s0-baseline01/{history.csv,training_activity.png,training_activity.svg,report.json}`; full evidence index `01_benchmarks/mnist_baseline/realdata_evidence.json`.
- Limits/gate: one seed only; no exact matched paper comparison, official-test result, MNIST Verilog/RTL check, hardware fit, power/energy evidence or novelty claim. Logical toggle count is an activity proxy. Step 1.2 has not started; user review/authorization is required before proceeding.

## Step 1.2 — Fashion-MNIST setup and blocked acquisition (Dec 23)

- Status: **SETUP VERIFIED / REAL-DATA BASELINE BLOCKED**. Step 1.1 remains complete as recorded above. No Fashion pilot, configuration freeze, baseline, or Step 1.3 work is accepted.
- Setup: train-only Fashion loader verifies the official training IDX archives against expected MD5 and records SHA-256; runner reuses the 784-bit row-major `>=128` encoding and proposed MNIST protocol (6×8,000, τ=10, seed 0, Adam .01, batch 100, 60 epochs, λ=0, CPU). Fashion split/order is dataset-specific. Official test data is locked.
- Failures preserved: `fashion-s0-download-attempt01` and `fashion-s0-download-attempt02` both failed at DNS resolution (1.7819 s and 1.7888 s). The underlying cause is unknown. No training started and the data directory remains empty.
- Verification: independent setup review found and corrected the 1-epoch baseline-role acceptance defect; runner and reporter now enforce baseline=60 epochs and smoke=1. The registry writer uses LF and preserves prior parsed rows. Corrected focused tests: 10 passed in 4.38 s (main); independent rerun 10 passed in 4.47 s. Corrected full suite: **363 passed in 31.45 s**. Logs: `runs/research_dec28/audit/step12-focused-after-review.log` and `step12-full-after-review.log`.
- Reproduction and next gate: after the verified terminal download, run the loader command and fresh-ID pilot in [the walkthrough](../../docs/steps/dec28-1.2-fashion-mnist-baseline.md). Inspect the real pilot before freezing config and training `fashion-s0-baseline01`; independently audit it before closing Step 1.2.
- Bounded assessment: synthetic correctness and resume parity tested; no Fashion accuracy or activity proxy measured; no Fashion RTL, power or energy evidence; novelty remains unverified. Later penalty effects must compare to a matched Fashion control with identical split, model and ordered workload. Cross-dataset metric differences are descriptive.

Reviews: [independent setup review](../../docs/reviews/dec28-1.2-independent-review.md); [debug review](../../docs/reviews/dec28-1.2-debug-review.md).

## Step 1.2 continuation — real-data pilot accepted; baseline running (Dec 23)

- Status: **PILOT INDEPENDENTLY VERIFIED / PROTOCOL FROZEN / BASELINE RUNNING**. Step 1.2 is not complete. Initial blocked acquisition records above remain preserved; user-provided terminal download later succeeded.
- Data/protocol: official training archive MD5s matched; dataset contains 60,000 images and labels. Stratified seed-0 training/validation split is 50,000/10,000 with 5,000/1,000 examples per class. The unchanged transfer protocol is frozen in `01_benchmarks/fashion_mnist_baseline/protocol_freeze.json`: 784-bit row-major `>=128`, 6×8,000, τ=10, Adam .01, batch 100, seed 0, λ=0, CPU, 60 epochs, final epoch; official test remains sealed.
- Pilot `fashion-s0-realpilot01`: soft 7,724/10,000 (77.24%); hard 7,517/10,000 (75.17%); gap 2.07 pp; training CE 1.2405159004; validation CE 0.6358545128; epoch time 33.76043 s. The gap is an early pilot observation, not a failure criterion or retuning trigger.
- Independent correctness/activity: fresh NumPy batch-73 check matched all 10,000 score rows/classes, including 78 ties resolved by lowest index. Checkpoint includes 500 Adam updates; 14 artifact files/eight sources and manifest integrity passed. Activity proxy: 156,015,893 / 479,952,000 opportunities = 0.3250656169783645 toggles per gate per pair; per-layer counts are recorded in the walkthrough and freeze. This is logical activity, not energy.
- Current run: `fashion-s0-baseline01` is running under the frozen 60-epoch config. No final metrics are accepted. Wait for completion, then conduct the independent final audit before marking Step 1.2 complete or beginning Step 1.3.
- Evidence/reproduction: pilot artifacts and generated report/charts are under `01_benchmarks/fashion_mnist_baseline/fashion-s0-realpilot01/`; current evidence index is `01_benchmarks/fashion_mnist_baseline/realdata_evidence.json`. Commands and full result are in the [walkthrough](../../docs/steps/dec28-1.2-fashion-mnist-baseline.md); data/comparison scope is in [benchmark context](01_benchmarks/fashion_mnist_baseline/benchmark_context.md).
- Bounded assessment: real-data software correctness and a logical activity proxy are verified for the pilot. No RTL equivalence, hardware power/energy, multi-seed robustness or novelty evidence. Cross-dataset differences are descriptive; later penalty evaluation must match Fashion split, target, architecture, clock and input order.

## Step 1.2 final continuation — accepted Fashion-MNIST baseline (Dec 23)

- Status: **COMPLETE / INDEPENDENTLY VERIFIED** for the one-seed software discovery-baseline scope. The earlier DNS failures and pilot record remain as history. Step 1.3 is not started and requires separate authorization.
- Run/protocol: `fashion-s0-baseline01`, frozen `dec28-fashion-mnist-baseline-v1`; 6×8,000 gates, τ=10, binary uint8 `>=128`, stratified 50k/10k official-training split seed 0, model seed 0, Adam .01, batch 100, 60 epochs, one CPU thread, λ=0. Fixed epoch 60 was the predeclared selection rule; no early stopping or test access.
- Final result: soft 8,471/10,000 = 84.71%; hard 8,397/10,000 = 83.97%; gap 0.74 percentage points. Online training CE 0.18844715604186058; final validation CE 0.4269850721359253; runtime 1,964.1128927506506 s (32.735214879 min). Epoch 59 hard accuracy was 84.34%; the final-epoch rule was followed without substituting that earlier epoch.
- Independent audit: batch-73 NumPy evaluator matched all 10,000 hard integer score rows/classes, including 85 tied top-score rows resolved to the lowest index. Raw archives, split/order identities, 60 finite history records and seeded order IDs, epoch-60 checkpoint/30,000 Adam steps, 14 manifest files/eight source files, and identical re-exported model JSON checked. Independent CE was 0.4269850777, 5.6e-9 from recorded CE. Soft count matched 8,471.
- Activity proxy: 176,217,540 toggles / 479,952,000 opportunities (48,000 gates × 9,999 validation pairs) = 0.3671565906590659 toggles per gate per pair, or 17,623.516351635164 per pair. Layer counts: 26,298,191; 26,744,492; 27,588,960; 29,634,153; 31,749,770; 34,201,974. This is settled logical activity, not power/energy evidence.
- Regression/reports: full suite **363 passed in 31.80 s**, `runs/research_dec28/audit/step12-realdata-final-pytest.log`. Outputs: `01_benchmarks/fashion_mnist_baseline/fashion-s0-baseline01/{history.csv,report.json,training_activity.png,training_activity.svg}`; evidence index `01_benchmarks/fashion_mnist_baseline/realdata_evidence.json`. See [walkthrough](../../docs/steps/dec28-1.2-fashion-mnist-baseline.md) and [independent review](../../docs/reviews/dec28-1.2-independent-review.md).
- Bounded assessment: one-seed software validation and settled logical activity only. No official-test result, Fashion RTL equivalence, hardware mapping/power/energy, across-seed robustness or novelty evidence. Raw MNIST/Fashion metrics are descriptive across different samples/classes/splits; no intrinsic-difficulty or method-effect claim. Future comparisons require matched Fashion conditions and ordered workload.

## Step 1.3 — CIFAR-10 third benchmark (Dec 23)
- Date/time (Pacific): 2026-12-23.
- Status: **DEFERRED** (decision by Anoop, Dec 23).
- Research question: Can a CIFAR-10 DLGN baseline and penalty comparison be evaluated rigorously before the Dec 28 freeze?
- Planned configuration / protocol revision: none frozen. No CIFAR-10 data downloaded, no architecture chosen, no run launched.
- Actual commands or scripts and commit: N/A.
- Dataset / architecture / seeds: N/A.
- Controls and why the comparison is fair: N/A.
- Run IDs / artifact paths: none.
- Raw results table (include failures): none; no CIFAR-10 run exists.
- Baseline comparison: N/A (not measured).
- Comparison against other methods/datasets or literature: N/A.
- Interpretation and limitations, in Anoop's working notes: Compute is CPU-only. MNIST and Fashion-MNIST Step 2 work alone is about 56 runs × ~33 min ≈ 31 CPU-hours. The plan lists the full CIFAR-10 sweep as the first item to cut under time pressure. No CIFAR-10 result or penalty comparison will be implied.
- Verification checks passed / not passed: N/A.
- Remaining uncertainty / errors: CIFAR-10 runtime and baseline accuracy on this machine are unknown.
- Decision and next step: Defer. **Revisit note:** if CPU cores are idle after the MNIST/Fashion sweeps and confirmations are launched, run only a documented CIFAR-10 feasibility pilot (data acquisition, 1-epoch timing, baseline), labelled pilot-only. Otherwise report CIFAR-10 as omitted for compute/deadline reasons.

## Step 2 — decisions recorded before implementation (Dec 23)
- Scope order: Step 2 penalty implementation (Methods A/B/C) for MNIST and Fashion-MNIST first, then Step 1.4 Digits anchor.
- Compute: up to ~5 concurrent single-thread CPU jobs, matching the frozen baselines' device/thread settings; per-job memory to be checked before launch. MPS is not used (would break the match with CPU controls).
- Seed-0 discovery controls: reuse the verified `mnist-s0-baseline01` and `fashion-s0-baseline01` only after a check shows the penalty-capable runner at λ=0 reproduces the verified one-epoch pilot checkpoints bit for bit. If it does not, retrain fresh controls.

## Steps 2.1–2.4 — penalty implementation, λ=0 equivalence and batch-1 launch (Dec 23)
- Status: **IMPLEMENTATION COMPLETE / INDEPENDENTLY VERIFIED**; Step 2.5 discovery **RUNNING**.
- Research question: Are the three penalties implemented exactly as Sections 2.2–2.4 define, and is λ=0 training identical to the verified controls?
- Protocol: `dec28-penalty-v1`; all frozen baseline settings unchanged (6×8,000, τ=10, ≥128 784-bit inputs, 50k/10k split seed 0, Adam 0.01, batch 100, 60 epochs, 1 CPU thread). Grid 0.01/0.03/0.1/0.3; Method C schedule E=60: epochs 1–12 λ=0, 13–36 λ_max(e−12)/24, 37–60 λ_max. Plan frozen before launch: `results/research_dec28/02_penalty_sweeps/sweep_plan_v1.json`; configs `configs/research_dec28/penalty_v1/`.
- Code: `dlgn/penalties.py`, `scripts/run_penalty_training.py` (derived from the Step 1.2 runner; training loop unchanged except the penalty term and no-grad diagnostics), `scripts/make_penalty_configs.py`, `scripts/check_penalty_equivalence.py`, `tests/test_penalties.py`.
- Tests: 28 penalty tests (all plan cases for A/B/C, gradients, B=1 skip, λ=0 step identity, schedule endpoints). Full suite **391 passed in 33.02 s**.
- λ=0 equivalence: one-epoch runs `mnist-s0-equiv-l0` and `fashion-s0-equiv-l0` reproduce the verified pilots bit for bit (all model and Adam tensors, RNG states, split, model.json, validation scores, epoch-1 metrics); each pilot's epoch 1 equals its baseline's epoch 1. Reports: `runs/research_dec28/02_penalty_sweeps/*-s0-equiv-l0/equivalence_check.json`. Seed-0 controls `mnist-s0-baseline01` / `fashion-s0-baseline01` are therefore reused (they ran under different runner source hashes; cite these reports when calling them matched).
- Independent verification (Opus sub-agent, read-only): no blocking finding. Non-blocking: config without `seed` raises KeyError (cosmetic); after C runs finish, check epochs 1–12 equal the baseline's epochs 1–12 (extends equivalence); queue does not stop on failure; summariser must fill loss/reduction fields.
- Batch 1 launched 19:16 Pacific: 24 seed-0 discovery runs + 8 seed 1–4 λ=0 controls, 5 concurrent. Epoch-1 sanity: λ applied, penalty nonzero, hard toggle rate falls with λ for Method A (0.263→0.152 for λ 0.01→0.3, epoch 1 only; not a result). Per-job peak memory ≈0.85 GB.
- Runtime limitation: with 5 jobs an epoch takes ≈133–145 s versus ≈34 s alone (≈1.3× throughput gain only). Other host processes used ≈3 cores; memory-bandwidth contention is a hypothesis, not established. Estimated batch 1 ≈14 h.
- Next: monitor exits/status; then Step 2.5 selection on validation; generate confirmatory candidate configs; Step 1.4 Digits anchor in parallel.

### Step 2.5 — batch-1 queue interruption and Method C warm-up check (Dec 23)

- The first queue (`run_queue.sh`, `xargs -I`) completed the 12 MNIST seed-0
  discovery runs (all `status: complete`, 60 epochs), then stopped with
  `xargs: command line cannot be assembled, too long`. Cause: BSD `xargs -I`
  limits replacement space to 255 bytes; the longer `fashion-…` IDs, repeated
  five times in the command, exceeded it. The remaining 20 runs never started,
  so no partial output exists. The queue now calls a one-run wrapper
  (`run_one.sh`, `xargs -n 1`); the 20 runs were relaunched unchanged
  (`queue_batch1b.txt`). Runner sources and configs were not modified.
- Method C check (verifier item b): for all four MNIST λ_max, epochs 1–12 have
  λ_e = 0 and match the reused baseline's epochs 1–12 exactly in order_id,
  train_loss, validation loss, hard/soft correct, total and per-layer toggles.
  Epoch 13 uses λ_max/24 and diverges, as specified.
- Provisional MNIST seed-0 observation (selection waits for the full discovery
  set): Method C at λ_max 0.3 lost only 0.02 pp, so its best value sits at the
  top edge of the frozen grid. The frozen plan extends downward only and allows
  λ = 1.0 only as a labelled stress test; any upward extension needs a recorded
  decision.

### Step 2.5 — seed-0 discovery complete and selection verified (Dec 24)

- All 32 batch-1 runs complete (24 discovery, 8 seed 1–4 controls; 60 epochs,
  exit 0). Fashion Method C epochs 1–12 also match the control exactly.
- `scripts/summarize_penalty_discovery.py` checks every discovery run against
  its reused control (status, role, seed, budget, split, init/connectivity
  hashes, every epoch's data order, validation order, oracle flags, test lock;
  C warm-up identity), computes loss from integer correct counts and reduction
  from total toggles, applies the frozen rule and fills the three derived
  registry columns. Outputs: `02_penalty_sweeps/discovery_summary_v1.{json,md}`,
  `discovery_candidates_v1.json`. 0 problems.
- Selected (validation, seed 0; logical switching, not energy):

  Signs below are changes vs control (accuracy pp, toggles %); +0.18 pp = accuracy gain.

  | Dataset | A batch-mean | B direct | C gradual (λ_max) |
  |---|---|---|---|
  | MNIST | 0.1: −0.64 pp, −27.49% | 0.03: −0.84 pp, −27.60% | 0.3: −0.02 pp, −9.61% |
  | Fashion | 0.1: −0.17 pp, −24.65% | 0.03: −0.49 pp, −20.50% | 0.3: +0.18 pp, −7.65% |

  The smallest λ passes for every method, so the weaker grid is not triggered.
  C's selection is the top grid value on both datasets (open decision: labelled
  λ 1.0 stress test vs protocol revision; must be settled before C confirmatory runs).
- Independent Opus verifier (read-only): no blocking findings; own NumPy
  evaluator reproduced scores/classes/toggles of all 26 models; selections and
  registry values reproduced. Non-blocking fixes applied: match checks now
  reject keys missing on both sides and empty order IDs; tests added for
  control/baseline/method mismatch, missing keys and registry-cell preservation.
  Notes: MNIST B passes by only 0.16 pp; the Fashion C accuracy gain (+18
  images, one seed) is not evidence of a causal benefit.
- Suite: 402 passed in 22.33 s.

### Step 2.6 — A/B repeated-seed confirmation (Dec 24; C pending a decision)

- 16 runs: A λ 0.1 and B λ 0.03 × MNIST/Fashion × seeds 1–4, configs from
  `make_penalty_configs.py --candidates` (A/B only), all complete (exit 0).
  Each is paired with its own seed's λ=0 control; λ not retuned.
- `scripts/summarize_penalty_confirmatory.py` checks each pair (status, roles,
  seed, λ, run IDs, split/init/connectivity/validation order, every epoch's data
  order, oracle flags, test lock; C warm-up) and writes
  `03_confirmatory/confirmatory_summary_v1.{json,md}`. 0 problems.

  | Dataset / method | Loss (pp, mean ± SD) | Reduction (%, mean ± SD) | ≤1 pp | Step 2.7 label |
  |---|---|---|---|---|
  | MNIST A 0.1 | 0.56 ± 0.11 | 25.81 ± 0.33 | 4/4 | all seeds within budget |
  | MNIST B 0.03 | 0.80 ± 0.25 | 26.55 ± 0.52 | 3/4 (s2 1.12) | trade-off |
  | Fashion A 0.1 | 0.44 ± 0.64 | 24.30 ± 0.66 | 3/4 (s1 1.10) | trade-off |
  | Fashion B 0.03 | 0.69 ± 0.55 | 20.31 ± 0.66 | 3/4 (s1 1.48) | trade-off |

  All 16 reductions positive (19.5–27.2%). Validation only, n = 4, logical
  switching (not energy); held-out test still locked (Step 4).
- Independent Opus verifier (read-only): no blocking findings; own NumPy
  evaluator reproduced all 24 models; seeds 0–4 have distinct init/connectivity/
  data order. Non-blocking fix applied: candidate run_id checked against its
  expected name (+1 test). Suite: 406 passed.
- Pending: Method C confirmation (8 runs) and the λ 1.0 stress-test decision.

### Step 2.6 — continuation audit and C config preparation (Dec 25)

- Status: **PARTIAL**, A/B results unchanged; no new training launched.
- Resumption checks: full suite **406 passed in 19.29 s**; in-memory
  recomputation of the tracked confirmation JSON is exactly equal, zero
  protocol problems. All 50 penalty status files complete; six older blocked
  registry rows retained alongside 55 complete rows.
- Corrected the checklist preface, which still described the Step 1.2 stopping
  point. Current next work is C confirmation, not baseline retraining.
- Ran `scripts/make_penalty_configs.py --candidates
  results/research_dec28/02_penalty_sweeps/discovery_candidates_v1.json`:
  eight new C λ_max=0.3 configs, MNIST/Fashion, seeds 1–4; existing A/B
  configs unchanged. Validated all configs against their matched controls.
- Pending user decision: confirm frozen C λ_max=0.3 next, or first run two
  separate seed-0 λ_max=1.0 stress tests. The stress points would not enter
  frozen selection. No new run registry entries before launch.
- Scope: test health and summary/config integrity only; no new accuracy,
  switching, power/energy or novelty result. See
  [continuation audit](../../docs/reviews/dec28-2.6-continuation-audit.md).
- Independent read-only Sol High review: no blocking findings; reproduced
  the summary, status counts and config checks, including C schedule endpoints.
  Documentation correction and config preparation verified; Step 2.6 partial.

### Step 2.6 — Method C confirmation launched (Dec 25, 11:16 Pacific)

- Status: **RUNNING / PARTIAL**. Anoop requested continuation; proceed with
  frozen C λ_max=0.3 and defer the optional λ_max=1.0 stress tests.
- Eight runs: `{mnist,fashion}-s{1,2,3,4}-C-l0.3`, same 60-epoch CPU protocol,
  paired against each seed's existing λ=0 control. Five workers; three queued.
  No tuning or official-test access.
- Initial background command failed before any run began:
  `nohup: can't detach from console: Inappropriate ioctl for device`.
  Minimal `nohup true` reproduced exit 127. Direct `Popen` with
  `start_new_session=True` fixed the launch; sources/configs unchanged.
  Both attempt manifests/logs retained; see
  [debug record](../../docs/reviews/dec28-2.6-C-launch-debug.md).
- Launch artifacts: `runs/research_dec28/02_penalty_sweeps/queue_batch3_C.txt`,
  `batch3_C_launch_retry01.json`, `queue_batch3_C_retry01.log`, worker logs and
  per-run status/checkpoints. Successful supervisor PID 20841.
- First epoch: all five active workers completed in 60.16–60.64 s; observed
  warm-up history matches matched controls exactly. Expected batch 2–3 hours
  if this pace holds, budget 2–6 hours for host-load variation. No final
  accuracy/activity conclusion before full runs and independent review.
- Post-fix full suite: **406 passed in 42.18 s**,
  `runs/research_dec28/audit/step26-C-launch-pytest.log`.
- Deadline target: C review Dec 25; remaining software/Digits/literature Dec
  26; matched hardware Dec 27; audit/freeze Dec 28. Full energy evidence is
  uncertain: local hardware commands exist, `radiantc` not on PATH; historical
  power-flow access not yet confirmed. This is a work plan, not a promised
  hardware or energy result. Logical activity remains a proxy; novelty unverified.
- Independent read-only Sol High launch review: no blockers; detached queue
  alive, five runs at epoch 2 / three queued, warm-up/control equality and
  config/source hashes verified. Final model-level review remains pending.

## Step 3.2 — A/B plots and model diagnostics (Dec 25)

- Status: **PARTIAL / A/B subset READY FOR INDEPENDENT VERIFICATION**.
  Anoop requested development while C trains, with manual external review.
- Research question: where do the selected A/B logical switching reductions
  occur, and how do constant-gate/rule distributions differ from controls?
- Protocol: `dec28-penalty-v1`, unchanged. This is post-training validation
  analysis, not a new training condition or a revised selection rule.
- Code: `scripts/analyze_penalty_models.py`,
  `scripts/plot_penalty_diagnostics.py`; tests in
  `tests/test_penalty_diagnostics.py`. Commands and exact logs in the
  [walkthrough](../../docs/steps/dec28-3.2-ab-plots-and-diagnostics.md).
- Models/workload: 24 models, MNIST/Fashion × seeds 1–4 × control/A/B;
  6×8,000 gates, 10,000 saved ordered validation images per model. A λ=0.1,
  B λ=0.03 remain fixed. Each pair shares inputs, labels, split, initialization,
  connectivity and all epoch orders. Discovery seed 0 plotted separately.
- Run IDs: `{mnist,fashion}-s{1,2,3,4}-{ctrl-l0,A-l0.1,B-l0.03}` under
  `runs/research_dec28/02_penalty_sweeps/`; original artifacts read-only.
- Output: `results/research_dec28/figures/ab_diagnostics_v1/`: 5 PNG/SVG
  pairs, 144-row layer table, 16-row paired table, JSON diagnostics and hashes.
  All failed-budget seeds retained. No new training registry row is warranted.
- Correctness: all 240,000 image/model integer score vectors/classes,
  correct counts and exact per-layer/whole-network transitions reproduce
  saved outputs. All sixteen A/B paired summary points match existing results.
- Diagnostic observations (means across four seeds): observed constant-gate
  share MNIST control/A/B = 10.01/23.44/28.78%; Fashion =
  3.96/19.14/18.70%. Explicit constant rules 0/15 are counted separately.
  MNIST A paired mean reduction: layer 1 39.03%, layer 6 9.29%; Fashion A:
  34.79%, 6.43%. This is a layer pattern, not its causal explanation.
- Failure preserved: initial analysis misunderstood the existing discovery
  summarizer's `(report, candidates)` return as a dict; failed before model
  evaluation. Fixed the new integration, added stale-snapshot/contract checks,
  preserved `ab_diagnostics_v1_failed_attempt01/status.json` and original log.
  No original runner/config/protocol changed; see the
  [debug record](../../docs/reviews/dec28-3.2-ab-diagnostics-debug.md).
- Developer checks: twenty focused tests; full suite **426 passed in 98.93 s**.
  Final renderer succeeded; five PNGs visually inspected. Final shared-axis/
  legend refinements are presentation only and followed the full-suite run.
- Limits/remaining work: all activity is a logical proxy; no mapping, power,
  electrical energy, significance, causality or novelty established. Soft
  gaps reuse archived soft-correct counts. C confirmation, additional Step
  3.2 figures, final method selection and held-out testing remain separate.
- Decision: hand off the bounded new code/results to Anoop's external
  verifier using `docs/AGENT_HANDOFF.md`. Do not mark this subset independently
  verified or commit it before acceptance and recheck of blocking corrections.
  Prior workflow-only external acceptance was committed as `826f170`.

### Step 3.2 — A/B subset external acceptance (Dec 25)

- Status: **A/B SUBSET VERIFIED / COMMITTED `f64bb67`**; overall Step 3.2
  remains partial. No blocking findings in
  [external report](../../docs/reviews/dec28-3.2-ab-diagnostics-external-review.md).
- Independent raw evaluator matched all 24 models, 240,000 score rows/classes,
  per-layer transitions, constants and rules. Raw pairing, statistics and all
  ten rendered files reproduced; verifier suite **426 passed in 72.34 s**.
- All 43 recorded file/reference/audit hashes and scoped diff matched before
  closure. Preserved code, numeric data and images byte-for-byte. Separate
  `review_acceptance.json` records acceptance despite the historical image
  footer. Documentation updates record that verdict; no results changed.
- Non-blockers: retain overlapping labels/exact CSV/JSON; extra rejection-path
  coverage deferred; include controls' absolute constant shares; fresh C
  verifier preferred. No figure rerender or energy/causal claim.
- Git whitespace checks flagged only generated SVG path formatting, retained
  to preserve reviewed hashes. Source/document checks pass; raw evidence is
  in `runs/research_dec28/audit/ab_commit_whitespace_check.{log,json}`.

### Step 2.6 — C confirmation complete, development bundle ready (Dec 25)

- Status: **READY FOR INDEPENDENT VERIFICATION**, not yet accepted. All eight
  `{mnist,fashion}-s{1,2,3,4}-C-l0.3` runs complete at 60 epochs, exit 0.
  Last finish 13:23:21 Pacific; batch took about 2 h 7 min after valid launch.
- Question/protocol: confirm discovery-selected gradual λ_max=0.3 with the
  unchanged `dec28-penalty-v1` matched controls/settings. No tuning or test use.
- Code: `scripts/check_method_c_confirmation.py`; twelve focused tests in
  `tests/test_method_c_confirmation.py`. It produces a fresh separate bundle
  without rewriting the reviewed A/B summaries or figures. No training.
- Evidence: `results/research_dec28/03_confirmatory/method_C_v1/` has the full
  A/B/C summary, sixteen golden model checks and hashes. Raw artifacts remain
  under `runs/research_dec28/02_penalty_sweeps/`. Commands and all seed points:
  [C walkthrough](../../docs/steps/dec28-2.6-method-c-confirmation.md).
- Fairness/correctness: all sixteen C/control models match 160,000 saved
  validation score vectors/classes, counts and per-layer/total toggles; paired
  x/y/split hashes, configs, source provenance, all warm-up rows and all sixty
  schedule coefficients checked. A/B summary values remain exactly unchanged.
- Preliminary paired mean ± sample SD (n=4): MNIST C loss 0.105 ± 0.130 pp,
  reduction 10.179 ± 0.165%; Fashion loss −0.150 ± 0.260 pp, reduction
  7.744 ± 0.138%. Both 4/4 within 1 pp; every reduction positive. Absolute
  paired control/candidate counts and toggles/pair are in the bundle tables.
- Shared registry: filled three derived cells per C row (24 cells), atomic
  replacement under lock; checked every other cell and blocked provenance
  unchanged. Audit/backup: `method_C_registry_{update.json,before.csv}` under
  `runs/research_dec28/audit/`. No registry write by the bundle script itself.
- Developer suite: **438 passed in 20.64 s**. Logs:
  `runs/research_dec28/audit/method_C_developer_{checks,pytest}.log`.
- Limits: validation logical switching only; four seeds, not significance or
  causal improvement. No test, hardware, energy or novelty claim. Checkpoint
  tensors are not deserialized. C plots/full Step 3.2 remain open.
- Next: fresh independent C reviewer per `docs/AGENT_HANDOFF.md`; fix/recheck
  blockers before Step 2.6 acceptance/commit. Final method selection, Digits
  anchor and held-out/hardware work remain separate; no final method chosen.

### Step 2.6 — fresh external C acceptance (Dec 25)

- Status: **VERIFIED for MNIST/Fashion Method C confirmation**, no blockers.
  [Report](../../docs/reviews/dec28-2.6-C-external-review.md). This closes
  Step 2.6 for these standard datasets; Step 3.2 C figures remain open.
- All 54 snapshot/reference/audit/protected hashes and scoped diff matched at
  review start/end and before closure. Code, numerical results, original
  manifests, registry values and protected A/B artifacts remain unchanged.
  Separate acceptance metadata records the verdict.
- Fresh independent Boolean evaluator matched all sixteen models' 160,000
  score vectors/classes, real ties, correct counts and exact layer transitions.
  It rebuilt the local training data/encoding/split and detected deliberately
  flipped gates and swapped inputs in negative-control checks.
- Pairings: identical starting weights/wiring/split/encoding and all sixty
  epoch orders. All warm-up fields except timing match for epochs 1–12;
  divergence starts at epoch 13. Every coefficient matches the frozen schedule.
- Checkpoint gap closed independently: all sixteen checkpoints loaded with
  `weights_only=True`; epoch 60, learned rules/wiring, config and history match
  their files. The developer checker itself still does not deserialize tensors.
- Registry: exactly the intended 24 derived cells; all earlier rows and six
  blocked/failed provenance rows intact. Bundle reproduction byte-identical.
- Independent tests: **12 focused pass; 438 full-suite pass in 19.40 s**.
- Accepted validation results (n=4, mean ± sample SD): MNIST loss
  0.105 ± 0.130 pp / reduction 10.179 ± 0.165%; Fashion −0.150 ± 0.260 pp /
  7.744 ± 0.138%; each 4/4 within 1 pp, all reductions positive.
- Non-blockers recorded: optional fault-injection coverage deferred; precision
  difference is formatting; Fashion gain is descriptive, not causal. No held-
  out, significance, energy or novelty claim. Final selection not performed.
- Next: C figures/full Step 3.2 and remaining planned software/hardware work;
  no new READY review scope until its development handoff is prepared.

## Steps 2.7/3.2 — three-method software presentation (Dec 25)

- Status: **READY FOR INDEPENDENT VERIFICATION**, software presentation only.
  User requested all remaining paper steps before continuing; the current
  checklist now enumerates those stages and deferred scope.
- Question: compare all three frozen methods fairly and show layer/constant/
  rule diagnostics, individual seeds and failures alongside aggregate results.
- Protocol unchanged: accepted MNIST/Fashion confirmation inputs, seeds 1–4,
  A=0.1, B=0.03, C λ_max=0.3. No training, raw inference, test access or final
  method selection. Shared controls deduplicated: 24 A/B + 16 C − 8 = 32 models.
- Code: `scripts/combine_confirmation_analysis.py`,
  `scripts/plot_three_method_analysis.py`; seventeen focused tests.
- Outputs: `results/research_dec28/figures/abc_analysis_v1/` has 32 model rows,
  24 pairs, six method/dataset groups, 192 layer CSV rows, six PNG/SVG pairs,
  comparison text and provenance. Original seed-0 discovery remains separate.
- All paired statistics reproduce the accepted full summary. A/C meet all
  four MNIST budgets; C meets all four Fashion budgets. MNIST B s2, Fashion A
  s1 and Fashion B s1 are retained as failures. No acceptance rule relaxed.
- New C constant/rule plots reuse supporting golden fields; those fields
  require explicit raw-model independent checks in this new review.
- Current main summary repaired (old one still said C pending). Historical
  A/B table preserved byte-for-byte at
  `results/research_dec28/archive/main_summary_validation_AB_v1.md`; see
  [development notes](../../docs/reviews/dec28-3.2-three-method-dev-notes.md).
- Developer full suite: **455 passed in 19.36 s**. All six PNGs inspected;
  fresh render reproduces all twelve image files byte-for-byte. Logs:
  `runs/research_dec28/audit/abc_analysis_*`. No test failure occurred.
- Scope/limits: post-processing accepted validation counts, no new learning
  result, significance, causal mechanism, held-out, hardware/energy or novelty
  claim. Controls' absolute constant populations retained; workload constants
  do not establish physical pruning. SD is descriptive, not a CI.
- Walkthrough/reproduction:
  [three-method analysis](../../docs/steps/dec28-3.2-three-method-analysis.md).
  User's external verifier must accept the bounded scope before commit;
  no verifier is automatically launched. Next after review: Digits anchor,
  selection/hash freeze, test evaluation and new hardware work; literature
  alongside. Manuscript remains Anoop's independent writing.

### Steps 2.7/3.2 — three-method software presentation accepted (Dec 25)

- Status: **VERIFIED**, no blockers in the
  [external report](../../docs/reviews/dec28-3.2-three-method-analysis-external-review.md).
  This accepts the MNIST/Fashion matrix/software figures, not final selection
  or the future hardware-chain figure.
- All 69 recorded hashes/diff matched. The reviewer authored none of the new
  code; its prior C review role is disclosed. Raw independent recomputation of
  all 32 models matches 320,000 score rows/classes, layer activity, every rule
  histogram and explicit/observed constants. This closes the C diagnostic gap.
- Eight controls count once; all 24 pairs, six groups, 24/192 CSV rows and
  current summary match. Three failing seeds and six negative losses retained.
- Data and twelve images reproduce byte-for-byte. Independent tests:
  **17 focused; 455 full-suite passed in 18.99 s**.
- Original code/numerical data/images/manifests and earlier accepted artifacts
  preserved. Acceptance recorded separately; documentation labels updated.
- Non-blockers recorded: fixed closing prose is valid for this immutable
  bundle; reconsider if inputs change. Marker overlap/exact CSVs, workload-
  specific constants and archived soft accuracy limitations retained.
- No held-out, significance, causality, hardware/energy or novelty claim.
  User authorized continuing the simulation-based path; physical board and
  electrical measurements remain optional. Next bounded work: new matched
  Digits controls/runner, then validation-selected hardware candidates.

## Step 1.4 — new Digits controls and runner (Dec 25)

- Status: **PARTIAL / BASELINE SCOPE READY FOR INDEPENDENT VERIFICATION**.
  Accepted three-method presentation committed as `2e7f711`; user requested
  acceleration and continuation on the tool-based FPGA path.
- Question: establish reproducible matched Digits controls before new penalty/
  hardware comparisons; retain historical exploratory evidence separately.
- Freeze: `dec28-digits-penalty-v1`, 192 bits via strict thermometer thresholds
  .25/.5/.75, DLGN 4×1,000, τ10, Adam 0.01, batch 100, CPU one thread, 60 epochs;
  model seeds 0–4 with partition/split seed 0. Data: 1,077 train /270 validation /450 reserved;
  reserved historically exposed and not evaluated. No official test access.
- Configs/plan: `configs/research_dec28/digits_v1/`; source/config hashes frozen
  before experiments in `01_benchmarks/digits_baseline/protocol_freeze_v1.json`.
- Code: `scripts/run_digits_penalty_training.py`,
  `scripts/check_digits_baselines.py`, `tests/test_digits_anchor.py`. Existing
  historical/MNIST/Fashion sources unchanged. Penalty functions are available,
  but only controls run here; no meaningful penalty result yet.
- Pilot: `digits-s0-pilot01` versus actual fresh `digits-s0-legacy-pilot01`;
  model/Adam/order/input/scores/classes/loss exact. Global RNG identity not
  claimed beyond the equivalent order stream. Pilot is not a final result or
  another independent seed. Baseline0 epoch1 matches new pilot except time.
- Baselines: `digits-s{0..4}-baseline01`, all complete 60 epochs; five workers,
  about 33.35–33.64 s each. Soft/hard correct: s0 249/249, s1 247/248,
  s2 251/253, s3 251/248, s4 251/249 out of 270. Hard total toggles:
  373910,379602,377280,376560,379777 over 1,076,000 opportunities each.
- Seeds 1–4 mean ± sample SD hard accuracy 92.407 ±0.882%, soft 92.593 ±0.741%,
  logical rate 0.351584 ±0.001512; seed 0 excluded from these means. Matching old
  corrected-protocol values is reproducibility, not additional independent
  evidence or a new pristine test result.
- Developer checks: all 1,350 final score rows/classes, per-layer/total activity,
  seed initialization/wiring, complete data orders, split/config/source hashes,
  checkpoint contents/history/gates, and soft/hard inference match. Eleven
  focused tests; full suite **466 passed in 18.22 s**. Logs/audits under
  `runs/research_dec28/audit/digits_*`.
- Metadata correction retained: auxiliary legacy row initially inherited the
  new pilot's clocks; clear unknown start/end, preserve actual train_seconds
  and separate file-time bounds. No result changed. All 69 earlier registry
  rows/cells and blocked provenance unchanged; exactly 7 execution rows added.
  See [notes](../../docs/reviews/dec28-1.4-digits-developer-notes.md).
- Outputs: `01_benchmarks/digits_baseline/{pilot_equivalence_v1.json,baselines_v1/}`
  and [walkthrough](../../docs/steps/dec28-1.4-digits-anchor-baselines.md).
- Scope: software controls/initial implementation, not penalty benefit, RTL
  equivalence, fit/timing, glitches, power/energy or novelty. Next gate: user-
  launched independent baseline review, fix/recheck blockers, then commit and
  begin validation-only Digits coefficient discovery under a separate freeze.

## Step 1.4 — external baseline acceptance (Dec 25)

- **VERIFIED for baseline/runner scope, no blockers**; report
  `docs/reviews/dec28-1.4-digits-baselines-external-review.md`.
- All 296 snapshot hashes/diff match. Independent raw evaluator reproduces
  1,350 score rows/classes, all counts/toggles, split/encoder and pilot.
  All five checkpoints, Adam state (660 steps), wiring/init and 60 orders/seed
  match; pilot/legacy model/Adam/order/loss/output equivalence is exact.
- Independent tests: 11 focused; **466 passed in 17.68 s**. Checker files
  reproduce byte-for-byte. All 69 old registry rows preserved; seven appended.
- Five model JSON files and validation inputs exactly reproduce historical
  corrected-protocol step 4.3/4.5 controls. No extra independent seeds claimed.
- Non-blockers: no pilot-JSON generator (all claims independently reproduced);
  permissive equal-value Python types (shipped configs valid; frozen sources
  retained; future launches enforce frozen types). Spacing corrected in docs.
  Presentation excluded. Acceptance saved separately; original artifacts intact.
- Step 1.4 baseline gate accepted. Step 1.5 quality table, Step 3.1 literature,
  Digits Step 2 discovery/confirmation, final selection/test and all new
  hardware stages remain open. No penalty, energy or novelty result yet.
- Closure full-suite check before next-step development: **466 passed in 19.93 s**;
  log `runs/research_dec28/audit/digits_baseline_closure_pytest.log`.

## Step 2.5 — Digits A/B/C discovery (Dec 25)

- **READY FOR INDEPENDENT VERIFICATION, discovery only**. Baselines accepted
  and committed as `94d6bad`; closure suite 466 passed in 19.93 s before transition.
  User asked to accelerate without omitting agreed steps or discussion points.
- Question: select Digits coefficients on its own validation workload, before
  independent seeds 1–4 confirmation and any final hardware choice.
- Freeze: `02_penalty_sweeps/digits_v1/sweep_plan_v1.json`, before all launches:
  methods A/B/C × coefficients 0.01/0.03/0.1/0.3, discovery seed 0, 60 epochs,
  shared accepted zero-penalty control; source/config/control hashes frozen.
  Same 192-bit encoder, 4×1,000 architecture, τ10, Adam 0.01, batch100,
  CPU one thread, initialization/wiring, 1,077/270/450 split and all orders.
- Code: `scripts/prepare_digits_discovery.py`, `scripts/check_digits_discovery.py`,
  `scripts/run_digits_job.py`, `tests/test_digits_discovery.py`.
  Eleven accepted training sources unchanged; new launch adapter changes only
  invocation-log allocation and its hash is recorded before retry.
- Actual runs: twelve fixed-budget models complete; 21.69–35.35 s each. Four
  workers initially. Original batch has one pre-training C0.03 log collision,
  remains failed; its no-metrics registry row/log retained. Same frozen config
  retried for all 60 epochs via atomic unique logs, exit 0; no successful reruns.
  [Debug record](../../docs/reviews/dec28-2.5-digits-launch-debug.md) gives exact
  reproduction, diagnosis, correction and prevention tests.
- All twelve points saved; four fail 1 pp (A0.1, B0.03/B0.1/B0.3), one negative
  loss retained (C0.03). Integer budget allows at most two lost correct of 270.
  Provisional choices: A0.3 correct 247, loss 0.741 pp, switching−17.173%;
  B0.01 correct 249, loss 0 pp, switching−2.344%; C0.3 correct 249, loss 0 pp,
  switching−3.764%. Control 249/270, 373910 transitions, 1076000 opportunities.
- Frozen weaker-grid condition not triggered: smallest 0.01 passes all methods.
  No optional λ1.0/width sweep; no step silently skipped or constraints relaxed.
- Developer audit: all 3,240 candidate score rows/classes plus 270 control rows,
  per-layer/total activity, checkpoints/Adam 660 steps, split/input/source hashes,
  every order/schedule, raw/weighted/objective consistency and C first 12 epochs
  exactly match control except time. Two checker outputs byte-identical.
  Ten focused tests; final full suite **476 passed in 19.17 s**.
- Registry: all 76 prior rows/cells unchanged, thirteen execution rows added:
  twelve complete models plus one pre-training failure. Derived loss/reduction/
  budget columns filled only in twelve new rows; original raw rows preserved.
  `digits_discovery_registry_*` audits retain pre/post identities.
- Evidence/limitations: [walkthrough](../../docs/steps/dec28-2.5-digits-discovery.md),
  tracked plan/summary under `02_penalty_sweeps/digits_v1/`; raw runs/manifests
  under `runs/research_dec28/02_penalty_sweeps/digits_v1/`.
  One discovery seed, validation logical activity only; no causal accuracy,
  held-out, new RTL/mapped/routed, power/energy or novelty claim.
- Next gate: independent discovery review/corrections/acceptance/commit, then
  frozen seeds 1–4 confirmation. Baseline quality table 1.5, literature 3.1,
  final software selection/tests, all FPGA tool stages, provenance and final
  audit remain open. Official tests locked; physical board optional.

### Dec 25 — Step 2.5 Digits discovery acceptance

- External report accepts the frozen snapshot with no blockers: 476 tests in
  19.03 s; all 3,240 candidate score rows, gradients, checkpoints, orders,
  schedules, selection and thirteen-row registry/failure provenance verified.
- Developer closure snapshot matches all 527 listed hashes and scoped diff.
- A historical identity and prior exposure explicitly recorded for Step2.6:
  A reruns are reproducibility only; preserve frozen rule, never pool extra seeds.
- Original source/config/numeric outputs preserved; separate acceptance record.
- No confirmation, hardware, held-out, power/energy or novelty acceptance.

### Dec 25 — Step 2.6 Digits A/B/C confirmation development

- **READY FOR INDEPENDENT VERIFICATION; not complete/verified.** Discovery
  externally accepted and committed as `dba8258`, closure suite 476/20.65 s.
- Preparation first failed before writing any output: results README closure
  text differed from protected reviewed hash. Exact reviewed bytes restored;
  acceptance remains separate. All protected hashes match; full post-fix suite
  476/20.23 s before freeze/launch. Debug report included in pending review.
- Frozen plan/configs before launch: A0.3, B0.01, C0.3, seeds1–4; matched
  accepted controls, 60 epochs, final checkpoint, same split/encoder/architecture,
  optimizer/initialization/wiring/orders/workload. Twelve fresh jobs complete,
  exit0, four workers maximum, training 35.80–54.67 s each, no retry/failure.
- A historical exposure recorded before launch; all four A model JSON files
  reproduce step4.5 byte for byte. Reproducibility, not blind or extra seeds.
- Mean ± sample SD: A loss1.481 ±1.171 pp / reduction16.715 ±0.806%, 1/4 within
  1 pp; B loss0.093 ±1.224 / reduction1.620 ±0.631%, 3/4; C loss−0.185 ±0.642 /
  reduction3.856 ±0.404%, 4/4. Only C passes fixed all-seeds rule. No retuning.
  Four failed-budget seeds and four negative losses retained; seed0 excluded.
- Developer checker verifies all3,240 candidate +1,080 control score rows,
  layer/total activity, source/config/launch/archive hashes, checkpoints/JSON,
  soft/hard inference, 660 Adam updates, all orders/schedules/penalty arithmetic
  and C warm-up. Two fresh builds reproduce all three files byte for byte.
- Sixteen focused tests passed in1.45 s; full suite492 passed in48.94 s.
  All89 prior registry rows/cells and byte prefix unchanged; twelve complete
  rows added;36 derived cells filled only in new rows; raw rows unchanged.
- [Walkthrough](../../docs/steps/dec28-2.6-digits-confirmation.md),
  `03_confirmatory/digits_v1/`, raw models/logs/manifests under analogous runs
  root; manual independent-review snapshot and scope in shared handoff.
- Validation logical activity only. No final software method/hardware pair,
  held-out test, new RTL/mapped/routed/timing/glitch, power/energy, significance,
  causal gain or novelty claim. After acceptance/commit: baseline gate1.5,
  literature3.1, selection4.1/held-out4.2, hardware5.1–5.5 and final audit/freeze.

### Dec 25 — Step 2.6 Digits confirmation acceptance

- External review VERIFIED, no blockers; all six checks accepted. All 1,170
  snapshot hashes, HEAD dba8258 and scoped diff match before/after review.
- Independent evaluator matched 3,240 candidate and 1,080 control score rows,
  classes/ties, switching; all 16 checkpoints, orders/schedules/Adam660, launch
  freeze, penalty probe, 89+12 registry rows/36 cells and README restoration.
- Fresh checker outputs byte-identical; focused16 /0.52 s, full492 /20.31 s.
- All failures and negative losses retained. Only C passes frozen strict rule;
  losses +1,+1,−2,−2 predictions out of270. A/control exact historical repeats,
  never extra seeds. Logical switching only; no energy/significance/novelty.
- Separate review_acceptance.json preserves original reviewed hashes/outputs.
  Readiness labels inside protected results remain historical provenance.
- Reviewer authored none of this implementation/config/results and used the
  same second-shell session as baseline/discovery; report discloses this.
- Next bounded gate: Step1.5 baseline-quality/protocol table. Literature3.1,
  selection4.1/tests4.2, hardware5.1–5.5 and final audit remain open.

Developer transition/debug review: `.venv/bin/python -m pytest tests -q`
passed **492 tests in 20.70 s**; no failure to reproduce/isolate or fix.
Log: `runs/research_dec28/audit/digits_confirmation_closure_pytest.log`.

### Dec 25 — Step 1.5 baseline quality/protocol aggregation development

- **READY FOR INDEPENDENT VERIFICATION; not complete/accepted.** Base04dab9f
  accepted Digits confirmation; closure suite492 /20.70 s, no failure.
- New metadata-only builder consolidates15 accepted unregularized controls,
  six cohorts (seed0 separate from seeds1–4), no repeated A/B/C controls or
  historical duplicate seeds. CIFAR explicitly deferred; unavailable is not zero.
- Counts/rates/final history/registry/frozen configs/manifests and split/order
  checked; JSON/CSV retain individual counts/denominators and input hashes.
- Seeds1–4 hard accuracy:MNIST96.980 ±0.092%, Fashion83.998 ±0.136%,
  Digits92.407 ±0.882%. Sample SD on shared validation inputs; not significance.
- Fresh three-file rebuild byte-identical; separate NumPy registry arithmetic
  matches all six cohorts; five copied-metadata integrity probes rejected.
  All1,136 earlier protected artifacts unchanged. No original results edited.
- Focused15 /0.02 s; full507 /21.11 s, no failures. Logs/audit under
  runs/research_dec28/audit/baseline_quality_*.
- Protocol/reference mismatch and wall-runtime/concurrency limits explicit;
  existing reviewed reference context reused, no new literature audit.
- No training/new inference, reserved/official-test access, selection, RTL,
  mapped/routed/power/energy or novelty claim. Await manual independent review.

### Dec 25 — Step 1.5 baseline quality/protocol acceptance

- Independent review VERIFIED, no blockers. All six checks accepted; all1,229
  hashes, base04dab9f and scoped diff match before/after review.
- Property-based selection independently finds the same15 controls; all seven
  metrics across six cohorts agree under exact arithmetic.24 corruption probes
  on copies rejected, three output files reproduce byte-for-byte.
- Independent focused15 /0.01 s; full507 /21.15 s. Reviewer authored none of
  builder/tests/outputs; same Digits review session, relied on previous accepted
  MNIST/Fashion reviews, metadata-only/no inference.
- Clarified developer1136 is a subset of review1208 protected files. Fixed ID
  list, Digits registry split-check and cosmetic rounding are retained limits.
- Separate review_acceptance.json preserves original builder/test/output hashes.
  User presentation/rubric/notebook/study-plan files excluded.
- Next: focused primary-source literature3.1; selection4.1/tests4.2 and matched
  hardware5.1–5.5 remain open. No new energy or novelty claim.

Developer closure/transition debug review: `.venv/bin/python -m pytest tests -q`
passed **507 tests in21.47 s**; no failure to reproduce/isolate or fix.
Log: `runs/research_dec28/audit/baseline_quality_closure_pytest.log`.

### Dec 25 — Step3.1 primary-source literature evidence development

- **READY FOR INDEPENDENT VERIFICATION of source evidence only.** Whole3.1
  remains partial pending independent acceptance and Anoop-authored notes.
  Base19adf70 records accepted Step1.5; transition suite507 /21.47 s.
- Ten primary-paper matrix rows, verified titles/authors/versioned URLs/DOIs,
  method/dataset/protocol/objective/baseline/result/quantity/hardware/measurement
  type/limits and source locators. Exact intended Nguyen/Eshraghian link found
  in connected correspondence, then public primary paper inspected. No private
  message text/headers/attachments copied or message sent.
- Broad first-work claims unsupported; narrower same-model software-to-hardware
  question remains testable, novelty unverified. Three additional primary leads
  screened only, no quantitative values imported. Targeted/non-exhaustive search.
- Missing local base-paper file handled by versioned public primary HTML.
  Silicon Aware PDF archive: both sandbox/approved host curl attempts exit6 DNS;
  cause below DNS uncertain. Primary PDF text accessible but no visual source
  check/binary/hash claimed. Table/prose energy conflict retained, no single
  normalized energy benchmark. Source-access debug record preserves limitations.
- No training/new inference, reserved/official-test access, final selection,
  code/config/numeric experiment change or new hardware/energy evidence.
- Evidence in literature/; walkthrough/current review scope in docs; developer
  audit under runs/research_dec28/audit/literature_*. Human note file remains
  explicitly PENDING and user-owned, outside the immutable evidence snapshot.

### Dec25 — Step3.1 bounded source evidence acceptance

- Source evidence VERIFIED, no blockers. Ten papers independently checked;
  all1,232 hashes and scoped diff at19adf70 match before/after review.
  Independent suite507 /21.62 s. No code/model/held-out change.
- Reviewer archived ten v1 PDFs/abstract pages with hashes; developer rechecked
  all20 files. Source manifest now pins archive/audit; original DNS failures
  remain historical and unexplained. Silicon Aware discrepancy visually confirmed.
- Corrected Petersen2024 locator to5.1/Tables1–2 and5.2/Table3; added LUTNet
  publisher DOI and reviewer-noted source conflicts/prior-art citation.
- Original reviewed hashes/snapshot retained in separate acceptance record.
- All ten Anoop-authored notes remain PENDING. Whole3.1 partial; accepting
  evidence does not complete human-authored requirement or establish novelty.
  Anoop requested next step: proceed to validation-only4.1 preparation with
  notes explicitly open, before any held-out inference.

Developer closure/transition debug review: `.venv/bin/python -m pytest tests -q`
passed507 tests in19.77 s; no failure to isolate/fix. Log:
`runs/research_dec28/audit/literature_closure_pytest.log`.

### Dec25 — Step4.1 validation selection/hash freeze development

- **READY FOR INDEPENDENT VERIFICATION; not accepted/complete.** Basefc0a908
  records bounded literature source acceptance. Ten own-word notes still open;
  Anoop explicitly requested proceeding without silently completing3.1.
- Metadata-only builder checks committed acceptance records,48 raw model/
  checkpoint/metadata manifests, frozen configs, integer counts, initialization/
  wiring/training settings/order and validation input/order pairing. No model
  loading, training, registry editing or test/reserved inference.
- Nine groups/36 pairs, exact all-seeds1pp and positive-reduction rule. Common
  method C0.3; dataset winners MNIST A0.1/Fashion C0.3/Digits C0.3. MNIST A
  retained secondary; no universal-best or blind-confirmation claim. All seven
  failures/gains retained; seed0 and historical duplicate seed pooling excluded.
- results/selection.json freezes policy/time/baseHEAD,48 inventory/28 selected
  model/config/checkpoint records and872 input hashes. Future official scope:
 20 unique models,12 pairs; each control evaluated once. Official tests locked
  until separate independent acceptance pins exact selection hash. No Digits
  reserved450 or CIFAR test jobs. Test ledger must preserve frozen inputs.
- Hardware: fixed Digits C seed1/control1,UP5K-SG48,12MHz,head-only pipeline,
  all270 ordered validation inputs,placement seeds1–3; no automatic fallback.
- First attempt KeyError soft_correct before freeze creation: Digits candidate
  summary retains percentage rather than integer. Fixed format-aware checks
  against raw/final counts; failed log and successful attempt02 preserved.
- Focused post-fix19 /0.38 s; full526 /22.79 s. Read-only freeze reproduces;
  fresh readable-summary rebuild byte-identical; separate raw arithmetic all
  nine groups matches. Four copied-freeze edits/injected checkpoint-digest probe
  rejected; overwrite refused with original unchanged.1,240 earlier artifacts
  unchanged. Debug report/independent fix review included in next handoff.
- No new held-out generalization, RTL/mapped/routed/timing/power/energy,
  significance, causal accuracy gain or verified novelty. Await manual review.

### Dec25 — Step4.1 selection/hash freeze acceptance

- Independently VERIFIED, no blockers. Reviewer authored none of the code/data/
  documents and independently re-derived every decision field without importing
  the builder. Property-selected48 models/36 pairs/nine groups, seven failures,
 28 selected and20 future official-test models all agree.
- All1,763 hashes/scoped diff atfc0a908 match before/after review. Freeze
  a80bf5152e35ec38410599c8be9f5450b9c4147cd7dfdb588d07718b3c296242
  unchanged; separate acceptance record pins it. Scripts/tests/JSON/summary/debug
  keep original reviewed bytes/readiness labels.
- Independent focused19 /0.02 s; full526 /21.28 s. Ten damaged freeze copies,
  eight injected file hashes and overwrite refusal checked. Initial probe false
  flag was build-only coverage; full-check recheck confirms rejection.
- Frozen20-model scope retained; no B/Fashion A extension. Step4.2 must pin
  official files/decoded inputs/order on first access and preserve validation
  registry/872 inputs via separate held-out ledger. No tests opened by closure.
- Summary prose independently verified; current hard-coded hardware flag correct
  and retained. Fixed seed1 persists even if mapping removes logical savings.
- All ten Step3.1 notes remain open; unrelated presentation/rubric/notebook/plan
  files excluded. No new held-out, hardware/energy, significance or novelty result.

Developer closure/transition debug review: `.venv/bin/python -m pytest tests -q`
passed526 tests in20.25 s, no regression failure. Read-only freeze check PASS;
logs:`runs/research_dec28/audit/selection_closure_pytest.log` and
`runs/research_dec28/audit/selection_closure_freeze_check.log`.

Final post-bookkeeping-fix full suite:526 passed in21.40 s. Log:
`runs/research_dec28/audit/selection_closure_pytest_postguard.log`.
The immutable five-path map matches; all eleven original review hashes retained.

## Dec28 Step4.2 — evaluator/setup prepared; acquisition DNS-blocked

- Base `b53f7ff`; Step4.1 selection/acceptance and all872 frozen inputs unchanged.
- New test-only module/runner and16 synthetic tests; focused16 /0.88 s,
  preaccess full542 /22.40 s. All20 checkpoints strictly reconstructed with
  no inference before data acquisition. Canonical once-only claim/source
  archive prepared; exact20 models/12 pairs, no B/Fashion A expansion.
- Acquisition attempts01/02 fail at DNS before any transfer. Attempt02 was
  approved outside sandbox; curl exit6 and direct Python DNS reproduce the
  failure on the frozen hosts. No local matching archives. Underlying DNS
  cause uncertain; no source/checksum/TLS/protocol weakening or data substitute.
- Preserve both failures/events and the claim; retry acquisition only after
  network recovery, no reset/overwrite. Zero official archives, decoded test
  datasets or models evaluated; no training or Digits reserved inference.
- All1,255 prior protected hashes match before explicit mutable status updates.
  Separate held-out setup record and walkthrough/debug/handoff prepared.
- **READY FOR INDEPENDENT VERIFICATION for setup only. Step4.2 incomplete and
  unverified; official evaluation blocked.** No new numerical test result,
  hardware/power/energy or novelty claim. Human literature notes remain open;
  unrelated presentation/rubric/notebook/study-plan files untouched/uncommitted.

Final postfailure debug review: `.venv/bin/python -m pytest tests -q`
passed542 tests in20.98 s. All872 frozen inputs and nine pinned sources match;
only the two authorized mutable metadata files in the1,255-file before snapshot
changed (`docs/steps/README.md`, `results/research_dec28/step_log.md`). No official
archive, decoded test dataset or models output directory exists. Preservation
record: `runs/research_dec28/audit/official_test_preservation_check.json`.

## Dec28 Step4.2 — official evaluation finished once; fresh review required

- Successful attempt03 acquisition came from the earlier independent-verifier
  shell on direct user instruction. It participated in this step; a different
  session must verify final outputs. Transfer/log hashes and prepared-state
  copy: `results/research_dec28/04_heldout/acquisition_record.json`.
- The developer rechecked all four MD5/SHA256 archives, exact decoded arrays,
  both prepared manifests, unchanged plan64e50d43…60e5/selection a80bf515…6242,
  nine pinned source hashes and all872 frozen inputs before inference. No model
  starts beforehand; preinference snapshot915 hashes.
- Ran exactly20 frozen models, sequentially, once each:20 starts/20 completions,
  one final success event, no inference failure/retry. Saved200,000 hard score
  rows/classes and200,000 soft-logit rows/classes. All hard scores/classes match
  NumPy/PyTorch within that single evaluation;971 hard ties use lowest class.
- All12 pairs pass the1pp/positive-activity-reduction rule. Means ±sample SD:
  MNIST C0.110 ±0.156pp loss /10.159 ±0.138% reduction;
  MNIST A secondary0.4775 ±0.1778pp /25.814 ±0.301%;
  Fashion C−0.0625 ±0.2043pp /7.732 ±0.140%. No paired failures to omit;
  all four negative losses and all positive losses remain. No retuning,
  selection change, pooled extra seed or hardware-pair substitution.
- Separate test registry plus JSON/Markdown summary; fresh saved-output-only
  rebuild gives all three files byte for byte. Developer cross-check separately
  computes saved counts, exact-rational pairs and sample SDs without model replay;
  it is developer evidence, not independent review. Postrun full542 /18.97 s.
- All915 preinference hashes unchanged except intended raw status/events.
  All872 original frozen inputs and nine pinned sources match. Historical setup
  snapshot/failures retained. Stale DNS error remains alongside status:complete;
  documented as prior attempts01/02 because pinned success path leaves the key.
- **READY FOR INDEPENDENT VERIFICATION; Step4.2 not yet verified/committed.**
  Fresh-session review scope in handoff; no production --run/repeated inference.
  No training, Digits reserved access, hardware/energy/significance/novelty
  claim. All ten human literature notes remain PENDING; unrelated user files
  remain excluded. No push.

## Dec28 Step4.2 — external acceptance and closure

- Fresh independent review recommends ACCEPT, no blockers:
  `docs/reviews/dec28-4.2-official-test-external-review.md`. All1,467 snapshot
  hashes/scoped diff match before/after at baseb53f7ff. Developer closure checked
  the same full snapshot before metadata updates; no reviewed source/data change.
- Saved outputs, checkpoint/data provenance, all20 starts/completions,971 ties,
  registry and exact-rational12-pair/three-group statistics independently accepted.
  Focused16 /1.38 s; full542 /20.36 s; three outputs rebuild byte for byte.
- Main accepted limit: no independent model replay of per-layer switching.
  Counting code matches a separate scalar oracle in24/24 synthetic cases;
  layer6 score bounds/parity pass but are wide; layers1–5 have no such check.
  Published reductions depend on the saved original-run counts. Do not label
  those counts independently regenerated or call activity energy.
- Seven code mutations caught; eight copied-output corruptions rejected. A
  consistent forged/rehashed activity total can still pass --summarize; real
  artifacts are protected by metrics event hashes and snapshot. Event-hash
  cross-check belongs only in a future runner version, not the pinned one.
- Old DNS error, freeze-check wording and three-decimal summary formatting kept
  unchanged. Quote means0.4775 and−0.0625 at four decimals in current notes.
  Once-only evidence is logged/exclusive/hash-pinned, not proof against an
  unlogged run elsewhere. No significance/causal gain/novelty is established.
- Separate exact-hash acceptance records current verdict and all limitations;
  original execution/setup/summary readiness labels remain historical. No new
  inference, training, reserved access, code/config changes or hardware work.
- Step4.2 COMPLETE / independently VERIFIED within this stated scope. Commit
  on main after closure checks; no push. Next5.1 retains the fixed Digits
  C seed1/control1 pair. Ten human notes and unrelated user files stay untouched.

Developer closure/transition debug review: `.venv/bin/python -m pytest tests -q`
passed542 tests in21.39 s. Expected all tests pass; actual pass, no regression
to isolate or fix. All10 immutable reviewed code/data/debug records remain
unchanged; original16-path review map retained separately from mutable status
documents. No production model inference repeated. Log:
`runs/research_dec28/audit/official_test_closure_full.log`.

Closure CSV check: default staged whitespace check flagged the21 existing
CRLF CSV terminators. No trailing spaces/tabs or reviewed-byte changes found;
strict checks pass for all other files, and a command-local CR-at-EOL check
passes for the CSV only. Default csv.DictWriter dialect explains the flags.
Pinned CSV/hash preserved; no global Git option, source or data changed. Debug:
`runs/research_dec28/audit/official_test_closure_csv_debug.json`.

## Dec28 Step5.1 — fixed Digits pair RTL export independently accepted

- Frozen selection a80bf515…6242 fixes seed1 control `digits-s1-baseline01`
  and candidate `digits-s1-C-l0.3`, UP5K-SG48 /12MHz /head-only pipeline,
  all270 ordered validation inputs. Config/checkpoint/model/input/label hashes
  match; no training or reserved450 read.
- Export script checks frozen hashes and NumPy baseline vectors, exports into a
  new path and refuses overwrite. Expected RTL vectors exactly match NumPy for
  all270×10 scores/classes in each model. Icarus13.0 and Verilator5.38 each
  report270/270 for both; control has1 tied row, C5, lowest index wins.
- Full suite542 passed in20.57 s. Tool versions/availability recorded. Radiant
  is absent; Yosys/nextpnr/icepack available later. No synthesis, routing,
  timing, board or energy result in5.1.
- Independent reviewer accepted the RTL export and correction recheck with no
  blocking findings. Report:
  `docs/reviews/dec28-5.1-digits-seed1-rtl-external-review.md`. The review
  independently rebuilt a scalar oracle (zero mismatches), checked all4,000
  gate expressions per model, ran both models under Icarus and Verilator
  (270/270 each), tested four broken scratch copies, and passed the full suite
  (542 tests in19.64 s). Reviewer correction snapshot has five matching hashes;
  original 45-file snapshot changed only in four intended docs/evidence files.
- **COMPLETE / independently verified for fixed270-vector simulation workload.**
  Not a proof over all inputs. No synthesis, routing, timing, board, power or
  energy result. Next: Step5.2 mapped synthesis/activity/resources.

## Dec28 Step5.2 — matched mapped activity independently accepted

- Fixed pair: `digits-s1-baseline01` vs `digits-s1-C-l0.3`, seed1, same 270
  validation vectors/order, 12MHz and II=1. No training or held-out/reserved
  data access. Yosys `synth_ice40 -device u` mapped the standalone head-only
  cores; UART and board-level logic are out of scope.
- Both RTL captures pass270/270 score/class rows, and the NumPy/RTL activity
  comparisons report every sampled layer state and transition mask matching.
  Logical changes are379,602 vs365,710 /1,076,000 opportunities (−3.660%).
- Mapped resources: LUT4 2,908 vs2,867; FF339 vs338; carry123 vs123; unique
  net bits3,565 vs3,523. Mapped burst changes are398,626 vs394,112 (−1.132%),
  with zero X/Z transitions. Burst includes fill/drain. This is a zero-delay
  digital activity proxy, not physical glitches, power or energy.
- First runner attempt reproducibly stopped after control mapping with
  `KeyError: 'known_toggles'`. Expected the paired summary to finish; actual
  counter object had totals nested under `totals`. Root cause: wrong JSON path
  in the new summary builder, not failed synthesis/simulation. Fix reads
  `totals.known_toggles`/`totals.unknown_changes` and checks category sums.
  Failed attempt is retained under `runs/.../step52_mapped_pair/`; corrected
  final runs are `.../step52_mapped_pair_repro03/` and `repro04/`. Prevention: keep typed field
  paths and reconcile categories to totals before writing the pair summary.
- Runner syntax/help check passed; full suite has not been rerun by developer
  for this step. Independent reviewer scope is in `docs/AGENT_HANDOFF.md`;
  frozen developer boundary is `runs/research_dec28/audit/step52_review_snapshot.json`.
- **COMPLETE / independently accepted within the stated scope.** External
  review `docs/reviews/dec28-5.2-mapped-activity-external-review.md` accepts
  the reviewed repro03 run: all152 snapshot hashes matched;542 tests passed;
  an independent oracle found0/1,080 RTL layer-state mismatches per model and
 0 mapped-net transition mismatches across3,565/3,523 nets. It confirmed
  379,602/365,710 learned-gate changes,2,908/2,867 LUT4 and398,626/394,112
  mapped changes. The total reduction tracks fewer nets; average changes/net
  and changes/LUT4 are unchanged.
- Before closure, added tracked evidence
  `results/research_dec28/05_hardware/step52_mapped_activity_evidence.json`.
  Walkthrough explains the per-net interpretation. Fixed pair summaries no
  longer carry a repeated debug record; the original failure remains recorded
  above. New Step5.2 mapped manifests carry matched-pair wording. Correction
  run repro04 has byte-identical mapped netlists and identical counts to
  reviewed repro03; only the contextual metadata changed. No power/energy claim.

## Dec28 Step 5.3 — matched placement, timing and timed activity independently accepted

- Fixed hardware pair: `digits-s1-baseline01` and `digits-s1-C-l0.3`, same
  iCE40UP5K-SG48 board top and 12 MHz constraint. Yosys0.63 and nextpnr-ice40
  0.11.1_2 synthesized/routed all six placements (seeds1–3); each passes
  12MHz. Packed ICESTORM_LC counts are4,142 control and4,116 C. Estimated
  Fmax ranges are18.202–19.252MHz control and20.419–20.591MHz C. No physical
  clock measurement was made.
- Seed1 SDF reroutes match the archived bitstreams. Both models pass8/8 UART
  replies under timed and zero-delay simulation on the same first eight
  ordered validation inputs. The eight-image timed capture reports core,
  UART interface, unclassified and clock activity separately. Non-clock
  extra transitions are812,988 control and1,109,562 C; core extras are19,708
  and17,430, while UART-interface extras are772,396 and1,092,056. The two
  clock nets add1,302,720 edges per design and are excluded from `totals`.
  The reviewer also replayed one image across the three placements: core
  extras were lower for C each time, while aggregate totals varied by seed.
- Core latency is two cycles (about167ns at12MHz), with initiation interval
  one. The nominal UART request/reply wire budget is40,560 cycles (about
  3.38ms); both are calculated schedule figures, not measured throughput.
- Review `docs/reviews/dec28-5.3-place-route-external-review.md` accepted the
  routes, timing estimates, resources and raw counts. Blocking documentation
  findings B1/B2 and minor N1–N4 were corrected; the reviewer rechecked all
  counts/percentages against existing captures/replay logs. No hardware runs
  were repeated for the text fixes. All542 tests pass. Step is accepted only
  within this digital implementation/timing/activity scope; no physical
  timing, power, energy or novelty claim.
- Tracked walkthrough: `docs/steps/dec28-5.3-place-route-timing.md`;
  evidence: `results/research_dec28/05_hardware/step53_place_route_evidence.json`.
  Next: Step5.4, if supported Radiant power estimation is available; keep core
  and full-board estimates separately scoped.

## Dec28 Step 5.4 — Linux preparation, pending independent review

Radiant 2026.1.1.229.0 passed a counter route and a synthetic UART route
at 12 MHz. Calculator probes used a saved counter project. The matched
flow stopped at its missing-input checks. The [walkthrough](../../docs/steps/dec28-5.4-radiant-power.md)
records the transfer paths, activity derivation and limitations. The
[handoff](../../docs/AGENT_HANDOFF.md) covers preparation only. Two test
runs each passed 520 and skipped six historical checks with the official-test
module excluded. No paired vendor estimate or measurement yet.

### Dec28 Step 5.4 — portable exports and settled estimate pending review

Commit `7971906` supplied the 34 hash-checked Step 5.1 files. The separate
Linux checkout ran two fresh nextpnr routes and two Radiant LSE builds at
12 MHz. The 270-image settled UART simulation passed all expected bytes
for both models. At 294.767870 inferences/s the vendor model estimates
4.499 vs 4.271 mW, or 15.26286 vs 14.48937 µJ per inference. The clock
estimate accounts for 206 of 228 µW of the difference. One placement
and aggregate activity factors limit interpretation. The interrupted
timed attempts provide no paired energy result. See the
[walkthrough](../../docs/steps/dec28-5.4-radiant-power.md) and
[handoff](../../docs/AGENT_HANDOFF.md). No electrical measurements.

### Dec28 Step 5.4 — delay sensitivity follow-up

The saved seed 1 routes passed a one-image Icarus SDF reference and the
two-state event model passed all 270 UART score/class replies. The first
image agrees on every settled net count, with 147 and 108 timed net
differences. The cause remains unresolved. The full event capture matches
the settled counts by category. Its distinct preliminary Radiant estimate
is 4.601 vs 4.382 mW, or 15.60889 vs 14.86594 µJ per inference. Compared
with the settled estimate the logic difference changes sign. The original
settled result remains primary. See the [walkthrough](../../docs/steps/dec28-5.4-radiant-power.md)
and [review handoff](../../docs/AGENT_HANDOFF.md). Independent review pending.

### Dec28 Step 5.4 — HOLD corrections pending recheck

[Independent second-shell review](../../docs/reviews/dec28-5.4-radiant-external-review.md)
reproduced the estimates and returned HOLD on B1 and B2. The activated
venv selected the pip Verilator wrapper, which failed on missing FindBin.
The explicit `SIM=iverilog` command passed 520 with six historical skips
in 70.27 s. Logs are in `runs/research_dec28/audit/step54_corrections01/`.

The 100% `clk_c` row includes the inactive reset. Its unseparated tap
share biases the totals upward by an unknown amount. Reviewer variants
attribute the 206 µW difference to 221 versus 204 taps at about 12.12 µW
per tap. The settled difference also includes 20 µW of static power.
Neither the −2 µW settled nor the +6 µW delay sensitivity resolves logic
direction. The [walkthrough](../../docs/steps/dec28-5.4-radiant-power.md)
and [handoff](../../docs/AGENT_HANDOFF.md) record B1, B2 and N1–N7.
The original estimates and simulations are preserved. No new hardware
simulation, power replay or electrical measurement was performed.

### Dec28 Step 5.4 — independent recheck ACCEPT

The second-shell verifier appended ACCEPT to the original HOLD report.
B1, B2 and N1 are resolved. N2–N7 are addressed, with the external
Lattice guide unavailable offline for the reviewer. All 275 hashes passed
before and after with no diff in `runs/research_dec28/audit/step54_recheck.poKbTD/`.
The activated Icarus command passed 520 tests, six skipped, in 52.19 s.
The six scripts and experiment outputs retain their original hashes.

The [acceptance record](05_hardware/step54_radiant_review_acceptance.json)
preserves the settled −5.07% and secondary −4.76% FPGA estimates. The
17-tap difference in one placement per model dominates the comparison.
The static reset biases both totals upward by an unknown amount. Logic
and core energy direction, physical energy and novelty remain unverified.
Next is Step 5.5, the matched hardware comparison and figure.

## Dec28 Step 1.3 reopened — CIFAR-10

Anoop authorized the full comparison. Pilot v1 ran one CPU epoch in 122.00 s.
Developer hard replay reproduced 1,831 correct and 81,789,514 transitions.
The v2 native CPU path matched the pilot's first-epoch hard counts and
transition totals, and took 43.55 s. The v2 full comparison uses 40 epochs, four
coefficients and four confirmation seeds. Baseline in progress, conditional
sweep queued. Separate validation ledger, no CIFAR-10 official-test access.
[Walkthrough](../../docs/steps/dec28-1.3-cifar10.md) and
[protocol](01_benchmarks/cifar10_baseline/protocol_v2.json).

## Dec28 Step 1.3 and 2.5 — CIFAR-10 seed-0 evidence

The control reached 49.62% hard and 50.02% soft validation accuracy at
epoch 40. All 12 discovery points are recorded in the [walkthrough](../../docs/steps/dec28-1.3-cifar10.md).
A 0.1, B 0.03 and C 0.3 qualified with 12.580%, 6.631% and 5.062%
fewer transitions and 0.34, 0.34 and 0.00 pp loss. The developer replayed
13 models, checked all 13 checkpoints and confirmed 410 stable hashes.
Independent review accepted this scope. Confirmation is running, with the official
test partition locked. [Baseline record](01_benchmarks/cifar10_baseline/baseline_summary.json).

### Step 1.3 review disposition

The [second-shell review](../../docs/reviews/dec28-1.3-cifar10-external-review.md)
accepted the seed-0 baseline and all 12 discovery models with no blockers.
The review passed 410 hashes before and after, 526 tests with six skips
and all 13 hard replays. The reviewer independently checked 650,000 scores,
65,000 classes and all transition counts. Logs are in
`runs/research_dec28/audit/cifar10_external.7LvunR/`.

The developer corrected the pilot replay attribution and narrowed the
epoch-1 comparison to saved metrics. The original environment lacks the
native compiler version and CPU flags. The walkthrough records this
limitation and the later host check. The A 0.03 soft discrepancy reproduced
on row 212. The same float32 gate values gave different classes when the
summation layout changed. The [walkthrough](../../docs/steps/dec28-1.3-cifar10.md)
records the margins. The paired hard counts and selection are unchanged.
Developer closure passed 526 tests with six historical skips in 98.92 s
using Icarus and the same exclusion as the review. The 410-file snapshot
passed again. Log: `runs/research_dec28/audit/cifar10_closure.n1s_ay53/pytest.log`.
