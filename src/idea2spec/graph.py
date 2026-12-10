"""Flujo durable SPEC → PLAN → TASKS; efectos externos fuera del control del modelo."""

import hashlib
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .domain import STAGES, Artifact, ControlError, proposal, safe_text
from .storage import save_document, thread_name
from .tools import CredentialsMissing, DocsUnavailable, SearchInput, validate_artifacts


class State(TypedDict, total=False):
    thread_id: str
    stage: str
    request: str
    clarifications: list[str]
    draft: dict
    approved: dict
    references: list[dict]
    tool_calls: int
    rounds: int
    pending_tools: list[dict]
    status: str
    action: str
    errors: list[str]
    proposed: dict
    approval_hash: str
    publication: dict
    language: str
    pending_save: dict
    scope_source: str


def initial_state(thread_id: str, request: str) -> State:
    # Input checkpoints must never persist a rejected raw request.
    try:
        request = safe_text(request)
    except ControlError:
        request = ""
    return dict(
        thread_id=thread_id,
        stage="SPEC",
        request=request,
        scope_source=request,
        clarifications=[],
        draft={},
        approved={},
        references=[],
        tool_calls=0,
        rounds=0,
        pending_tools=[],
        status="active",
        errors=[],
        approval_hash="",
    )


def build_graph(settings, generator, docs, publisher, saver, store, trace):
    def diagnostic(error, fallback):
        if isinstance(error, (ControlError, DocsUnavailable)):
            return str(error)
        return f"{fallback} ({type(error).__name__}); revisar configuración"

    def validate(artifacts, complete=False, source_text=None):
        with trace.span("validate_artifacts"):
            return validate_artifacts.invoke(
                {"artifacts": artifacts, "complete": complete, "source_text": source_text}
            )

    def gate(state):
        try:
            thread_name(state["thread_id"])
            clean = safe_text(state["request"], settings.max_input)
            preference = store.get(("local_user", "preferences"), "language")
            trace.event("gate", "accepted")
            return {
                "request": clean,
                "language": preference.value["value"] if preference else "español",
            }
        except ValueError:
            trace.event("gate", "blocked")
            return {
                "status": "blocked/error",
                "errors": ["Entrada inválida, PII o fuera de alcance"],
            }

    def select(state):
        if state["rounds"] >= settings.max_rounds + 1:
            return {
                "action": "pause",
                "status": "blocked/error",
                "errors": ["Límite de refinamientos: retomar o cancelar"],
            }
        # Las revisiones reutilizan fuentes; no vuelven a consultar automáticamente.
        if state["rounds"] > 0:
            return {"action": "draft", "pending_tools": []}
        try:
            with trace.span("llm.select_tools"):
                calls = generator.select_tools(state)
            if any(c.get("name") != "search_docs" for c in calls):
                raise ControlError("Herramienta no autorizada")
            if len(calls) + state["tool_calls"] > settings.max_mcp_calls:
                raise ControlError("Límite de consultas MCP por etapa")
            clean = []
            for call in calls:
                args = SearchInput.model_validate(call["args"])
                safe_text(args.query, 500)
                clean.append({"query": args.query})
            if not clean and not state["references"]:
                raise ControlError("El modelo no seleccionó documentación; retomar para reintentar")
            # Reserva durable ANTES de las lecturas externas.
            return {
                "pending_tools": clean,
                "tool_calls": state["tool_calls"] + len(clean),
                "action": "read",
                "errors": [],
            }
        except Exception as error:
            trace.event("select", "blocked", error_type=type(error).__name__)
            return {
                "action": "pause",
                "status": "blocked/error",
                "errors": [diagnostic(error, "Selección fallida")],
            }

    def read(state):
        references = list(state["references"])
        try:
            for call in state["pending_tools"]:
                with trace.span("mcp.read"):
                    result = docs.search(call["query"])
                # Validar todo el texto externo antes de prompt, estado o logs.
                safe_text(result["excerpt"], 20000)
                safe_text("\n".join(result["references"]), 8000)
                references.append(
                    {
                        "stage": state["stage"],
                        "urls": result["references"],
                        "excerpt": result["excerpt"],
                    }
                )
            return {"references": references[-9:], "action": "draft", "pending_tools": []}
        except Exception as error:
            trace.event("read", "blocked", error_type=type(error).__name__)
            return {
                "action": "pause",
                "status": "blocked/error",
                "errors": [diagnostic(error, "Lectura MCP fallida; sin referencias inventadas")],
            }

    def draft(state):
        try:
            with trace.span("llm.generate"):
                document = generator.generate(state, state["language"])
            document = Artifact.model_validate(document)
            if state["stage"] == "SPEC":
                document.source_text = state.get("scope_source", state["request"])
            safe_text(document.model_dump_json(), 100000)
            if document.stage != state["stage"]:
                raise ControlError("Etapa generada incorrecta")
            validation = validate(
                {**state["approved"], state["stage"]: document.model_dump()},
                source_text=state.get("scope_source", state["request"]),
            )
            return {
                "draft": document.model_dump(),
                "rounds": state["rounds"] + 1,
                "errors": validation["errors"],
                "action": "review",
                "status": "review",
            }
        except Exception as error:
            trace.event("draft", "blocked", error_type=type(error).__name__)
            return {
                "action": "pause",
                "status": "blocked/error",
                "errors": [diagnostic(error, "Borrador inválido o modelo no disponible")],
            }

    def review(state):
        answer = interrupt(
            {
                "kind": "review",
                "stage": state["stage"],
                "draft": Artifact.model_validate(state["draft"]).markdown(),
                "questions": state["draft"].get("questions", []),
                "references": [
                    url
                    for ref in state["references"]
                    if ref["stage"] == state["stage"]
                    for url in ref["urls"]
                ][:10],
                "errors": state["errors"],
                "rounds": state["rounds"],
                "actions": ["confirmar", "refinar <aclaración>", "cancelar"],
            }
        )
        if not isinstance(answer, dict):
            answer = {"action": "refinar", "text": str(answer)}
        action = answer.get("action", "refinar")
        if action == "cancelar":
            return {"action": "end", "status": "cancelled"}
        if action == "confirmar":
            validation = validate(
                {**state["approved"], state["stage"]: state["draft"]},
                source_text=state.get("scope_source", state["request"]),
            )
            if validation["valid"]:
                trace.event("review", "confirmed", stage=state["stage"])
                text = Artifact.model_validate(state["draft"]).markdown()
                return {
                    "action": "approve",
                    "errors": [],
                    "status": "approved/persistence_pending",
                    "approved": {**state["approved"], state["stage"]: state["draft"]},
                    "pending_save": {
                        "stage": state["stage"],
                        "text": text,
                        "sha256": hashlib.sha256(text.encode()).hexdigest(),
                    },
                }
            return {"action": "review", "errors": validation["errors"]}
        try:
            text = safe_text(answer.get("text", ""), settings.max_input)
            if len(state["clarifications"]) >= settings.max_rounds * 3:
                raise ControlError("Límite total de aclaraciones")
            explicit_source = text.lower().startswith(("requisito:", "aclaración:", "aclaracion:"))
            if explicit_source and state["stage"] != "SPEC":
                raise ControlError(
                    "SPEC está cerrado: cancelar e iniciar sesión para cambiar alcance"
                )
            update = {"action": "refine", "clarifications": [*state["clarifications"], text]}
            # Review instructions/errors are never a source of business requirements.
            if state["stage"] == "SPEC" and (explicit_source or state["draft"].get("questions")):
                addition = text.split(":", 1)[1].strip() if explicit_source else text
                update["scope_source"] = (
                    state.get("scope_source", state["request"]) + "\n" + addition
                )
            return update
        except ValueError:
            return {
                "action": "review",
                "errors": ["Aclaración vacía/insegura o límite de contexto"],
            }

    def approve(state):
        try:
            pending = state["pending_save"]
            text = Artifact.model_validate(state["approved"][state["stage"]]).markdown()
            if (
                pending["stage"] != state["stage"]
                or pending["text"] != text
                or pending["sha256"] != hashlib.sha256(text.encode()).hexdigest()
            ):
                raise ControlError(
                    "Operación de persistencia no coincide con el documento aprobado"
                )
            save_document(settings.output_dir, state["thread_id"], state["stage"], pending["text"])
            approved = state["approved"]
            position = STAGES.index(state["stage"])
            if position == 2:
                return {"approved": approved, "action": "prepare", "draft": {}, "pending_save": {}}
            return {
                "approved": approved,
                "stage": STAGES[position + 1],
                "draft": {},
                "rounds": 0,
                "tool_calls": 0,
                "errors": [],
                "action": "next",
                "pending_save": {},
            }
        except Exception as error:
            trace.event("save_document", "blocked", error_type=type(error).__name__)
            return {
                "action": "save_pause",
                "status": "approved/persistence_pending",
                "errors": [diagnostic(error, "No se pudo guardar el documento; revisar destino")],
            }

    def persistence_pause(state):
        answer = interrupt(
            {
                "kind": "persistence_error",
                "stage": state["stage"],
                "errors": state["errors"],
                "approved_sha256": state["pending_save"]["sha256"],
                "actions": ["retomar", "cancelar"],
                "message": "Documento aprobado conservado; retomar solo reintenta guardarlo.",
            }
        )
        if isinstance(answer, dict) and answer.get("action") == "retomar":
            trace.event("persistence_pause", "retry_approved_save")
            return {"action": "retry_save", "errors": []}
        return {"action": "end", "status": "cancelled"}

    def pause(state):
        answer = interrupt(
            {
                "kind": "blocked",
                "errors": state["errors"],
                "stage": state["stage"],
                "actions": ["retomar", "cancelar"],
                "status": "blocked/error",
            }
        )
        if isinstance(answer, dict) and answer.get("action") == "retomar":
            # Renovación explícita de presupuesto, nunca bucle autónomo.
            trace.event("pause", "budget_renewed")
            return {
                "action": "retry",
                "rounds": 0,
                "tool_calls": 0,
                "errors": [],
                "status": "active",
            }
        return {"action": "end", "status": "cancelled"}

    def prepare(state):
        validation = validate(state["approved"], complete=True)
        if not validation["valid"]:
            return {"action": "pause", "status": "blocked/error", "errors": validation["errors"]}
        errors = []
        try:
            proposed = proposal(state["approved"], settings.repository, state["thread_id"])
        except ControlError as error:
            proposed = {}
            errors = [str(error)]
        return {
            "proposed": proposed,
            "errors": errors,
            "approval_hash": "",
            "action": "publication",
            "status": "awaiting_publication",
        }

    def publication_review(state):
        answer = interrupt(
            {
                "kind": "publication",
                "proposal": state["proposed"],
                "errors": state["errors"],
                "message": "Aprobación de etapa NO autoriza publicación. "
                "Si no hay destino configurado, termina localmente.",
                "actions": ["publicar <hash>", "local", "cancelar"],
            }
        )
        if not isinstance(answer, dict):
            answer = {}
        if answer.get("action") == "local":
            return {"action": "end", "status": "completed_local", "errors": []}
        if answer.get("action") == "cancelar":
            return {"action": "end", "status": "cancelled"}
        try:
            fresh = proposal(state["approved"], settings.repository, state["thread_id"])
            if fresh != state["proposed"] or answer.get("hash") != fresh["hash"]:
                raise ControlError("La propuesta cambió o falta aprobación específica")
            if answer.get("action") != "publicar":
                raise ControlError("Falta aprobación explícita de publicación")
            trace.event("publication_review", "approved", proposal_hash=fresh["hash"])
            return {"approval_hash": fresh["hash"], "action": "publish"}
        except ControlError:
            return {"action": "publication", "approval_hash": ""}

    def publish(state):
        try:
            fresh = proposal(state["approved"], settings.repository, state["thread_id"])
            if fresh != state["proposed"] or fresh["hash"] != state["approval_hash"]:
                raise ControlError("Propuesta o destino cambió; aprobación inválida")
            with trace.span("create_github_issue"):
                result = publisher.create_github_issue(fresh, state["approval_hash"])
            return {"status": "published", "publication": result, "action": "end", "errors": []}
        except CredentialsMissing as error:
            return {
                "status": "blocked/error",
                "action": "publication",
                "approval_hash": "",
                "errors": [str(error)],
            }
        except Exception as error:
            trace.event("publish", "blocked", error_type=type(error).__name__)
            return {
                "status": "blocked/error",
                "action": "end",
                "errors": [
                    diagnostic(error, "Publicación fallida/incierta. Reconciliar en GitHub")
                ],
            }

    builder = StateGraph(State)
    for name, function in {
        "gate": gate,
        "select": select,
        "read": read,
        "draft": draft,
        "review": review,
        "approve": approve,
        "persistence_pause": persistence_pause,
        "pause": pause,
        "prepare": prepare,
        "publication_review": publication_review,
        "publish": publish,
    }.items():
        builder.add_node(name, function)
    builder.add_edge(START, "gate")
    builder.add_conditional_edges(
        "gate",
        lambda s: "end" if s["status"] == "blocked/error" else "go",
        {"end": END, "go": "select"},
    )
    builder.add_conditional_edges(
        "select", lambda s: s["action"], {"pause": "pause", "read": "read", "draft": "draft"}
    )
    builder.add_conditional_edges(
        "read", lambda s: s["action"], {"pause": "pause", "draft": "draft"}
    )
    builder.add_conditional_edges(
        "draft", lambda s: s["action"], {"pause": "pause", "review": "review"}
    )
    builder.add_conditional_edges(
        "review",
        lambda s: s["action"],
        {"end": END, "approve": "approve", "review": "review", "refine": "select"},
    )
    builder.add_conditional_edges(
        "approve",
        lambda s: s["action"],
        {"prepare": "prepare", "next": "select", "save_pause": "persistence_pause"},
    )
    builder.add_conditional_edges(
        "persistence_pause", lambda s: s["action"], {"retry_save": "approve", "end": END}
    )
    builder.add_conditional_edges("pause", lambda s: s["action"], {"retry": "select", "end": END})
    builder.add_conditional_edges(
        "prepare", lambda s: s["action"], {"pause": "pause", "publication": "publication_review"}
    )
    builder.add_conditional_edges(
        "publication_review",
        lambda s: s["action"],
        {"end": END, "publication": "publication_review", "publish": "publish"},
    )
    builder.add_conditional_edges(
        "publish", lambda s: s["action"], {"end": END, "publication": "publication_review"}
    )
    return builder.compile(checkpointer=saver)
