# Evidence and reproduction guide

This is a four-page IEEE conference working draft on MNIST and Fashion-MNIST, with a separately scoped hardware check on Digits. The paper uses saved records from the December research checkout at `d950914`. The project has independently reviewed the underlying experiments. The manuscript and its reviews are separate from those experiment acceptances.

## Rebuild

The Overleaf archive contains the compiled review copy `paper.pdf`, the main source `paper.tex`, both vector figures, `supplement.tex`, a standalone `supplement.pdf`, the evidence guide and three CSV files. Use `paper.tex` as the main document and XeLaTeX as the compiler. Open the two PDFs and three CSV files directly from the extracted archive. Repository-relative links in this guide require the project checkout. The separate supplement is outside the four-page manuscript. The bibliography is embedded. The local build used Tectonic 0.15.0 with IEEEtran, newtx, amsmath, booktabs, graphicx, cite and hyperref. The four-page layout should be rechecked after changing compilers or adding authors.

The figure generator uses the December checkout's Python environment with NumPy and Matplotlib. From the checkout root, run

```bash
source .venv/bin/activate
python docs/manuscript/make_figures.py
python docs/manuscript/make_supplement.py
cd docs/manuscript
xelatex supplement.tex
xelatex paper.tex
xelatex paper.tex
```

The generator reads saved tables, checks the 24 validation pairs against the accepted analysis and checks all three test groups against the saved means and sample standard deviations. It also recomputes the decisions from the frozen three-dataset selection and checks all 36 seed-0 grid points. These commands use only the saved records.

| File | Contents |
|---|---|
| `discovery_grid.csv` | 36 seed-0 screening comparisons, with eligibility and the selected coefficient for each method and dataset. |
| `selection_pairs.csv` | All 36 validation pairs for seeds 1–4, including the 12 Digits pairs. Pass requires fewer transitions and at most one point of accuracy loss. |
| `paired_results.csv` | 24 image-benchmark validation pairs and the 12 official-test pairs, with exact counts and model IDs. The 24 validation rows overlap the selection table. |
| `supplement.pdf` | The decision rule, all Digits comparisons, individual test pairs and hardware measurement boundaries. |

The same control can appear in several rows. Count it once per dataset and seed. The recorded training environment used Python 3.13.7, PyTorch 2.15.0, NumPy 2.5.4 and scikit-learn 1.9.1. The [environment record](../../results/research_dec28/environment.json) and [held-out review](../reviews/dec28-4.2-official-test-external-review.md) give separate provenance for training and evaluation.

## Trace each result to the project

| Paper item | Evidence in the checkout |
|---|---|
| Gate relaxation, masks, sums and fixed wiring | [Model](../../dlgn/model.py), [factored evaluation](../../dlgn/mnist_baseline.py), [hard reference](../../dlgn/hard.py) |
| Methods A, B and C | [Penalty implementation](../../dlgn/penalties.py), [training runner](../../scripts/run_penalty_training.py), [schedule checks](../steps/dec28-2.6-method-c-confirmation.md) |
| Data and fixed settings | [MNIST](../steps/dec28-1.1-mnist-baseline.md), [Fashion-MNIST](../steps/dec28-1.2-fashion-mnist-baseline.md), [configs](../../configs/research_dec28/penalty_v1/) |
| Seed-0 sweep and selection | [All points](../../results/research_dec28/02_penalty_sweeps/discovery_summary_v1.md), [frozen decision](../../results/research_dec28/04_selection/selection_summary.md), [selection policy](../steps/dec28-4.1-validation-selection-freeze.md) |
| Table I and Fig. 1 (Digits rows are also in `selection_pairs.csv`) | [Training registry](../../results/research_dec28/run_registry.csv), [paired results](../../results/research_dec28/figures/abc_analysis_v1/paired_comparisons.csv) |
| Fig. 2 and constant counts | [Layer data](../../results/research_dec28/figures/abc_analysis_v1/layer_diagnostics.csv), [validation review](../reviews/dec28-3.2-three-method-analysis-external-review.md) |
| Table II and test comparisons | [Test registry](../../results/research_dec28/04_heldout/official_test_v1/test_registry.csv), [summary](../../results/research_dec28/04_heldout/official_test_v1/summary.json), [independent review](../reviews/dec28-4.2-official-test-external-review.md) |
| Digits hardware context | [Mapped core](../steps/dec28-5.2-mapped-activity.md), [UART estimate](../steps/dec28-5.4-radiant-power.md), [review and correction](../reviews/dec28-5.4-radiant-external-review.md) |
| Literature | [Primary-source register](../../literature/references.md), [method comparison](../../literature/comparison.csv), [claim limits](../../literature/claim_boundaries.md) |

The held-out evaluation was a single run of the frozen selection. The external reviewer checked the saved scores, classes, paired statistics and the counting implementation. The reviewer did not independently replay all held-out gate states. The validation review independently replayed all 32 models. The saved models and raw per-image traces are outside the Overleaf archive.

## Interpretation and author checks

- The primary endpoint is C on both datasets. The separate MNIST A comparison is secondary. The six groups in Table I describe validation. Table II contains only the three groups selected before test access.
- Each test reduction is the mean of four within-seed percentages. For example, MNIST C seed 1 used 152,645,717 control transitions and 137,306,527 candidate transitions. The reduction is 10.0489%. The control classified 9,701 images correctly versus 9,698 for C, a loss of 0.03 points.
- The rounded table entries may differ in the last digit from older summaries because those summaries use a different rounding convention. Use the integer counts in the CSV for comparisons.
- The test comparison uses 9,999 adjacent pairs per model. A gate with no transitions on that sequence may still implement a nonconstant function. The logical count carries no capacitance weighting. The hardware paragraph refers to the separate 4,000-gate Digits model only.
- The original selection included Digits. A and B failed the validation budget on at least one Digits seed. C qualified on all four seeds across all three datasets. The paper shows the two standard image benchmarks and one fixed hardware pair.
- Seed 0 supplies an equal-peak comparison at 0.3 on both image benchmarks. Fixed batch mean lost 1.63 and 1.21 accuracy points on MNIST and Fashion-MNIST, while gradual batch mean lost 0.02 and gained 0.18. The grid contains no fixed 0.1825 comparison. The 60 epoch coefficients under the gradual schedule sum to 10.95, averaging 0.1825.
- For the MNIST fixed-versus-gradual test comparison, subtract each fixed model’s total transitions from its gradual partner’s total, divide by 9,999 adjacent pairs and average across four seeds. The result is 2,378.84 fewer transitions per pair. The mean difference in correct counts is 36.75 more errors per 10,000 images.
- For the power diagnostic, the reported zero-tap variant was 145 µW for both clock rows. The corresponding restored variants were 2,823 and 2,617 µW. The unknown share attributable to reset prevents a corrected total. The paper and supplement omit the biased totals.
- The observed comparison does not isolate the causal effect of a ramp. The settings differ in coefficient and schedule. The four seeds share a split, and the task-specific choices were selected on validation data. The test accuracy and activity are descriptive.
- The final paper needs author review, independent rewriting and agreement on the byline. The draft names Anoop for review purposes. It does not imply consent by other contributors. The AI disclosure describes this working draft and should accurately reflect the final version. See the [MCSoC instructions](https://mcsoc-forum.org/2027/index.php/paper-submission/) and [IEEE guidance](https://open.ieee.org/author-guidelines-for-artificial-intelligence-ai-generated-text/).

## Citation checks for the annotated review

The motivation uses Horowitz’s operation and memory-access comparison. The original DLGN comparison uses Petersen et al., Table 4 (48,000 gates and 97.69%), Appendix A.1 (up to 200 epochs) and Tables 6 and 8 (architecture and variability). References 3–7 cover convolutional gates, learned connections, stimulation cost, expected cell area and modeled arithmetic bit flips, respectively. Reference 9 varies FPGA network dimensions and discusses final-layer summation. References 10–12 identify the datasets. The local split, chosen coefficients and accuracy numbers come from the project records. [Prior-work comparison and section locators](../../literature/comparison.csv)

For reference 8, Eq. 1 weights each net’s switching activity by its capacitive load. Section II-B introduces temporal independence to estimate transitions. The manuscript contrasts this with the unweighted learned-gate penalty. [DiffPower, Sections II-A–B](https://arxiv.org/html/2608.03778v1#S2)

## Primary references

1. [Horowitz, computing energy](https://doi.org/10.1109/ISSCC.2014.6757323)
2. [Petersen et al., DLGNs](https://arxiv.org/abs/2210.08277)
3. [Petersen et al., convolutional DLGNs](https://arxiv.org/abs/2411.04732)
4. [Mommen et al., learned connections](https://arxiv.org/abs/2607.09399)
5. [Nguyen et al., actuator energy](https://arxiv.org/abs/2606.28600)
6. [Fieldhouse and Tang, expected cell area](https://arxiv.org/abs/2604.19334)
7. [Spingarn Eliezer et al., quantized arithmetic](https://arxiv.org/abs/2202.02783)
8. [Jacobson et al., DiffPower](https://arxiv.org/abs/2608.03778)
9. [Wormald et al., FPGA resource use](https://arxiv.org/abs/2605.04109)
10. [LeCun et al., MNIST](https://doi.org/10.1109/5.726791)
11. [Xiao et al., Fashion-MNIST](https://arxiv.org/abs/1708.07747)
12. [Scikit-learn, Digits dataset](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html)

## Future CIFAR-10 extension

The current paper contains no CIFAR-10 outcome. If the four-seed comparison is accepted, report it as a separate validation experiment with 9,216 input bits, four layers of 12,000 gates, a 40-epoch budget and a 45,000/5,000 split. Distinguish the new validation evidence from the current official test results. Any official-test study needs its own selection and evaluation protocol.
