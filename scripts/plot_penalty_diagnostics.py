"""Render auditable Dec28 validation figures; discovery and A/B confirmation separate."""
import argparse
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import digest  # noqa: E402
from scripts.analyze_penalty_models import DEFAULT_OUT  # noqa: E402

METHODS = ("unregularized", "batch_mean", "direct")
COLORS = {"unregularized": "#656565", "batch_mean": "#0072B2", "direct": "#D55E00",
          "gradual_batch_mean": "#7A5195"}
NAMES = {"unregularized": "Control λ=0", "batch_mean": "A λ=0.1", "direct": "B λ=0.03"}
MARKERS = {"unregularized": "o", "batch_mean": "s", "direct": "^", "gradual_batch_mean": "D"}
STYLES = {"unregularized": "-", "batch_mean": "--", "direct": ":"}
DATASETS = ("mnist", "fashion")
LABELS = {"mnist": "MNIST", "fashion": "Fashion-MNIST"}
FOOTER = "Validation only · 6 × 8,000 gates · logical switching, not energy · independent review pending"


def save(fig, out, name, footer=FOOTER):
    fig.text(0.5, 0.015, footer, ha="center", fontsize=9, color="#444444")
    fig.tight_layout(rect=(0, 0.065, 1, 0.96))
    for ext in ("png", "svg"):
        fig.savefig(out / f"{name}.{ext}", dpi=160,
                    metadata={"Date": None} if ext == "svg" else None)
    plt.close(fig)


def confirmation(data, out):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharex=True, sharey=True)
    xs = [p["accuracy_loss_pp"] for p in data["pairs"]]
    xlo, xhi = min(-0.15, min(xs) - 0.12), max(1.15, max(xs) + 0.17)
    for ax, ds in zip(axes, DATASETS):
        ax.axvspan(1, xhi, color="#ededed", zorder=0)
        ax.axvline(1, color="#444444", linestyle="--", linewidth=1)
        for method in METHODS[1:]:
            pts = [p for p in data["pairs"] if p["dataset"] == ds and p["method"] == method]
            ax.scatter([p["accuracy_loss_pp"] for p in pts], [p["switching_reduction_pct"] for p in pts],
                       color=COLORS[method], marker=MARKERS[method], s=65, label=NAMES[method], zorder=3)
            for p in pts:
                ax.annotate(f"s{p['seed']}", (p["accuracy_loss_pp"], p["switching_reduction_pct"]),
                            xytext=(5, 5 if p["seed"] % 2 else -13), textcoords="offset points", fontsize=9)
        ax.set(title=LABELS[ds], xlabel="Hard accuracy loss vs paired control (percentage points)",
               xlim=(xlo, xhi), ylim=(0, max(p["switching_reduction_pct"] for p in data["pairs"]) + 3))
        ax.legend(loc="lower left", fontsize=10)
    axes[0].set_ylabel("Settled logical switching reduction (%)")
    fig.suptitle("A/B confirmation: all four seeds, including accuracy-budget failures", fontsize=14)
    save(fig, out, "confirmation_tradeoffs",
         FOOTER + "\nSeeds 1–4; s# labels identify seeds. Gray region exceeds the frozen 1 pp allowance.")


def discovery(data, out):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharex=True, sharey=True)
    labels = {"batch_mean": "A batch-mean", "direct": "B direct", "gradual_batch_mean": "C gradual"}
    for ax, ds in zip(axes, DATASETS):
        d = data["discovery"]["datasets"][ds]
        c = d["control"]
        ax.axhline(c["hard_accuracy_pct"] - 1, color="#555555", linestyle="--", linewidth=1)
        ax.scatter([c["hard_toggle_rate"]], [c["hard_accuracy_pct"]], color="black", marker="*", s=120,
                   label="Seed-0 control", zorder=5)
        for method, group in d["methods"].items():
            pts = sorted(group["points"], key=lambda p: p["lambda"])
            ax.plot([p["hard_toggle_rate"] for p in pts], [p["hard_accuracy_pct"] for p in pts],
                    color=COLORS[method], marker=MARKERS[method], linewidth=1, label=labels[method])
            selected = next((p for p in pts if p["run_id"] == group["selected"]), None)
            if selected:
                ax.scatter([selected["hard_toggle_rate"]], [selected["hard_accuracy_pct"]],
                           s=140, facecolors="none", edgecolors=COLORS[method], linewidths=1.5, zorder=4)
        ax.set(title=LABELS[ds], xlabel="Settled transitions per learned gate per input pair")
        ax.legend(loc="lower right", fontsize=9)
    axes[0].set_ylabel("Hard validation accuracy (%)")
    fig.suptitle("Seed-0 discovery: every frozen-grid point retained", fontsize=14)
    save(fig, out, "discovery_accuracy_switching",
         FOOTER + "\nλ ∈ {0.01, 0.03, 0.1, 0.3}; λ_max for C. Rings: selected points. Dashed: control −1 pp.")


def layer_lines(ax, data, ds, field, percent=False):
    for method in METHODS:
        runs = [r for r in data["runs"] if r["dataset"] == ds and r["method"] == method]
        values = np.array([[l[field] / l["gates"] * 100 if percent else l[field]
                            for l in r["layers"]] for r in runs])
        x = np.arange(1, values.shape[1] + 1)
        for row in values:
            ax.plot(x, row, color=COLORS[method], alpha=0.2, linewidth=0.8, linestyle=STYLES[method])
        ax.errorbar(x, values.mean(0), yerr=values.std(0, ddof=1), color=COLORS[method],
                    linestyle=STYLES[method], marker=MARKERS[method], capsize=3, label=NAMES[method])
    ax.set_xticks(x)
    ax.set_xlabel("Learned layer")


def layers(data, out):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    ymax = max(l["toggle_rate"] for r in data["runs"] for l in r["layers"]) * 1.12
    for ax, ds in zip(axes, DATASETS):
        layer_lines(ax, data, ds, "toggle_rate")
        ax.set(title=LABELS[ds], ylim=(0, ymax))
        ax.legend(fontsize=10, loc="upper left")
    axes[0].set_ylabel("Transitions per gate per adjacent validation pair")
    fig.suptitle("Where switching changes: control versus A/B confirmation", fontsize=14)
    save(fig, out, "layer_activity", FOOTER + "\nMean ± sample SD across seeds 1–4 (n=4); faint lines show each seed.")


def constants(data, out):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True, sharey=True)
    fields = ("observed_constant_gates", "truth_table_constant_gates")
    max_pct = max(100 * l[f] / l["gates"] for r in data["runs"] for l in r["layers"] for f in fields)
    for row, field in enumerate(fields):
        for col, ds in enumerate(DATASETS):
            ax = axes[row, col]
            layer_lines(ax, data, ds, field, percent=True)
            ax.set_ylim(0, min(100, max_pct * 1.15 + 2))
            if row == 0:
                ax.set_title(LABELS[ds])
                ax.legend(fontsize=9, loc="upper right")
        axes[row, 0].set_ylabel(("Observed constant gates (%)" if row == 0 else "Truth-table constant gates (%)"))
    fig.suptitle("Workload-constant gates and constant truth tables are different", fontsize=14)
    save(fig, out, "constant_gates", FOOTER +
         "\nTop: zero toggles over the saved 10,000 images. Bottom: rules 0/15. Mean ± sample SD, n=4.")


def rules(data, out):
    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True, sharey=True)
    for ax, ds in zip(axes, DATASETS):
        for i, method in enumerate(METHODS):
            runs = [r for r in data["runs"] if r["dataset"] == ds and r["method"] == method]
            v = np.array([[sum(l["rule_counts"][g] for l in r["layers"]) / r["num_gates"] * 100
                           for g in range(16)] for r in runs])
            ax.bar(np.arange(16) + (i - 1) * 0.25, v.mean(0), 0.24, yerr=v.std(0, ddof=1),
                   color=COLORS[method], hatch=("", "//", "..")[i], capsize=2, label=NAMES[method])
        ax.set_title(LABELS[ds])
        ax.set_ylabel("Share of all 48,000 learned gates (%)")
        ax.legend(fontsize=10)
        ax.set_ylim(bottom=0)
    axes[-1].set_xticks(np.arange(16))
    axes[-1].set_xlabel("Selected hard truth-table rule ID")
    fig.suptitle("Selected Boolean rules: control versus A/B confirmation", fontsize=14)
    save(fig, out, "gate_rules", FOOTER +
         "\nMean ± sample SD, n=4. ID bits give outputs for (00,01,10,11); IDs 0 and 15 are constants.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analysis", type=Path, default=DEFAULT_OUT / "diagnostics.json")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT / "plots")
    args = parser.parse_args()
    data = json.loads(args.analysis.read_text())
    if data.get("schema") != "dec28-ab-diagnostics-v1" or data.get("partition") != "validation":
        raise ValueError("Require validation diagnostics schema")
    expected = {(ds, seed, method) for ds in DATASETS for seed in (1, 2, 3, 4) for method in METHODS}
    if len(data["runs"]) != 24 or {(r["dataset"], r["seed"], r["method"]) for r in data["runs"]} != expected:
        raise ValueError("Require all 24 A/B/control models; no omitted seeds or partial C")
    expected_pairs = {(ds, seed, method) for ds in DATASETS for seed in (1, 2, 3, 4) for method in METHODS[1:]}
    if len(data["pairs"]) != 16 or {(p["dataset"], p["seed"], p["method"]) for p in data["pairs"]} != expected_pairs:
        raise ValueError("Require all 16 paired A/B comparisons")
    args.out.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": 0.2, "axes.axisbelow": True,
                         "svg.hashsalt": "dec28-ab-diagnostics-v1"})
    for render in (discovery, confirmation, layers, constants, rules):
        render(data, args.out)
    manifest = dict(status="ready_for_independent_verification", analysis_sha256=digest(args.analysis),
                    renderer_sha256=digest(Path(__file__)),
                    files_sha256={p.name: digest(p) for p in sorted(args.out.iterdir())})
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Five PNG/SVG figure pairs: {args.out}")


if __name__ == "__main__":
    main()
