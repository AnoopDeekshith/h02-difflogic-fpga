# Independent review — seed-0 equal-cumulative-penalty pilot and writing reference

**Verdict: ACCEPT** for the scope in the handoff section "Dec28 — Writing-reference
feedback and seed-0 schedule pilot". There are no blocking findings. The four
findings below are non-blocking wording and record-keeping items for the
developer's disposition. No reviewer recheck is required for them.

Reviewed on 2026-12-29 in `~/h02-difflogic-fpga/h02-difflogic-fpga`, HEAD
`84bf8ff`, uncommitted working tree. No training, official-test access, artifact
edits, commits or pushes were made. No pilot trainer was running during the
review. The audit logs are in
`runs/research_dec28/audit/schedule_pilot_external.6fLzOM/`.

## Scope snapshot

- `files.txt` lists 212 files. They cover:
  - all pilot run, config and result files;
  - the writing-reference sources, PDFs and CSVs;
  - the training sources and the developer checker;
  - the walkthrough, handoff and the archived registry.
- The SHA-256 of `before.sha256` is
  `c450b44df8d88fe961b53ddc17ad98d619e84f3a0b5a8dc72ceb79bdce51ed00`.
- `after.log`: all 212 entries were OK after the review.
- `git_status_before.txt` and `git_status_after.txt` are identical. The only
  change to the tree is this report.

## 1. Package and CSV hashes

| Item | SHA-256 | Handoff |
|---|---|---|
| `docs/manuscript/writing_reference.zip` | `48a4f795…0488` | match |
| `results/research_dec28/schedule_pilot_v1/paired_validation.csv` | `ee18c9c3…6e57` | match |

The ZIP has 14 members, and each one equals its working source byte for byte
(`zip_vs_working.txt`, `zip_mapped.txt`):

| ZIP member | Working source |
|---|---|
| `main.tex` | `writing_reference.tex` |
| `supplement.tex` | `writing_reference_supplement.tex` |
| `supplement.pdf` | `writing_reference_supplement.pdf` |
| `writing_reference.pdf` | the shipped PDF |
| three original CSVs and two figures | same names |
| `schedule_pilot.csv` | the pilot CSV |
| `schedule_pilot_provenance.json` | `provenance.json` |
| `cifar10_confirmation.json` (`50bec4be…0cd8`) | dec27 `runs/research_dec28/cifar10_v2/confirmation.json`, accepted in the Step 2.6 review |
| `cifar10_seed0_summary.json` (`c28719cf…70d`) | dec27 `results/research_dec28/01_benchmarks/cifar10_baseline/baseline_summary.json` |

The copy of the Step 2.6 review in this checkout is byte-identical to the
dec27 original (`05c9a5b1…66f1`). The local
`results/research_dec28/03_confirmatory/cifar10_v2/confirmation.json` is also
byte-identical to the packaged one.

`EVIDENCE.md` is a package-specific reading guide. It differs from the
Step 8 `docs/manuscript/EVIDENCE.md` by design.

## 2. Fits against frozen configurations

`independent.py` produced 185 checks and `PROBLEMS: 0` in 34 s, with a peak of
0.55 GB. It does not import `dlgn/` or the developer checker.

**Configs and sources.** All six runs are complete, and every file listed in
each run manifest matches its hash.
- Each `config.json` is byte-equal to its frozen config in
  `configs/research_dec28/schedule_pilot_v1/`, whose hashes equal `configs.sha256`.
- The source snapshots, the manifest sources and the current working-tree
  sources are identical, and all six runs share them.

**Splits.** I read the raw training archives myself and checked their MD5 and
SHA-256 values. A direct stratified sklearn split (seed 0) gives 50,000/10,000
disjoint sets.
- The split identities are MNIST `304f5841…` and Fashion `f8fbcef2…`. They equal
  the archived paper runs `*-s0-baseline01`.
- The `>=128` row-major encoding reproduces each run's saved validation bits
  and labels, and the archived evaluation-order IDs `a5ed9254…` and `e023ca5e…`.
- `official_test_accessed` is false. Only the training archives are present locally.

**Initial weights and wiring.** I re-derived the constructor stream directly
with a `torch.Generator` seeded at 0: per layer, randperm, then randperm, then randn.
- This gives init hash `190c003fffb4…` for all six runs.
- It gives connectivity `de7432af…`, which equals the archived macOS wiring.
- `model.json` wiring and the checkpoint buffers equal this wiring.
- Each `model.json` gate list is the argmax of its checkpoint weights.

**Training and evaluation order.** The 60 per-epoch `order_id` values equal an
independent seed-0 `randperm(50000)` stream in all six runs.
- Each checkpoint's `order_rng` equals that generator's state after 60 permutations.
- Each checkpoint is at epoch 60, with Adam step 30,000 (60 × 500), and its
  history equals `history.json`.

**Warm-up.** On both datasets, gradual epochs 1–12 equal the control in every
recorded field except wall time. That includes the loss terms, penalties,
correct counts, soft counts, per-layer transitions and order IDs. The gradual
run diverges at epoch 13. The fixed run diverges at epoch 1.

**Coefficients.** In exact rational arithmetic, the fixed arm is 0.1825 × 60 = 10.95.
The gradual arm is 0 for epochs 1–12, then 0.3(e−12)/24, then 0.3 from epoch 36
on. That sums to 3.75 + 7.2 = 10.95. Every per-epoch `lambda_epoch` agrees, and
the control is 0 throughout.

## 3. Independent validation replay

My replay used its own truth-table forward pass (bit `3−(2a+b)` of the gate ID)
in batches of 1,250. The developer used 113 and training used 256.
- Every integer score matches `validation_scores.npy`.
- Explicit lowest-index tie breaking reproduces `validation_classes.npy`.
- Correct counts match.
- Transitions are counted over 48,000 gates × 9,999 pairs, including batch
  boundaries, and match `metrics.json` per layer.

The deltas below were recomputed against each dataset's local control:

| Dataset | Arm | Correct | Loss (pp) | Transitions | Reduction (%) | ≤1 pp |
|---|---|---:|---:|---:|---:|---|
| MNIST | ctrl | 9,702 | 0.00 | 153,264,191 | 0.000 | – |
| MNIST | fixed 0.1825 | 9,613 | 0.89 | 92,987,045 | 39.329 | yes |
| MNIST | gradual 0.3 | 9,712 | −0.10 | 138,516,348 | 9.622 | yes |
| Fashion | ctrl | 8,400 | 0.00 | 176,215,720 | 0.000 | – |
| Fashion | fixed 0.1825 | 8,366 | 0.34 | 113,648,879 | 35.506 | yes |
| Fashion | gradual 0.3 | 8,422 | −0.22 | 162,754,892 | 7.639 | yes |

Fixed minus gradual:
- MNIST: +99 errors, and fixed saves 4,553.39 more transitions per pair.
- Fashion: +56 errors, and fixed saves 4,911.09 more transitions per pair.

All values and model hashes match the shipped CSV. As a cross-check only, the
developer checker (`dev_checker.log`) exited 0, and its CSV and summary are
byte-identical to the shipped ones.

## 4. Writing reference

**Rebuild.** I extracted the ZIP into scratch and built it with Tectonic 0.17.0.
- `main.tex` gives 4 pages and `supplement.tex` gives 3.
- The pdftotext output is identical to the shipped PDFs (`main_text_diff.txt`
  and `supp_text_diff.txt` are empty).
- The build had no overfull boxes and no undefined references. The only
  warnings were font-request messages.
- I visually inspected supplement page 3 (Tables S4 and S5) and main page 4.

**Tables S4 and S5.**
- Table S4 equals the replayed counts above, rounded.
- Table S5 equals the accepted four-seed CIFAR-10 values:
  - fixed batch mean 0.1: 0.200 ± 0.255 pp, 12.194 ± 0.240%;
  - adjacent difference 0.03: 0.120 ± 0.434 pp, 6.547 ± 0.113%;
  - gradual batch mean 0.3: −0.180 ± 0.341 pp, 4.906 ± 0.095%;
  - 4/4 seeds for each.
- The S6 text on the seed-2 resumes matches the Step 2.6 review: the epoch-3
  continuation is shown equal during warm-up, and the epoch-29 restart is inferred.

**Historical maximum losses.** I recomputed these from `paired_results.csv`
(gradual, official test), as errors added per seed:
- MNIST: +3, −7, +26, +22. The maximum is 0.26 pp on seed 3.
- Fashion: +22, −5, −24, −18. The maximum is 0.22 pp on seed 1.

That gives 26 and 22 errors against 100 allowed. The abstract's 0.26 is the
maximum over all eight pairs.

**Weaker fixed coefficients.** All 36 rows of `discovery_grid.csv` equal the
archived registry counts. Seed-0 values against the archived control:

| Setting | MNIST loss | MNIST reduction | Fashion loss | Fashion reduction |
|---|---:|---:|---:|---:|
| Fixed 0.03 | 0.42 pp | 12.27% | 0.26 pp | 10.71% |
| Gradual 0.3 | 0.02 pp | 9.61% | −0.18 pp | 7.65% |

- Fixed 0.01 lost 0.16 and 0.21 pp, and saved only 6.32% and 4.74%.
- Every fixed grid point lost more accuracy than gradual 0.3, so "no exact
  accuracy match" holds.
- The equal-peak values are fixed 0.3 at 1.63 and 1.21 pp, against gradual 0.02 and −0.18.
- All of these claims in the paper and walkthrough hold (`manuscript_recompute.log`).

**CIFAR-10 paragraph.** The paper states 12.19% at 0.20 pp, 6.55% at 0.12 pp,
and 4.91% with a gain of 0.18 pp, and that every pair met the budget. These
agree with the accepted Step 2.6 review, and the paragraph keeps the study
outside the original selection and test comparison.

**Energy wording.** The paper keeps switching evidence separate from physical
energy:
- the pilot and CIFAR results are labelled validation logical-transition counts;
- Section V says the Radiant estimates "leave the energy effect unresolved";
- the conclusion requires measured energy per completed inference before any
  energy claim;
- the supplement S4 says there was no electrical measurement and omits total
  power and energy.

The pilot is described as one seed, post hoc and descriptive, with the roles of
warm-up, ramp and peak still open.

## 5. Tests

`SIM=iverilog python -m pytest tests -q` gave **548 passed** in 37.11 s (`pytest.log`).

## Findings (non-blocking)

**N1 — The stated reason for retraining overstates what the evidence shows.**
The paper says "the Linux initializer produced different weights", and S5 says
"initial weight hashes differed". The hashes do differ (`190c003fffb4` locally,
`106a29f58bca` archived). However:
- The local epoch-1 controls match the archived macOS epoch-1 records exactly:
  - MNIST: 8,852 correct and 128,532,134 transitions;
  - Fashion: 7,517 correct and 156,015,893 transitions.
- Their training losses differ only around the eighth significant digit
  (MNIST 1.17318476 versus 1.17318480).

So the mismatch looks like floating-point-level differences, not a different
random draw. Its cause is still not isolated. Retraining the controls remains
the correct, conservative choice. Suggested wording: "did not reproduce the
historical weight hashes bit for bit". Optionally, also mention the epoch-1 agreement.

**N2 — "The same input sequences as the original runs" is inferred.** The
archived histories do not record per-epoch `order_id`. The local orders equal
the seed-0 generator stream, and the archived evaluation order and split match.
Equality with the historical training orders therefore rests on the same code
plus the exact epoch-1 agreement in N1, not on a recorded identity. The
comparisons inside the pilot are fully verified.

**N3 — Typography and phrasing nits.**
- Table S4 prints −0.10 and −0.22 with a hyphen-minus, while Table S5 uses a true minus.
- "All three arms … were trained together" could read as one joint run. They
  were separate matched runs; "retrained as a matched set" would be clearer.
- Section V quotes the archived seed-0 gradual 0.3 values (9.61% and 7.65%).
  The pilot paragraph quotes the new local gradual run (9.62% and 7.64%). Both
  are correct, but labelling which run each pair comes from would stop them
  reading as a typo.

**N4 — Some records still say review is pending.** These records describe
themselves as pending independent review:
- `provenance.json`, also packaged as `schedule_pilot_provenance.json`;
- `summary.md`;
- the walkthrough and handoff.

Updating them changes the ZIP hash, so the developer should record the
disposition and re-hash, or leave the snapshot text as is.

## Limits of this review

All five requested checks were completed, and none was skipped. The limits
below fall outside the requested scope.

- No training was reproduced; only the saved checkpoints and models were replayed.
- I did not replay soft-model accuracy, because the claims use hard counts only.
- The CIFAR-10 values rely on my accepted Step 2.6 review, not on a new replay.
- The author rewrite, byline, AI disclosure and professor review remain with
  Anoop and the contributors.

## After review

All 212 snapshot entries were OK and git status was unchanged at the final
check (`after_final.log`). This report is the only new project file.
