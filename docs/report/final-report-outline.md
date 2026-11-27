# Final report outline (ECE 210, project H02, due December 4, 2026)

Draft outline, November 27, 2026. Every number below comes from a verified
step note or tracked result file (linked). Items marked **[decide]** need
Anoop's choice; **[gap]** marks work that does not exist yet.

Working title: *From differentiable logic gates to an FPGA: a bit-exact flow,
and how much gate-level switching savings survive on the chip*

## 0. Abstract (≈150 words, write last)

Train a small differentiable logic-gate network, discretize it, export it to
Verilog, and verify the RTL bit for bit. Report accuracy, LUTs, flip-flops,
latency and Fmax on an iCE40UP5K. Then test a switching-aware training
penalty and a Gray-counter interface change, and show how much of each
logical saving survives mapping, routing and glitches.

## 1. Introduction and goal (½ page)

- Low-power inference motivation; logic-gate networks need no multipliers.
- The professor's H02 brief: soft vs hard vs RTL, then resources and timing.
- Our extension: estimate and reduce switching during training.
- Contributions, stated with their limits (no energy measurement).

## 2. Background (½ page)

- Petersen et al. 2022: 16 two-input gates, softmax relaxation, GroupSum,
  tau, discretization (paper Sec. 3–4, Table 1).
- Switching proxy: a gate with output-1 probability p toggles at about
  2p(1−p) for independent inputs.
- Related work: hardware-aware DLGN training and differentiable power
  analysis (see PROJECT_CONTEXT). Novelty is not claimed.

## 3. Method: model and hardware flow (1 page)

- Data: digits 8×8, thermometer encoding with 3 thresholds = 192 input bits
  ([1.1](../steps/1.1-prepare-the-digits-data.md)).
- Network: 4 layers × 1,000 gates, tau 10, 60 epochs.
- Golden model `dlgn/hard.py`; exporter writes gates, popcount and argmax with
  lowest-index tie-breaking; registered inputs and outputs.
- Target: iCEBreaker iCE40UP5K-SG48, 12 MHz; Yosys 0.63 + nextpnr 0.11.1.
- UART board interface (8N1, 115,200 baud) ([UART notes](../UART_INTERFACE.md)).
- Figure 1 **[make]**: pipeline diagram train → discretize → export → simulate → synthesize/route.

## 4. Results A: baseline brief (1½ pages) — the required part

### 4.1 Accuracy after discretization
- Soft 93.78%, hard 93.56%, gap 0.22 points; PyTorch and NumPy hard scores agree.
- **Disclose:** this historical baseline used all 1,347 training images and
  looked at test results during development; it is exploratory. Later
  experiments use 1,077 train / 270 validation with test deferred.
- **[decide]** run the deferred test evaluation once for the final selected
  model, or report validation only.

### 4.2 Bit-exact RTL verification
- 450/450 test images: every integer class score and predicted class match
  NumPy, combinational and pipelined; UART board 450/450 over the serial pins.
- Scope: supplied vectors, not formal equivalence.

### 4.3 Resources, latency, Fmax
Table 1 (from PROJECT_CONTEXT, [2.8](../results/step-2.8-results.json),
[2.9](../results/step-2.9-timing.json), [2.10](../results/step-2.10-performance.json)):

| Design | LUT4 | FF | Carry | Packed cells | Fmax (est.) | Latency |
|---|---:|---:|---:|---:|---:|---|
| Core, comb | 2,929 | 268 | 123 | — | — | 2 register stages |
| Core, pipelined | 4,528 | 3,523 | 123 | — | — | 6 stages |
| UART board, head-pipelined | 3,449 | 911 | 167 | 4,160 / 5,280 | 19.39 MHz | 3 stages, II = 1 |
| UART board, full pipeline | — | — | — | 6,575 / 5,280 | does not fit | 7 stages |

- At 12 MHz: output after 166.67 ns, capture at 250 ns; core capacity 12 M
  images/s; UART-limited ≈296 images/s (3.38 ms per request).
- Critical path 51.6 ns (33.9 ns routing).
- Point to make: the original board failed 12 MHz (7.26 MHz) until the score
  register bank and balanced argmax were added.

## 5. Results B: switching measurement (1 page)

- Measurement chain, each step cross-checked: RTL VCD → settled per-gate
  changes = NumPy exactly ([3.7](../steps/3.7-cross-check-numpy-and-rtl-activity.md))
  → mapped cells ([3.8](../steps/3.8-measure-mapped-activity.md)) → routed,
  SDF-timed ([3.9](../steps/3.9-assess-glitch-activity.md)).
- Baseline 0.34976 changes per gate per image pair; surrogate 2p(1−p) 0.3466
  ([3.10](../steps/3.10-report-complementary-switching-metrics.md)).
- Glitches: 1.68 extra transitions per settled change in the routed core.
- Board ranking: UART counters ≈69%, clock 27%, core 0.7% of transitions
  ([4.11 ranking](../results/step-4.11-board-activity-ranking.json)).
- Figure 2 **[make]**: pie or bar of board transitions by block.

## 6. Results C: switching-aware training (1½ pages) — the extension

- Penalty λ·mean(2p(1−p)), p = batch mean; validation-only selection,
  frozen 1-point accuracy rule ([4.10](../steps/4.10-prepare-validation-only-selection.md)).
- Sweep, seed 0: λ = 0.3 gives 17.2% fewer logical changes at 0.74 points
  ([4.4](../steps/4.4-sweep-penalty-strengths.md)).
- Seeds 1–4: 16.7% mean reduction, 1.48-point mean accuracy loss; only 1/4
  within the rule ([4.5](../steps/4.5-repeat-the-selected-penalty-across-seeds.md)).
- On mapped cells: 16% logical → 3.2% mapped core toggles
  ([4.13](../steps/4.13-run-the-screening-probe.md)); layer targeting does not
  help; ≤ ~3.6% within the rule ([4.15](../steps/4.15-test-a-layer-targeted-penalty.md)).
- Figure 3 **[make]**: accuracy vs logical switching across λ and seeds.
- Figure 4 **[make]**: "how much survives" bars: logical 16% → mapped core 3.2% → board ≈0.02% (estimate: 3.2% × the core's 0.7% share; not measured).

## 7. Results D: interface change — Gray counters (½ page)

- Counter register toggles −48%, converter LUT transitions ×11.5, routed board
  +52.8% ([4.11](../steps/4.11-assess-gray-coding.md)).
- Lesson: on this chip counter cost is in next-state logic, not registers.

## 8. Power and energy: what we could and could not measure (½ page)

- No energy or power measurement exists. Transitions are not energy.
- Lattice Radiant 2026.1.1 on the routed design: dynamic power is modelled per
  clock domain (one activity factor × resource counts), linear in activity;
  iCE40UP model status "Preliminary". It cannot resolve per-net savings.
- Vivado (per-net activity, Artix-7) would be a separate device experiment.
- **[decide]** depends on the professor's answer.

## 9. Discussion (½ page)

- Ranking of levers for energy per prediction: idle time (3.38 ms UART vs
  250 ns compute) ≫ glitches ≫ network size ≫ interface counters ≫ penalty.
- Reproducibility: tool builds on two machines give different large-design
  results (3,444 vs 3,449 LUT4; different placement); compare within a machine.

## 10. Limitations and future work (¼ page)

- Toy dataset, one size, one chip; 8-image timed captures; no board run.
- **[gap]** MNIST experiment (7.4), hardware pilot (4.14), board deployment
  (6.x), quantized-NN comparison (stretch option not taken).
- Next: count less (gate the timeout counter), glitch-aware design.

## 11. Reproducibility appendix

- Commands from CLAUDE.md and each step note; repo is public.

## Slides (≈10–12, same order)

1 title · 2 goal/brief · 3 DLGN idea · 4 flow · 5 accuracy + bit-exact ·
6 resources/Fmax/latency · 7 where switching happens · 8 penalty results ·
9 how much survives · 10 Gray counters · 11 power tools · 12 conclusions.

## Questions for Anoop

1. Required format and length? (IEEE two-column, page limit, template?)
2. Run the one-time deferred test evaluation for the final report?
3. Include the Gray-counter section, or keep it for the paper?
4. Is a live board demo expected? (Nothing has been programmed yet.)
