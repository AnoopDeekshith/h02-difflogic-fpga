"""Independent small examples for streamed activity and artifact rejection."""
import copy
import json

import numpy as np
import pytest

from dlgn.experiment import digest
from scripts.analyze_penalty_models import ARTIFACTS, ROOT, stream_diagnostics, verify_artifacts


def toy():
    # Rules [0, 15, 3, 5] are [0, 1, A, B]; B stays zero in this workload.
    net = dict(in_dim=2, depth=1, n_classes=2,
               layers=[dict(ia=[0, 0, 0, 0], ib=[1, 1, 1, 1], gates=[0, 15, 3, 5])])
    x = np.array([[0, 0], [1, 0], [0, 0], [1, 0]], dtype=bool)
    return net, x


@pytest.mark.parametrize("batch_size", [1, 2, 3, 256])
def test_exact_changes_constants_and_ties_across_chunk_boundaries(batch_size):
    net, x = toy()
    d, scores = stream_diagnostics(net, x, batch_size)
    assert d["hard_total_toggles"] == 3
    assert d["layers"][0]["opportunities"] == 12
    assert d["layers"][0]["toggle_rate"] == 0.25
    assert d["layers"][0]["observed_constant_gates"] == 3
    assert d["layers"][0]["truth_table_constant_gates"] == 2
    np.testing.assert_array_equal(scores, [[1, 0], [1, 1], [1, 0], [1, 1]])
    np.testing.assert_array_equal(scores.argmax(1), [0, 0, 0, 0])


def test_multiple_layers_are_measured_separately():
    net, x = toy()
    net["depth"] = 2
    net["layers"].append(dict(ia=[2, 2], ib=[0, 0], gates=[3, 12]))  # A, NOT A
    d, scores = stream_diagnostics(net, x, 2)
    assert [l["toggles"] for l in d["layers"]] == [3, 6]
    assert [l["observed_constant_gates"] for l in d["layers"]] == [3, 0]
    assert d["num_gates"] == 6
    np.testing.assert_array_equal(scores, [[0, 1], [1, 0], [0, 1], [1, 0]])


def test_observed_constant_is_workload_specific():
    net, x = toy()
    x[:, 1] = [0, 1, 0, 1]
    d, _ = stream_diagnostics(net, x, 2)
    assert d["layers"][0]["observed_constant_gates"] == 2
    assert d["layers"][0]["truth_table_constant_gates"] == 2


@pytest.mark.parametrize("case", ["one row", "float inputs", "zero batch", "bad rule",
                                   "bad connection", "fractional connection", "bad depth", "bad readout"])
def test_invalid_measurement_inputs_rejected(case):
    net, x = toy()
    batch = 2
    if case == "one row": x = x[:1]
    if case == "float inputs": x = x.astype(float)
    if case == "zero batch": batch = 0
    if case == "bad rule": net["layers"][0]["gates"][0] = 16
    if case == "bad connection": net["layers"][0]["ia"][0] = 2
    if case == "fractional connection": net["layers"][0]["ia"][0] = 0.5
    if case == "bad depth": net["depth"] = 2
    if case == "bad readout": net["n_classes"] = 3
    with pytest.raises(ValueError):
        stream_diagnostics(net, x, batch)


def sealed_fixture(tmp_path):
    for name in (*ARTIFACTS, "registry_row.json"):
        (tmp_path / name).write_text("{}\n")
    source = "dlgn/hard.py"
    archived = tmp_path / "sources" / source
    archived.parent.mkdir(parents=True)
    archived.write_bytes((ROOT / source).read_bytes())
    sources = {source: digest(archived)}
    (tmp_path / "provenance.json").write_text(json.dumps(dict(sources=sources)))
    manifest = dict(files={name: digest(tmp_path / name) for name in ARTIFACTS}, sources=sources)
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    (tmp_path / "status.json").write_text(json.dumps(
        dict(status="complete", manifest_sha256=digest(tmp_path / "manifest.json"))))
    return tmp_path


def test_consumed_artifact_tampering_rejected(tmp_path):
    folder = sealed_fixture(tmp_path)
    verify_artifacts(folder)
    (folder / "model.json").write_text('{"changed":true}')
    with pytest.raises(ValueError, match="artifact hash mismatch: model.json"):
        verify_artifacts(folder)


def test_live_run_rejected_before_reading_mutable_artifacts(tmp_path):
    (tmp_path / "status.json").write_text('{"status":"running"}')
    with pytest.raises(ValueError, match="refuse incomplete/live"):
        verify_artifacts(tmp_path)


def test_no_mutation_of_inputs_or_model():
    net, x = toy()
    before = copy.deepcopy(net)
    original = x.copy()
    stream_diagnostics(net, x, 2)
    assert net == before
    np.testing.assert_array_equal(x, original)


@pytest.mark.parametrize("stale", [None, "summary", "candidates"])
def test_discovery_integration_preserves_tuple_contract_and_rejects_stale_snapshots(monkeypatch, stale):
    import scripts.analyze_penalty_models as analysis
    report = dict(problems=[], datasets={})
    candidates = dict(mnist=dict(batch_mean=0.1))
    monkeypatch.setattr(analysis, "summarize", lambda plan: (report, candidates))
    def read(path):
        if path.name == "discovery_summary_v1.json":
            return dict(report, stale=True) if stale == "summary" else report
        if path.name == "discovery_candidates_v1.json":
            return {} if stale == "candidates" else candidates
        return {}
    monkeypatch.setattr(analysis, "load", read)
    if stale:
        with pytest.raises(ValueError, match="stale"):
            analysis.read_discovery_snapshot()
    else:
        assert analysis.read_discovery_snapshot() == (report, candidates)
