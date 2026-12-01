# Agent reference: ECE 210 course wrap-up (target December 2, 2026)

Written November 30, 2026. Presentation: **6 minutes**, final submission and
presentation **December 4, 2026**; Anoop wants everything finished by **Dec 2**.
Co-author on the Oct 30 proposal: Lakshmi Prasad Seetharamu.
Proposal: [`docs/H02_proposal_preview.pdf`](../H02_proposal_preview.pdf).
Paper work is parked in [mcsoc-2027-paper-plan.md](mcsoc-2027-paper-plan.md).
Read CLAUDE.md, AGENTS.md and docs/PROJECT_CONTEXT.md first; their rules apply
(independent verifier per step, walkthrough, results JSON, focused commits,
no AI attribution, never relax constraints, transitions ≠ energy).

## Proposal promises: status on Nov 30

| Promise | Status |
|---|---|
| Aim 1: soft / hard / RTL agree, bit-exact | done (450/450) |
| Aim 2: accuracy, LUTs, FFs, latency, Fmax, throughput | done; pipelined board does not fit |
| Aim 3: regularizer + λ sweep | done (switching, not energy) |
| Predicted vs measured activity; zero-delay vs timed (glitches) | done (3.10, 3.9) |
| Code release | done (public repo) |
| **Static vs dynamic power, energy per inference** | **to do (B)** |
| **Per-sample penalty ablation** | **to do (A)** |
| **Accuracy vs energy/switching trade-off plot** | **to do (C)** |
| **Live toy demo on the iCEBreaker** | **to do (D)**; Anoop has the board |
| MNIST 2–3 sizes, Vivado SAIF, fanout-weighted training | future work (say so) |
| Full literature search | paper plan |

## Work items, in order

### A. Per-sample ablation (checklist 4.9) — start first, runs in background
- Matched to step 4.5: digits, 4×1,000, tau 10, 60 epochs, bs 100, lr 0.01,
  split seed 0, `--defer-test`, the step 4.5 selection policy, λ = 0.3,
  `--act-mode sample`, model seeds 1–4.
- Linux uses Python 3.12 (Mac 3.13). First retrain seed-1 batch λ = 0.3 here
  and compare `model.json` with the Mac run. If not byte-identical, train
  control, batch and sample on Linux for all four seeds so the comparison is
  matched on one machine; report the cross-machine difference.
- Report validation hard accuracy and settled logical switching (changes /
  1,076,000) per seed versus control and batch-mean. Expectation from the
  proposal: per-sample pushes outputs to 0/1 (discreteness), not switching.

### B. Static/dynamic power and energy per inference (5.x, partial)
- Tool: Lattice Radiant 2026.1.1 (`~/lscc/radiant/2026.1.1`), iCE40UP5K-SG48I,
  12 MHz. Batch `radiantc` works; load the routed `.udb` in the **standalone**
  `powercal` GUI (launch with `LD_PRELOAD=/usr/lib64/libstdc++.so.6`), save the
  `.pcf`, then script `pwc_set_freq 12`, `pwc_set_af <measured>`,
  `pwc_calculate`, `pwc_gen_csvreport`.
- Design: the delivered head-only UART board (historical model,
  `runs/digits_w1000/uart_comb_head` sources) built with Radiant LSE and the
  step 2.7 pins/12 MHz clock. Record Radiant's own LUT/FF/Fmax.
- Activity: Radiant uses one AF per clock domain. Use the measured average
  toggle rate of the routed board from step 3.9 / 4.11 (state the formula and
  that it comes from the Yosys/nextpnr netlist, not Radiant's). Also report
  AF sensitivity (e.g. measured, 2×).
- Energy per prediction = power × 3.377375 ms (UART request/reply, step 2.10);
  give total and dynamic-only. Give the bound: the network is ~0.7% of board
  transitions, so a ~3% core switching reduction moves board energy by far
  less than 1%. Label everything a vendor per-domain estimate; power model
  status "Preliminary".

### C. Plots (4.8)
- Accuracy vs logical switching (λ sweep seed 0; seeds 1–4 control vs λ 0.3;
  ablation points). "How much survives": logical 16% → mapped core 3.2% →
  board estimate. Board switching breakdown. Gray counters bars.
- Save PNG/PDF under `docs/figures/`; script under `scripts/`.

### D. iCEBreaker demo (6.1–6.5)
- 6.1: `lsusb` should show FTDI 0403:6010; serial is the second interface
  (usually `/dev/ttyUSB1`); user needs `dialout` group and a udev rule (or
  sudo) for `iceprog`. Anoop runs any sudo step.
- 6.4: program the validated head-only board bitstream (step 2.8
  `runs/digits_w1000/uart_comb_head/implementation.UVAx2g/routed_uart.asc` →
  `icepack` → `iceprog`). Record its hash.
- 6.2: host client `scripts/board_client.py` (pyserial, 115200 8N1): request
  `A5 5A` + 24 image bytes (lowest bits first), reply `5A A5`, class, 10 scores.
- 6.5: send all 450 saved images; require every class **and score** to match
  NumPy (`exp_scores.hex` / `exp_class.hex`); record wall-clock throughput
  (host + USB included; not the core's throughput).
- Programming the board is an outward action: confirm with Anoop first.

### E. Presentation (6 minutes, 6 slides)
1. Title (proposal title, both names) + question. 2. Flow (proposal Fig. 1
   with done/not-done marks). 3. Baseline: accuracy, bit-exact, hardware table,
   **board demo result**. 4. Regularizer: −16.7% switching, accuracy cost,
   ablation. 5. On the chip: 16% → 3.2%, core 0.7% of board, glitches, Gray
   +52.8%, Radiant energy bound. 6. Takeaways, limits, next (paper Dec 31).
- Speaker notes with exact numbers; downloadable PPTX/PDF.
- Confirm with Anoop whether a written report is also due Dec 4 (outline:
  `docs/report/final-report-outline.md`).

### F. Close-out
- Checklist and PROJECT_CONTEXT updates; full test suite; independent
  verification of A, B, D; commit; ask Anoop before pushing.
