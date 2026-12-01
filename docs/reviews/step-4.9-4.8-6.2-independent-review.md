# Independent review: step 4.9 ablation, step 4.8 figures, step 6.2 host client

Date: December 1, 2026. Verifier: independent sub-agent, separate context.
Scratch evidence: `runs/verifier-dec1/`. **Verdict: PASS, no blocking findings.**

| Item | Result |
|---|---|
| 4.9: settings matched across all 13 runs (args, split/data identities, policy hash, epoch 60, test not evaluated) | PASS |
| 4.9: Linux retrain of seed-1 batch-mean reproduces the Mac discretized `model.json`, validation scores/classes byte for byte; `checkpoint.pt` differs slightly (max weight diff 7.7e-3) | PASS (wording corrected) |
| 4.9: own recomputation of accuracy and settled switching for all 12 models (separate truth-table evaluator) | PASS; batch-mean −16.715% (1/4 within 1 pt), per-sample −6.757% (2/4) |
| 4.9: per-sample penalty code computes mean over batch of 2a(1−a) per gate (`dlgn/model.py`) | PASS |
| 4.8: all four figures regenerate bit-identically from `docs/results/*.json`; every value traced | PASS with labelling fixes |
| 6.2: `board_client.py` request bytes equal the testbench bytes for all 450 images; fresh NumPy equals exported references incl. 6 ties | PASS with robustness fixes |

## Fixes applied after review

- Ablation JSON limits now state the cross-machine provenance (Mac vs Linux,
  Python versions, source versions), that only the discretized model is
  byte-identical, that per-sample was not swept, and that neither mode meets the
  all-seeds accuracy rule. The script now checks policy hash and layer weights.
- Figures: board breakdown counts the clock once (clock 15.7%, counter logic +
  carry 54.3%, counter registers 25.1%, other 4.1%, core 0.79%); survival
  chart's board bar is hatched as an estimate with a footnote on the different
  setups and the clock-once share (0.025%), M2 note (2.37% excluding input
  register difference) and the accuracy-failed status of λ = 0.3 seed 1; Gray
  chart says "interface flip-flops (mostly counters)" and +0.6%; accuracy chart
  title no longer claims a uniform cost.
- Host client: waits 0.5 s (longer than the 250 ms receive timeout) before
  flushing; a short or malformed reply now writes `status=failed` evidence;
  checks input width, records the bitstream hash and leftover bytes.

## Research relevance

At equal λ the per-sample term collapses to about 0.05 while the batch term
stays near 0.30, consistent with per-sample mainly enforcing discreteness. Batch-mean targets logical
switching more strongly at λ = 0.3, but neither mode passes the all-seeds
accuracy rule, and a per-sample sweep could change its trade-off.
