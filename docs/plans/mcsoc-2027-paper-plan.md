# Agent reference: MCSoC 2027 characterization paper (set aside until after Dec 2)

Written November 30, 2026. Status: **parked**. Start only after the course
wrap-up in [course-wrapup-plan.md](course-wrapup-plan.md) is done (target Dec 2).
Read CLAUDE.md, AGENTS.md and docs/PROJECT_CONTEXT.md first; their rules apply.

## Venue (verified Nov 28 on mcsoc-forum.org/2027)

- IEEE MCSoC 2027, Tokyo, May 2027, hybrid. **Full paper deadline December 31,
  2026 (extended from Nov 30).** Notification Jan 31, 2027; camera-ready Feb 10.
- Regular paper 8 pages (+2 at USD 50 each); short paper 4 pages. IEEE
  double-column template, PDF via EDAS, single-blind, at least 3 reviewers.
- Relevant tracks: 7 (design automation and low-power techniques), 10 (AI
  hardware acceleration at the edge), 12 (ML for energy-efficient systems).
- IEEE policy: AI-generated text must be disclosed in the Acknowledgments.
  Anoop decides how (the repo rule against AI attribution covers commits only).
- Fallbacks (2027 calls not yet posted; dates guessed from 2026): FCCM (~Jan),
  ISLPED (~Mar), FPL (~late Mar).

## Open decisions for Anoop (do not decide for him)

1. Authorship: the Oct 30 proposal lists Anoop and Lakshmi Prasad Seetharamu;
   professor involvement to be agreed.
2. Which machine runs step 4.14 (Mac: faster, can require exact 4.13
   reproduction, only ~5.5 GB free disk; Linux: slower, N = 32 timed images).
3. Whether a device power estimate is required (professor not yet replied).
4. AI-use disclosure wording.

## Paper claim (characterization, not an energy-saving claim)

How much of a gate-level switching reduction learned by a differentiable
logic-gate network survives mapping, routing and glitches on a real FPGA,
measured with a bit-exact, predeclared, independently reproduced method.
Never claim energy savings without energy evidence. Transitions are not energy.

## Evidence already verified (cite the step notes)

| Finding | Source |
|---|---|
| Soft 93.78% → hard 93.56%; RTL 450/450 bit-exact (historical exploratory baseline) | steps 1.x–2.x |
| NumPy = RTL settled activity exactly; 2p(1−p) predicts within 1% | 3.7, 3.10 |
| Glitches: 1.68 extra transitions per settled change (routed core) | 3.9 |
| λ = 0.3: −16.7% logical switching, 1/4 seeds within 1-point accuracy | 4.4, 4.5 |
| Only ~3.2% survives zero-delay mapping (seed 1); ≤ ~3.6% across 28 models | 4.13, 4.15 |
| Board: UART counters ~69%, clock 27%, core 0.7% of transitions | 4.11 ranking |
| Gray counters: registers −48%, board +52.8% | 4.11 Gray |
| Radiant iCE40UP power model: one activity factor per clock domain | PROJECT_CONTEXT Nov 21 |
| Cross-machine: same tool sources give different large-design synthesis/placement | 4.11 Gray |

## Experiments still needed, in order

1. **Step 3.11 (minimal):** extend `scripts/capture_timed_activity.py` with
   `--model-run` and an input file (`x_validation_bits.npy`); never load test
   data; check fresh NumPy against the run's `validation_scores.npy` /
   `validation_classes.npy`; add the v3 routed window (rising edge before the
   first start bit, last reply stop bit + one clock); a counter-free 270-image
   zero-delay functional testbench per routed netlist (show it can fail);
   `validate_route`-equivalent checks and `.asc` hashes for every placement
   seed; routed M2 fanout from routed-netlist cell input pins. Record the VCD
   parser consolidation as an explicit deferral (routed counts are in-sim).
2. **Step 4.14 run plan:** write and commit a plan fixing machine, tool hashes,
   t_image measurement, N, window, gate and metrics; independent pre-run
   review; then run 10 models × placement seeds 1–3 under
   `docs/experiments/hardware-switching-stop-rule-v3.json` (STOP / PROCEED /
   INCONCLUSIVE). Measure t_image on the seed-1 control, placement 1, before
   any λ = 0.3 timed result exists.
3. **Steps 4.6–4.8:** bit-exact verification and hardware cost for every
   pilot model; plots: accuracy vs switching; "how much survives" (logical →
   mapped → routed timed core → board).
4. Optional if time: small MNIST model (7.4); Radiant per-domain estimate as a
   labelled vendor view; Vivado per-net SAIF (separate device experiment).

Every completed step: independent verifier, walkthrough in docs/steps,
results JSON, checklist/context update, focused commit (no AI attribution).

## Paper outline (8 pages)

1. Introduction: low-power DLGN inference; question; contributions with limits.
2. Background and related work (DLGN, hardware DLGN, activity estimation,
   Silicon Aware NN, DiffPower; full literature search still owed).
3. Method: flow, bit-exact gate, validation-only selection, frozen stop rule.
4. Measurement chain: RTL → mapped → routed SDF-timed; window and metrics.
5. Results: regularizer trade-off; survival through mapping/routing;
   where the board switches; Gray counters; vendor estimator limits.
6. Discussion: levers ranked (idle time, glitches, size, interface, penalty);
   reproducibility across tool builds.
7. Limitations; conclusion.

## Timeline

Dec 3–10: 3.11 + 4.14 plan, review, compute. Dec 10–18: draft. ~Dec 20: to
professor (step 7.6). Dec 31: submit via EDAS.
