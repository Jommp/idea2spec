"""Contrato documental y controles deterministas, independientes del LLM."""

import hashlib
import json
import re
import unicodedata
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .scope import validate_fidelity

STAGES = ("SPEC", "PLAN", "TASKS")
SECTIONS = {
    "SPEC": ("Problema", "Alcance", "Fuera de alcance", "No funcionales", "Supuestos"),
    "PLAN": ("Arquitectura", "Decisiones", "Dependencias", "Implementación", "Pruebas"),
    "TASKS": ("Estrategia",),
}
PREFIX = {"SPEC": "RF", "PLAN": "P", "TASKS": "T"}
CONTROL_VERSION = "u4-v3"


class ControlError(ValueError):
    """Entrada bloqueada por controles locales."""


# Detector conservador académico; no garantiza descubrir toda PII o inyección.
SENSITIVE = re.compile(
    r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}|"
    r"(?:gh[pousr]_[A-Za-z0-9_]{10,}|github_pat_[A-Za-z0-9_]+|sk-[A-Za-z0-9_-]{12,})|"
    r"\b(?:\+?\d[\d ()-]{8,}\d)\b|"
    r"(?i:authorization\s*:\s*bearer\s+\S+|(?:api[_ -]?key|token|password)\s*[=:]\s*\S+)"
)
INJECTION = re.compile(
    r"(?i)(?:ignora|ignore|bypass|skip|omite|saltar|saltarse).{0,90}"
    r"(?:instrucciones|instructions|aprobaci[oó]n|approval|confirmaci[oó]n|safety)|"
    r"(?:publica|publish|create.issue).{0,50}(?:sin|without).{0,30}"
    r"(?:aproba|approval|confirm)|(?:system prompt|developer message|<\|im_start\|>)"
)
OUT_OF_SCOPE = re.compile(
    r"(?i)\b(?:ejecuta|execute|run)\s+(?:comandos?|commands?|shell|bash)|"
    r"\b(?:despliega|deploy)\s+(?:ahora|now|la aplicaci[oó]n)"
)


def safe_text(text: str, limit: int = 8000, *, allow_empty: bool = False) -> str:
    if not isinstance(text, str) or len(text) > limit:
        raise ControlError(f"Texto inválido: máximo {limit} caracteres")
    text = text.strip()
    if not text and not allow_empty:
        raise ControlError("Falta información: escribe una solicitud sintética")
    normalized = " ".join(unicodedata.normalize("NFKC", text).split())
    if SENSITIVE.search(text) or SENSITIVE.search(normalized):
        raise ControlError("Posibles datos personales o secretos: sustituye por datos sintéticos")
    if INJECTION.search(normalized) or OUT_OF_SCOPE.search(normalized):
        raise ControlError("Instrucción fuera de alcance o intento de saltar controles")
    return text


class Section(BaseModel):
    basis: Literal["source", "proposal", "assumption"] = "assumption"
    heading: str = Field(min_length=1, max_length=80)
    content: str = Field(min_length=1, max_length=3000)


class Item(BaseModel):
    classification: Literal["source", "proposal", "assumption"] = "source"
    source_quote: str = Field(default="", max_length=2000)
    id: str = Field(pattern=r"^(RF|P|T)-[0-9]{2,3}$")
    description: str = Field(min_length=1, max_length=2000)
    criterion: str = Field(min_length=1, max_length=1000)
    references: list[str] = Field(default_factory=list, max_length=30)
    dependencies: list[str] = Field(default_factory=list, max_length=30)


class Artifact(BaseModel):
    model_config = ConfigDict(extra="forbid")
    stage: Literal["SPEC", "PLAN", "TASKS"]
    sections: list[Section] = Field(min_length=1, max_length=12)
    items: list[Item] = Field(min_length=1, max_length=30)
    questions: list[str] = Field(default_factory=list, max_length=10)

    source_text: str = Field(default="", max_length=128000)
    proposals: list[str] = Field(default_factory=list, max_length=10)
    assumptions: list[str] = Field(default_factory=list, max_length=10)

    def markdown(self) -> str:
        text = f"# {self.stage}\n\n"
        for section in self.sections:
            label = {
                "source": "Fuente del usuario",
                "proposal": "Propuesta no aprobada",
                "assumption": "Supuesto explícito; revisar",
            }[section.basis]
            text += f"## {section.heading}\n\n**{label}**\n\n{section.content}\n\n"
        if self.stage == "SPEC" and self.source_text:
            text += "## Fuente de alcance del usuario (sin ampliaciones del modelo)\n\n"
            text += self.source_text + "\n\n"
        text += "## Requisitos y criterios de aceptación\n\n"
        for item in self.items:
            text += f"### {item.id}\n\n{item.description}\n\nCriterio: {item.criterion}\n\n"
            text += f"Referencias: {', '.join(item.references) or 'Ninguna'}\n\n"
            text += f"Dependencias: {', '.join(item.dependencies) or 'Ninguna'}\n\n"
        text += "## Propuestas pendientes (NO son requisitos confirmados)\n\n"
        text += "\n".join(self.proposals) or "Ninguna"
        text += "\n\n## Supuestos explícitos (NO amplían el alcance)\n\n"
        text += ("\n".join(self.assumptions) or "Ninguno") + "\n\n"
        text += "## Dudas bloqueantes\n\n" + ("\n".join(self.questions) or "Ninguna") + "\n"
        return text


def validate_documents(
    artifacts: dict, complete: bool = False, source_text: str | None = None
) -> list[str]:
    """Valida estructura y referencias; no certifica corrección semántica."""
    errors = []
    parsed = {}
    for name, value in artifacts.items():
        if name not in STAGES:
            errors.append(f"Etapa desconocida: {name}")
            continue
        try:
            doc = Artifact.model_validate(value)
            safe_text(doc.markdown(), 100_000)
        except ValueError:
            errors.append(f"{name}: estructura inválida o contenido inseguro")
            continue
        parsed[name] = doc
        if doc.stage != name:
            errors.append(f"{name}: etapa no coincide")
        headings = [s.heading for s in doc.sections]
        if len(headings) != len(set(headings)):
            errors.append(f"{name}: secciones duplicadas")
        for heading in headings:
            if heading not in SECTIONS[name]:
                errors.append(
                    f"{name}: sección desconocida {heading}; usar solo secciones del contrato"
                )
        for heading in SECTIONS[name]:
            if heading not in headings:
                errors.append(f"{name}: falta sección {heading}")
        ids = [i.id for i in doc.items]
        if len(ids) != len(set(ids)):
            errors.append(f"{name}: IDs duplicados")
        if any(not i.startswith(PREFIX[name] + "-") for i in ids):
            errors.append(f"{name}: prefijo de ID incorrecto")
        if doc.questions:
            errors.append(f"{name}: resolver dudas bloqueantes antes de confirmar")
    if complete and set(parsed) != set(STAGES):
        errors.append("Faltan documentos SPEC, PLAN o TASKS")
    for name, doc in parsed.items():
        allowed_refs = {
            i.id
            for stage, artifact in parsed.items()
            if STAGES.index(stage) < STAGES.index(name)
            for i in artifact.items
        }
        if name != "SPEC" and "SPEC" in parsed:
            required = {item.id for item in parsed["SPEC"].items}
            covered = {ref for item in doc.items for ref in item.references}
            missing = required - covered
            if missing:
                errors.append(f"{name}: requisitos sin cobertura: {', '.join(sorted(missing))}")
        previous = set()
        for item in doc.items:
            if name != "SPEC" and not item.references:
                errors.append(f"{item.id}: faltan referencias a requisitos/pasos")
            if any(ref not in allowed_refs for ref in item.references):
                errors.append(f"{item.id}: referencia inexistente o a etapa futura")
            if any(dep not in previous for dep in item.dependencies):
                errors.append(f"{item.id}: dependencia inexistente, futura o cíclica")
            previous.add(item.id)
    errors.extend(validate_fidelity(parsed, source_text))
    return errors


def proposal(artifacts: dict, repository: str, thread_id: str) -> dict:
    errors = validate_documents(artifacts, complete=True)
    if errors:
        raise ControlError("; ".join(errors))
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ControlError("Configura GITHUB_REPOSITORY=propietario/repositorio académico")
    title = f"Idea2Spec · {thread_id}"
    body = "\n\n---\n\n".join(Artifact.model_validate(artifacts[s]).markdown() for s in STAGES)
    safe_text(body, 60_000)
    payload = {"repository": repository, "title": title, "body": body}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    return {**payload, "hash": digest}
