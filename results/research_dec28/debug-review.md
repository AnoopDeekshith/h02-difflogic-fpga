# Step 1.1 debug review

## Existing MNIST path

- Expected: a usable train-only benchmark path with the official test locked.
- Actual: environment inspection found no torchvision package, and reading
  `dlgn/data.py:load_mnist` showed it loops over training and official test.
- Reproduction: `.venv/bin/python -c 'import torchvision'` fails; inspect the
  existing loader's `for train in (True, False)`.
- Root cause: optional MNIST dependency absent; historical loader's contract
  includes both partitions. This is unsuitable for the new strict loading rule.
- Fix: isolated IDX loader using verified training-resource digests; leave
  historical trainer/model and results unchanged.
- Verification/prevention: IDX corruption, threshold/order, resource validation,
  and no-test-fetch tests. Successful real-data download/loading remains untested.

## Network acquisition

- Expected: download two verified training gzip files, then execute smoke.
- Actual: direct probes and both registered attempts stop at DNS resolution.
- Reproduction: the two `run_mnist_baseline.py --download` commands in registry;
  curl HEAD checks of S3 and original `yann.lecun.com` training resource.
- Isolation: same DNS error occurs inside sandbox and approved outside retries.
- Diagnosis: host resolution failure is observed; its underlying network or
  policy cause is uncertain. There is no evidence of a training failure.
- Fix status: unresolved; access must be restored or checksum-verified training
  gzip files supplied locally. No data, accuracy or charts were substituted.
- Verification/prevention: blocked status, raw tracebacks, source/environment
  snapshots and blank numerical metrics retained. Fresh run IDs required.

## Independent-review finding: smoke misreported as baseline

- Expected: a completed one-epoch smoke cannot establish a trained baseline.
- Actual: the initial summary used any `MNIST` + `complete` row, so a future
  completed smoke would set `baseline_completed=true`. Current blocked records
  were unaffected; no successful baseline was reported.
- Exact reproduction: create a temporary CSV with `dataset=MNIST`,
  `status=complete`, `epochs=1`, `run_role=smoke`, then run the summary generator.
  The old `bool(completed)` predicate included that row.
- Root cause: summary filtered by dataset/status without experiment role;
  static narrative could also remain stale after later successful runs.
- Fix: explicit validated `run_role` in configs and runner/registry. Summary
  requires role `baseline` and the v1 60-epoch budget, reports smoke separately,
  rejects legacy missing roles or a mislabeled short run as baseline evidence,
  handles old headers safely, and makes missing-baseline text conditional.
- Prevention: regression includes completed smoke, missing-role legacy record,
  and a subsequent explicit baseline; summary flag/text must reflect each state.
- Verification: focused and full-suite results recorded in evidence.json;
  independent verifier rechecks the correction before commit. Historical test
  runs and initial code review remain dated evidence, not final validation.

The full suite is the final debug review for this step. No next numbered step
has started. Real-data quality and convergence remain unknown.
