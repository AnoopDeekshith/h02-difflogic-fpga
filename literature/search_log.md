# Step 3.1 search and source-access record

Scope: targeted primary-source review through December25,2026 Pacific.
Research plan: original/convolutional DLGN, switching/energy-aware objectives,
FPGA/LUT mapping, exact Nguyen/Eshraghian reference. No experimental reproduction.

## Searches executed

- `"Binh" "Nguyen" "Eshraghian" energy`
- `"Binh Nguyen" "Jason Eshraghian" "energy-aware"`
- `"Convolutional Differentiable Logic Gate Networks" paper`
- `"Silicon Aware Neural Networks" "DiffPower"`
- `LUTNet Rethinking Inference FPGA Soft Logic arxiv 2019`
- `LogicNets Co-Designed Neural Networks Circuits Extreme-Throughput Applications arxiv`
- `"Fully Trainable Deep Differentiable Logic Gate Networks" 2607.09399`
- `"differentiable logic gate" "switching" training power before:2026-12-26`
- `"logic gate networks" "activity" "penalty" before:2026-12-26`
- `"switching-aware" "learning" neural networks before:2026-12-26`
- `"logic gate networks" "energy" "loss" before:2026-12-26`

Connected instructor correspondence resolved the intended public arXiv link.
Only the public paper citation is tracked; no private message content is copied.
Web results were screened for primary arXiv/proceedings/author sources.
Secondary summaries were discovery leads, not quantitative evidence.

## Screened leads outside the ten-paper quantitative matrix

- [Confidence-Guided Candidate Elimination and Cross-Stage Dense Routing for Convolutional Differentiable Logic Networks](https://arxiv.org/abs/2612.20729):
  primary abstract/metadata screened; not full-paper reviewed. No numerical
  result imported. Prevents treating the2024 convolution paper as exhaustive.
- [BitPlanarNet: Learning-to-Layout Planar Gate Networks for Emerging Devices](https://www.cda.cit.tum.de/files/eda/2026_bitplanarnet.pdf):
  primary search snippet screened; physical-layout prior-work lead, not a
  verified energy comparator in this bounded review.
- [Mind the Gap: Removing the Discretization Gap in Differentiable Logic Gate Networks](https://openreview.net/pdf/eea57b95fe3d4019496aea61074d0a5bf157b35b.pdf):
  primary snippet screened; discretization-training lead, no energy claim imported.
- Search results included patent and informal overview pages. These are excluded
  from the scientific quantitative matrix. No legal novelty/patentability
  conclusion or comprehensive forward/backward citation search was performed.

## Source-access debug record

Expected: read the local original paper named in `CLAUDE.md`, and archive the
Silicon Aware PDF for visual inspection of its conflicting table/text values.
Actual: `docs/papers/petersen2022_difflogic.pdf` is absent in this checkout.
The versioned public original-paper HTML was read instead.

Exact attempted PDF download (inside sandbox, then approved outside sandbox):

```sh
curl --fail --location --connect-timeout 15 --max-time 60 --output runs/research_dec28/literature/sources/fieldhouse2026v1.pdf https://arxiv.org/pdf/2604.19334v1
```

Both attempts exited6: `curl: (6) Could not resolve host: arxiv.org`.
Root cause established only at the DNS-resolution failure; the underlying
network/resolver cause is uncertain, including why it persisted outside the
sandbox. No failed attempt is reported as a successful source archive.

The web tool accessed the primary PDF's text. The versioned Silicon Aware HTML
endpoint was inaccessible. Screenshot calls returned a citation but no image
payload accessible for inspection. No local binary, visual confirmation or
source-byte SHA256 is claimed. The table/text disagreement is preserved as an
unresolved source issue rather than repaired by inference. The reviewer should
reopen the primary PDF visually; the matrix excludes it from a single ranked
energy comparison. No numerical experiment/configuration was changed.

Prevention: distinguish primary-text inspection, visual inspection, binary
archival and independent reproduction in the source manifest; do not infer one
from another. Raw source downloading can be repeated when network access works.
This access limitation does not establish that a paper or its values are wrong.

## Independent review and closure update

The second-shell reviewer downloaded all ten v1 PDFs/abstract pages and
archived them under `runs/research_dec28/audit/literature_external_sources/`.
Hashes are recorded in `literature_external_source_audit.json`; the developer
rechecked every archived byte hash before recording acceptance. This does not
explain the developer's earlier DNS failure. Reviewer visually confirmed the
Silicon Aware conflict; the intended figure remains unresolved. OpenReview
returned403 to the reviewer, so that screened lead remains unconfirmed.
Petersen2024 result locator corrected to Sec5.1/Tables1–2 and Sec5.2/Table3.
No numerical result, experimental source/config or human note was changed.
