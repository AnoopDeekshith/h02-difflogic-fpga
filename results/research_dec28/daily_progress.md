# December 23, 2026 — working checkpoint

- Applied the full December plan; worked on Step 1.1 only. Read-only benchmark
  reference check supports the proposed small architecture; protocol differences
  are explicit in the benchmark-context note.
- Implemented a train-only MNIST path and reproducible runner. Independent code
  review and synthetic checks pass; final full suite: 353 passed in 15.74 s.
- Four acquisition probes/attempts are blocked by DNS, including approved host
  retries. No MNIST images, real-data training epochs, accuracy/activity result
  or charts exist. The official test partition remains unopened.
- Sandbox reports no MPS; approved host reports MPS and 16 GiB RAM. CPU training
  is the tested path. One 12-update synthetic timing probe is kept separately.
- Historical baseline model hash matches the recorded routed design; all 1,064
  inventoried files remain unchanged. Unrelated user changes are preserved.
- Next action: restore data access or place verified training gzip files in
  `runs/research_dec28/data/mnist/`; launch the separate one-epoch smoke config.
  Freeze a feasible protocol only after those real results, then run baseline.
  No Step 1.2 work has started. December 28 remains the target freeze.
- Usage quota/reset display was unavailable; no usage or quota is guessed.

This local checkpoint was not emailed or sent to anyone.

# December 23–24, 2026 — Step 2 checkpoint

- Completed: Steps 2.1–2.4. Methods A (batch-mean), B (direct) and C (gradual)
  are implemented and verified (`d2c972e`). λ=0 runs reproduce the verified
  pilots bit for bit, so the seed-0 baselines serve as controls. CIFAR-10
  (Step 1.3) is deferred.
- Completed: Step 2.5 discovery. 24 seed-0 runs on MNIST and Fashion-MNIST over
  the λ grid 0.01–0.3, plus 8 controls for seeds 1–4 (`3d84426`).
- Completed: Step 2.6 for A and B. 16 runs on seeds 1–4 (`63888d6`).
- Findings (validation, 10,000 images per dataset, logical toggles, not energy):
  - MNIST A λ 0.1 cut toggles by 25.8 ± 0.3% at a 0.56 ± 0.11 pp accuracy
    cost, within 1 pp on 4/4 seeds.
  - MNIST B, Fashion A and Fashion B also cut toggles by 20–27% on every seed,
    but each exceeded 1 pp on one seed, so they are trade-offs.
- Uncertain or open:
  - Method C sits at the top of the λ grid (λ_max 0.3) and has not been
    confirmed. Decision pending on a labelled λ 1.0 stress test.
  - The side-effect analysis (constant gates, layers) has not been done.
- Execution note: the batch queue stopped once on a macOS `xargs` length limit.
  It was fixed and relaunched with no lost runs.
- Next: Method C confirmation (≈2 h), then Step 1.4 (Digits hardware anchor),
  then Step 4 held-out evaluation.

This local checkpoint was not emailed or sent to anyone.
