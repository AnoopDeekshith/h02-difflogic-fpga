"""Render six confirmation figures from accepted A/B/C counts; no model reads."""
import argparse
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import digest  # noqa: E402
from scripts.combine_confirmation_analysis import (  # noqa: E402
    COHORTS, COEFFICIENTS, DATASETS, DEFAULT_OUT, METHODS, merge_models)

COLORS = dict(unregularized="#666666", batch_mean="#0072B2", direct="#D55E00", gradual_batch_mean="#7A5195")
LABELS = dict(unregularized="Control λ=0", batch_mean="A λ=0.1", direct="B λ=0.03", gradual_batch_mean="C λ_max=0.3")
DS_LABELS = dict(mnist="MNIST", fashion="Fashion-MNIST")
STYLES = dict(unregularized="-", batch_mean="--", direct=":", gradual_batch_mean="-.")
MARKERS = dict(unregularized="o", batch_mean="s", direct="^", gradual_batch_mean="D")
SEED_MARKERS = {1: "o", 2: "s", 3: "^", 4: "D"}
FOOTER = "Validation only · 6 × 8,000 gates · seeds 1–4 · logical settled switching, not energy"


def finish(fig, out, name, note, handles=None):
    if handles:
        fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.065),
                   ncol=len(handles), frameon=False, fontsize=10)
    fig.text(0.5, 0.014, FOOTER + "\n" + note, ha="center", fontsize=9, color="#444444")
    fig.tight_layout(rect=(0, 0.15 if handles else 0.09, 1, 0.96))
    fig.savefig(out / f"{name}.png", dpi=160)
    svg = out / f"{name}.svg"
    fig.savefig(svg, metadata={"Date": None})
    # Canonicalize newly generated SVG formatting; old reviewed SVGs are untouched.
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
    plt.close(fig)


def seed_legend():
    return [Line2D([], [], linestyle="none", marker=SEED_MARKERS[s], color="black", label=f"Seed {s}")
            for s in (1, 2, 3, 4)]


def cohort_legend():
    return [Line2D([], [], color=COLORS[m], linestyle=STYLES[m], marker=MARKERS[m], label=LABELS[m])
            for m in COHORTS]


def tradeoffs(data, out):
    fig, axes = plt.subplots(2, 3, figsize=(12, 8), sharex=True, sharey=True)
    lo = min(p["accuracy_loss_pp"] for p in data["pairs"]) - 0.15
    hi = max(1.15, max(p["accuracy_loss_pp"] for p in data["pairs"]) + 0.15)
    ymax = max(p["switching_reduction_pct"] for p in data["pairs"]) + 3
    for row, ds in enumerate(DATASETS):
        for col, method in enumerate(METHODS):
            ax = axes[row, col]
            ax.axvspan(1, hi, color="#eeeeee", zorder=0)
            ax.axvline(1, color="#555555", linestyle="--", linewidth=1)
            for p in data["pairs"]:
                if (p["dataset"], p["method"]) == (ds, method):
                    ax.scatter(p["accuracy_loss_pp"], p["switching_reduction_pct"], s=70,
                               marker=SEED_MARKERS[p["seed"]], color=COLORS[method], zorder=3)
            ax.set(title=f"{DS_LABELS[ds]} · {LABELS[method]}", xlim=(lo, hi), ylim=(0, ymax))
            if row == 1:
                ax.set_xlabel("Hard accuracy loss (pp)")
        axes[row, 0].set_ylabel("Switching reduction vs own control (%)")
    fig.suptitle("All three methods: every paired seed, including budget failures", fontsize=14)
    finish(fig, out, "confirmation_tradeoffs", "Gray region exceeds the frozen 1 pp budget; panels share identical axes.", seed_legend())


def absolute_accuracy(data, out):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharex=True, sharey=True)
    for ax, ds in zip(axes, DATASETS):
        for m in COHORTS:
            rows = [r for r in data["runs"] if r["dataset"] == ds and r["method"] == m]
            x = [r["hard_total_toggles"] / (r["num_gates"] * r["image_pairs"]) for r in rows]
            ax.scatter(x, [r["hard_accuracy_pct"] for r in rows], color=COLORS[m], marker=MARKERS[m], s=65)
        ax.set(title=DS_LABELS[ds], xlabel="Transitions per learned gate per input pair")
    axes[0].set_ylabel("Hard validation accuracy (%)")
    fig.suptitle("Confirmation accuracy versus settled logical switching", fontsize=14)
    finish(fig, out, "confirmation_accuracy_switching", "Four points per cohort; seed 0 discovery is a separate preserved figure.", cohort_legend())


def overview(data, out):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True, sharey="row")
    limits = [p["accuracy_loss_pp"] for p in data["pairs"]]
    for g in data["groups"]:
        limits += [g["accuracy_loss_pp"]["mean"] - g["accuracy_loss_pp"]["sd"],
                   g["accuracy_loss_pp"]["mean"] + g["accuracy_loss_pp"]["sd"]]
    lo, hi = min(limits) - 0.2, max(1.2, max(limits) + 0.2)
    for col, ds in enumerate(DATASETS):
        axes[0, col].set_title(DS_LABELS[ds])
        axes[0, col].axhspan(1, hi, color="#eeeeee", zorder=0)
        axes[0, col].axhline(1, color="#555555", linestyle="--", linewidth=1)
        axes[0, col].axhline(0, color="#999999", linewidth=0.6)
        for row, metric in enumerate(("accuracy_loss_pp", "switching_reduction_pct")):
            ax = axes[row, col]
            for i, method in enumerate(METHODS):
                pts = sorted((p for p in data["pairs"] if p["dataset"] == ds and p["method"] == method), key=lambda p: p["seed"])
                for p, offset in zip(pts, (-0.18, -0.06, 0.06, 0.18)):
                    ax.scatter(i + offset, p[metric], marker=SEED_MARKERS[p["seed"]], color=COLORS[method], s=55, zorder=3)
                g = next(g for g in data["groups"] if g["dataset"] == ds and g["method"] == method)
                ax.errorbar(i, g[metric]["mean"], yerr=g[metric]["sd"], fmt="_", markersize=17,
                            color="black", linewidth=1.6, capsize=5, zorder=4)
            ax.set_xticks(range(3), [LABELS[m].replace(" ", "\n", 1) for m in METHODS])
            ax.set_xlim(-0.5, 2.5)
            ax.set_ylim((lo, hi) if row == 0 else (0, max(p[metric] for p in data["pairs"]) + 3))
    axes[0, 0].set_ylabel("Hard accuracy loss (pp)")
    axes[1, 0].set_ylabel("Switching reduction (%)")
    fig.suptitle("Method comparison: individual paired seeds and mean ± sample SD", fontsize=14)
    finish(fig, out, "method_overview", "Black bars: mean ± sample SD (n=4), not confidence intervals. Gray exceeds 1 pp.", seed_legend())


def layer_lines(ax, data, ds, field, percent=False):
    for method in COHORTS:
        runs = [r for r in data["runs"] if r["dataset"] == ds and r["method"] == method]
        values = np.array([[100 * l[field] / l["gates"] if percent else l[field] for l in r["layers"]] for r in runs])
        x = np.arange(1, 7)
        for value in values:
            ax.plot(x, value, color=COLORS[method], linestyle=STYLES[method], alpha=0.15, linewidth=0.7)
        ax.errorbar(x, values.mean(0), yerr=values.std(0, ddof=1), color=COLORS[method],
                    linestyle=STYLES[method], marker=MARKERS[method], capsize=3)
    ax.set_xticks(x)
    ax.set_xlabel("Learned layer")


def layers(data, out):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    ymax = max(l["toggle_rate"] for r in data["runs"] for l in r["layers"]) * 1.12
    for ax, ds in zip(axes, DATASETS):
        layer_lines(ax, data, ds, "toggle_rate")
        ax.set(title=DS_LABELS[ds], ylim=(0, ymax))
    axes[0].set_ylabel("Transitions per gate per adjacent pair")
    fig.suptitle("Layer activity: controls and all three penalty methods", fontsize=14)
    finish(fig, out, "layer_activity", "Mean ± sample SD, n=4; faint lines retain individual seeds.", cohort_legend())


def constants(data, out):
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True, sharey=True)
    fields = ("observed_constant_gates", "truth_table_constant_gates")
    maximum = max(100 * l[f] / l["gates"] for r in data["runs"] for l in r["layers"] for f in fields)
    for row, field in enumerate(fields):
        for col, ds in enumerate(DATASETS):
            ax = axes[row, col]
            layer_lines(ax, data, ds, field, percent=True)
            ax.set_ylim(0, maximum * 1.15 + 2)
            if row == 0:
                ax.set_title(DS_LABELS[ds])
        axes[row, 0].set_ylabel("Observed constant gates (%)" if row == 0 else "Explicit constant rules 0/15 (%)")
    fig.suptitle("Constants: retain each control alongside A, B and C", fontsize=14)
    finish(fig, out, "constant_gates", "Top: zero changes on this workload only. Bottom: constant truth tables. Mean ± sample SD, n=4.", cohort_legend())


def rules(data, out):
    fig, axes = plt.subplots(2, 1, figsize=(12, 8), sharex=True, sharey=True)
    hatches = ("", "//", "..", "xx")
    for ax, ds in zip(axes, DATASETS):
        for i, method in enumerate(COHORTS):
            rows = [r for r in data["runs"] if r["dataset"] == ds and r["method"] == method]
            v = np.array([[100 * sum(l["rule_counts"][g] for l in r["layers"]) / r["num_gates"] for g in range(16)] for r in rows])
            ax.bar(np.arange(16) + (i - 1.5) * 0.20, v.mean(0), 0.19, yerr=v.std(0, ddof=1),
                   color=COLORS[method], hatch=hatches[i], capsize=2)
        ax.set(title=DS_LABELS[ds], ylabel="Share of all 48,000 gates (%)")
        ax.set_ylim(bottom=0)
    axes[-1].set_xticks(np.arange(16))
    axes[-1].set_xlabel("Selected hard truth-table rule ID")
    fig.suptitle("Boolean rule distributions for all three methods", fontsize=14)
    handles = [Patch(facecolor=COLORS[m], hatch=hatches[i], label=LABELS[m]) for i, m in enumerate(COHORTS)]
    finish(fig, out, "gate_rules", "Mean ± sample SD, n=4. ID bits give outputs for 00,01,10,11; IDs 0/15 are constants.", handles)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_OUT / "combined_data.json")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT / "plots")
    args = parser.parse_args()
    data = json.loads(args.data.read_text())
    status = json.loads((args.data.parent / "status.json").read_text())
    if status["files_sha256"].get(args.data.name) != digest(args.data):
        raise ValueError("Analysis data hash differs from its manifest")
    if data.get("schema") != "dec28-abc-analysis-v1" or data.get("partition") != "validation":
        raise ValueError("Require the A/B/C validation schema")
    if len(data["runs"]) != 32 or len(data["pairs"]) != 24 or len(data["groups"]) != 6:
        raise ValueError("Incomplete analysis populations")
    merge_models(data["runs"], [])
    expected = {(ds, seed, method) for ds in DATASETS for seed in (1, 2, 3, 4) for method in METHODS}
    if {(p["dataset"], p["seed"], p["method"]) for p in data["pairs"]} != expected:
        raise ValueError("Missing or duplicate pair")
    if any(p["coefficient"] != COEFFICIENTS[p["method"]] for p in data["pairs"]):
        raise ValueError("Figure coefficient labels differ from data")
    args.out.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": 0.2, "axes.axisbelow": True,
                         "svg.hashsalt": "dec28-abc-analysis-v1"})
    for render in (tradeoffs, absolute_accuracy, overview, layers, constants, rules):
        render(data, args.out)
    manifest = dict(status="ready_for_independent_verification", data_sha256=digest(args.data),
                    renderer_sha256=digest(Path(__file__)), matplotlib=matplotlib.__version__,
                    files_sha256={p.name: digest(p) for p in sorted(args.out.iterdir())})
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Six confirmation PNG/SVG figure pairs: {args.out}")


if __name__ == "__main__":
    main()
