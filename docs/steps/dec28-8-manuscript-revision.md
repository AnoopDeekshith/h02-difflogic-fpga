# Dec28 Step 8 — Revising the manuscript after review

**Working draft for Anoop and the independent verifier.** The numbered comments refer to the [four-page annotated review](../reviews/DLGN_Manuscript_Review.pdf). The [revised paper](../manuscript/paper.pdf), [supplement](../manuscript/supplement.pdf) and [review archive](../manuscript/overleaf.zip) reproduce the saved experiments. The author rewrite and submission decisions remain open.

| Comments | Change or remaining action |
|---|---|
| 1 | Byline is provisional. Anoop and Lakshmi Prasad Seetharamu should identify contributions from the class project retained here and agree with all contributors on authorship or acknowledgment. |
| 2–5 | The abstract leads with the paired test results. The introduction specifies the XOR inputs, the primary cross-task question and the secondary MNIST question. Related work identifies the fixed-wiring, post-discretization comparison. |
| 6–8 | The methods distinguish two costs and three training settings. The discussion uses the saved equal-peak seed-0 comparison. Fixed 0.1825 was outside the grid. A matched cumulative-coefficient experiment remains optional. The local control and published 48,000-gate baseline are identified separately. |
| 9–11 | Table I includes Digits, with coefficients in the selection results. The caption defines the seed count. Figure 1 names the methods and explains zero loss and the threshold. Only seed-0 winners advanced to confirmation. |
| 12–13 | From integer test counts, fixed versus gradual batch mean on MNIST saved 2,378.84 additional transitions per pair at 36.75 extra errors per 10,000 images. From the validation layer records, the mean net increases in silent and truth-table-constant gates are 6,444 and 1,678.5. Rounding each endpoint first gives the review's 1,678. Roughly 74% of the net increase came from nonconstant functions. |
| 14–15 | A separate Digits Methods paragraph defines the pair, order, clock, nets and counting window. Results distinguish RTL, zero-delay mapped totals and net population. The power discussion and supplement explain the zero-tap check, omit reset-biased totals and report the change of sign in logic power. |
| 16–18 | Figure 2 has space for both titles and a legend below the axes. The conclusion names the settings and the energy limit. The archive includes the two PDFs and three CSVs. Table I and the main text carry the common-method decision. |
| 19–20 | The AI disclosure describes the working copy. Anoop should explain the figures and rewrite the argument independently, then update the disclosure for the final text, code, tables and figures. Review citations, including DiffPower Eqs. 1–2, with Jason and agree on the author list, submission track and supplement. A local archive check establishes package contents. External reviewer access still needs confirmation when it is shared. |

## Author's starting questions

1. Using Table I, why did the gradual setting qualify across tasks even though the fixed setting saved more transitions on MNIST?
2. Using Table II, what would choosing fixed batch mean cost on 10,000 MNIST images, compared with gradual batch mean?
3. Why did a 3.66% decrease at the learned gates become 1.13% after mapping, and what can one placement establish about energy? Use the numbers of nets and transitions per net to describe what was observed.

## Developer checks and limitations

Run the [rebuild commands](../manuscript/EVIDENCE.md#rebuild) from the repository checkout. In an extracted archive, the two LaTeX sources compile directly using the included figures. The Python generators additionally require the saved project records. The generator checked the frozen choices, 36 discovery points, 36 validation pairs and the three groups of official-test comparisons. The developer checked all 12 ZIP members byte-for-byte against the working files.

**Layout debug.** Expected four pages. The first revised Tectonic build produced five, with references 6–12 on page five despite free space in the preceding column. To reproduce, insert `\IEEEtriggeratref{6}` immediately before the bibliography and build the revised source with `tectonic paper.tex`. The old forced column break had moved into the final column after the text changed. Removing it restored four pages with the same margins and font size. Inspect the rasterized pages after future caption, legend or byline changes. Both dataset titles and all method labels were visible on the compiled figures. The supplement is two pages.

**Regression check.** From the project root, `SIM=iverilog OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -m pytest tests -q` passed 548 tests. This revision reused saved records. The NumPy/RTL score and class checks apply to the ordered Digits vectors. The activity counts are proxies. The vendor estimate has unresolved logic-power direction, there is no electrical energy comparison, and priority is unverified.

For the bounded independent check, use the [shared handoff](../AGENT_HANDOFF.md). The human decisions and the independent review are pending.
