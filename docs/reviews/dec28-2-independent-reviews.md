# Independent reviews — Dec28 Step 2 (penalties, discovery, confirmation)

Three read-only reviews were run by independent Opus sub-agents. Each used its
own scripts and did not import the code under review. None changed repository
files.

Reviews 2 and 3 are recorded here from their full reports. For review 1, only
the summary kept in the step log at the time survives; its complete report was
not saved to the repository.

## Review 1 — Steps 2.1–2.4 implementation and λ=0 equivalence (Dec 23)

**Scope:**
- the code: `dlgn/penalties.py`, `scripts/run_penalty_training.py`,
  `scripts/make_penalty_configs.py`, `scripts/check_penalty_equivalence.py` and
  `tests/test_penalties.py`;
- the frozen sweep plan and configs;
- the two equivalence reports.

**Verdict:** no blocking findings.
- The formulas match plan Sections 2.2–2.4, and so does C's schedule.
- At λ = 0 the loss is the control objective.
- The equivalence evidence justifies reusing the seed-0 baselines as controls.
- The reviewer's own run of the penalty tests: 28 passed.

**Non-blocking, with what happened to each:**
1. A config without `seed` raises KeyError before the type check (cosmetic).
   *Not changed:* editing runner sources during runs would fail them.
2. After the C runs finish, check that their epochs 1–12 equal the baseline's.
   *Done for all 8 C runs:* exact match in order ID, losses, correct counts,
   total and per-layer toggles.
3. Do not edit runner sources while runs are in progress. *Followed.*
4. The queue does not stop on failure. *Each `exit=` line and `status.json` was
   checked.* The queue later broke for a different reason; see the
   [Step 2.5–2.6 walkthrough](../steps/dec28-2.5-2.6-penalty-sweep-and-confirmation.md).
5. A summariser must fill accuracy loss, reduction and within-1-pp. *Done*
   (`summarize_penalty_discovery.py`).
6. Cite the equivalence reports whenever the controls are called matched.
   *Done in the walkthroughs.*

## Review 2 — Step 2.5 discovery summary and selection (Dec 24)

**Checks:**
- **All 24 runs:**
  - status complete, with 60 epochs; test never evaluated; oracle flags true;
  - role, seed, method, λ and control correct;
  - split, init, connectivity and validation order equal to the control,
    together with every epoch's data order;
  - the validation and split files byte-identical to the control's.
- **Independent recomputation:** the reviewer rebuilt all 26 models (24 runs
  and 2 controls) with its own NumPy evaluator. All scores, classes, correct
  counts, total toggles and per-layer toggles matched.
- **Method C:** all 60 epochs follow the schedule, epochs 1–12 equal the
  control, and epoch 13 = λ_max/24.
- **Numbers:** accuracy loss was recomputed with exact fractions; the registry
  and summaries reproduce.

**Verdict:** no blocking findings. The six selections were confirmed.

**Non-blocking, with outcomes:**
- Match checks could pass vacuously when a key is missing on both sides.
  *Fixed:* missing or empty keys and empty order IDs are now rejected.
- Missing tests for control-ID or method mismatch and for registry-cell
  preservation. *Added.*
- The warm-up check covers only epochs 1–12. *The ramp and hold epochs were
  verified independently by the reviewer.*
- The plan says "toggle rate" while the code ranks by total toggles. These are
  equivalent here because the opportunities are identical.

**Research notes:**
- MNIST B passed by only 0.16 pp.
- C was chosen at the top of the grid.
- A labelled λ 1.0 stress test is allowed under the frozen plan. Making 1.0
  selectable is a post-hoc protocol revision that must be frozen before any C
  confirmation.
- Fashion C's +18 images on one seed is not causal evidence.

## Review 3 — Step 2.6 A/B repeated-seed confirmation (Dec 24)

**Checks:**
- **All 16 candidates and 8 controls:**
  - complete, 60 epochs, test locked, oracle flags true;
  - controls are unregularized with λ = 0 in every epoch;
  - each candidate matches its own seed's control in split, init,
    connectivity, validation order, all 60 data-order IDs, input bits and
    wiring.
- **Seeds are distinct:** seeds 0–4 have different init and connectivity hashes
  and different data orders.
- **Independent recomputation:** all 24 models matched exactly. Tied images per
  model: 9–36 (MNIST), 76–113 (Fashion), all resolved to the lowest index.
  (Counts recomputed from `validation_scores.npy` of the 24 seed 1–4 runs.)
- **Statistics:** means, SDs, within-budget counts, labels and registry values
  reproduce.

**Verdict:** no blocking findings.

**Non-blocking, with outcomes:**
- The candidate `run_id` was not checked against its expected name. *Fixed, and
  a test added.*
- If only some of a method's seeds exist, the method is reported as "pending"
  rather than as an error. *Kept, as intended.*
- Mismatch tests assert only that some error is reported. *Kept;* each mutation
  trips its own check.

**Research notes (bounded):**
- **Supported:** MNIST A at λ 0.1 cut logical toggles by about 26% on 4/4 new
  seeds, within 1 pp each time. The other three method/dataset pairs reduced
  toggles consistently but failed the budget on one seed each, so they are
  trade-offs.
- **Not supported:** significance, held-out performance, energy, Method C
  conclusions, or a choice of method that holds across datasets.

## Full-suite debug reviews

| After | Result |
|---|---|
| Steps 2.1–2.4 | 391 passed in 33.02 s |
| Step 2.5 fixes | 402 passed in 22.33 s |
| Step 2.6 fixes | 406 passed in 16.85 s |

No failures needed debugging. The only runtime fault was the queue's `xargs`
limit; it is recorded in the step log and the Step 2.5–2.6 walkthrough.
