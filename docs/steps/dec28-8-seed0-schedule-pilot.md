# Step 8 follow-up — equal cumulative penalty on validation

## Question and design

Does spreading the same total coefficient uniformly over training give the same accuracy and settled switching as the 12-epoch warm-up and ramp? This post hoc pilot was specified after the paper's original held-out evaluation. It has two datasets, one seed, three arms per dataset and a final-epoch comparison. Its denominator is a new local control for each dataset. The original one-percentage-point accuracy budget and frozen paper selection continue to apply to the original comparisons.

| Arm | Epochs 1–60 | Sum of coefficients |
|---|---|---:|
| Control | Cross-entropy alone | 0 |
| Fixed batch mean | 0.1825 each epoch | 10.95 |
| Gradual batch mean | Zero for epochs 1–12, linear rise to 0.3 at 36, then hold | 10.95 |

A matched sum gives the two penalized arms the same total nominal penalty weight. They can follow different optimization trajectories and experience different gradients. Compare the two penalized arms directly and against their local control. Report the hard correct counts and learned-gate transitions even if a setting exceeds the budget. These are validation results on ordered images, with no additional official-test evaluation or hardware measurement.

## Why rerun controls?

With the archived seed, deterministic PyTorch, one CPU thread and the existing model constructor, Linux reproduces the wiring hashes but gives different initial weight hashes than the historical macOS runs for seeds 0–4. For seed 0 the local and archived weight hashes start with `190c003fffb4` and `106a29f58bca`. The local and archived controls agreed at epoch 1 on correct counts and transitions for MNIST (8,852 and 128,532,134) and Fashion-MNIST (7,517 and 156,015,893). The cause of the hash difference remains unresolved. New local controls give each penalty a bit-for-bit matched initialization. The six configurations retain the original architecture, Adam parameters, preprocessing, split, validation order and 60-epoch budget. Historical training-order agreement is inferred from the shared shuffle procedure because the archive lacks per-epoch order IDs. All 60 orders match directly across the three local arms within each dataset. The training-only loaders check the original archives' digests.

## Reproduce

Use the [six configuration files](../../configs/research_dec28/schedule_pilot_v1) and the existing runner from the repository root. The run folder stores source/config hashes, checkpoints and per-epoch training order. Checkpoints permit resumption with the same configuration and sources. The ledger lives under the pilot folder so these trials cannot replace the paper's discovery runs.

```bash
source .venv/bin/activate
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python - <<'PY'
from dlgn import fashion_mnist_baseline, mnist_baseline
mnist_baseline.load_training('runs/research_dec28/data/mnist', download=True)
fashion_mnist_baseline.load_training('runs/research_dec28/data/fashion_mnist', download=True)
PY
pilot=runs/research_dec28/schedule_pilot_v1
for dataset in mnist fashion; do
  for arm in ctrl fixed gradual; do
    trial="${dataset}-s0-schedule-${arm}"
    python scripts/run_penalty_training.py \
      --config "configs/research_dec28/schedule_pilot_v1/${trial}.json" \
      --run-id "$trial" --output-root "$pilot/models" --ledger-root "$pilot/ledger"
  done
done
python scripts/summarize_schedule_pilot.py --models "$pilot/models" --report-dir /tmp/seed0-schedule-report
```

The summary requires six completed fits. It checks the run manifests, the per-epoch coefficient sums, matching seeds, wiring, initialization, splits, input and training orders, and the gradual model's first 12 epochs against the unregularized control. It replays NumPy inference on validation in batches of 113 and compares all integer scores, lowest-index classes and layer transition totals with the saved training outputs.

## Archived evidence used in the writing revision

Rebuilding the supplement from the frozen registries reproduced its tables and the three CSVs. The package includes 36 discovery points, 36 validation pairs and 12 official-test pairs. Of the last 12, eight used gradual batch mean. The four MNIST losses, in seed order, were +0.03, −0.07, +0.26 and +0.22 points. Fashion-MNIST gave +0.22, −0.05, −0.24 and −0.18. The maxima correspond to 26 and 22 additional errors out of 10,000. The criterion remained 100. [Paired counts](../manuscript/paired_results.csv)

On seed-0 validation, fixed 0.03 saved more transitions than gradual peak 0.3 on both datasets, at a larger accuracy cost. Fixed 0.01 saved fewer transitions and also cost more accuracy. No archived fixed coefficient attained the gradual setting's observed accuracy on either task. A single seed and a discrete grid cannot establish the entire accuracy–activity trade-off. [Discovery grid](../manuscript/discovery_grid.csv)

The final byline, author-written manuscript, AI disclosure for that version and professor review remain author decisions. The current reference identifies AI drafting assistance.

## Execution record

Both datasets' training archives passed their checksums. The training/validation counts are 50,000/10,000 for each, and both local split identities match the original registries. Both local seed-0 control runs checkpointed epoch 1 with matching NumPy and PyTorch scores and classes. Their epoch times were 274.1 seconds on MNIST and 274.6 seconds on Fashion-MNIST. These are startup timing observations only. The final endpoint is epoch 60 for all six arms.

Before adding the pilot, the revised reference package included its own evidence map. The three rebuilt CSVs matched the shipped tables byte-for-byte. The reconstructed supplement matched the shipped PDF's extracted text. Both the working source and the source extracted from the ZIP compiled to four manuscript pages. [Writing reference](../manuscript/writing_reference.pdf) · [Editable ZIP](../manuscript/writing_reference.zip)

## Final validation results, December 29

All six runs completed epoch 60. The [checked CSV](../../results/research_dec28/schedule_pilot_v1/paired_validation.csv) records each correct count, transition total and hard-model hash. The [direct comparison](../../results/research_dec28/schedule_pilot_v1/summary.md) and [provenance file](../../results/research_dec28/schedule_pilot_v1/provenance.json) identify the completed models and source records.

| Dataset | Setting | Accuracy change vs. local control (pp) | Fewer settled transitions |
|---|---|---:|---:|
| MNIST | Fixed 0.1825 | −0.89 | 39.33% |
| MNIST | Gradual peak 0.3 | +0.10 | 9.62% |
| Fashion-MNIST | Fixed 0.1825 | −0.34 | 35.51% |
| Fashion-MNIST | Gradual peak 0.3 | +0.22 | 7.64% |

At equal cumulative weight, fixed training made 99 more errors than gradual training on MNIST and 56 more on Fashion-MNIST per 10,000 images. It saved an additional 4,553 and 4,911 transitions per adjacent pair, respectively. Four penalized fits met the original one-point budget. The schedule changes the trade-off on this seed, while the roles of the warm-up, ramp and peak remain unresolved. No corresponding physical energy measurement or novelty claim follows.

**Developer check and correction.** Expected the checker to accept a paired run with seed 0. The first invocation of `python scripts/summarize_schedule_pilot.py` stopped on its shared-field presence check. Inspecting both registry records showed equal integer seeds of zero, which Python treated as false. The correction checks the seed explicitly against zero and checks the nonempty identity strings separately. Rerunning the command completed the six-model replay with matching scores, classes and all layer counts. Future verification runs this same seed-0 input through the normal checker entry point. The fits and archived evidence were unchanged.

**Manuscript package.** The main paper reports this pilot separately from the original official-test results and from the accepted four-seed CIFAR-10 validation study. Tables S4 and S5 in the [extended supplement](../manuscript/writing_reference_supplement.pdf) report the extra evidence. In the four-page layout check, adding the two paragraphs overflowed the old bibliography break. Removing that break and shortening repeated protocol explanations restored the four-page paper at standard margins and font size. The three-page supplement splits the original tables and new data onto separate pages. Both files rebuilt from the 14-member archive. The numerical text checks and visual inspection passed. See the [handoff](../AGENT_HANDOFF.md) for the independent review scope.

The full test suite passed after the checker correction (548 tests in 37.31 seconds with Icarus Verilog).

## Independent review and disposition

The [independent verifier](../reviews/dec28-8-schedule-pilot-external-review.md) accepted all five checks on December 29. A separate replay passed 185 checks and the suite passed all 548 tests. N1 and N2 clarified what the weight hashes and archived training records establish. N3 corrected the two minus signs in Table S4 and labeled the separate matched runs and historical grid. N4 updated the review records and package digest. The [handoff](../AGENT_HANDOFF.md) identifies both package versions.
