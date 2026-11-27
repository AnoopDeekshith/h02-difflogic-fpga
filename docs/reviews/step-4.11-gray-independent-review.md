# Step 4.11 (second part) independent review: Gray-coded UART counters

Date: November 26, 2026. Verifier: independent sub-agent, separate context.
Scratch evidence: `runs/step4.11-gray/verifier/` (own recomputation script and
mutants). **Verdict: PASS, no blocking findings.**

| Check | Result |
|---|---|
| Gray RTL: only the three counters change; decode/encode, constants and widths correct (7, 3, 22, 13, 9 bits) | PASS |
| Full suite 342 passed; 5/5 Gray tests; binary export byte-identical between HEAD (`git archive`) and current code | PASS |
| Lockstep compares TX, decoded counters and other state every clock; 6/6 verifier mutants caught (cycles 220–26,292); real 3,000,000-cycle timeout passes | PASS |
| Own recomputation from raw `net-ledger.json`, `counts_timed.txt`, `renamed.json`, `result.json`: 6 captures passed, 8/8 replies, 325,680 samples each, zero late/unknown events, seeds {1,2,3}, seed 1 matches each design's own bitstream | PASS |
| Methodology and claim bounds | PASS with notes |

Recomputed means: board transitions with the clock counted once 4,024,489 →
6,150,483 (+52.83%); without clock +63.03%; interface flip-flops −48.18%;
LUT outputs ×11.53; carry +0.56%; core +0.17% (ranges overlap); packed cells
4,157 → 4,245. The results JSON equals the analysis output and contains no
absolute paths or personal data.

## Non-blocking notes (incorporated in the walkthrough)

- The flip-flop difference is the counters: both designs have 647 flip-flops,
  and the whole −508,386 difference sits in 9 per design whose counts follow
  counter bit weights. Name-only attribution is unreliable here.
- Core RTL is identical but its mapping differs slightly (3,243 vs 3,241 nets,
  settled −0.87%); not a strict control.
- LUT settled changes 144,905 → 1,486,563: mostly real switching, not only
  glitches. Carry settled changes are unchanged; this decode/±1/encode design
  still runs a binary carry chain. The conclusion applies to this
  implementation only.
- 42 unnamed interface nets (carry pass-through, TX-pin and reset flip-flops)
  are grouped identically by both analyses.
- Cross-machine finding confirmed: same Yosys git sha gives 3,449 (clang) vs
  3,444 (g++) LUT4; nextpnr diverges at analytic-placer iteration 1.
- Bounds: unweighted transitions, no energy; single delay corner; Icarus
  inertial delays; 8 images; Linux only; no timeout events in the captures.

## Research relevance

Gray-coded storage halves the counter register toggles, but this
implementation adds about 2.1 M LUT transitions, so logical board switching
rises about 53%. It is a negative result for this implementation and does not
show energy, other counter designs or any effect on the trained network.
