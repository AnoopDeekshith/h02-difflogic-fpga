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

The proposed transfer keeps the verified MNIST model, threshold ≥128,
temperature, optimizer, batch size, seed handling and 60-epoch budget. Split
policy is the same 50k/10k stratification with seed 0; actual indices and
validation order belong to each dataset. Future Fashion penalty conditions
must match their own Fashion control, not use MNIST as the control.

Data access is currently blocked by DNS inside and outside the app sandbox.
No Fashion pilot, configuration freeze, baseline accuracy, transition count
or chart exists. The generated cross-dataset table leaves those metrics
unavailable. Once trained, cross-dataset accuracy/activity differences will
remain descriptive: samples and class definitions differ. No hardware
mapping, power/energy reduction or novelty claim follows from this setup.
