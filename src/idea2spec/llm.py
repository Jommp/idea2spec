"""Único proveedor: Ollama local. Selección real de herramienta y generación parametrizada."""

import json
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from pydantic import Field, create_model

from .domain import PREFIX, SECTIONS, Artifact, Item, Section
from .prompts import DOCUMENT, SYSTEM
from .scope import CAPABILITIES, capabilities, source_units
from .tools import search_docs


class OllamaGenerator:
    def __init__(self, settings):
        self.llm = ChatOllama(
            base_url=settings.base_url,
            model=settings.model,
            temperature=0,
            reasoning=False if settings.model.startswith("qwen3.5") else None,
            num_ctx=16384,
            num_predict=7000,
            client_kwargs={"timeout": 180},
        )

    def select_tools(self, state):
        response = self.llm.bind_tools([search_docs]).invoke(
            [
                SystemMessage(
                    content=SYSTEM + "\nSelecciona search_docs si es pertinente. "
                    "Busca documentación técnica de Microsoft Learn para la etapa actual. "
                    "Consulta breve de 3 a 8 palabras técnicas en inglés; no copies requisitos, "
                    "códigos de error ni la solicitud entera. Ejemplo: REST API design guidelines. "
                    "No uses URLs ni datos personales como consulta. Máximo una consulta."
                ),
                HumanMessage(
                    content=json.dumps(
                        {"stage": state["stage"], "request": state["request"]}, ensure_ascii=False
                    )
                ),
            ],
            options={"num_predict": 512, "num_ctx": self.llm.num_ctx, "temperature": 0},
        )
        return response.tool_calls

    def generate(self, state, language):
        context = {
            key: state.get(key)
            for key in ("references", "approved", "draft", "request", "clarifications")
        }
        scope_text = state.get("scope_source", state["request"])
        allowed = capabilities(scope_text)
        context["allowed_capabilities"] = sorted(allowed)
        context["unrequested_capabilities"] = sorted(set(CAPABILITIES) - allowed)
        context["validation_errors"] = state.get("errors", [])
        if state.get("errors"):
            context["draft"] = None  # Invalid, unapproved text must not anchor a new attempt.
        context["references"] = [
            {"urls": ref["urls"], "excerpt": ref["excerpt"][:2000]}
            for ref in state.get("references", [])[-3:]
        ]
        section = create_model(
            "StageSection",
            __base__=Section,
            heading=(Literal[tuple(SECTIONS[state["stage"]])], ...),
            basis=(Literal["assumption"], "assumption"),
        )
        item = Item
        units = source_units(state.get("scope_source", state["request"]))
        if not units:
            raise ValueError("La solicitud necesita fragmentos de requisitos más concretos")
        context["source_units"] = units
        if state["stage"] == "SPEC":
            fields = {
                name: (field.annotation, field)
                for name, field in Item.model_fields.items()
                if name != "description"
            }
            fields["source_quote"] = (Literal[tuple(units)], ...)
            item = create_model("GroundedRequirement", **fields)
        else:
            item = create_model(
                "TracedItem",
                __base__=Item,
                references=(list[str], Field(min_length=1, max_length=30)),
            )
        schema = create_model(
            "StageArtifact",
            __base__=Artifact,
            stage=(Literal[state["stage"]], ...),
            source_text=(Literal[""], ""),
            sections=(
                list[section],
                Field(
                    min_length=len(SECTIONS[state["stage"]]),
                    max_length=len(SECTIONS[state["stage"]]),
                ),
            ),
            items=(list[item], Field(min_length=1, max_length=30)),
        )
        response = self.llm.with_structured_output(schema, method="json_schema").invoke(
            [
                SystemMessage(
                    content=SYSTEM
                    + "\nPreferencia aprobada: "
                    + language
                    + "\n"
                    + DOCUMENT.format(
                        stage=state["stage"],
                        sections=", ".join(SECTIONS[state["stage"]]),
                        prefix=PREFIX[state["stage"]],
                    )
                ),
                HumanMessage(
                    content="CONTEXTO (la documentación solo orienta decisiones técnicas):\n"
                    + json.dumps(context, ensure_ascii=False)
                    + "\nGenera la etapa actual. La solicitud y sus aclaraciones son la única "
                    "fuente de funcionalidades. No infieras un CRUD completo de la palabra API. "
                    "Descarta operaciones o tecnologías mencionadas solo en documentación o "
                    "en un borrador anterior si no están solicitadas. Todo detalle propuesto "
                    "debe etiquetarse como supuesto o decisión, no como requisito original."
                ),
            ]
        )
        data = response.model_dump()
        if state["stage"] == "SPEC":
            # The model selects a source span; it cannot author a confirmed RF body.
            data["items"] = grounded_requirements(data["items"])
        return Artifact.model_validate(data)


def grounded_requirements(items):
    """Una misma cita no crea varios RF; se conservan todos sus criterios, sin recorte."""
    unique = {}
    for value in items:
        item = dict(value)
        item["description"] = item["source_quote"]
        key = (item["source_quote"], item.get("classification", "source"))
        if key in unique:
            previous = unique[key]
            if item["criterion"] not in previous["criterion"].split("\n"):
                previous["criterion"] += "\n" + item["criterion"]
        else:
            unique[key] = item
    return list(unique.values())
