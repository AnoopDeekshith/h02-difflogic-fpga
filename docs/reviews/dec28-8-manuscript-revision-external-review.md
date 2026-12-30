# Dec28 Step 8 — Manuscript revision: external review

**Verdict: ACCEPT. Every checked number agrees with the saved evidence, and the package rebuilds exactly. There are no blocking findings.**
Comments 1, 19 and 20 remain author decisions, as the disposition says: byline, independent rewrite and disclosure, and the final citation and submission check.

- **Reviewer:** an independent verifier session in Anoop's second shell.
- **Checkout:** `~/h02-difflogic-fpga/h02-difflogic-fpga` at HEAD `84bf8ff`. That is one commit after the handoff's base `10180c6` and adds an earlier manuscript package; see N5. The revised package is uncommitted, and the ZIP hash pins the snapshot.
- **Audit logs:** `runs/research_dec28/audit/step8_manuscript_external.bL7KPi/`.
- **Scope of changes:** I wrote only this report and that folder. I did not edit the manuscript, generators, sources or configs. I did not touch the two schedule-pilot trainers in `runs/research_dec28/schedule_pilot_v1/`, which run from this checkout. I did not commit or push.

## Scope

**In scope**

- `docs/manuscript/overleaf.zip`, SHA-256 `68d024d6…0ba9a`, which matches the handoff, and its 12 members.
- The [20-comment review](DLGN_Manuscript_Review.pdf) and the [revision disposition](../steps/dec28-8-manuscript-revision.md).

**Out of scope**

- `writing_reference.*`, a later follow-up outside the snapshot.
- The running seed-0 schedule pilot.
- CIFAR-10. It is reviewed separately, and the paper contains no CIFAR-10 result.

## Preservation and regression

| Check | Result |
|---|---|
| Snapshot of 54 files: manuscript package, disposition, review PDF, `selection.json` and all cited registries and evidence under `results/` (`before.sha256`, SHA-256 `d0bcbfdf…7e88`) | 54/54 OK before and after, with an empty diff. A second recheck after pytest also passed. |
| `git status --porcelain` | Identical before and after (`git_status_*.txt`) |
| ZIP members against the working files | 12/12 byte-identical (`zip_vs_working.txt`) |
| `SIM=iverilog … .venv/bin/python -m pytest tests -q -rs` | **548 passed**, 63.39 s (`pytest.log`) |
| Cited records against the reviewed December checkout | `run_registry.csv`, the test registry and summary, layer diagnostics, paired comparisons, `selection.json`, and the Step 5.2 and 5.4 evidence are byte-identical to `d950914` in `~/h02-difflogic-fpga-dec27`, as `EVIDENCE.md` states. |

## Rebuild and visual inspection

**LaTeX rebuild**

- No TeX engine was installed. I installed Tectonic 0.17.0 into a throwaway scratch environment (micromamba, conda-forge). The developer used 0.15.0.
- From the extracted ZIP alone, `paper.tex` builds to **4 pages** (US letter) and `supplement.tex` to **2 pages**.
- `pdftotext` of both rebuilt PDFs is identical to the shipped PDFs: zero diff lines (`*_text_diff.txt`).
- The only warnings are underfull boxes in the bibliography lines (tex lines 199–206). There are no overfull boxes and no undefined references or citations.

**Generator rebuild**

- I ran copies of `make_figures.py` and `make_supplement.py` from the repository root. Their outputs went only to `regen/`.
- All six outputs are byte-identical to the package: `discovery_grid.csv`, `selection_pairs.csv`, `paired_results.csv`, `supplement.tex`, `validation.pdf` and `layers.pdf`.
- The generator's own assertions passed: 36 grid points, 36 validation pairs, 12 test pairs, the frozen choices, and the test means and SDs.

**Visual inspection** (`png/`, 110 dpi pages and 200 dpi figures)

- **Fig. 1:** both dataset titles are visible, and the three method names sit in a legend below the axes. The dashed 1 pp line and the shaded region are present. The point positions agree with the per-seed values in the text: MNIST B seed 2 at 1.12, and Fashion A at 1.10 and B at 1.48 for seed 1.
- **Fig. 2:** both titles are visible and nothing is clipped. That fixes comment 16. The four-method legend is below the axes, and the caption says the points are means over four paired seeds.
- **Tables I and II and supplement Tables S1–S3:** all are legible and fit the column or page.

## Independent recomputation

`recompute.py` (log `recompute.log`, results `recompute.json`) reads only `results/`, without the generators, and checks **166 manuscript claims**. 156 match within tolerance. The log flags the other 10 as mismatches at its 5e-4 tolerance, but all 10 are exact half-unit means that the paper rounds away from zero, for example 96.4175 → 96.418, 0.4775 → 0.478 and −0.0625 → −0.063. See N1.

### Table I (validation, seeds 1–4, including Digits)

**What I checked**

- I recomputed every control accuracy, candidate accuracy, loss mean ± SD, reduction mean ± SD and pass count for MNIST, Fashion-MNIST and Digits × A/B/C from the registry.
- Each pair shares `eval_order_id`, `init_hash`, `connectivity_hash`, `split_id` and seed with its control.

**Results**

- All 27 table cells match. For example, Digits C is 92.593%, −0.185 ± 0.642 pp, 3.86 ± 0.40% and 4/4.
- Eligibility and failed seeds agree with `results/selection.json` for all nine groups. The failed seeds are MNIST B {2}, Fashion A {1}, Fashion B {1}, Digits A {1, 2, 4} and Digits B {2}.

**Selection claims**

- Only C qualifies on all three datasets.
- On MNIST, A and C both qualify, and A reduces transitions more.
- The Digits coefficients are A 0.3, B 0.01 and C 0.3, passing on 1/4, 3/4 and 4/4 seeds.

### Seed-0 grid and schedule comparison

**Grid**

- All 36 seed-0 points are recomputed. The frozen rule (≤ 1 pp, then fewest transitions, most correct, smallest λ) reproduces all nine choices.
- B 0.3 gives 82.09% and 80.25% reduction at 16.45 and 18.23 pp loss.

**Equal peak at 0.3**

- A loses 1.63 pp on MNIST and 1.21 pp on Fashion-MNIST.
- C loses 0.02 pp on MNIST and gains 0.18 pp on Fashion-MNIST.

**Gradual schedule (Eq. 5)**

- The schedule is zero through epoch 12, first nonzero at epoch 13, and at its peak from epoch 36.
- Over 60 epochs the coefficients sum to 10.95, a mean of 0.1825.
- Eqs. 3–5 match `dlgn/penalties.py` exactly: mean over all learned gates, normalization by N(B−1), and `round(0.2E)` / `round(0.4E)` for the schedule.
- The grid contains no fixed 0.1825 run, as the paper says.

### Official test (12 pairs, 20 models)

**Coverage**

- All 12 pairs pass both criteria, across 20 distinct models with 48,000 × 9,999 opportunities each.

**Table II and abstract**

- Table II and the abstract match: 10.16% and 7.73% reduction, accuracy changes of −0.11 and +0.06 pp, and A at 25.81% / 0.48 pp. All eight C models are within budget.
- The controls are 97.018% and 82.990%, which gives the 0.67 pp gap to the published 97.69%.

**Per-pair figures**

- C: 15,196 → 13,652 transitions per pair on MNIST and 17,715 → 16,345 on Fashion-MNIST. A reaches 11,274 per pair on MNIST.
- The largest C losses are 0.26 and 0.22 pp. Exactly one Fashion-MNIST seed lost accuracy.
- Supplement Table S3 matches all 12 integer rows. The MNIST C seed-1 example is 10.0489% with 3 images lost.

**MNIST error trade-off (comment 12)**

- From the integer counts per seed, fixed versus gradual saves **2,378.84** more transitions per pair, at **36.75** more errors per 10,000 images.
- Rounding the table means first gives 13,652 − 11,274 = 2,378. The paper's "2,379" and its note that the averages use unrounded integer counts per seed are correct.

### Layer and silent-gate decomposition (comment 13)

**Layer rates** (MNIST validation, means over four seeds)

- Layer 1: 0.207 → 0.126, a 39% fall.
- Layer 6: 0.437 → 0.397, a 9% fall.
- C is below the control at every layer on both datasets.

**Silent gates**

- Silent gates, meaning no transitions on validation, rise from **4,806.5 to 11,250.5**, a net **+6,444**.
- Gates with a constant truth table (rule 0 or 15, checked against the rule histogram in every row) rise by **+1,678.5**.
- So 73.95% of the increase, the paper's "74%", came from nonconstant functions.

### Digits hardware (Steps 5.2 and 5.4)

**Step 5.2: tracked evidence and registry**

- RTL transitions are 379,602 → 365,710 (−3.66%) over 4,000 × 269 = 1,076,000 opportunities.
- Mapped transitions are 398,626 → 394,112 (−1.13%) over 3,565 / 3,523 unique net bits, which is 111.82 / 111.87 transitions per bit.
- Correct counts are 248 and 247. The validation-order hash prefix is `2447bda6e683b0f1`.
- The Table S2 seed-1 C row equals the registry.

**Step 5.4: raw evidence from my own Step 5.4 audit in the dec27 checkout**

The tap counts are 221 and 204. The clock gap is 206 of the 228 µW total gap, about 12.12 µW per tap.

| Quantity | Control | Candidate | Source |
|---|---:|---:|---|
| Zero-tap clock row | 145 µW | 145 µW | `step54_external.3LXX4b/pwc/summary.txt`, the hash recorded in the acceptance record |
| Restored clock row | 2,823 µW | 2,617 µW | same |
| Settled logic power | 235 µW | 233 µW | `step54_external.3LXX4b/recompute.json` |

- The candidate-minus-control logic difference is −2 µW settled and +6 µW with delay sensitivity.
- The UART run took 10,991,700 cycles, which is 294.77 simulated inferences/s.
- The operating conditions are typical process, 25 °C, 1.2 V core and 3.3 V I/O, matching the PCF and the Step 5.4 walkthrough.
- The paper omits the reset-biased totals, as comment 15 requested.

## Disposition of the 20 comments

| # | Assessment |
|---|---|
| 1 | Open (author). The byline is still provisional, and the disposition correctly leaves authorship to Anoop and the contributors. |
| 2–5 | Addressed. The abstract leads with why switching matters and the paired test results, and defines settled transitions. Selection and Digits are out of the abstract. The XOR contrast now names inputs that change often but agree. The primary and secondary questions are separated from the test evaluation. The gap is stated relative to [5]–[9] without a priority claim (see N3). |
| 6–8 | Addressed. The section names two costs and three settings, and keeps the 0011/0101 example. The equal-peak discussion uses the saved grid, says there is no fixed 0.1825 run, and does not attribute the effect to the ramp. The baseline context gives 97.69% against 97.018% (0.67 pp) and the 200-epoch training. |
| 9–11 | Addressed. Table I includes Digits, with the coefficients in the text. The text says only selected coefficients advanced, and "only" is limited to confirmed settings. The Pass column is defined in the caption, and the Fig. 1 caption and legend stand alone. Precision is still mixed (N2). |
| 12–13 | Addressed and recomputed above. |
| 14–15 | Addressed. The Digits Methods paragraph gives the seed, peak coefficient, order, clock, nets and window. Absolute mapped and net counts are given. A tap is defined and its share isolated with the zero-tap variants. The biased totals are omitted, and the reversal from −2 to +6 µW is stated. |
| 16–18 | Addressed. The Fig. 2 titles and legend are fixed. The conclusion names the settings, the MNIST trade-off and the energy limit. The ZIP contains the supplement and the 36/36/12 CSVs. Whether external reviewers can access the package still needs confirming when it is shared. |
| 19 | Open (author). The acknowledgment says "OpenAI Codex drafted the abstract, Sections I–VII, tables and figure code…". The reviewer cannot verify authorship history. Anoop's rewrite and a disclosure updated to match it remain required before submission. |
| 20 | Partly open. Locators for Petersen (Table 4: 97.69%, 48,000 gates; App. A.1 / Table 6: up to 200 epochs; Table 8) and DiffPower (Sec. II / Eqs. 1–2: 2p(1−p) with capacitance weighting) agree with the independently accepted Step 3.1 register (`literature/comparison.csv`). I could not re-read the primary sources offline. The final check with Jason, and the author list, track and supplement, remain open. |

## Findings

**Blocking findings:** none.

**Non-blocking findings**

1. **N1 — Half-unit rounding.** Ten means sit exactly on a half unit, and the paper rounds them away from zero. Examples:
   - Table II: 96.9075, 0.4775 and −0.0625 appear as 96.908, 0.478 and −0.063.
   - Table I: 96.4175 and 0.8025 appear as 96.418 and 0.803.

   None of these is wrong, but the accepted Step 4.2 disposition asked for 0.4775 and −0.0625 to be quoted at four decimals. Consider four decimals for the Table II loss column, or a footnote stating the rounding rule. `EVIDENCE.md` already points readers to the integer CSVs.
2. **N2 — Mixed precision (comment 10).** Table I reductions use two decimals, while Table II and the supplement use three. Harmonize them if space allows.
3. **N3 — Wording nits.**
   - Fig. 1 caption: "Shading marks seeds that exceed it." The shading marks the region beyond the budget, and the points inside it are the seeds that exceed it.
   - Related Work: "The question left open is whether…" reads as a gap claim. Something like "These studies do not test whether…" keeps it tied to the cited work, in line with comment 5.
4. **N4 — Rebuild environment.** The four-page layout was confirmed with Tectonic 0.17.0. `EVIDENCE.md` names 0.15.0 and tells Overleaf users to choose XeLaTeX. Recheck the page count on Overleaf after the byline and the author rewrite, as the disposition already notes.
5. **N5 — Base commit in the handoff.** The handoff names base `10180c6`, but the checkout's HEAD is `84bf8ff` ("Add manuscript PDF and editable source package"). The reviewed snapshot is pinned by the ZIP hash, which matches, so this changes nothing in the review. Update the handoff base to `84bf8ff`.

## Limitations

- **Saved records only.** This review checks agreement between the manuscript and the saved records. No training or inference was rerun.
- **Inherited scope from earlier reviews.** The held-out per-layer counts were not independently replayed, and the paper's supplement correctly says so. The Digits hardware numbers are single-placement vendor estimates and zero-delay proxies, with no electrical measurement.
- **Clock variants are not independent of this reviewer.** The 145, 2,823 and 2,617 µW clock-row values come from my own Step 5.4 audit. Checking the paper against them is a consistency check against accepted evidence, not a fresh independent derivation.
- **No significance or novelty.** No statistical significance or novelty is established, and the manuscript does not claim either.
- **Out-of-scope files.** `writing_reference.*`, the schedule-pilot outputs and the untracked `-.png` in the repository root were not reviewed.

## Audit artifacts

All in `runs/research_dec28/audit/step8_manuscript_external.bL7KPi/`:

- `files.txt`, `before.sha256`, `before.log`, `after.log`, `after2.log` and `git_status_{before,after}.txt`
- `zip/` (the extracted archive), `zip_vs_working.txt`
- `build/`, `tectonic_*.log` and `*_text_diff.txt`
- `png/`
- `regen/` and `regen_*.log`
- `recompute.py`, `recompute.log` and `recompute.json`
- `pytest.log`

The scratch Tectonic environment is at `/tmp/claude-1000/s/421752946694/scratchpad/texenv`. It is disposable and not part of the evidence.

**Final verdict: ACCEPT** for the manuscript revision's evidence fidelity, rebuild and handling of comments 2–18. Comments 1, 19 and 20 remain author actions before submission.

## After review

- The final recheck passed 54/54 (`after_final.log`).
- Compared with `git status` before the review, the only change is this untracked report (`git_status_final.txt`).
- The scratch Tectonic environment and the audit folder are outside tracked files.
