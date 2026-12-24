# Step 1.2 — source and comparison boundaries

Primary sources checked December 23, 2026:

- [Zalando's Fashion-MNIST repository](https://github.com/zalandoresearch/fashion-mnist)
  describes 60,000 training and 10,000 test examples, 28×28 grayscale, ten
  clothing classes. Its download table gives training archive MD5s
  `8d4fb7e6c68d591d4c3dfef9ec88bf0d` (images) and
  `25c81989df183df01b3e8a0aad5dffbe` (labels), and identifies `data/fashion`
  as the repository copy. Only those two training archives are requested.
- [Torchvision's FashionMNIST resource definition](https://raw.githubusercontent.com/pytorch/vision/main/torchvision/datasets/mnist.py)
  independently lists the same two training digests. The loader uses HTTPS
  from the official GitHub repository and records URL, MD5 and SHA-256.
  `master`/`main` references are mutable; the expected archive digests pin
  accepted data bytes. A mismatched file is rejected, including MNIST files
  that share the same filenames.
- [Mommen et al., Fully Trainable Deep Differentiable Logic Gate Networks and Lookup Table Networks (2026)](https://arxiv.org/abs/2607.09399)
  reports Fashion-MNIST experiments with optimized connections and changes
  such as straight-through training. Its abstract establishes relevant
  prior evaluation, not a matched accuracy target for this fixed-connectivity
  local protocol. No numerical Fashion-MNIST literature result is imported as
  a directly comparable local baseline.

The frozen transfer keeps the verified MNIST model, threshold ≥128,
temperature, optimizer, batch size, seed handling and 60-epoch budget. Split
policy is the same 50k/10k stratification with seed 0; actual indices and
validation order belong to each dataset. Future Fashion penalty conditions
must match their own Fashion control, not use MNIST as the control.

The two initial DNS-blocked acquisition attempts remain in the registry as
historical failures; their underlying cause is uncertain. The user later
downloaded the official training archives in Terminal. Their expected MD5
checks passed, and the recorded SHA-256 digests are in the frozen protocol
record. The real-data smoke `fashion-s0-realpilot01` completed and was
independently verified: 77.24% soft and 75.17% hard validation accuracy after
one epoch; all 10,000 hard score rows and classes matched the independent
NumPy oracle, including 78 lowest-index ties. Its logical toggle proxy was
156,015,893 / 479,952,000 opportunities = 0.3250656169783645 per gate per
pair. This is settled software activity only.

The protocol was frozen unchanged after the pilot. `fashion-s0-baseline01`
completed the fixed 60 epochs and passed independent final audit. Soft
validation accuracy was 84.71% (8,471/10,000), hard accuracy was 83.97%
(8,397/10,000), and the gap was 0.74 percentage points. All hard score rows and
classes matched the independent NumPy oracle, including 85 lowest-index ties.
Final validation CE was 0.4269850721; runtime was 1,964.11289 s. The full
details, evidence and generated outputs are in the benchmark subdirectory and
linked from the [walkthrough](../../../../docs/steps/dec28-1.2-fashion-mnist-baseline.md).

The final settled logical proxy was 176,217,540 / 479,952,000 opportunities =
0.3671565906590659 toggles per gate per pair. Cross-dataset accuracy/activity
differences remain descriptive because samples and class targets differ; they
do not show that one dataset is inherently harder or demonstrate a method
effect. Future penalty effects require matched Fashion conditions and identical
ordered input sequence. No hardware mapping, power/energy reduction or novelty
claim follows from this result.
