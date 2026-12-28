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

## Step 1.2 — Fashion-MNIST accepted software baseline boundary

The one-seed, fixed-epoch-60 baseline is independently verified: 84.71% soft
and 83.97% hard validation accuracy. Official test data stayed sealed.

- **Tested correctness:** all 10,000 final hard integer score rows and classes
  matched the independent NumPy oracle, including 85 lowest-index ties. This
  does not establish Fashion RTL equivalence.
- **Measurement proxy:** 176,217,540 settled logical toggles over 479,952,000
  validation-pair opportunities (0.3671565906590659 per gate per pair). This
  does not establish power or energy savings.
- **Power/energy:** no Fashion RTL, hardware mapping, power estimate or
  electrical energy measurement exists.
- **Novelty:** unverified; no novelty or state-of-the-art claim is made.

This is one seed, so across-seed uncertainty and robustness remain unknown.
MNIST/Fashion differences are descriptive across different data, classes and
dataset-specific splits. Future penalty comparisons need matched Fashion
splits, target, architecture, clock and ordered inputs, with selection on
validation data. See the [walkthrough](../../docs/steps/dec28-1.2-fashion-mnist-baseline.md)
and [benchmark context](01_benchmarks/fashion_mnist_baseline/benchmark_context.md).

## CIFAR-10 reopened (Dec 28)

The [current validation-only study](../../docs/steps/dec28-1.3-cifar10.md)
uses a 40-epoch CPU protocol. The original held-out freeze predates this
extension. A successful comparison would support a software switching claim
on the validation partition. The [seed-0 review](../../docs/reviews/dec28-1.3-cifar10-external-review.md)
accepted the baseline and discovery. The same 5,000 images guided selection
and reported the discovery effect. Confirmation tests repeatability across
seeds on this split. The compiler version and CPU flags were absent from
the training environment record, so bit-exact retraining across hosts is uncertain.

## CIFAR-10 deferred (Dec 23, historical decision)

Step 1.3 is deferred by decision on Dec 23 because only CPU compute is
available and the MNIST/Fashion-MNIST penalty work needs roughly 31 CPU-hours.
No CIFAR-10 data, baseline or penalty comparison exists. A pilot-only run may
be added later if cores are idle; otherwise CIFAR-10 is reported as omitted.
