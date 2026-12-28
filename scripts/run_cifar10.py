"""Dec28 CIFAR-10 extension. Separate ledger, validation only, no test access."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import digest
from scripts import run_penalty_training as trainer
from scripts import summarize_penalty_discovery as discovery
from scripts import summarize_penalty_confirmatory as confirmation

BASE = ROOT / "runs/research_dec28"
DATA = BASE / "data/cifar10"
OUT = BASE / "cifar10_v2"
CONFIGS = OUT / "configs"
LEDGER = OUT / "ledger"
GRID = (0.01, 0.03, 0.1, 0.3)
SEEDS = (1, 2, 3, 4)
METHODS = tuple(discovery.SHORT)
CONTROL = "unregularized"


def run_id(seed, method, lam):
    label = discovery.SHORT.get(method, "ctrl")
    return f"cifar10-s{seed}-{label}-l{lam:g}"


def config(seed, method, lam, pilot=False):
    role = "equivalence" if pilot else "discovery" if seed == 0 else "confirmatory"
    return dict(trainer.CIFAR_SETTINGS, protocol_id=trainer.CIFAR_PROTOCOL,
                dataset=trainer.CIFAR_DATASET, run_role=role, seed=seed,
                epochs=1 if pilot else trainer.CIFAR_EPOCHS, method=method,
                schedule=trainer.SCHEDULES[method], **{"lambda": lam},
                checkpoint_rule="final epoch; no early stopping or test selection",
                control_run_id=run_id(seed, CONTROL, 0) if method != CONTROL else "")


def save_once(path, value):
    """Freeze the exact config or summary. Refuse to overwrite different evidence."""
    payload = json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_text() != payload:
            raise ValueError(f"Frozen file differs: {path}")
    else:
        with path.open("x") as f:
            f.write(payload)


def launch(seed, method=CONTROL, lam=0, pilot=False):
    rid = "cifar10-pilot-epoch1" if pilot else run_id(seed, method, lam)
    cfg = CONFIGS / f"{rid}.json"
    save_once(cfg, config(seed, method, lam, pilot))
    folder = OUT / rid
    if folder.exists():
        status = discovery.load(folder / "status.json")["status"]
        if status == "complete":
            return checked(rid)
        raise ValueError(f"{rid} is {status}. Inspect its checkpoint before resuming.")
    print(f"Starting {rid}", flush=True)
    cmd = [sys.executable, str(ROOT / "scripts/run_penalty_training.py"),
           "--config", str(cfg), "--run-id", rid, "--data-root", str(DATA),
           "--output-root", str(OUT), "--ledger-root", str(LEDGER)]
    with (OUT / f"{rid}.log").open("x") as log:
        subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    return checked(rid)


def checked(rid):
    folder = OUT / rid
    run = discovery.load_run(folder)
    cfg = run["config"]
    trainer.validate_config(cfg)
    problems = discovery.check_common(run, cfg["epochs"])
    if cfg != config(cfg["seed"], cfg["method"], cfg["lambda"], cfg["run_role"] == "equivalence"):
        problems.append("unexpected frozen config")
    if cfg != discovery.load(CONFIGS / f"{rid}.json"):
        problems.append("config mismatch")
    status = discovery.load(folder / "status.json")
    manifest = discovery.load(folder / "manifest.json")
    if digest(folder / "manifest.json") != status["manifest_sha256"]:
        problems.append("manifest mismatch")
    if digest(folder / "config.json") != discovery.load(folder / "provenance.json")["config_sha256"]:
        problems.append("config hash mismatch")
    for name, expected in manifest["files"].items():
        if digest(folder / name) != expected:
            problems.append(f"hash mismatch: {name}")
    for name, expected in manifest["sources"].items():
        if digest(ROOT / name) != expected or digest(folder / "sources" / name) != expected:
            problems.append(f"source mismatch: {name}")
    data = discovery.load(folder / "dataset.json")
    if (data["official_test_accessed"] or data["train_n"] != 45000 or data["validation_n"] != 5000
            or data["validation_class_counts"] != [500]*10 or data["train_class_counts"] != [4500]*10):
        problems.append("split or test lock mismatch")
    m = run["metrics"]
    if m != {k: run["history"][-1][k] for k in m} or m["eval_n"] != 5000:
        problems.append("final validation mismatch")
    if m["opportunities"] != 48000*4999 or m["hard_total_toggles"] != sum(m["per_layer_toggles"]):
        problems.append("activity denominator or numerator mismatch")
    if problems:
        raise ValueError(f"{rid}: {problems}")
    return run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["pilot", "baseline"])
    args = parser.parse_args()
    run = launch(0, pilot=args.stage == "pilot")
    print(json.dumps(run["metrics"], indent=2))
    print("Runtime in seconds", run["row"]["runtime_s"])


if __name__ == "__main__":
    main()
