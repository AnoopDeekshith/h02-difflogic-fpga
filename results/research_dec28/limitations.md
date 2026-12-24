# Current limitations and evidence boundaries

## Step 1.1 status

The one-seed discovery baseline `mnist-s0-baseline01` is complete and
independently accepted. Final epoch 60 scored 97.12% soft and 97.03% hard on
10,000 validation images, with a 0.09 percentage-point gap. Its logical
activity was 153,252,245 toggles over 479,952,000 opportunities (0.3193074412
per gate per adjacent pair). The official test set was not accessed.

The pilot `mnist-s0-realpilot01` and initial acquisition failures remain in
the evidence history. Both initial attempts stopped at DNS resolution; the
cause beyond that observation is uncertain. Later the user's terminal showed
an SSL issuer error consistent with a missing default CA bundle. After the
supplied certificate installer, the user downloaded the files and expected
checksums matched. This later event does not diagnose the earlier DNS failures.

## What was verified

The independent final review matched every hard integer score row and class,
including ten ties using the lowest class index; checked the frozen config,
data/split and order identities, 60 finite history rows and training-order
IDs, final checkpoint at epoch 60 (30,000 Adam updates), artifact/source hashes,
and generated CSV/chart/report outputs. Regression log: 353 passed in 30.15 s.
This establishes software correctness for the audited validation workload,
not RTL equivalence.

The final model's activity count is zero-delay logical toggling on the saved
validation order. It is not mapped switching, glitch activity, FPGA power or
energy. The baseline is one seed, so across-seed variation and robustness are
unknown. The final-epoch rule was frozen before training; no best-epoch
selection or test selection was used.

## Benchmark comparison limits

The paper's 97.69% ±0.11% is context, not a matched comparison. The local
protocol uses binary uint8 ≥128 training/evaluation, a 50k/10k stratified
training/validation split, 60 epochs, local connectivity/software details,
and reports one-seed validation. Differences do not establish superiority or
explain the numeric gap.

## Research claims

- **Tested correctness:** exact NumPy hard scores and classes on all 10,000 validation samples; MNIST RTL equivalence was not tested.
- **Measurement proxy:** 153,252,245 settled logical toggles over 479,952,000 opportunities; no hardware activity was measured.
- **Power and energy:** no MNIST RTL export, hardware fit, mapped power estimate, electrical measurement or energy evidence.
- **Novelty:** switching-aware DLGN training novelty remains unverified.

Step 1.1 is complete within this scope.

## Step 1.2 — Fashion-MNIST setup boundary

The Fashion loader, runner, and protocol guards have independent setup review,
but both real archive acquisitions stopped at DNS resolution. The cause beyond
DNS is unknown. The Fashion data directory is empty; no real pilot, frozen
config, accuracy, hard-score agreement, transition count, or chart exists.
Synthetic loader and training-resume checks do not establish Fashion results.

- **Tested correctness:** synthetic IDX/checksum/dataset guards, configuration
  and registry checks, and tiny interrupted-resume parity passed. No real
  Fashion prediction has been checked against the NumPy reference.
- **Measurement proxy:** no Fashion activity proxy was measured. Future settled
  logical toggles will not by themselves demonstrate energy savings.
- **Power/energy:** no Fashion RTL, hardware mapping, power estimate or
  electrical energy measurement exists.
- **Novelty:** unverified; no claim is made.

Once available, Fashion comparisons must use matched Fashion splits, target,
architecture, clock and ordered input sequence, with settings selected on
validation data. Cross-dataset accuracy or activity differences are descriptive
because samples and labels differ. See the [walkthrough](../../docs/steps/dec28-1.2-fashion-mnist-baseline.md)
and [debug review](../../docs/reviews/dec28-1.2-debug-review.md).
