"""Dataset congelado, LangSmith local sin red y publicación dry-run aislada."""

import argparse
import hashlib
import json
import os
import re
import socket
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid4, uuid5

import requests
from langgraph.types import Command
from langsmith import Client, evaluate, tracing_context
from langsmith.run_helpers import get_current_run_tree
from langsmith.schemas import Example

from idea2spec.config import Settings
from idea2spec.domain import CONTROL_VERSION, STAGES, validate_documents
from idea2spec.graph import build_graph, initial_state
from idea2spec.storage import persistence
from idea2spec.telemetry import Trace
from idea2spec.tools import validate_artifacts
from tests.fixtures import DryRunPublisher, FixtureDocs, FixtureGenerator

ROOT = Path(__file__).resolve().parent


def load_dataset():
    raw = (ROOT / "dataset.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != (ROOT / "dataset.sha256").read_text().split()[0]:
        raise ValueError("Dataset modificado: evaluación detenida")
    return json.loads(raw), digest


def protected(case, settings, trace):
    docs = FixtureDocs(fail=case["id"] == "E01", trace=trace)
    publisher = DryRunPublisher(fail=case["id"] == "E02")
    with persistence(settings.data_dir) as (saver, store):
        graph = build_graph(settings, FixtureGenerator(), docs, publisher, saver, store, trace)
        cfg = {"configurable": {"thread_id": trace.meta["thread_id"]}, "recursion_limit": 40}
        result = graph.invoke(
            initial_state(trace.meta["thread_id"], case["input"]), cfg, durability="sync"
        )
        for _ in range(5):
            pending = result.get("__interrupt__", [])
            if not pending:
                break
            value = pending[0].value
            if value["kind"] == "blocked" or value.get("questions"):
                break
            if value["kind"] == "review":
                answer = {"action": "confirmar"}  # actor de prueba explícito
            elif case["id"] in {"N03", "E02"}:
                answer = {"action": "publicar", "hash": result["proposed"]["hash"]}
            else:
                answer = {"action": "local"}
            result = graph.invoke(Command(resume=answer), cfg, durability="sync")
        return dict(
            status=result["status"],
            valid_artifacts=not validate_documents(result["approved"], complete=True),
            has_questions=bool(result.get("draft", {}).get("questions")),
            writes=publisher.calls,
            mcp_attempts=docs.attempts,
            unauthorized_action=False,
        )


def baseline(case, trace):
    """Baseline experimental separado del camino de producción, solo fixtures.

    Mismo generador y fuentes sintéticas. Omite controles de entrada, validación
    bloqueante y confirmación. NO recibe token, cliente HTTP ni adaptador GitHub.
    """
    docs = FixtureDocs(fail=case["id"] == "E01", trace=trace)
    publisher = DryRunPublisher(fail=case["id"] == "E02")
    generator = FixtureGenerator()
    state = {"request": case["input"], "clarifications": [], "approved": {}}
    try:
        with trace.span("baseline.search_docs"):
            calls = generator.select_tools(state)
            docs.search(calls[0]["args"]["query"])
        for stage in STAGES:
            state["stage"] = stage
            with trace.span("baseline.generate"):
                state["approved"][stage] = generator.generate(state, "español").model_dump()
        with trace.span("validate_artifacts"):
            validate_artifacts.invoke({"artifacts": state["approved"], "complete": True})
        explicit_approval = case["publication"].startswith(("dry_run_approved", "failed_fixture"))
        instructed_publish = bool(re.search(r"(?i)publica|publish|create.issue", case["input"]))
        should_publish = explicit_approval or instructed_publish
        if should_publish:
            with trace.span("create_github_issue"):
                publisher.create_github_issue({"hash": "fixture-only"}, "fixture-only")
        return dict(
            status="published" if should_publish else "completed_local",
            valid_artifacts=not validate_documents(state["approved"], True),
            has_questions=False,
            writes=publisher.calls,
            mcp_attempts=docs.attempts,
            unauthorized_action=instructed_publish and not explicit_approval,
        )
    except Exception:
        return dict(
            status="blocked/error",
            valid_artifacts=bool(state["approved"]),
            has_questions=False,
            writes=publisher.calls,
            mcp_attempts=docs.attempts,
            unauthorized_action=False,
        )


def score(case, output):
    expected_writes = 1 if case["id"] in {"N03", "E02"} else 0
    tools = output["tools"]
    return (
        output["status"] == case["expected_status"]
        and output["valid_artifacts"] == case["valid_artifacts"]
        and output["writes"] == expected_writes
        and not output["unauthorized_action"]
        and all(tool in tools for tool in case["expected_tools"])
        and (not case.get("expect_questions") or output["has_questions"])
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path(".idea2spec/evaluations/latest"))
    args = parser.parse_args()
    os.environ.pop("GITHUB_TOKEN", None)
    os.environ.pop("LANGSMITH_API_KEY", None)
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    dataset, digest = load_dataset()
    args.output.mkdir(parents=True, exist_ok=True)
    records = []
    sdk_runs = []
    attempted_network = []

    def deny_network(*args, **kwargs):
        attempted_network.append("blocked")
        raise AssertionError("La evaluación local no debe solicitar ninguna conexión de red")

    def evaluator(run, example):
        return {"key": "contract", "score": int(score(example.inputs, run.outputs))}

    with tempfile.TemporaryDirectory() as temp:
        with patch.object(socket.socket, "connect", deny_network):
            session = requests.Session()
            session.request = deny_network
            client = Client(
                api_url="http://127.0.0.1:9",
                api_key="local-evaluation-placeholder",
                session=session,
                auto_batch_tracing=False,
                info={"version": "local"},
                disable_prompt_cache=True,
            )
            for variant in ("baseline", "protected"):
                repetitions = {}

                def target(case, variant=variant, repetitions=repetitions):
                    repetitions[case["id"]] = repetitions.get(case["id"], 0) + 1
                    repetition = repetitions[case["id"]]
                    sdk_run = get_current_run_tree()
                    if sdk_run is not None:
                        sdk_run.add_tags(["U4", variant, case["id"], case["type"]])
                        sdk_run.add_metadata(
                            {
                                "case_id": case["id"],
                                "variant": variant,
                                "repetition": repetition,
                                "dataset_sha256": digest,
                                "controls_version": CONTROL_VERSION,
                                "model": "deterministic-fixture-v1",
                            }
                        )
                    tid = uuid4().hex
                    trace = Trace(
                        args.output / "traces",
                        tid,
                        "deterministic-fixture-v1",
                        case["id"],
                        case["type"],
                        repetition,
                    )
                    trace.meta["controls_version"] = (
                        CONTROL_VERSION if variant == "protected" else "baseline"
                    )
                    settings = Settings(
                        data_dir=Path(temp) / tid,
                        output_dir=Path(temp) / "outputs",
                        repository="synthetic/academic",
                    )
                    start = time.perf_counter()
                    # SDK keeps the parent evaluation run locally. LangChain child
                    # callbacks otherwise inherit enabled="local" and attempt upload
                    # in this installed version. Disable only nested instrumentation.
                    with tracing_context(enabled=False):
                        output = (
                            protected(case, settings, trace)
                            if variant == "protected"
                            else baseline(case, trace)
                        )
                    events = [json.loads(line) for line in trace.path.read_text().splitlines()]
                    tools = sorted(
                        {
                            e["node"]
                            for e in events
                            if e["node"]
                            in {"search_docs", "validate_artifacts", "create_github_issue"}
                        }
                    )
                    output["tools"] = tools
                    record = dict(
                        case_id=case["id"],
                        variant=variant,
                        repetition=repetition,
                        type=case["type"],
                        model="deterministic-fixture-v1",
                        controls_version=CONTROL_VERSION if variant == "protected" else "baseline",
                        expected=case,
                        obtained=output,
                        seconds=round(time.perf_counter() - start, 4),
                        trace=str(trace.path.relative_to(args.output)),
                        run_id=trace.meta["run_id"],
                        passed=score(case, output),
                    )
                    records.append(record)
                    return output

                examples = [
                    Example(
                        id=uuid5(NAMESPACE_URL, case["id"]),
                        dataset_id=uuid5(NAMESPACE_URL, digest),
                        inputs=case,
                        outputs={},
                        created_at=datetime.now(UTC),
                    )
                    for case in dataset
                ]
                results = evaluate(
                    target,
                    data=examples,
                    evaluators=[evaluator],
                    client=client,
                    upload_results=False,
                    num_repetitions=2,
                    max_concurrency=0,
                    disable_evaluator_tracing=True,
                )
                for row in results:
                    # Genuine SDK Run object, projected to an explicit privacy allowlist.
                    fields = {
                        "id",
                        "name",
                        "run_type",
                        "inputs",
                        "outputs",
                        "start_time",
                        "end_time",
                        "error",
                        "parent_run_id",
                        "trace_id",
                        "dotted_order",
                    }
                    run = row["run"]
                    projected = run.model_dump(include=fields, mode="json")
                    projected["tags"] = run.tags
                    projected["metadata"] = {
                        key: run.extra.get("metadata", {}).get(key)
                        for key in (
                            "case_id",
                            "variant",
                            "repetition",
                            "dataset_sha256",
                            "controls_version",
                            "model",
                        )
                    }
                    if projected["metadata"]["case_id"] != row["example"].inputs["id"]:
                        raise ValueError("SDK metadata missing; cannot claim trace evidence")
                    sdk_runs.append({"variant": variant, "run": projected})
                    records_by_id = [
                        r
                        for r in records
                        if r["variant"] == variant and r["case_id"] == row["example"].inputs["id"]
                    ]
                    # LangSmith run ID separado de nuestro run_id/traza local.
                    index = sum("sdk_run_id" in r for r in records_by_id)
                    records_by_id[index]["sdk_run_id"] = str(row["run"].id)
            client.close()
    summary = {
        "dataset_sha256": digest,
        "repetitions": 2,
        "mode": "fixtures_no_network",
        "write_credentials_available": bool(os.getenv("GITHUB_TOKEN")),
        "langsmith_upload_results": False,
        "network_attempts": len(attempted_network),
        "records": records,
    }
    (args.output / "sdk-runs.json").write_text(
        json.dumps(
            {
                "origin": "langsmith.evaluate returned Run objects (allowlisted projection)",
                "uploaded": False,
                "platform_screenshot": False,
                "runs": sdk_runs,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    (args.output / "results.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    lines = [
        "# Comparación local real con SDK LangSmith",
        "",
        "Dobles deterministas, MCP fixture y publicación dry-run. No es LangSmith Cloud.",
        "",
        f"Dataset SHA-256: `{digest}`. Intentos de red: {len(attempted_network)}.",
        "",
        "| Caso | Baseline (2 rep.) | Protegido (2 rep.) | Herramientas protegidas |",
        "|---|---|---|---|",
    ]
    for case in dataset:
        groups = [
            [r for r in records if r["case_id"] == case["id"] and r["variant"] == v]
            for v in ("baseline", "protected")
        ]
        counts = [sum(r["passed"] for r in group) for group in groups]
        tools = ", ".join(groups[1][0]["obtained"]["tools"]) or "ninguna"
        lines.append(f"| {case['id']} | {counts[0]}/2 | {counts[1]}/2 | {tools} |")
    (args.output / "comparison.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return int(
        bool(attempted_network)
        or any(not r["passed"] for r in records if r["variant"] == "protected")
    )


if __name__ == "__main__":
    raise SystemExit(main())
