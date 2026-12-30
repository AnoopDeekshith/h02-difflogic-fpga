# Reading this package

Compile main.tex using XeLaTeX. The four-page writing_reference.pdf and three-page supplement.pdf can be read directly.

The supplement describes the original frozen comparisons. discovery_grid.csv lists 36 seed-0 screening points. selection_pairs.csv gives all 36 validation comparisons on seeds 1–4. paired_results.csv includes the 24 image-benchmark validation comparisons (also in selection_pairs.csv) and the 12 official-test pairs. The 12 test comparisons use 20 distinct models because the two MNIST settings share the four controls.

To reproduce the worst observed accuracy loss, filter paired_results.csv to partition=test and method=C (gradual batch mean). Each model processed 10,000 images. Subtract candidate_correct from control_correct and divide by 100 to get loss in percentage points. The maximum within each dataset is 0.26 for MNIST seed 3 and 0.22 for Fashion-MNIST seed 1. The fixed acceptance criterion was 1.00 point.

For the weaker fixed comparison, use discovery_grid.csv and compare rows within the same dataset on seed 0. A denotes fixed batch mean and C denotes gradual batch mean. The underlying comparison uses the same unregularized control for both.

The separate 40-epoch CIFAR-10 validation screen is recorded in cifar10_seed0_summary.json. The screened seed-0 checkpoint and selection were independently reviewed. The CIFAR-10 official test set was not evaluated.

The separate CIFAR-10 four-seed confirmation is in cifar10_confirmation.json. The independent reviewer accepted 16 fits and 12 validation pairs with all four seeds meeting both criteria for each setting. For the table of published means, use the paired counts under methods, keeping this dataset separate from the two official-test partitions. The official CIFAR-10 test set remained locked.

The post hoc 60-epoch Linux seed-0 schedule study is in supplement Table S4 and schedule_pilot.csv. All six models completed. The developer replayed the saved integer scores, classes and transitions. The two schedules each summed to 10.95 over 60 epochs and were paired to a local same-seed control. Positive loss is a drop in accuracy against that control. This one-seed validation result is separate from the historical four-seed test results. The independent verifier accepted all six fits and reproduced all integer scores, classes and per-layer transition totals in batches of 1,250. The source and model hashes are in schedule_pilot_provenance.json. Table S5 covers the independently reviewed four-seed CIFAR-10 validation confirmation.
