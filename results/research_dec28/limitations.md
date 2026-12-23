# Current limitations and evidence boundaries

## Step 1.1 status

The MNIST step is blocked because no verified dataset files are available. Both logged attempts (`mnist-s0-download-attempt01` and `mnist-s0-download-attempt02`) ended at DNS resolution before any data was loaded. Do not interpret their null accuracy, switching, and sample fields as zero-valued measurements. The underlying cause beyond the observed DNS failure is unknown.

`torchvision` is unavailable. The historical data loader reads both MNIST partitions, so the new path uses verified-resource IDX data and the official training partition only. The split proposal is stratified 50,000/10,000 with seed 0 and the official test set stays locked. No successful real-data loader evidence exists yet.

## What current checks establish

An independent review found deterministic encoding and splitting, factored soft outputs with input and weight gradients, hard integer scores and lowest-index tie handling, streaming transition counts across batches, and synthetic interruption/resume equivalence correct. The final focused suite passed 11 tests (accepted focused rerun; see evidence); the final full suite passed 353 tests in 15.74 s, including resume label-identity and checkpoint-corruption rejection (342 before the new tests). The exploratory synthetic timing value is not a real-data pilot. It used synthetic data, so it cannot establish MNIST runtime or model quality.

The sandbox environment reported MPS unavailable and could not query host RAM. The approved outside-sandbox environment capture reports MPS available and 16 GiB RAM. The runner was exercised on CPU only; MPS training/runtime is untested.

The historical toy result remains separate. Its model hash is `e41fff60d1d77688291053b507b874c7c98e18120089d8b9a0096f83c3f45c96`; no files under `runs/digits_w1000` were modified in this work.

## Benchmark comparison limits

The proposed model is 6×8,000 gates with τ=10, but its preprocessing differs from the cited upstream reference. Upstream uses grayscale `ToTensor` for training and `round()` for evaluation; this proposal uses binary uint8 ≥128 inputs and a held-out validation split drawn from official training data. Published accuracy and variability are context only until protocol differences are reconciled. The proposed settings are not frozen until a real-data pilot.

## Research claims

- **Tested correctness:** synthetic-path software and runner behavior listed above.
- **Measurement proxies:** no MNIST activity measurement exists. Logical transition counts, if later reported, remain activity proxies.
- **Power and energy:** no new mapped, hardware, electrical, power, or energy evidence exists in Step 1.1.
- **Novelty:** whether switching-aware DLGN training is novel remains unverified and outside this blocked step's evidence.

Next action: obtain verified MNIST training IDX gzip files or restore network resolution; run a real-data pilot; then review and freeze the configuration. Keep official-test data sealed until the planned final evaluation.
