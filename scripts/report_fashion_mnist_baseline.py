"""Export actual completed Step 1.2 histories and standalone diagnostic charts.

Usage: .venv/bin/python scripts/report_fashion_mnist_baseline.py RUN_FOLDER
Outputs go to results/research_dec28/01_benchmarks/fashion_mnist_baseline/RUN_ID.
The runner's original artifacts are never modified.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generate(run_folder, output_root):
    folder = Path(run_folder)
    status = json.loads((folder / "status.json").read_text())
    if status["status"] != "complete":
        raise ValueError("Only completed runs can be reported")
    manifest = json.loads((folder / "manifest.json").read_text())
    if sha256(folder / "manifest.json") != status["manifest_sha256"]:
        raise ValueError("Run manifest hash differs")
    for name, expected in manifest["files"].items():
        if sha256(folder / name) != expected:
            raise ValueError(f"Artifact hash differs: {name}")
    config = json.loads((folder / "config.json").read_text())
    dataset = json.loads((folder / "dataset.json").read_text())
    if (config["protocol_id"] != "dec28-fashion-mnist-baseline-v1"
            or config["dataset"] != "Fashion-MNIST-official-training-only"
            or config["run_role"] not in ("smoke", "baseline")):
        raise ValueError("Report requires an explicit Fashion-MNIST v1 smoke or baseline run")
    if config["run_role"] == "baseline" and config["epochs"] != 60:
        raise ValueError("A Fashion-MNIST baseline report requires 60 epochs")
    if config["run_role"] == "smoke" and config["epochs"] != 1:
        raise ValueError("A Fashion-MNIST smoke report requires one epoch")
    if (dataset.get("dataset") != "Fashion-MNIST"
            or dataset.get("protocol_id") != config["protocol_id"]
            or dataset["official_test_accessed"] is not False
            or dataset["train_n"] <= 0 or dataset["validation_n"] < 2
            or dataset["train_n"] + dataset["validation_n"] != 60000
            or dataset["validation_n"] != config["validation_n"]):
        raise ValueError("Invalid Fashion-MNIST training split or official-test lock")
    history = json.loads((folder / "history.json").read_text())
    if [r["epoch"] for r in history] != list(range(1, config["epochs"] + 1)):
        raise ValueError("Incomplete or unordered epoch history")
    metrics = json.loads((folder / "metrics.json").read_text())
    if any(history[-1][key] != value for key, value in metrics.items()):
        raise ValueError("Final history and metrics differ")
    if any(r["eval_n"] != dataset["validation_n"] or r["test_evaluated"] is not False
           for r in history):
        raise ValueError("History partition differs from the verified dataset")
    output = Path(output_root) / folder.name
    output.mkdir(parents=True, exist_ok=True)
    fields = ("epoch", "train_loss", "validation_loss", "soft_accuracy_pct",
              "hard_accuracy_pct", "correct", "soft_correct", "eval_n",
              "hard_toggle_rate", "hard_total_toggles", "toggles_per_pair",
              "opportunities", "image_pairs", "num_gates", "seconds")
    with (output / "history.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(history)

    cache = ROOT / "runs/research_dec28/plot_cache"
    cache.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(cache / "matplotlib"))
    os.environ.setdefault("XDG_CACHE_HOME", str(cache))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator

    plt.rcParams.update({"font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False})
    epochs = [r["epoch"] for r in history]
    role = "one-epoch smoke" if config["run_role"] == "smoke" else "discovery baseline"
    title = f"Fashion-MNIST {role}: seed {config['seed']}, {config['depth']} × {config['width']:,} gates"
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    fig.suptitle(title)
    for key, label, color, style in (
            ("soft_accuracy_pct", "Soft validation", "#0072B2", "-"),
            ("hard_accuracy_pct", "Hard validation", "#D55E00", "--")):
        axes[0, 0].plot(epochs, [r[key] for r in history], style,
                        color=color, label=label, marker=".")
    axes[0, 0].set(ylabel="Validation accuracy (%)", ylim=(0, 100))
    axes[0, 0].legend()
    for key, label, color, style in (
            ("train_loss", "Training (online epoch mean)", "#0072B2", "-"),
            ("validation_loss", "Validation (epoch end)", "#D55E00", "--")):
        axes[0, 1].plot(epochs, [r[key] for r in history], style,
                        color=color, label=label, marker=".")
    axes[0, 1].set(ylabel="Cross-entropy loss", ylim=(0, None))
    axes[0, 1].legend(fontsize=9)
    axes[1, 0].plot(epochs, [r["hard_toggle_rate"] for r in history],
                    color="#0072B2", marker=".")
    axes[1, 0].set(ylabel="Settled toggles / gate / image pair")
    final = history[-1]
    per_layer = [n / (config["width"] * final["image_pairs"])
                 for n in final["per_layer_toggles"]]
    axes[1, 1].bar(range(1, config["depth"] + 1), per_layer, color="#0072B2")
    activity_top = max(.5, 1.05 * max(per_layer + [r["hard_toggle_rate"] for r in history]))
    axes[1, 0].set_ylim(0, activity_top)
    axes[1, 1].set(xlabel="Logic layer (fixed final epoch)",
                    ylabel="Settled toggles / gate / image pair", ylim=(0, activity_top))
    for ax in axes.flat:
        ax.grid(axis="y", alpha=.2)
    for ax in (axes[0, 0], axes[0, 1], axes[1, 0]):
        ax.set_xlabel("Epoch")
        if len(epochs) == 1:
            ax.set_xlim(.5, 1.5)
            ax.set_xticks([1])
        else:
            ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
    fig.supxlabel(f"{dataset['train_n']:,} training / {dataset['validation_n']:,} validation; official test locked. "
                  "Logical activity is a proxy, not power or energy.", fontsize=10)
    for extension in ("png", "svg"):
        fig.savefig(output / f"training_activity.{extension}", dpi=160)
    plt.close(fig)
    report = dict(run_id=folder.name, run_role=config["run_role"],
                  source_run=str(folder), source_manifest_sha256=sha256(folder / "manifest.json"),
                  report_script_sha256=sha256(Path(__file__)),
                  matplotlib_version=matplotlib.__version__,
                  config=config, final_metrics=metrics, fixed_final_epoch=config["epochs"],
                  train_n=dataset["train_n"], validation_n=dataset["validation_n"],
                  official_test_accessed=dataset["official_test_accessed"],
                  uncertainty="One discovery seed; no across-seed uncertainty measured.",
                  scope="Software validation and settled logical activity only; no energy or novelty claim.",
                  files={p.name: sha256(p) for p in output.iterdir()
                         if p.name in ("history.csv", "training_activity.png", "training_activity.svg")})
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(output)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_folder")
    parser.add_argument("--output-root", default=str(
        ROOT / "results/research_dec28/01_benchmarks/fashion_mnist_baseline"))
    args = parser.parse_args()
    generate(args.run_folder, args.output_root)


if __name__ == "__main__":
    main()
