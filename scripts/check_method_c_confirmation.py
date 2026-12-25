"""Create a separate review bundle for completed Method C confirmation.

Preserves the reviewed A/B summary/figures byte-for-byte. Re-evaluates the
eight C models and their eight controls with the committed NumPy diagnostic
path, checks all 60 schedule values, and emits a full A/B/C summary to a new
folder. Never trains, opens test data, rewrites the old summary or the registry.
"""
import argparse
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import digest  # noqa: E402
from scripts.analyze_penalty_models import evaluate_run  # noqa: E402
from scripts.summarize_penalty_confirmatory import (  # noqa: E402
    CANDIDATES, OUT, SEEDS, check_pair, load, markdown, summarize)
from scripts.summarize_penalty_discovery import SWEEPS  # noqa: E402

DEFAULT_OUT = OUT / "method_C_v1"


def check_schedule(history, coefficient):
    if len(history) != 60 or [r.get("epoch") for r in history] != list(range(1, 61)):
        raise ValueError("Require exactly ordered epochs 1..60")
    for epoch, row in enumerate(history, 1):
        expected = 0.0 if epoch <= 12 else coefficient * (epoch - 12) / 24 if epoch <= 36 else coefficient
        actual = row.get("lambda_epoch")
        if type(actual) not in (int, float) or not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-15):
            raise ValueError(f"epoch {epoch}: lambda {actual!r} != {expected}")


def require_full_summary(summary):
    if summary.get("partition") != "validation" or summary.get("protocol_id") != "dec28-penalty-v1":
        raise ValueError("Require the frozen validation protocol")
    if summary["problems"] or summary["pending"]:
        raise ValueError("Confirmation has matching problems or pending runs")
    if set(summary["datasets"]) != {"mnist", "fashion"}:
        raise ValueError("Dataset coverage differs")
    for dataset in summary["datasets"].values():
        methods = dataset["methods"]
        if set(methods) != {"batch_mean", "direct", "gradual_batch_mean"}:
            raise ValueError("Method coverage differs")
        for method in methods.values():
            if method["n"] != 4 or len(method["points"]) != 4 or {p["seed"] for p in method["points"]} != set(SEEDS):
                raise ValueError("Require all four distinct confirmation seeds")


def build(batch_size=256):
    candidates = load(CANDIDATES)
    summary = summarize(candidates)
    require_full_summary(summary)
    old = load(OUT / "confirmatory_summary_v1.json")
    for ds in ("mnist", "fashion"):
        for method in ("batch_mean", "direct"):
            if summary["datasets"][ds]["methods"][method] != old["datasets"][ds]["methods"][method]:
                raise ValueError(f"{ds} {method}: reviewed A/B values changed")
    checks = []
    for ds in ("mnist", "fashion"):
        coefficient = candidates[ds]["gradual_batch_mean"]
        if coefficient != 0.3:
            raise ValueError("Frozen C selection must remain lambda_max=0.3")
        for seed in SEEDS:
            control_id = f"{ds}-s{seed}-ctrl-l0"
            rid = f"{ds}-s{seed}-C-l{coefficient:g}"
            control, cd = evaluate_run(SWEEPS / control_id, ds, seed, "unregularized", batch_size)
            run, rd = evaluate_run(SWEEPS / rid, ds, seed, "gradual_batch_mean", batch_size)
            errors = check_pair(run, control, ds, seed, "gradual_batch_mean", coefficient)
            for name in ("x_validation_bits.npy", "y_validation.npy", "split_indices.npz"):
                if rd["input_sha256"][name] != cd["input_sha256"][name]:
                    errors.append(f"paired {name} differs")
            if rd["input_sha256"]["config.json"] != digest(ROOT / f"configs/research_dec28/penalty_v1/{rid}.json"):
                errors.append("archived config differs from frozen config")
            if errors:
                raise ValueError(f"{rid}: {errors}")
            check_schedule(run["history"], coefficient)
            checks.extend([cd, rd])
            print(f"checked {rid} and {control_id}: scores/classes/toggles, pairing, warm-up and schedule", flush=True)
    return summary, dict(status="ready_for_independent_verification", partition="validation",
                         scope="Step2.6 Method C confirmation only; eight C models and eight matched controls",
                         note="Per-layer/constant counts are supporting golden checks; C figure extension is not completed. "
                              "Logical switching only, not energy. No test evaluation or novelty claim.",
                         models=checks,
                         sources={str(p.relative_to(ROOT)): digest(p) for p in (
                             Path(__file__), ROOT / "scripts/analyze_penalty_models.py",
                             ROOT / "scripts/summarize_penalty_confirmatory.py",
                             ROOT / "scripts/summarize_penalty_discovery.py", CANDIDATES,
                             OUT / "confirmatory_summary_v1.json")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--batch-size", type=int, default=256)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    status = args.out / "status.json"
    status.write_text('{"status":"running"}\n')
    try:
        summary, checks = build(args.batch_size)
        (args.out / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
        (args.out / "summary.md").write_text(
            "Separate Method C review bundle, generated by `scripts/check_method_c_confirmation.py` "
            "using the existing confirmation formatter. A/B v1 artifacts are preserved.\n\n" + markdown(summary))
        (args.out / "model_checks.json").write_text(json.dumps(checks, indent=2, allow_nan=False) + "\n")
        status.write_text(json.dumps(dict(status="ready_for_independent_verification",
                                         files_sha256={p.name: digest(p) for p in args.out.iterdir()
                                                       if p.name != "status.json"}), indent=2) + "\n")
    except Exception as exc:
        status.write_text(json.dumps(dict(status="failed", error=f"{type(exc).__name__}: {exc}")) + "\n")
        raise


if __name__ == "__main__":
    main()
