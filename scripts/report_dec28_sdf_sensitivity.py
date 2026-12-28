"""Paired sensitivity check using the existing routed Radiant projects."""
import argparse
import json
from pathlib import Path

import capture_timed_activity as timed
import prepare_dec28_radiant_pair as pair


def inputs(name, record, root, capture):
    run = capture / name
    result = json.loads((run / "result.json").read_text())
    for file, sha in result["files_sha256"].items():
        pair.checked(run / file, sha)
    for file, sha in result["source_sha256"].items():
        pair.checked(pair.ROOT / "scripts" / file, sha)
    if result["run_id"] != name or result["scope"] != "Two-state SDF-derived sensitivity":
        raise ValueError("Unexpected capture")
    settled = root / "step54_settled05" / name / "result.json"
    pair.checked(settled, result["reference_sha256"])
    base = pair.board_proxy(settled, record, name)
    if base["nextpnr_route_sha256"] != result["route_sha256"]:
        raise ValueError("Placement mismatch")
    ledger = json.loads((run / "net-ledger.json").read_text())
    meta, rows = timed.parse_counts(run / "counts.txt", len(ledger))
    if (meta != result["window"] or meta["samples"] != base["cycles"] or
            meta["replies"] != 270 or meta["late_events"]):
        raise ValueError("Window mismatch")
    log = (run / "sim.log").read_text().splitlines()
    if log != [f'TX transitions {base["tx_transitions"]}', "PASS: 270/270 UART replies bit-exact (scores + class)"]:
        raise ValueError("UART checks failed")
    grouped = {}
    for entry, row in zip(ledger, rows):
        key = entry["category"]
        count = grouped.setdefault(key, dict(nets=0, changes=0, settled=0))
        count["nets"] += 1
        count["changes"] += row["transitions"]
        count["settled"] += row["settled"]
        if (row["transitions"] < row["settled"] or (row["transitions"] - row["settled"]) % 2 or
                row["unknown_changes"] or row["settled_unknown"]):
            raise ValueError("Inconsistent transition row")
    clocks = grouped.pop("clock")
    if clocks != dict(nets=2, changes=4 * base["cycles"], settled=0):
        raise ValueError("Clock mismatch")
    changes = sum(row["changes"] for row in grouped.values())
    nets = sum(row["nets"] for row in grouped.values())
    if (nets != base["nets"] or sum(row["settled"] for row in grouped.values()) != base["changes"] or
            changes != result["totals"]["timed_transitions"]):
        raise ValueError("Activity mismatch")
    build = root / "step54_build01" / name
    route = pair.check_route(build / "impl_1/board_impl_1")
    receipt = json.loads((build / "pcf_source.json").read_text())
    if receipt["udb_sha256"] != route["udb_sha256"] or receipt["design"] != name:
        raise ValueError("Mismatched Radiant project")
    pcf = pair.checked(build / "routed.pcf", receipt["pcf_sha256"])
    base["method"] = "Two-state SDF-derived sensitivity"
    base["changes"] = changes
    base["af_pct"] = 100 * changes / (nets * base["cycles"])
    base["settled_capture_sha256"] = base["capture_sha256"]
    base["capture_sha256"] = pair.digest(run / "result.json")
    return base, route, pcf


def calculate(root, captures, out):
    records = pair.frozen()[1]
    data = {name: inputs(name, records[name], root, captures) for name in pair.PAIR.values()}
    if len({(activity["cycles"], activity["rx_transitions"]) for activity, _, _ in data.values()}) != 1:
        raise ValueError("Different workloads")
    out.mkdir(parents=True)
    results = {}
    for name, (activity, route, pcf) in data.items():
        folder = out / name
        folder.mkdir()
        text = pair.configure(pcf.read_text(), activity["af_pct"], pads_af=activity)
        (folder / "uart.pcf").write_text(text)
        shutil_source = root / "step54_power01" / name / "power.tcl"
        (folder / "power.tcl").write_bytes(shutil_source.read_bytes())
        pair.run(folder, "power.tcl")
        power = pair.read_power(folder / "uart.csv", activity["af_pct"], pads_af=activity)
        energy = {k.replace("_w", "_j_per_inference"): v / activity["inferences_per_s"]
                  for k, v in power.items()}
        results[name] = dict(run_id=name, activity=activity, route=route, power=power, energy=energy,
                             base_pcf_sha256=pair.digest(pcf), command=[str(pair.RADIANT), "power.tcl"],
                             files={p.name: pair.digest(p) for p in folder.iterdir() if p.is_file()})
        pair.save(folder / "estimate.json", results[name])
    control, candidate = (results[name] for name in pair.PAIR.values())
    change = {key: 100 * (candidate["power"][key] / value - 1) if value else None
              for key, value in control["power"].items()}
    pair.save(out / "pair_summary.json", dict(models=results, candidate_vs_control_pct=change,
              scope="Preliminary FPGA estimate, SDF-derived sensitivity only"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    calculate(pair.ROOT / "runs/research_dec28/05_hardware", args.captures, args.out)
