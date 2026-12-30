"""Build paper figures and paired evidence from the accepted saved registries.

Run from the project root with python docs/manuscript/make_figures.py.
No training or inference is performed.
"""
import csv
import json
from pathlib import Path
from statistics import mean, stdev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = Path("results/research_dec28")
ANALYSIS = ROOT / "figures/abc_analysis_v1"
TEST = ROOT / "04_heldout/official_test_v1"
DATASETS = ("mnist", "fashion")
NAMES = {"mnist": "MNIST", "fashion": "Fashion-MNIST"}
LABELS = {"ctrl": "Control", "A": "Fixed batch mean", "B": "Adjacent difference", "C": "Gradual batch mean"}
COLORS = {"ctrl": "#333333", "A": "#00519c", "B": "#b44010", "C": "#007559"}
MARKERS = {"ctrl":"x", "A": "o", "B": "s", "C": "^"}
SEEDS = (1, 2, 3, 4)


def csv_rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def pairs():
    data = []
    for part, path in [("validation", ROOT / "run_registry.csv"),
                       ("test", TEST / "test_registry.csv")]:
        registry = {r["run_id"]: r for r in csv_rows(path)}
        for d in DATASETS:
            for seed in SEEDS:
                ctrl = registry[f"{d}-s{seed}-ctrl-l0"]
                for method, coefficient in (("A", "0.1"), ("B", "0.03"), ("C", "0.3")):
                    if part == "test" and (method == "B" or (method == "A" and d == "fashion")):
                        continue
                    run = registry[f"{d}-s{seed}-{method}-l{coefficient}"]
                    assert all(int(r["eval_n"]) == 10000 for r in (ctrl, run))
                    if part == "test":
                        assert all(int(r["opportunities"]) == 479952000 for r in (ctrl, run))
                    else:
                        assert all(int(r["num_gates"]) == 48000 and np.isclose(
                            float(r["hard_toggle_rate"]), int(r["hard_total_toggles"])/479952000)
                            for r in (ctrl, run))
                    if part == "validation":
                        assert ctrl["eval_order_id"] == run["eval_order_id"]
                        assert ctrl["connectivity_hash"] == run["connectivity_hash"]
                        assert ctrl["init_hash"] == run["init_hash"]
                    c, m = int(ctrl["correct"]), int(run["correct"])
                    ct, mt = int(ctrl["hard_total_toggles"]), int(run["hard_total_toggles"])
                    data.append(dict(partition=part, dataset=d, seed=seed, method=method,
                        coefficient=coefficient, control_id=ctrl["run_id"], candidate_id=run["run_id"],
                        control_correct=c, candidate_correct=m, control_transitions=ct, candidate_transitions=mt,
                        loss_pp=(c-m)/100, reduction_pct=100*(ct-mt)/ct, within_budget=c-m<=100))
    assert len(data) == 36
    recorded = {r['run_id']: r for r in csv_rows(ANALYSIS / 'paired_comparisons.csv')}
    for row in data:
        if row['partition'] == 'validation':
            accepted = recorded[row['candidate_id']]
            for field in ('loss_pp', 'reduction_pct'):
                source = 'accuracy_loss_pp' if field == 'loss_pp' else 'switching_reduction_pct'
                assert np.isclose(row[field], float(accepted[source]), rtol=0, atol=1e-10)
    test_summary = json.loads((TEST / "summary.json").read_text())
    for group in test_summary["groups"]:
        method = {"batch_mean": "A", "gradual_batch_mean": "C"}[group["method"]]
        records = [r for r in data if r["partition"] == "test" and r["dataset"] == group["dataset"]
                   and r["method"] == method]
        for field, key in (("loss_pp", "accuracy_loss_pp"), ("reduction_pct", "switching_reduction_pct")):
            values = [r[field] for r in records]
            assert np.isclose(mean(values), group[key]["mean"], atol=1e-10, rtol=0)
            assert np.isclose(stdev(values), group[key]["sd"], atol=1e-10, rtol=0)
    return data


def write_tables(data):
    with (HERE/"paired_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=data[0].keys())
        w.writeheader()
        w.writerows(data)
    for part in ("validation", "test"):
        for d in DATASETS:
            for m in ("A", "B", "C"):
                group = [r for r in data if (r["partition"],r["dataset"],r["method"]) == (part,d,m)]
                if not group:
                    continue
                assert [r["seed"] for r in group] == list(SEEDS)
                fields = ("control_correct", "candidate_correct", "control_transitions",
                          "candidate_transitions", "loss_pp", "reduction_pct")
                values = [[r[k] for r in group] for k in fields]
                print(part, d, m, [round(mean(v), 5) for v in values],
                      [round(stdev(v), 5) for v in values[-2:]], sum(r["within_budget"] for r in group))


def selection_evidence(rows):
    """Recompute frozen selection with all 36 validation pairs, including Digits."""
    registry = {r["run_id"]: r for r in csv_rows(ROOT / "run_registry.csv")}
    freeze = json.loads((ROOT.parent / "selection.json").read_text())
    groups = freeze["decision"]["groups"]
    records = []
    for group in groups:
        dataset = group["dataset"]
        method = group["label"]
        coefficient = group["coefficient"]
        pairs = []
        for p in group["points"]:
            control = registry[p["control_run_id"]]
            trial = registry[p["run_id"]]
            for key in ("seed", "eval_n", "eval_order_id", "init_hash", "connectivity_hash", "split_id"):
                assert control[key] == trial[key], (p["run_id"], key)
            n, c, m = int(control["eval_n"]), int(control["correct"]), int(trial["correct"])
            ct, mt = int(control["hard_total_toggles"]), int(trial["hard_total_toggles"])
            assert (n, c, m, ct, mt) == (p["eval_n"], p["control_correct"], p["correct"],
                                          p["control_toggles"], p["toggles"])
            passed = 100*(c-m) <= n and mt < ct
            pairs.append(passed)
            records.append(dict(dataset=dataset, seed=p["seed"], method=method, coefficient=coefficient,
                control_id=control["run_id"], candidate_id=trial["run_id"], examples=n,
                control_correct=c, candidate_correct=m, control_transitions=ct, candidate_transitions=mt,
                loss_pp=100*(c-m)/n, reduction_pct=100*(ct-mt)/ct, pass_both=passed))
        assert all(pairs) == group["eligible"] and len(pairs) == 4
    assert len(records) == 36
    assert {g["label"] for g in groups if g["eligible"] and g["dataset"]=="digits"} == {"C"}
    assert [g["label"] for g in groups if g["eligible"] and g["dataset"]=="fashion"] == ["C"]
    assert {g["label"] for g in groups if g["eligible"] and g["dataset"]=="mnist"} == {"A", "C"}
    for row in rows:
        if row["partition"] == "validation":
            p = next(r for r in records if r["candidate_id"] == row["candidate_id"])
            for field in ("loss_pp", "reduction_pct"):
                assert np.isclose(p[field],row[field],rtol=0,atol=1e-10)
    with (HERE / "selection_pairs.csv").open("w", newline="") as f:
        out = csv.DictWriter(f, fieldnames=records[0].keys())
        out.writeheader()
        out.writerows(records)

    screen = []
    for d in ("mnist", "fashion", "digits"):
        ctrl = registry[f"{d}-s0-baseline01"]
        n, c, ct = int(ctrl["eval_n"]), int(ctrl["correct"]), int(ctrl["hard_total_toggles"])
        for method in ("A","B","C"):
            candidates = []
            for lam in (0.01,0.03,0.1,0.3):
                r = registry[f"{d}-s0-{method}-l{lam:g}"]
                m, mt = int(r["correct"]), int(r["hard_total_toggles"])
                assert int(r["eval_n"]) == n
                candidates.append(dict(dataset=d, method=method, coefficient=lam, control_id=ctrl["run_id"],
                    candidate_id=r["run_id"], examples=n, control_correct=c, candidate_correct=m,
                    control_transitions=ct, candidate_transitions=mt, loss_pp=100*(c-m)/n,
                    reduction_pct=100*(ct-mt)/ct, within_budget=100*(c-m)<=n))
            chosen = min((r for r in candidates if r["within_budget"]),
                         key=lambda r: (r["candidate_transitions"],-r["candidate_correct"],r["coefficient"]))
            assert chosen["coefficient"] == next(g["coefficient"] for g in groups
                                                   if g["dataset"]==d and g["label"]==method)
            for row in candidates:
                row["selected"] = row == chosen
            screen.extend(candidates)
    assert len(screen) == 36
    with (HERE/"discovery_grid.csv").open("w",newline="") as f:
        w = csv.DictWriter(f,fieldnames=screen[0].keys())
        w.writeheader()
        w.writerows(screen)
    print("Checked 36 screening points and 36 independent-seed validation comparisons, including Digits.")


def plots(data):
    plt.rcParams.update({"font.size": 8.5, "font.family": "DejaVu Sans", "axes.linewidth": 0.65,
                         "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.5), sharex=True, sharey=True)
    for ax,d in zip(axes,DATASETS):
        ax.axvspan(1.0,1.65,color="#eeeeee",zorder=0)
        ax.axvline(1, ls="--", lw=0.9, color="#4b4b4b")
        ax.axvline(0, lw=0.5, color="#aaaaaa")
        ax.set(title=NAMES[d], xlim=(-.55,1.65), ylim=(3,30), xlabel="Accuracy loss (percentage points)")
        ax.set_xticks([-.5,0,.5,1,1.5])
        ax.set_yticks([5,10,15,20,25,30])
        ax.grid(axis="y",color="#dedede",lw=.5)
        assert all(ax.get_xlim()[0] < r["loss_pp"] < ax.get_xlim()[1] and
                   ax.get_ylim()[0] < r["reduction_pct"] < ax.get_ylim()[1]
                   for r in data if r["partition"] == "validation" and r["dataset"] == d)
        for method in ("A","B","C"):
            g=[r for r in data if r["dataset"]==d and r["method"]==method and r["partition"]=="validation"]
            ax.scatter([r["loss_pp"] for r in g],[r["reduction_pct"] for r in g],s=27,
                       marker=MARKERS[method],color=COLORS[method],label=LABELS[method],
                       edgecolors="white",linewidths=.45,zorder=3)
    axes[0].set_ylabel("Transition reduction (%)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False)
    fig.subplots_adjust(left=.085,right=.985,bottom=.30,top=.84,wspace=.09)
    fig.savefig(HERE/"validation.pdf",metadata={"CreationDate":None})
    plt.close(fig)
    layers=csv_rows(ANALYSIS/"layer_diagnostics.csv")
    fig,axes=plt.subplots(1,2,figsize=(7.0,2.5),sharex=True,sharey=True)
    for ax,d in zip(axes,DATASETS):
        for m in ("ctrl","A","B","C"):
            vals=[]
            for layer in range(1,7):
                g=[float(r["toggle_rate"]) for r in layers if r["dataset"]==d and int(r["layer"])==layer
                   and r["run_id"].split("-")[2]==m]
                assert len(g)==4
                vals.append(mean(g))
            ax.plot(range(1,7),vals,color=COLORS[m],marker=MARKERS[m],markersize=4.2,
                    lw=1.1,ls={"ctrl":"-","A":"--","B":":","C":"-."}[m],label=LABELS[m])
        ax.set(title=NAMES[d],xlabel="Logic layer",xticks=range(1,7),ylim=(.08,.47))
        ax.grid(axis="y",lw=.5,color="#dddddd")
    axes[0].set_ylabel("Transitions per gate per pair")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False)
    fig.subplots_adjust(left=.085,right=.985,bottom=.30,top=.84,wspace=.09)
    fig.savefig(HERE/"layers.pdf",metadata={"CreationDate":None})
    plt.close(fig)


if __name__=="__main__":
    results = pairs()
    selection_evidence(results)
    write_tables(results)
    plots(results)






