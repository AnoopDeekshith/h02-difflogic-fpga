"""Summarize Dec-28 Step 2.6 repeated-seed confirmation of the discovery candidates.

For every dataset/method in discovery_candidates_v1.json whose confirmatory runs exist,
pairs each seed's candidate (<ds>-s<seed>-<A|B|C>-l<lambda>) with that seed's own lambda-0
control (<ds>-s<seed>-ctrl-l0). Each pair must share split, initial parameters,
connectivity, every epoch's data order and the validation order; both must be complete
60-epoch validation-only runs with oracle agreement. Method C must equal its control in
epochs 1-12 (lambda_e = 0).

Reports per-seed paired loss (integer counts) and switching reduction (total toggles), the
mean and sample SD (n = 4; descriptive, no significance claim), seeds within 1 pp, whether
every reduction is positive, and the Step 2.7 decision-matrix label. Candidates are not
retuned here. Methods whose runs are absent are listed as pending.

Writes results/research_dec28/03_confirmatory/confirmatory_summary_v1.{json,md} and fills
the derived registry columns for confirmatory candidate rows.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.summarize_penalty_discovery import (  # noqa: E402
    LABEL, MATCH_KEYS, RESULTS, SHORT, SWEEPS, WARMUP_KEYS, check_common, fill_registry, load,
    load_run, point)

CANDIDATES = RESULTS / "02_penalty_sweeps/discovery_candidates_v1.json"
OUT = RESULTS / "03_confirmatory"
SEEDS = (1, 2, 3, 4)
EPOCHS = 60


def check_pair(run, control, ds, seed, method, lam, epochs=EPOCHS):
    """Problems with one confirmatory candidate/control pair; empty means matched and valid."""
    cid = f"{ds}-s{seed}-ctrl-l0"
    errs = check_common(run, epochs) + [f"control: {e}" for e in check_common(control, epochs)]
    cc = control["config"]
    want_c = dict(run_role="confirmatory", seed=seed, epochs=epochs, method="unregularized")
    errs += [f"control config {k}={cc.get(k)!r}" for k, v in want_c.items() if cc.get(k) != v]
    if cc.get("lambda") != 0:
        errs.append(f"control lambda={cc.get('lambda')!r}")
    c, row, crow = run["config"], run["row"], control["row"]
    want = dict(run_role="confirmatory", seed=seed, epochs=epochs, method=method,
                control_run_id=cid, **{"lambda": lam})
    errs += [f"config {k}={c.get(k)!r}, expected {v!r}" for k, v in want.items() if c.get(k) != v]
    if row.get("baseline_run_id") != cid:
        errs.append(f"baseline_run_id={row.get('baseline_run_id')!r}")
    rid = f"{ds}-s{seed}-{SHORT[method]}-l{lam:g}"
    if row.get("run_id") != rid:
        errs.append(f"run_id={row.get('run_id')!r}, expected {rid!r}")
    if crow.get("run_id") != cid:
        errs.append(f"control run_id={crow.get('run_id')!r}")
    errs += [f"{k} missing or empty" for k in MATCH_KEYS if row.get(k) in (None, "") or crow.get(k) in (None, "")]
    errs += [f"{k} differs from control" for k in MATCH_KEYS if row.get(k) != crow.get(k)]
    if run["metrics"].get("opportunities") != control["metrics"].get("opportunities"):
        errs.append("opportunities differ from control")
    h, ch = run["history"], control["history"]
    if len(h) == len(ch) and any(not a.get("order_id") or a.get("order_id") != b.get("order_id")
                                 for a, b in zip(h, ch)):
        errs.append("per-epoch data order differs from control")
    if method == "gradual_batch_mean":
        for e in range(min(round(0.2 * epochs), len(h), len(ch))):
            if h[e].get("lambda_epoch") != 0:
                errs.append(f"epoch {e + 1} lambda_epoch {h[e].get('lambda_epoch')} != 0")
            bad = [k for k in WARMUP_KEYS if h[e].get(k) != ch[e].get(k)]
            if bad:
                errs.append(f"warm-up epoch {e + 1} differs from control in {bad}")
    return errs


def outcome(points):
    """Step 2.7 decision-matrix label from the paired seed points."""
    reductions = [p["switching_reduction_pct"] for p in points]
    within = sum(p["within_1pp"] for p in points)
    if all(r > 0 for r in reductions):
        if within == len(points):
            if all(p["accuracy_loss_pp"] < 0 for p in points):
                return "reduced activity, improved accuracy on every seed"
            return "reduced activity, all seeds within accuracy budget"
        return "reduced activity, budget failed on some seeds: trade-off, not robust accuracy preservation"
    if all(r < 0 for r in reductions):
        return "activity increases"
    return "inconsistent activity change across seeds"


def describe(values):
    return dict(mean=statistics.mean(values), sd=statistics.stdev(values) if len(values) > 1 else None)


def summarize(candidates):
    out = dict(protocol_id="dec28-penalty-v1", partition="validation", seeds=list(SEEDS),
               note="paired against each seed's own lambda-0 control; logical settled toggles, "
                    "not power or energy; n=4 descriptive statistics",
               datasets={}, pending=[], problems=[])
    for ds, per_method in candidates.items():
        dsum = dict(methods={})
        for method, lam in per_method.items():
            rids = [f"{ds}-s{s}-{SHORT[method]}-l{lam:g}" for s in SEEDS]
            if not all((SWEEPS / r / "status.json").exists() for r in rids):
                out["pending"].append(f"{ds} {method} lambda {lam:g}")
                continue
            pts = []
            for seed, rid in zip(SEEDS, rids):
                run, control = load_run(SWEEPS / rid), load_run(SWEEPS / f"{ds}-s{seed}-ctrl-l0")
                out["problems"] += [f"{rid}: {e}" for e in check_pair(run, control, ds, seed, method, lam)]
                p = point(run, control, lam)
                cm = control["metrics"]
                p.update(seed=seed, control_run_id=f"{ds}-s{seed}-ctrl-l0", control_correct=cm["correct"],
                         control_hard_accuracy_pct=100 * cm["correct"] / cm["eval_n"],
                         control_toggles_per_pair=cm["toggles_per_pair"],
                         control_hard_total_toggles=cm["hard_total_toggles"])
                pts.append(p)
            loss = [p["accuracy_loss_pp"] for p in pts]
            red = [p["switching_reduction_pct"] for p in pts]
            dsum["methods"][method] = dict(
                **{"lambda": lam}, n=len(pts), points=pts,
                accuracy_loss_pp=describe(loss), switching_reduction_pct=describe(red),
                control_hard_accuracy_pct=describe([p["control_hard_accuracy_pct"] for p in pts]),
                method_hard_accuracy_pct=describe([p["hard_accuracy_pct"] for p in pts]),
                control_toggles_per_pair=describe([p["control_toggles_per_pair"] for p in pts]),
                method_toggles_per_pair=describe([p["toggles_per_pair"] for p in pts]),
                seeds_within_1pp=sum(p["within_1pp"] for p in pts),
                all_reductions_positive=all(r > 0 for r in red), outcome=outcome(pts))
        out["datasets"][ds] = dsum
    return out


def markdown(s):
    f = lambda d, nd=2: f"{d['mean']:.{nd}f} ± {d['sd']:.{nd}f}"  # noqa: E731
    lines = ["# Step 2.6 repeated-seed confirmation (seeds 1-4, validation)", "",
             "Generated by `scripts/summarize_penalty_confirmatory.py`. Each seed is paired with its",
             "own λ=0 control. Settled logical toggles across adjacent validation images; not power",
             "or energy. n = 4: mean ± sample SD is descriptive, not a significance test. λ values were",
             "fixed on seed-0 discovery and not retuned.", "",
             "| Dataset | Method | λ | n | Control hard acc (%) | Method hard acc (%) | Loss (pp) | Reduction (%) | Toggles/pair (control → method) | Seeds ≤1 pp | Outcome |",
             "|---|---|---:|---:|---:|---:|---:|---:|---|:---:|---|"]
    for ds, d in s["datasets"].items():
        for method, m in d["methods"].items():
            lines.append(f"| {ds} | {LABEL[method]} | {m['lambda']:g} | {m['n']} | "
                         f"{m['control_hard_accuracy_pct']['mean']:.2f} | {m['method_hard_accuracy_pct']['mean']:.2f} | "
                         f"{f(m['accuracy_loss_pp'])} | {f(m['switching_reduction_pct'])} | "
                         f"{m['control_toggles_per_pair']['mean']:.0f} → {m['method_toggles_per_pair']['mean']:.0f} | "
                         f"{m['seeds_within_1pp']}/{m['n']} | {m['outcome']} |")
    lines += ["", "## Per-seed points", "",
              "| Dataset | Method | Seed | Control correct | Method correct | Loss (pp) | Reduction (%) | ≤1 pp |",
              "|---|---|---:|---:|---:|---:|---:|:---:|"]
    for ds, d in s["datasets"].items():
        for method, m in d["methods"].items():
            for p in m["points"]:
                lines.append(f"| {ds} | {LABEL[method]} | {p['seed']} | {p['control_correct']} | {p['correct']} | "
                             f"{p['accuracy_loss_pp']:+.2f} | {p['switching_reduction_pct']:.2f} | "
                             f"{'yes' if p['within_1pp'] else 'no'} |")
    lines += ["", "## Pending", "", "\n".join(f"- {x}" for x in s["pending"]) or "None.", "",
              "## Checks", "", "No problems found." if not s["problems"] else
              "\n".join(f"- {p}" for p in s["problems"]), ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-registry", action="store_true", help="do not fill run_registry.csv")
    args = ap.parse_args()
    s = summarize(load(CANDIDATES))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "confirmatory_summary_v1.json").write_text(json.dumps(s, indent=2) + "\n")
    (OUT / "confirmatory_summary_v1.md").write_text(markdown(s))
    n = 0 if args.no_registry else fill_registry(RESULTS / "run_registry.csv", s)
    print(json.dumps(dict(problems=len(s["problems"]), pending=s["pending"], registry_rows_filled=n)))
    if s["problems"]:
        raise SystemExit("problems found: " + "; ".join(s["problems"][:5]))


if __name__ == "__main__":
    main()
