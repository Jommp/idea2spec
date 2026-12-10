"""CLI conversacional; confirmaciones exactas, sin aprobación implícita."""

import argparse
from uuid import uuid4

from langgraph.types import Command

from .config import Settings
from .domain import ControlError, safe_text
from .graph import build_graph, initial_state
from .llm import OllamaGenerator
from .storage import PublicationJournal, persistence, thread_name
from .telemetry import Trace
from .tools import GitHubIssues, LearnMCP


def parse_answer(text, kind):
    value = text.strip()
    if value in {"confirmar", "cancelar", "local", "retomar"}:
        return {"action": value}
    if kind == "publication" and value.startswith("publicar "):
        return {"action": "publicar", "hash": value.removeprefix("publicar ").strip()}
    return {"action": "refinar", "text": value.removeprefix("refinar ")}


def show(payload):
    if payload["kind"] == "review":
        print(f"\nBORRADOR {payload['stage']} (aún no guardado)\n{payload['draft']}")
        print("Dudas:", payload["questions"] or "ninguna")
        if payload.get("references"):
            print("Documentación MCP consultada:")
            for url in payload["references"]:
                print(" -", url)
        print(
            "Revisa alcance y supuestos antes de confirmar; la validación no es semántica completa."
        )
        if payload["stage"] == "SPEC":
            print(
                "Nuevo alcance explícito: refinar requisito: <requisito completo>. "
                "El resto del texto es revisión, no autorización de nuevas capacidades."
            )
    if payload["kind"] == "publication":
        proposed = payload["proposal"]
        if proposed:
            print(f"\nDestino exacto: https://github.com/{proposed['repository']}/issues")
            print(f"Título: {proposed['title']}\nContenido exacto:\n{proposed['body']}")
            print(f"Hash de aprobación: {proposed['hash']}")
        print(payload["message"])
    if payload.get("errors"):
        print("Pendientes:", "; ".join(payload["errors"]))
    print("Acciones:", " | ".join(payload["actions"]))
    if payload["kind"] == "review":
        print(
            "Texto libre aclara/refina; cambios sobre etapas cerradas "
            "requieren cancelar y nueva sesión."
        )


def main():
    parser = argparse.ArgumentParser(description="Idea2Spec · solo datos sintéticos")
    parser.add_argument("--resume", metavar="THREAD_ID")
    parser.add_argument("--graph", action="store_true")
    parser.add_argument("--language", choices=["español", "English"])
    parser.add_argument(
        "--remember-language",
        action="store_true",
        help="Aprueba guardar únicamente la preferencia de idioma entre sesiones",
    )
    args = parser.parse_args()
    thread_id = args.resume or uuid4().hex
    try:
        thread_name(thread_id)
        settings = Settings.load()
        with persistence(settings.data_dir) as (saver, store):
            trace = Trace(settings.data_dir / "traces", thread_id, settings.model)
            graph = build_graph(
                settings,
                OllamaGenerator(settings),
                LearnMCP(settings.timeout, trace),
                GitHubIssues(
                    settings.repository,
                    PublicationJournal(settings.data_dir / "publications.sqlite"),
                    settings.timeout,
                ),
                saver,
                store,
                trace,
            )
            if args.graph:
                print(graph.get_graph().draw_mermaid())
                return 0
            if args.remember_language:
                if not args.language:
                    raise ControlError("--remember-language requiere --language explícito")
                store.put(("local_user", "preferences"), "language", {"value": args.language})
            elif args.language:
                raise ControlError(
                    "Usa --language junto con --remember-language para aprobar preferencia"
                )
            config = {
                "configurable": {"thread_id": thread_id},
                "recursion_limit": settings.graph_steps,
            }
            print(f"Sesión: {thread_id}")
            if args.resume:
                snapshot = graph.get_state(config)
                if not snapshot.values:
                    raise ControlError("No existe checkpoint para ese THREAD_ID")
                print("Estado recuperado:", snapshot.values["status"], snapshot.values["stage"])
                pending = [i for task in snapshot.tasks for i in task.interrupts]
                if pending:
                    payload = pending[0].value
                    show(payload)
                    command = Command(resume=parse_answer(input("> "), payload["kind"]))
                elif not snapshot.next:
                    print("Estado final:", snapshot.values["status"])
                    if snapshot.values.get("errors"):
                        print("Pendientes:", "; ".join(snapshot.values["errors"]))
                    return 0 if snapshot.values["status"] != "blocked/error" else 1
                else:
                    command = None
            else:
                print("Describe el software solicitado. No incluyas datos personales ni secretos.")
                request = safe_text(input("> "), settings.max_input)
                command = initial_state(thread_id, request)
            while True:
                result = graph.invoke(command, config, durability="sync")
                pending = result.get("__interrupt__", [])
                if not pending:
                    print("Estado final:", result["status"])
                    if result.get("publication"):
                        print("Issue:", result["publication"]["url"])
                    if result.get("errors"):
                        print("Pendientes:", "; ".join(result["errors"]))
                    return 1 if result["status"] == "blocked/error" else 0
                payload = pending[0].value
                show(payload)
                command = Command(resume=parse_answer(input("> "), payload["kind"]))
    except (KeyboardInterrupt, EOFError):
        print(f"\nSalida limpia. Reanuda: python -m idea2spec --resume {thread_id}")
        return 130
    except ControlError as error:
        print(f"Bloqueado: {error}")
        return 1
    except Exception as error:
        print(
            f"Error {type(error).__name__}. Revisa configuración y reanuda {thread_id}; "
            "no se imprimen detalles que pudieran contener datos privados."
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
