# Current limitations and evidence boundaries

## Step 1.1 status

The genuine one-epoch smoke pilot `mnist-s0-realpilot01` completed and passed
independent review. It scored 89.24% soft and 88.52% hard on validation,
matched all 10,000 hard score rows and classes to an independent NumPy oracle,
and recorded 128,532,134 logical toggles over 479,952,000 opportunities
(0.2678020594 per gate per adjacent pair) in 33.9586 seconds per epoch. The
activity count is a zero-delay logical proxy only. The fixed 60-epoch protocol
is frozen and a fresh baseline run is ongoing; no accepted final baseline
result exists yet. The official test set remains locked.

Both initial acquisition attempts (`mnist-s0-download-attempt01` and
`mnist-s0-download-attempt02`) ended at DNS resolution before data was loaded.
Their null fields are not zero measurements; the underlying cause of those
initial failures remains uncertain. Later, the user's terminal showed an SSL
issuer error consistent with a missing default CA bundle. After the supplied
certificate installer, the user's download succeeded and the files passed
expected checksum verification. These are separate events; the later download
does not establish the cause of the initial DNS failures.

## What current checks establish

The independent pilot review confirmed the saved validation order, exact
integer scores and predicted classes, lowest-index tie handling (including 35
ties), and per-layer adjacent-image toggle totals. It also checked checkpoint,
manifest and source hashes. The final 60-epoch run still needs independent
review before Step 1.1 is complete. Earlier synthetic checks and their test
results remain historical evidence; they do not substitute for pilot or
baseline results.

The pilot took 33.9586 seconds for one epoch on CPU; this is not a guarantee of
full-run duration. The runner has not been tested on MPS. The full baseline
has no accepted final result yet.

## Benchmark comparison limits

The frozen local model is 6×8,000 gates with τ=10, but preprocessing and
evaluation differ from the cited upstream reference. Upstream uses grayscale
`ToTensor` for training and `round()` at evaluation; the local protocol uses
binary uint8 ≥128 inputs and a held-out validation split from official training
data. Published accuracy is context, not a directly matched result.

## Research claims

- **Tested correctness:** exact NumPy/PyTorch hard score and class agreement on the pilot's 10,000 validation samples; this does not establish RTL equivalence.
- **Measurement proxy:** pilot logical toggles are zero-delay counts tied to the saved validation order.
- **Power and energy:** no new mapped, post-route, electrical, power or energy evidence exists.
- **Novelty:** whether switching-aware DLGN training is novel remains unverified and outside this step's evidence.

Keep the official test data sealed. Review the completed baseline and its full
provenance before marking Step 1.1 verified or advancing to Step 1.2.
