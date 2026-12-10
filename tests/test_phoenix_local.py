import json
from pathlib import Path

import pytest

from scripts.phoenix_local import adapt, local_address


def test_existing_runs_preserve_evidence_without_inventing_metrics_or_parents():
    source = json.loads(Path("docs/evidence/audit/evaluation/sdk-runs.json").read_text())
    spans = adapt(source)
    assert len(spans) == 36
    for row, span in zip(source["runs"], spans, strict=True):
        run = row["run"]
        assert span["start_time"] == run["start_time"]
        assert span["end_time"] == run["end_time"]
        assert span["parent_id"] is None
        assert json.loads(span["attributes"]["input.value"]) == run["inputs"]
        assert json.loads(span["attributes"]["output.value"]) == run["outputs"]
        assert not any("token" in key or "cost" in key for key in span["attributes"])
        assert span["attributes"]["metadata"]["langsmith_run_id"] == run["id"]


def test_local_only_and_no_invented_trace_hierarchy():
    local_address(("127.0.0.1", 6006))
    local_address(("::1", 6006))
    with pytest.raises(RuntimeError):
        local_address(("192.0.2.1", 6006))
    with pytest.raises(ValueError):
        local_address(("remote.example", 6006))
    with pytest.raises(ValueError, match="raíz"):
        adapt({"runs": [{"run": {"parent_run_id": "unknown"}}]})
