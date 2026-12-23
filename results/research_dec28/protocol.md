# December research protocol checkpoint

Authority: [full execution plan](../../docs/DLGN_Research_Execution_Plan_Dec28.md).
Current authorized scope: **Step 1.1 only**; results freeze December 28, 2026,
Pacific time. Historical checklist numbering remains separate.

The configuration is **proposed**, pending a real-data pilot. Use only the
60,000 official MNIST training images. The train-only loader fetches precisely
two gzip resources, verifies torchvision's published resource digests, records
SHA-256 identities, validates IDX dimensions/payloads, and never loads t10k.
The 10,000 official test images remain unopened until Step 4 selection.

Proposed split: stratified 50,000 train / 10,000 validation, split seed 0;
exact ordered indices saved per run. Encoding is `pixel >= 128`, row-major,
784 Boolean inputs. For example, 127 maps to 0 and 128 maps to 1. No pooling,
augmentation or channel replication. Proposed baseline: six 8,000-gate layers,
tau 10, Adam 0.01, batch 100, 60 epochs, discovery/model seed 0, one CPU thread.
The smoke config uses **one epoch**, all other settings identical. Do not label
its result a trained reference or include it among confirmatory seeds 1–4.
Configs and the registry carry explicit `run_role` values. Only a completed
`baseline` row with the proposed v1 60-epoch budget can satisfy the summary's
baseline flag; completed `smoke`, short-budget or unclassified legacy rows
cannot do so. That flag records a finished run, not scientific quality or
independent step acceptance. A different final budget needs a protocol revision.

Connections and initial weights follow the historical generator exactly;
the new factored layer evaluates the same soft truth-table mixture using
four truth-table corner sums instead of allocating 16 outputs per gate.
Floating point operation order differs. Double-precision forward/input/weight
gradient tests and float32 network comparisons pass tolerances; this does not
promise an identical long training trajectory. Keep future matched conditions
on this same implementation and version. No penalty implementation changed.

Training is deterministic on the tested CPU path. Model and split seeds are
separate; epoch order, initialization and connectivity identities are saved.
Cross-entropy averages examples. Final fixed-budget checkpoint is used, with
no test-based selection. Checkpoints preserve optimizer and ordering RNG;
resume rejects changed configuration, source, data identity or checkpoint hash.

Hard evaluation uses NumPy as reference, compares all ten integer scores and
lowest-index class ties against hard PyTorch. Count every learned gate's
adjacent validation-image transitions, including pairs crossing batch
boundaries. Denominator: `(10000 - 1) * 48000`; report counts, rate per gate/pair,
and total toggles per pair. No clock, routing, readout or glitch activity is
included. This metric cannot demonstrate power or energy savings.

Large/raw artifacts live under ignored `runs/research_dec28/`; configs and
small persistent ledgers live under `configs/research_dec28/` and this directory.
Every blocked/failed/completed invocation retains a unique run ID. Atomic CSV
updates preserve missing metrics as blank. Reused checkpoints are not new seeds.

Actual status: both registered acquisitions blocked on DNS. No real-data
split/checkpoint/metric/curve exists. No other dataset or next step started.
See [step log](step_log.md), [generated summary](comparison_summary.md),
[evidence](01_benchmarks/mnist_baseline/evidence.json), and
[independent review](../../docs/reviews/dec28-1.1-independent-review.md).

Run the one-epoch smoke first when verified data are accessible:

```bash
.venv/bin/python scripts/run_mnist_baseline.py --config configs/research_dec28/mnist_smoke_v1.json --run-id mnist-s0-real-smoke01 --download
```

After reviewing real runtime and validation behavior, freeze the feasible
baseline config and launch it under a fresh ID. After a genuine checkpoint
interruption only, repeat that run's exact config/ID with `--resume`. Blocked
acquisitions have no checkpoint and must be retried with a new ID.

The usage display is unavailable through this session's tools. No remaining
quota is inferred. Anoop should inspect actual usage/reset information after
Step 1.1 and before larger sweeps. No model, speed, billing or account setting
was changed; required independent review and bounded documentation delegation
followed AGENTS.md.
