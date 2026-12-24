"""Summarize Dec-28 Step 2.5 seed-0 discovery runs and apply the frozen selection rule.

Reads results/research_dec28/02_penalty_sweeps/sweep_plan_v1.json, the reused seed-0
controls and every discovery run. Each run is checked against its control (status,
role, seed, budget, split, initial parameters, connectivity, every epoch's data order,
validation order, oracle agreement, test lock); Method C runs must also match the
control exactly in epochs 1-12, where lambda_e = 0.

Accuracy loss and the 1 pp budget use integer validation counts:
  within_1pp  <=>  100 * (control_correct - correct) <= eval_n.
Selection (frozen): lowest hard toggles among within_1pp points; ties -> more correct,
then smaller lambda. No qualifying point -> the control stays the reference.

Writes discovery_summary_v1.{json,md}, discovery_candidates_v1.json ({ds: {method:
lambda}}, input for make_penalty_configs.py --candidates) and fills accuracy_loss_pp,
switching_reduction_pct and within_1pp for discovery rows in run_registry.csv.
Validation only; the official test sets stay locked.
"""
import argparse
import csv
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/research_dec28"
PLAN = RESULTS / "02_penalty_sweeps/sweep_plan_v1.json"
SWEEPS = ROOT / "runs/research_dec28/02_penalty_sweeps"
CONTROL_DIRS = {"mnist": ROOT / "runs/research_dec28/01_benchmarks/mnist_baseline",
                "fashion": ROOT / "runs/research_dec28/01_benchmarks/fashion_mnist_baseline"}
SHORT = {"batch_mean": "A", "direct": "B", "gradual_batch_mean": "C"}
LABEL = {"batch_mean": "A batch-mean", "direct": "B direct", "gradual_batch_mean": "C gradual"}
MATCH_KEYS = ("split_id", "architecture_id", "init_hash", "connectivity_hash", "eval_order_id",
              "eval_n", "num_gates", "epochs", "batch_size", "learning_rate", "seed")
WARMUP_KEYS = ("order_id", "train_loss", "validation_loss", "correct", "soft_correct",
               "hard_total_toggles", "per_layer_toggles")


def load(path):
    return json.loads(Path(path).read_text())


def history(run_dir):
    h = load(run_dir / "history.json")
    return h if isinstance(h, list) else h["epochs"]


def load_run(run_dir):
    return dict(dir=run_dir, status=load(run_dir / "status.json")["status"],
                config=load(run_dir / "config.json"), row=load(run_dir / "registry_row.json"),
                metrics=load(run_dir / "metrics.json"), history=history(run_dir))


def check_common(run, epochs):
    m, errs = run["metrics"], []
    if run["status"] != "complete":
        errs.append(f"status {run['status']}")
    if len(run["history"]) != epochs:
        errs.append(f"history has {len(run['history'])} epochs, expected {epochs}")
    if m.get("test_evaluated") is not False:
        errs.append("test_evaluated is not False")
    if not (m.get("scores_match") is True and m.get("classes_match") is True):
        errs.append("NumPy oracle mismatch")
    return errs


def check_discovery(run, control, method, lam, control_id, epochs):
    """Return a list of problems; empty means the run is a valid matched discovery point."""
    c, row, crow = run["config"], run["row"], control["row"]
    errs = check_common(run, epochs)
    want = dict(run_role="discovery", seed=0, epochs=epochs, method=method,
                control_run_id=control_id)
    errs += [f"config {k}={c.get(k)!r}, expected {v!r}" for k, v in want.items() if c.get(k) != v]
    if c.get("lambda") != lam:
        errs.append(f"config lambda={c.get('lambda')!r}, expected {lam!r}")
    if row.get("baseline_run_id") != control_id:
        errs.append(f"baseline_run_id={row.get('baseline_run_id')!r}")
    errs += [f"{k} missing or empty" for k in MATCH_KEYS if row.get(k) in (None, "") or crow.get(k) in (None, "")]
    errs += [f"{k} differs from control" for k in MATCH_KEYS if row.get(k) != crow.get(k)]
    if run["metrics"].get("opportunities") != control["metrics"].get("opportunities"):
        errs.append("opportunities differ from control")
    h, ch = run["history"], control["history"]
    if len(h) == len(ch) and any(not a.get("order_id") or a.get("order_id") != b.get("order_id") for a, b in zip(h, ch)):
        errs.append("per-epoch data order differs from control")
    if method == "gradual_batch_mean":
        warm = round(0.2 * epochs)
        for e in range(min(warm, len(h), len(ch))):
            if h[e].get("lambda_epoch") != 0:
                errs.append(f"epoch {e + 1} lambda_epoch {h[e].get('lambda_epoch')} != 0")
            bad = [k for k in WARMUP_KEYS if h[e].get(k) != ch[e].get(k)]
            if bad:
                errs.append(f"warm-up epoch {e + 1} differs from control in {bad}")
    return errs


def point(run, control, lam):
    m, cm = run["metrics"], control["metrics"]
    n, d = m["eval_n"], cm["correct"] - m["correct"]
    ct, t = cm["hard_total_toggles"], m["hard_total_toggles"]
    return dict(run_id=run["row"]["run_id"], **{"lambda": lam}, correct=m["correct"], eval_n=n,
                hard_accuracy_pct=100 * m["correct"] / n, soft_accuracy_pct=m["soft_accuracy_pct"],
                hard_total_toggles=t, hard_toggle_rate=m["hard_toggle_rate"],
                toggles_per_pair=m["toggles_per_pair"], correct_lost=d,
                accuracy_loss_pp=100 * d / n, switching_reduction_pct=100 * (ct - t) / ct,
                within_1pp=100 * d <= n, within_0_5pp=200 * d <= n, within_0pp=d <= 0)


def select(points, flag="within_1pp"):
    """Frozen rule: lowest toggles among qualifying points; ties -> more correct, smaller lambda."""
    ok = [p for p in points if p[flag]]
    return min(ok, key=lambda p: (p["hard_total_toggles"], -p["correct"], p["lambda"])) if ok else None


def summarize(plan):
    grid, epochs = plan["grid"], 60
    out = dict(protocol_id=plan["protocol_id"], partition="validation", discovery_seed=0,
               selection_rule=plan["selection_rule"], conditional_extension=plan["conditional_extension"],
               datasets={}, problems=[])
    candidates = {}
    for ds, control_id in plan["seed0_controls"].items():
        control = load_run(CONTROL_DIRS[ds] / control_id)
        cerrs = check_common(control, epochs)
        out["problems"] += [f"{control_id}: {e}" for e in cerrs]
        cm = control["metrics"]
        dsum = dict(control=dict(run_id=control_id, correct=cm["correct"], eval_n=cm["eval_n"],
                                 hard_accuracy_pct=100 * cm["correct"] / cm["eval_n"],
                                 soft_accuracy_pct=cm["soft_accuracy_pct"],
                                 hard_total_toggles=cm["hard_total_toggles"],
                                 hard_toggle_rate=cm["hard_toggle_rate"],
                                 toggles_per_pair=cm["toggles_per_pair"]), methods={})
        for method in plan["methods"]:
            pts = []
            for lam in grid:
                rid = f"{ds}-s0-{SHORT[method]}-l{lam:g}"
                run = load_run(SWEEPS / rid)
                if run["row"].get("run_id") != rid:
                    out["problems"].append(f"{rid}: registry_row run_id {run['row'].get('run_id')!r}")
                errs = check_discovery(run, control, method, lam, control_id, epochs)
                out["problems"] += [f"{rid}: {e}" for e in errs]
                pts.append(point(run, control, lam))
            best = select(pts)
            smallest = min(pts, key=lambda p: p["lambda"])
            dsum["methods"][method] = dict(
                points=pts, selected=best and best["run_id"],
                selected_lambda=best and best["lambda"],
                accepted_reference="candidate" if best else "control",
                at_top_of_grid=bool(best) and best["lambda"] == max(grid),
                extension_triggered=not smallest["within_1pp"],
                descriptive=dict(within_0_5pp=(select(pts, "within_0_5pp") or {}).get("run_id"),
                                 within_0pp=(select(pts, "within_0pp") or {}).get("run_id")))
            if best:
                candidates.setdefault(ds, {})[method] = best["lambda"]
        out["datasets"][ds] = dsum
    return out, candidates


def markdown(s):
    lines = ["# Step 2.5 discovery summary (seed 0, validation)", "",
             "Generated by `scripts/summarize_penalty_discovery.py`. Logical settled toggles of the",
             "hard network across adjacent validation images; not power or energy. One discovery",
             "seed: candidates still need confirmation on seeds 1-4 (Step 2.6).", "",
             f"Selection rule: {s['selection_rule']}", ""]
    for ds, d in s["datasets"].items():
        c = d["control"]
        lines += [f"## {ds}", "",
                  f"Control `{c['run_id']}`: hard {c['correct']}/{c['eval_n']} = "
                  f"{c['hard_accuracy_pct']:.2f}%, toggle rate {c['hard_toggle_rate']:.6f} "
                  f"({c['toggles_per_pair']:.1f} toggles per image pair).", "",
                  "| Method | λ (λ_max for C) | Hard acc (%) | Loss (pp) | Toggle rate | Reduction (%) | ≤1 pp | Selected |",
                  "|---|---:|---:|---:|---:|---:|:---:|:---:|"]
        for method, md in d["methods"].items():
            for p in md["points"]:
                lines.append(f"| {LABEL[method]} | {p['lambda']:g} | {p['hard_accuracy_pct']:.2f} | "
                             f"{p['accuracy_loss_pp']:+.2f} | {p['hard_toggle_rate']:.4f} | "
                             f"{p['switching_reduction_pct']:.2f} | {'yes' if p['within_1pp'] else 'no'} | "
                             f"{'**yes**' if p['run_id'] == md['selected'] else ''} |")
        lines.append("")
        for method, md in d["methods"].items():
            note = []
            if md["at_top_of_grid"]:
                note.append("selected value is the largest grid value")
            if md["extension_triggered"]:
                note.append("smallest λ fails the budget: weaker grid triggered")
            lines.append(f"- {LABEL[method]}: selected {md['selected'] or 'none (control stays reference)'}"
                         + (f" ({'; '.join(note)})" if note else ""))
        lines.append("")
    lines += ["## Checks", "",
              "No problems found." if not s["problems"] else "\n".join(f"- {p}" for p in s["problems"]), ""]
    return "\n".join(lines)


def fill_registry(path, s):
    """Fill derived columns for discovery rows; every other cell is preserved."""
    text = path.read_text()
    rows = list(csv.DictReader(io.StringIO(text)))
    fields = next(csv.reader(io.StringIO(text)))
    pts = {p["run_id"]: p for d in s["datasets"].values() for md in d["methods"].values() for p in md["points"]}
    for r in rows:
        p = pts.get(r["run_id"])
        if p:
            r["accuracy_loss_pp"] = f"{p['accuracy_loss_pp']:.2f}"
            r["switching_reduction_pct"] = f"{p['switching_reduction_pct']:.4f}"
            r["within_1pp"] = str(p["within_1pp"]).lower()
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue())
    return sum(r["run_id"] in pts for r in rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-registry", action="store_true", help="do not fill run_registry.csv")
    args = ap.parse_args()
    s, candidates = summarize(load(PLAN))
    od = RESULTS / "02_penalty_sweeps"
    (od / "discovery_summary_v1.json").write_text(json.dumps(s, indent=2) + "\n")
    (od / "discovery_summary_v1.md").write_text(markdown(s))
    (od / "discovery_candidates_v1.json").write_text(json.dumps(candidates, indent=2) + "\n")
    n = 0 if args.no_registry else fill_registry(RESULTS / "run_registry.csv", s)
    print(json.dumps(dict(problems=len(s["problems"]), registry_rows_filled=n, candidates=candidates)))
    if s["problems"]:
        raise SystemExit("problems found: " + "; ".join(s["problems"][:5]))


if __name__ == "__main__":
    main()
