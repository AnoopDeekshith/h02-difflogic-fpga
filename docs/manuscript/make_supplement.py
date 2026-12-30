"""Generate two pages of printable selection and evaluation evidence."""
from pathlib import Path
import csv
from statistics import mean
from collections import defaultdict

HERE = Path(__file__).resolve().parent

def read(name):
    with (HERE / name).open(newline="") as f:
        return list(csv.DictReader(f))

def table(head, rows, cols):
    return (r"\begin{center}\small\setlength{\tabcolsep}{4pt}\begin{tabular}{" + cols +
            "}\n" + r"\toprule" + "\n" + head + r"\\" + "\n" + r"\midrule" + "\n" +
            "\n".join(" & ".join(row) + r"\\" for row in rows) + "\n" +
            r"\bottomrule\end{tabular}\end{center}" + "\n")

grid, selection, pairs = map(read, ("discovery_grid.csv","selection_pairs.csv","paired_results.csv"))
assert len(grid)==len(selection)==len(pairs)==36
assert sum(x["dataset"]=="digits" for x in selection)==12
assert sum(x["partition"]=="test" for x in pairs)==12
labels = {"mnist":"MNIST", "fashion":"Fashion-MNIST","digits":"Digits"}
groups = defaultdict(list)
for r in selection:
    groups[r["dataset"], r["method"]].append(r)
grows = []
for (d,m),g in groups.items():
    assert len(g)==4
    fail = [r["seed"] for r in g if r["pass_both"]!="True"]
    grows.append([labels[d],m,g[0]["coefficient"],f'{mean(float(r["loss_pp"]) for r in g):.4f}',
                  f'{mean(float(r["reduction_pct"]) for r in g):.3f}',
                  str(4-len(fail))+"/4", ", ".join(fail) or "--"])
drows = []
for r in selection:
    if r["dataset"]!="digits":
        continue
    drows.append([r["method"],r["seed"],r["control_correct"],r["candidate_correct"],
                  f'{int(r["control_transitions"]):,}', f'{int(r["candidate_transitions"]):,}',
                  f'{float(r["loss_pp"]):.3f}',f'{float(r["reduction_pct"]):.3f}',
                  "Yes" if r["pass_both"]=="True" else "No"])
trows = []
for r in pairs:
    if r["partition"]!="test":
        continue
    trows.append([labels[r["dataset"]],r["method"],r["seed"],r["control_correct"],r["candidate_correct"],
                  f'{int(r["control_transitions"]):,}',f'{int(r["candidate_transitions"]):,}',
                  f'{float(r["loss_pp"]):.2f}',f'{float(r["reduction_pct"]):.3f}'])
s = r"""\documentclass[10pt,letterpaper]{article}
\usepackage[margin=0.76in]{geometry}
\usepackage[T1]{fontenc}
\usepackage{newtxtext,booktabs}
\usepackage[hidelinks]{hyperref}
\setlength{\parindent}{0pt}
\setlength{\parskip}{4pt}
\begin{document}
{\Large\bfseries Supplementary evidence for switching-aware training}\\
{\large Selection across three datasets}

The main paper reports MNIST and Fashion-MNIST. The common method was selected using these two tasks and Digits. This supplement records the full decision and the test pairs. The accompanying CSV files retain the exact counts and model identifiers.

\section*{S1. Selection rule}
For each dataset, seed 0 screened A (fixed batch mean), B (adjacent difference) and C (gradual batch mean) at 0.01, 0.03, 0.1 and 0.3. For C this is the maximum coefficient. Within the one-point budget, the setting with fewest transitions won. Ties favored more correct predictions, then smaller coefficients. All 36 screening points are in \texttt{discovery\_grid.csv}.

For each selected setting, seeds 1--4 used the same data order, initialization and wiring as their own control. Each pair passed if the candidate had fewer transitions and lost at most one percentage point. A method qualified only when all four pairs passed. Among qualified methods the largest mean paired reduction won within each dataset. The common method had to qualify on all three. If more than one method qualified, the rule used the equal-dataset mean reduction. Of these confirmed settings, only C qualified across all three. MNIST A was retained separately for its larger reduction.

\textbf{Table S1.} Validation means and seed outcomes. Loss is control minus candidate accuracy in percentage points (pp). Reduction is the relative decrease in transitions.
"""
s += table(r"Dataset & Method & Coeff. & Loss (pp) & Reduction (\%) & Pass & Failed seeds",grows,"llrrrrl")
s += r"""
\section*{S2. Digits validation pairs}
The scikit-learn Digits data use 192 input bits from three thresholds per pixel, four layers of 1,000 gates and a 1,077/270 training/validation split. The 450 reserved images were outside this evaluation. The 270-image sequence gives 269 pairs. A loss of two correct classifications passes the budget, while three fails.

\textbf{Table S2.} Digits counts. Subscript 0 denotes the matched control. $K$ counts correct classifications and $T$ counts settled learned-gate transitions over the full sequence.
"""
s += table(r"Method & Seed & $K_0$ & $K$ & $T_0$ & $T$ & Loss (pp) & Reduction (\%) & Pass",drows,"lrrrrrrrl")
s += r"""
The Digits A and control runs reproduce previously studied models. They are counted once. The four-seed evidence is descriptive. Digits is excluded from the reported MNIST and Fashion-MNIST test averages.

\newpage
{\Large\bfseries Held-out comparisons and measurement scope}

\section*{S3. Official-test results by seed}
All 20 selected models were evaluated once on the official 10,000-image test partitions in their original order. Four MNIST controls serve both A and C. Four Fashion-MNIST controls serve C. Each model contributes 9,999 adjacent image pairs, or 479,952,000 gate-pair opportunities. The official test counts in Table S3 are the saved run results. The separate test audit verified the saved scores, methodology and statistics without independently replaying every per-layer transition.

\textbf{Table S3.} Correct predictions and total settled gate transitions. Each row compares one candidate with its own control.
"""
s += table(r"Dataset & Method & Seed & $K_0$ & $K$ & $T_0$ & $T$ & Loss (pp) & Reduction (\%)",trows,"llrrrrrrr")
s += r"""
For MNIST seed 1, C lost three correct predictions, giving 0.03 pp. Its transition reduction was $100(1-T/T_0)=10.0489\%$. The sample standard deviation describes variation across four seeds on the same split.

\section*{S4. Hardware interpretation}
The standalone Digits core used a 12 MHz clock and accepted one image per cycle. The frozen 270-image validation order has SHA-256 prefix 2447bda6e683b0f1. The seed-1 learned-gate counts in Table S2 correspond to 1,076,000 opportunities. Zero-delay mapped net transitions fell from 398,626 to 394,112. The number of unique mapped net bits fell from 3,565 to 3,523, so the average was nearly unchanged at 111.82 and 111.87 transitions per net.

The UART implementation ran separately from the standalone burst at 104 clocks per bit. The 270 transactions occupied 10,991,700 cycles, giving 294.77 simulated inferences/s. Aggregate activity from a nextpnr-routed simulation was used in the Lattice Radiant 2026.1.1.229.0 calculator with one independent placement per model. The calculator used typical process, 25~$^\circ$C and the 1.2 V core and 3.3 V I/O. The zero-tap sensitivity check compared clock rows at 221 and 204 taps against the same 145~$\mu$W zero-tap value. Restoring the taps gave 2,823 and 2,617~$\mu$W in those calculator variants. The inactive reset shared the clock row, and its share of taps and spines could not be recovered. We therefore omit total power and energy estimates.

"""
s += r"""
Logic dynamic power including routing was 235 and 233~$\mu$W with settled activity. Accounting for delay sensitivity changed the candidate-minus-control difference from $-2$ to $+6~\mu$W. These single-placement vendor estimates leave the direction unresolved. There was no electrical measurement.

\textbf{Data files.} See \texttt{selection\_pairs.csv} for all 36 validation pairs, \texttt{paired\_results.csv} for the two image benchmarks, and \texttt{EVIDENCE.md} for the evidence map.

\end{document}
"""
(HERE/"supplement.tex").write_text(s)
