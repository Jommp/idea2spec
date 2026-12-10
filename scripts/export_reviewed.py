"""Exporta una sesión sintética revisada por operador; nunca modifica el estado."""

import argparse
import json
import re
from datetime import datetime
from pathlib import Path

from eval.run import load_dataset
from idea2spec.domain import Artifact, validate_documents
from idea2spec.storage import persistence, thread_name


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("thread")
    parser.add_argument("--case", choices=["N01", "N02", "L03"], required=True)
    args = parser.parse_args()
    tid = thread_name(args.thread)
    dataset, digest = load_dataset()
    case = next(case for case in dataset if case["id"] == args.case)
    with persistence(Path(".idea2spec")) as (saver, _):
        saved = saver.get_tuple({"configurable": {"thread_id": tid}})
        if saved is None:
            raise ValueError("No existe esa sesión")
        state = saved.checkpoint["channel_values"]
    if state["request"] != case["input"]:
        raise ValueError("La entrada no corresponde al caso congelado; no exportar como ese caso")
    target = Path("docs/evidence") / f"reviewed-{args.case}-{tid}"
    target.mkdir(parents=True, exist_ok=False)
    trace = Path(".idea2spec/traces") / f"{tid}.jsonl"
    records = [json.loads(line) for line in trace.read_text().splitlines()]
    elapsed = (
        datetime.fromisoformat(records[-1]["timestamp"])
        - datetime.fromisoformat(records[0]["timestamp"])
    ).total_seconds()
    (target / trace.name).write_bytes(trace.read_bytes())
    transcript = Path(".idea2spec") / f"manual-{args.case}-terminal.txt"
    if transcript.exists():
        text = transcript.read_text().replace("\r", "")
        text = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", text)
        (target / "terminal.txt").write_text(text)
    for stage, document in state["approved"].items():
        (target / f"{stage}.md").write_text(Artifact.model_validate(document).markdown())
    report = {
        "type": "real_integration_operator_reviewed",
        "case_id": args.case,
        "thread_id": tid,
        "model": records[0]["model"],
        "dataset_sha256": digest,
        "seconds_including_operator_review": round(elapsed, 3),
        "operator": "Codex implementation test operator; not final acceptance by el operador",
        "scripted_stage_approvals": False,
        "publication": "local only",
        "state": {
            key: state.get(key)
            for key in ("status", "stage", "approved", "references", "errors", "clarifications")
        },
        "validation_errors": validate_documents(state["approved"], complete=True),
        "terminal_redaction": "CR and ANSI display escapes removed; synthetic content retained",
    }
    (target / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(target, state["status"], report["validation_errors"])


if __name__ == "__main__":
    main()
