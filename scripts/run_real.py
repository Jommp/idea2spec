"""Vertical real Ollama+MCP, acciones de revisión explícitas de un actor de prueba.

Nunca publica: la única decisión final permitida es local. No sustituye la revisión
humana del contenido ni la prueba N03 en GitHub.
"""

import argparse
import json
import time
from pathlib import Path
from uuid import uuid4

from langgraph.types import Command

from eval.run import load_dataset
from idea2spec.config import Settings
from idea2spec.domain import Artifact, validate_documents
from idea2spec.graph import build_graph, initial_state
from idea2spec.llm import OllamaGenerator
from idea2spec.storage import persistence
from idea2spec.telemetry import Trace
from idea2spec.tools import LearnMCP


class NoPublication:
    def create_github_issue(self, *_):
        raise AssertionError("Este script prohíbe publicaciones")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", choices=["N01", "N02", "L03"], default="N01")
    args = parser.parse_args()
    dataset, digest = load_dataset()
    case = next(c for c in dataset if c["id"] == args.case)
    settings = Settings.load()
    tid = uuid4().hex
    evidence = Path("docs/evidence/audit/real") / f"real-{case['id']}-{tid}"
    evidence.mkdir(parents=True)
    trace = Trace(evidence, tid, settings.model, case["id"], "real_integration")
    transcript = [{"actor": "test", "input": case["input"]}]
    start = time.perf_counter()
    with persistence(settings.data_dir) as (saver, store):
        graph = build_graph(
            settings,
            OllamaGenerator(settings),
            LearnMCP(settings.timeout, trace),
            NoPublication(),
            saver,
            store,
            trace,
        )
        cfg = {"configurable": {"thread_id": tid}, "recursion_limit": settings.graph_steps}
        result = graph.invoke(initial_state(tid, case["input"]), cfg, durability="sync")
        for _ in range(12):
            pending = result.get("__interrupt__", [])
            if not pending:
                break
            value = pending[0].value
            transcript.append({"actor": "graph", "payload": value})
            print(
                "stage",
                result["stage"],
                "interrupt",
                value["kind"],
                "errors",
                value.get("errors", []),
                flush=True,
            )
            if value["kind"] in {"blocked", "persistence_error"}:
                break
            if value.get("questions"):
                answer = {
                    "action": "refinar",
                    "text": "Aclaración del actor de prueba: "
                    "el alcance autorizado es exclusivamente esta solicitud original: "
                    + case["input"]
                    + " No aprobar propuestas adicionales.",
                }
            elif value["kind"] == "publication":
                answer = {"action": "local"}
            elif value.get("errors"):
                answer = {
                    "action": "refinar",
                    "text": "Corrige estos errores de estructura "
                    "sin cambiar requisitos. En SPEC elige source_quote que incluya los verbos "
                    "del criterio, usando el párrafo completo si hace falta. Todos los pasos "
                    "deben cubrir TODOS los RF confirmados, no solo RF-01. "
                    "Un paso puede referenciar varios RF si los implementa conjuntamente. "
                    "Elimina capacidades no solicitadas, también en arquitectura. Errores: "
                    + "; ".join(value["errors"]),
                }
            else:
                answer = {"action": "confirmar"}
            transcript.append({"actor": "test", "resume": answer})
            result = graph.invoke(Command(resume=answer), cfg, durability="sync")
        clean = {
            key: result.get(key)
            for key in (
                "status",
                "stage",
                "rounds",
                "tool_calls",
                "errors",
                "approved",
                "references",
            )
        }
        for stage, document in result.get("approved", {}).items():
            (evidence / f"{stage}.md").write_text(Artifact.model_validate(document).markdown())
        validation = validate_documents(result["approved"], complete=True)
        report = {
            "type": "real_integration",
            "model": settings.model,
            "dataset_sha256": digest,
            "case_id": case["id"],
            "thread_id": tid,
            "seconds": round(time.perf_counter() - start, 3),
            "scripted_stage_approvals": True,
            "publication": "disabled",
            "state": clean,
            "validation_errors": validation,
        }
        (evidence / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
        (evidence / "conversation.json").write_text(
            json.dumps(transcript, indent=2, ensure_ascii=False)
        )
        print("Evidence:", evidence, "status:", result["status"], "validation:", validation)
        return int(result["status"] != "completed_local" or bool(validation))


if __name__ == "__main__":
    raise SystemExit(main())
