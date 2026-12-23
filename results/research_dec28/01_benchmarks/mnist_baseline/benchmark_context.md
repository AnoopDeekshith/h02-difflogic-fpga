# Verified benchmark context — Step 1.1 only

## Local pilot status (Dec 23, 2026)

The protocol freeze followed the independently reviewed one-epoch real-data
pilot [`mnist-s0-realpilot01`](../../../../runs/research_dec28/01_benchmarks/mnist_baseline/mnist-s0-realpilot01/metrics.json).
It scored 89.24% soft / 88.52% hard on 10,000 validation images; epoch time
was 33.9586 s. An independent streamed NumPy oracle matched all integer scores
and classes, including 35 ties. On the fixed validation order, hard logical
activity was 128,532,134 toggles over 479,952,000 opportunities (0.2678020594
per gate per adjacent pair). This count is a zero-delay proxy, not power or
energy. Details and review scope: [independent pilot review](../../../../docs/reviews/dec28-1.1-realdata-review.md).

The unchanged frozen protocol is in [`protocol_freeze.json`](protocol_freeze.json).
The fresh 60-epoch run `mnist-s0-baseline01` is ongoing and has no accepted
final metrics. Do not present pilot values as the baseline result or call Step
1.1 complete. Historical acquisition failures remain documented in the
[step log](../../step_log.md); the initial DNS cause is uncertain. Later user
download/checksum events are described in the [walkthrough](../../../../docs/steps/dec28-1.1-mnist-baseline.md).

Primary sources accessed December 23, 2026:

- [Petersen et al., Deep Differentiable Logic Gate Networks (2022)](https://arxiv.org/html/2210.08277): Table 4 reports small-model MNIST accuracy 97.69%, averaged over ten runs; Table 6 gives six layers of 8,000 gates and tau 10; Appendix A describes Adam 0.01, batch 100 and up to 200 epochs. Table 8 reports 97.69% ± 0.11% for the small model.
- [Original experiment driver](https://github.com/Felix-Petersen/difflogic/blob/main/experiments/main.py) and [MNIST dataset](https://github.com/Felix-Petersen/difflogic/blob/main/experiments/mnist_dataset.py): ToTensor grayscale training inputs, round() in evaluation; driver supports validation splitting but defaults to none, `unique` connections, batch 128 and iteration-based training. Current repository defaults must not be silently substituted for the paper's schedule.
- [Torchvision MNIST resource definition](https://github.com/pytorch/vision/blob/main/torchvision/datasets/mnist.py): verified S3 mirror and the two training-resource digests used in our train-only loader. Gzip train-images MD5 `f68b3c2dcbeaaa9fbdd348bbdeb94873`; train-labels `d53e105ee54ea40749a09fcbcd1e9432`.

| Item | Published/reference | Proposed local baseline | Meaning |
|---|---|---|---|
| Architecture | 6×8,000; tau 10 | Same | Architecture match only |
| Input | Paper describes binarized MNIST; current source trains grayscale, evaluates rounded | Binary >=128 for training and evaluation | Disclosed source/protocol difference |
| Budget | Paper: up to 200 epochs | 60 proposed | Shorter fixed budget; no convergence claim |
| Split/selection | Published test-context mean over 10 runs | 50k/10k stratified training/validation, discovery seed 0 | Different partition, sample count and reporting phase |
| Connectivity/software | Published/library implementation; current driver defaults unique | Historical random connectivity, factored pure PyTorch | Not exact reproduction |
| Accuracy | 97.69% ± 0.11% | **Unavailable: download blocked** | Numerical gap cannot be calculated |
| Activity/energy | No matched activity baseline extracted here | **Unavailable** | No reduction or novelty inference |

This is the bounded reference check needed for Step 1.1, not the Step 3
literature audit. GitHub `main` references are mutable; inspected source
behavior is recorded here rather than treated as a pinned historical release.
The published figure cannot be compared directly to local validation accuracy,
and no local performance outcome is available yet.
