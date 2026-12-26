"""CLI adapter with atomic unique invocation logs for the frozen Digits trainer.

Keeps the accepted training source unchanged. The launch manifest must record
this adapter's hash in addition to the trainer's existing source freeze.
"""
import argparse
import contextlib
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_digits_penalty_training import OUT, run  # noqa: E402
from scripts.run_penalty_training import Tee  # noqa: E402


def invoke(config, run_id, output_root=OUT, ledger_root=ROOT / "results/research_dec28", resume=False):
    if not run_id or Path(run_id).name != run_id or run_id in (".", ".."):
        raise ValueError("Run ID must be a simple name")
    logdir = Path(output_root) / "invocations"
    logdir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", prefix=f"{run_id}-", suffix=".log", dir=logdir, delete=False) as log:
        with contextlib.redirect_stdout(Tee(sys.stdout, log)), contextlib.redirect_stderr(Tee(sys.stderr, log)):
            return run(config, run_id, output_root, ledger_root, resume)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output-root", type=Path, default=OUT)
    parser.add_argument("--ledger-root", type=Path, default=ROOT / "results/research_dec28")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    invoke(args.config, args.run_id, args.output_root, args.ledger_root, args.resume)


if __name__ == "__main__":
    main()
