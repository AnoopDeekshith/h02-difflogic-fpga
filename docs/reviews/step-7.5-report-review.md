# Step 7.5 independent review: final report (December 7, 2026)

Reviewer: an independent proofreading agent with no part in drafting. Scope:
every number and factual claim in `docs/report/h02_final_report.tex` against
`docs/results/*.json`, `docs/steps/*.md` and `docs/PROJECT_CONTEXT.md`;
claim bounds; notation; rubric fit; layout. A pre-edit copy was kept for diffing.

## Factual corrections applied

- Wormald et al.: "vectorless" power and "trained for accuracy only" were not
  supported by the paper; now "Vivado power estimates…; they did not add a
  power term to the training loss" (checked against arXiv 2605.04109).
- Gray counters: "counter flip-flop toggles" → interface flip-flop toggles
  (all in counter bits); LUT outputs (now including converters) ×11.5 (step 4.11).
- Radiant errors: found by "independent review or cross-check", not review alone (step 5.3).
- Total-energy sensitivity direction: with the clock tree, total estimated
  energy falls 2.15%; with routing also removed it rises 1.86%
  (`energy-pair-v1.json`, `total_saving_percent` +2.152 / −1.857; rechecked by the author session).
- Training time 13–18 s; constant gates 80 → 158/168; "499 constant gates"
  scoped to the 450 images; the 7.26 MHz failure credited to timing analysis.

## Overclaims softened

Abstract states 1 of 4 seeds meets the budget and that 2.45% is a vendor
estimate; λ = 0.3 described as not an accepted default and the seed-1 pair as
an accuracy-failed diagnostic; the historical 93.56% marked exploratory;
bit-exact scope limited to the supplied images; 12 M images/s marked
calculated; mapped-net breakdown marked heuristic; an unsourced "well under 1%"
bound replaced by the supported "all logic is 7%".

## Other

Notation clashes fixed (neuron inputs u_g, v_g; sample index j); missing
definitions added (π, b_g, λ, P, T_req, fanout); short motivations for
thermometer encoding, τ = 10, network size and the 1-point budget. Fig. 5
legend moved (no data change).

## Remaining caveats (not blocking)

Interpretive framing ("the hardware dilutes it") and future-work ideas are
judgement, not measurement. The 2.45% rests on one placement per model; glitch
ratio on 8 images and one delay corner; Gray result on 3 placement seeds.
Build: 7 pages, zero overfull boxes, zero errors.
