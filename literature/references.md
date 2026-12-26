# Step 3.1 primary-source reference register

**SOURCE EVIDENCE independently VERIFIED, no blockers.**
[External review](../docs/reviews/dec28-3.1-literature-external-review.md) accepts
all ten primary papers;507 tests /21.62 s and1,232 before/after snapshot hashes.
Whole Step3.1 remains partial; all ten Anoop-authored notes are still open.
Whole Step3.1 remains incomplete until
[Anoop's own difference notes](anoop_difference_notes.md) are written and recorded.
These are agent-prepared evidence notes, not manuscript prose or Anoop-authored text.

The [comparison matrix](comparison.csv) records architecture, dataset, protocol,
objective, baseline, accuracy/result, physical quantity, implementation scope,
limitations and source locators for ten inspected primary papers.
[Source manifest](source_manifest.json) pins each arXiv version and access limits.
All numerical results are the papers' reports, not local reproductions.
Access cutoff: December25,2026 Pacific; targeted review, not exhaustive search.

| ID | Verified citation / source | Exact inspected version and locator |
|---|---|---|
| petersen2022 | Felix Petersen, Christian Borgelt, Hilde Kuehne, Oliver Deussen. **Deep Differentiable Logic Gate Networks.** NeurIPS2022. [Primary](https://arxiv.org/html/2210.08277v1) · [DOI](https://doi.org/10.48550/arXiv.2210.08277) | v1; Sec3–4, Sec6.3/Table4, AppendixA.1/Table6, Table8 |
| petersen2024 | Felix Petersen, Hilde Kuehne, Christian Borgelt, Julian Welzel, Stefano Ermon. **Convolutional Differentiable Logic Gate Networks.** NeurIPS2024. [Primary](https://arxiv.org/html/2411.04732v1) · [Proceedings](https://papers.neurips.cc/paper_files/paper/2024/hash/db988b089d8d97d0f159c15ed0be6a71-Abstract-Conference.html) · [DOI](https://doi.org/10.48550/arXiv.2411.04732) | v1; Sec3, Sec5.1/Tables1–2; Sec5.2/Table3, AppendixA.2 |
| nguyen2026 | Binh Nguyen, Colleen Josephson, Mircea Teodorescu, Gert Cauwenberghs, Jason Eshraghian. **Neuromorphic Energy-Aware Learning for Adaptive Deep Brain Stimulation.** arXiv preprint2026. [Primary](https://arxiv.org/html/2606.28600v1) · [DOI](https://doi.org/10.48550/arXiv.2606.28600) | v1; Eqs6–8, Sec2.7.3–2.7.4, Sec3.2/Fig4, Sec3.4/Fig6 |
| fieldhouse2026 | Sebastian Fieldhouse, Kea-Tiong Tang. **Silicon Aware Neural Networks.** arXiv preprint2026. [Primary PDF](https://arxiv.org/pdf/2604.19334v1) · [Metadata](https://arxiv.org/abs/2604.19334v1) · [DOI](https://doi.org/10.48550/arXiv.2604.19334) | v1; SecIII.A/Eqs2–4; TablesII–III; SecIV.C; Conclusion |
| jacobson2026 | Isaac Jacobson, Zheng Zhao, Rashmi Mehrotra, Guanglei Zhou, Vineet Rashingkar, Yiran Chen. **DiffPower: GPU-Accelerated Differentiable Switching Power Analysis and Optimization.** arXiv preprint2026. [Primary](https://arxiv.org/html/2608.03778v1) · [DOI](https://doi.org/10.48550/arXiv.2608.03778) | v1; SecII/Eqs1–2; SecV.A–B; SecV.D/Fig3 |
| wormald2026 | Stephen Wormald, Gilon Kravatsky, Damon Woodard, Domenic Forte. **Resource Utilization of Differentiable Logic Gate Networks Deployed on FPGAs.** arXiv preprint2026. [Primary](https://arxiv.org/html/2605.04109v1) · [DOI](https://doi.org/10.48550/arXiv.2605.04109) | v1; SecII/TableI; SecIII.B–D/TableIII; SecIII.F; Conclusion |
| eliezer2022 | Nurit Spingarn Eliezer, Ron Banner, Elad Hoffer, Hilla Ben-Yaakov, Tomer Michaeli. **Energy awareness in low precision neural networks.** Inspected arXiv2022 version; later venue not verified. [Primary](https://arxiv.org/html/2202.02783v1) · [DOI](https://doi.org/10.48550/arXiv.2202.02783) | v1; Sec3/Table1; Sec5/Eq13; Sec6/Table2; AppendixA.1/A.8 |
| wang2019 | Erwei Wang, James J. Davis, Peter Y. K. Cheung, George A. Constantinides. **LUTNet: Rethinking Inference in FPGA Soft Logic.** FCCM2019. [Primary](https://arxiv.org/html/1904.00938v1) · [Publisher](https://ieeexplore.ieee.org/abstract/document/8735521) · [arXiv DOI](https://doi.org/10.48550/arXiv.1904.00938) · [Publisher DOI](https://doi.org/10.1109/FCCM.2019.00014) | v1; SecV.A–E, Figs7–8; SecVI |
| umuroglu2020 | Yaman Umuroglu, Yash Akhauri, Nicholas J. Fraser, Michaela Blott. **LogicNets: Co-Designed Neural Networks and Circuits for Extreme-Throughput Applications.** FPL2020; inspected arXivv1. [Primary](https://arxiv.org/html/2004.03021v1) · [Author repository citation](https://github.com/Xilinx/logicnets) · [DOI](https://doi.org/10.48550/arXiv.2004.03021) | v1; SecIII–IV; SecV/TableI |
| mommen2026 | Wout Mommen, Lars Keuninckx, Matthias Hartmann, Werner Van Leekwijck, Piet Wambacq. **Fully Trainable Deep Differentiable Logic Gate Networks and Lookup Table Networks.** arXiv2026; HTML journal label alone does not establish publication. [Primary](https://arxiv.org/html/2607.09399v1) · [DOI](https://doi.org/10.48550/arXiv.2607.09399) | v1; Sec4.1.2–4.1.3; Sec4.2 headline-method caveat; Tables1–2; Sec6 |

## Interpretation rules

Read each row's metric and measurement type before comparing numbers. Gate count,
unweighted logical transitions, capacitance-weighted activity, vendor power,
post-layout estimates and monitored system energy are different quantities.
Different devices, clocks, input orders, throughput, scopes and selection rules
prevent direct ratios between literature results and this project's controls.

The exact supervisor-linked reference is resolved as `nguyen2026`; the link was
confirmed through connected correspondence and then checked against the public
paper. Private email text, headers, attachments and personal identifiers are not
copied into tracked artifacts. This does not authorize contacting anyone.

`fieldhouse2026` has a source-text conflict between TableIII and SecIV.C.
The matrix retains both values and refuses a combined normalized benchmark.
The developer PDF download failed; the reviewer subsequently archived all ten
v1 PDFs/abstract pages with hashes and visually confirmed this conflict.
`source_manifest.json` now points to that ignored local archive and its audit.
The earlier DNS cause remains unknown. No preferred figure or energy rank is
inferred. Additional source-table inconsistencies are recorded in the manifest.

Use the [claim ledger](claim_boundaries.md) to distinguish established prior art
from the narrower local research question. Screened-only leads and search/access
limits remain in [search log](search_log.md). No claim of first, unique, best,
state-of-the-art, patentability, or demonstrated local energy savings is supported.
