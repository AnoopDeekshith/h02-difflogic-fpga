"""Audit five new Digits controls without training or reserved/test inference."""
import argparse
import csv
import json
import math
from pathlib import Path
import statistics
import sys

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dlgn.experiment import array_identity, digest  # noqa: E402
from dlgn.model import DLGN  # noqa: E402
from scripts.analyze_penalty_models import stream_diagnostics, verify_artifacts  # noqa: E402
from scripts.run_digits_penalty_training import OUT, PROTOCOL, load_data, validate_config  # noqa: E402

RESULT = ROOT / "results/research_dec28/01_benchmarks/digits_baseline"


def check_run(folder, seed):
    hashes = verify_artifacts(folder)
    c = json.loads((folder / "config.json").read_text()); validate_config(c)
    if (c["run_role"], c["seed"], c["epochs"], c["method"]) != ("baseline", seed, 60, "unregularized"):
        raise ValueError("Not the specified 60-epoch baseline control")
    history = json.loads((folder / "history.json").read_text())
    metrics = json.loads((folder / "metrics.json").read_text())
    row = json.loads((folder / "registry_row.json").read_text())
    if len(history) != 60 or [r["epoch"] for r in history] != list(range(1, 61)) or metrics["test_evaluated"] is not False:
        raise ValueError("Incomplete history or reserved/test evaluation")
    if any(history[-1].get(k) != v for k, v in metrics.items()):
        raise ValueError("Metrics differ from final epoch")
    _, _, xv, yv, splits, metadata = load_data(c)
    if json.loads((folder / "dataset.json").read_text()) != metadata:
        raise ValueError("Raw dataset/encoding identity differs")
    np.testing.assert_array_equal(np.load(folder / "x_validation_bits.npy", allow_pickle=False), xv)
    np.testing.assert_array_equal(np.load(folder / "y_validation.npy", allow_pickle=False), yv)
    saved = np.load(folder / "split_indices.npz", allow_pickle=False)
    for name, values in splits.items(): np.testing.assert_array_equal(saved[name], values)
    if row["split_id"] != array_identity(np.concatenate([splits[k] for k in ("train", "validation", "reserved")])):
        raise ValueError("Split identity differs")
    model = DLGN(192, 1000, 4, 10, 10, seed=seed)
    init = array_identity(np.concatenate([p.detach().numpy().ravel() for p in model.parameters()]))
    wiring = array_identity(np.concatenate([v.numpy() for l in model.layers for v in (l.ia, l.ib)]))
    if row["init_hash"] != init or row["connectivity_hash"] != wiring:
        raise ValueError("Seed initialization/wiring identity differs")
    gen = torch.Generator().manual_seed(seed)
    for h in history:
        order = torch.randperm(1077, generator=gen)
        if h["order_id"] != array_identity(order.numpy()) or h["lambda_epoch"] != 0 or h["weighted_penalty"] != 0:
            raise ValueError("Training order or zero-penalty control differs")
    checkpoint_hash = digest(folder / "checkpoint.pt")
    if checkpoint_hash != json.loads((folder / "checkpoint_manifest.json").read_text())["sha256"]:
        raise ValueError("Checkpoint digest differs")
    checkpoint = torch.load(folder / "checkpoint.pt", weights_only=True, map_location="cpu")
    if checkpoint["completed_epochs"] != 60 or checkpoint["config"] != c or checkpoint["history"] != history:
        raise ValueError("Checkpoint epoch/config/history differs")
    if checkpoint["split_id"] != row["split_id"] or not torch.equal(checkpoint["order_rng"], gen.get_state()):
        raise ValueError("Checkpoint split or order generator differs")
    net = json.loads((folder / "model.json").read_text())
    for i, layer in enumerate(net["layers"]):
        for field in ("ia", "ib"):
            np.testing.assert_array_equal(checkpoint["model"][f"layers.{i}.{field}"].numpy(), layer[field])
        np.testing.assert_array_equal(checkpoint["model"][f"layers.{i}.weights"].argmax(-1).numpy(), layer["gates"])
    diagnostic, scores = stream_diagnostics(net, xv, 256)
    np.testing.assert_array_equal(scores, np.load(folder / "validation_scores.npy", allow_pickle=False))
    np.testing.assert_array_equal(scores.argmax(1), np.load(folder / "validation_classes.npy", allow_pickle=False))
    correct = int(np.count_nonzero(scores.argmax(1) == yv))
    expected = dict(eval_n=270, image_pairs=269, num_gates=4000, correct=correct, opportunities=1076000,
                    hard_total_toggles=diagnostic["hard_total_toggles"],
                    per_layer_toggles=[l["toggles"] for l in diagnostic["layers"]])
    for k,v in expected.items():
        if metrics[k] != v: raise ValueError(f"Golden mismatch: {k}")
    model.load_state_dict(checkpoint["model"]); model.eval()
    with torch.no_grad():
        tensor = torch.from_numpy(xv.astype(np.float32)); model.set_hard(True); logits = model(tensor)
        integer = model.layers[-1].last_out.reshape(270, 10, 100).sum(-1).to(torch.int64).numpy()
        np.testing.assert_array_equal(integer, scores)
        np.testing.assert_array_equal(logits.argmax(1).numpy(), scores.argmax(1))
        model.set_hard(False)
        soft_correct = int(np.count_nonzero(model(tensor).argmax(1).numpy() == yv))
    if soft_correct != metrics["soft_correct"]: raise ValueError("Soft count differs from checkpoint")
    for key,value in dict(hard_accuracy_pct=100*correct/270, soft_accuracy_pct=100*soft_correct/270,
                           hard_toggle_rate=diagnostic["hard_total_toggles"]/1076000,
                           toggles_per_pair=diagnostic["hard_total_toggles"]/269).items():
        if not math.isclose(metrics[key],value,rel_tol=1e-12,abs_tol=1e-12): raise ValueError(key)
    if any(digest(folder/name)!=h for name,h in hashes.items()): raise ValueError("Artifact changed during audit")
    return dict(run_id=folder.name,seed=seed,correct=correct,soft_correct=soft_correct,eval_n=270,
                hard_accuracy_pct=100*correct/270,soft_accuracy_pct=100*soft_correct/270,
                soft_hard_gap_pp=100*(soft_correct-correct)/270,hard_total_toggles=diagnostic["hard_total_toggles"],
                hard_toggle_rate=metrics["hard_toggle_rate"],toggles_per_pair=metrics["toggles_per_pair"],
                layers=diagnostic["layers"],tied_rows=int(np.count_nonzero((scores==scores.max(1,keepdims=True)).sum(1)>1)),
                runtime_s=row["runtime_s"],split_id=row["split_id"],eval_order_id=row["eval_order_id"],
                init_hash=init,connectivity_hash=wiring,checkpoint_sha256=checkpoint_hash,input_sha256=hashes)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=RESULT/'baselines_v1')
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    status=args.out/'status.json';status.write_text('{"status":"running"}\n')
    try:
        torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
        freeze=json.loads((RESULT/'protocol_freeze_v1.json').read_text())
        for p,h in freeze['source_sha256'].items():
            if digest(ROOT/p)!=h: raise ValueError(f"Frozen source changed: {p}")
        for r in freeze['runs']:
            if digest(ROOT/r['config'])!=r['config_sha256']: raise ValueError('Frozen config changed')
        rows=[]
        for seed in range(5):
            r=check_run(OUT/f'digits-s{seed}-baseline01',seed);rows.append(r)
            print(f"checked seed{seed}: {r['correct']}/270 hard, {r['soft_correct']}/270 soft, {r['hard_toggle_rate']:.6f} logical activity",flush=True)
        if len({r['split_id'] for r in rows})!=1 or len({r['eval_order_id'] for r in rows})!=1:
            raise ValueError('Controls do not share the frozen workload')
        if len({r['init_hash'] for r in rows})!=5 or len({r['connectivity_hash'] for r in rows})!=5:
            raise ValueError('Model seeds are not distinct')
        first=json.loads((OUT/'digits-s0-baseline01/history.json').read_text())[0]
        pilot=json.loads((OUT/'digits-s0-pilot01/history.json').read_text())[0]
        if {k:v for k,v in first.items() if k!='seconds'}!={k:v for k,v in pilot.items() if k!='seconds'}:
            raise ValueError('Baseline epoch1 differs from validated pilot')
        registry={r['run_id']:r for r in csv.DictReader((RESULTS_ROOT/'run_registry.csv').open())}
        for r in rows:
            row=registry[r['run_id']]
            if row['status']!='complete' or int(row['correct'])!=r['correct'] or int(row['hard_total_toggles'])!=r['hard_total_toggles']:
                raise ValueError('Registry differs')
        desc=lambda values:dict(mean=statistics.mean(values),sd=statistics.stdev(values))
        result=dict(status='ready_for_independent_verification',protocol_id=PROTOCOL,partition='validation',
                    discovery_control=rows[0],confirmatory_controls=rows[1:],
                    confirmatory_summary={k:desc([r[k] for r in rows[1:]]) for k in ('hard_accuracy_pct','soft_accuracy_pct','hard_toggle_rate','toggles_per_pair')},
                    note='New Digits controls only. Seed0 separate from seed1-4 means. Reserved450 historically inspected, not evaluated. No penalty result, RTL/timing/energy or novelty claim.',
                    sources_sha256={str(p.relative_to(ROOT)):digest(p) for p in (Path(__file__),ROOT/'scripts/run_digits_penalty_training.py',RESULT/'protocol_freeze_v1.json',RESULT/'pilot_equivalence_v1.json')})
        (args.out/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
        lines=['# New Digits baseline controls — awaiting independent verification','','Validation270 images; 4000 gates ×269 pairs. No reserved/test inference.','',
               '| Seed | Role | Soft correct | Hard correct | Hard accuracy (%) | Total logical toggles | Toggles/gate/pair | Runtime (s) |','|---:|---|---:|---:|---:|---:|---:|---:|']
        for r in rows:lines.append(f"| {r['seed']} | {'discovery' if r['seed']==0 else 'confirmatory control'} | {r['soft_correct']} | {r['correct']} | {r['hard_accuracy_pct']:.3f} | {r['hard_total_toggles']} | {r['hard_toggle_rate']:.6f} | {float(r['runtime_s']):.2f} |")
        (args.out/'summary.md').write_text('\n'.join(lines)+'\n')
        status.write_text(json.dumps(dict(status=result['status'],files_sha256={p.name:digest(p) for p in args.out.iterdir() if p.name!='status.json'}),indent=2)+'\n')
    except Exception as exc:
        status.write_text(json.dumps(dict(status='failed',error=f'{type(exc).__name__}: {exc}'))+'\n');raise


RESULTS_ROOT=ROOT/'results/research_dec28'
if __name__=='__main__':main()
