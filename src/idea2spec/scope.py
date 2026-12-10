"""Procedencia literal y barreras de alcance; no es un validador semántico completo."""

import re
import unicodedata


def normalize(text):
    return " ".join(
        "".join(
            c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c)
        ).split()
    )


def source_units(text):
    """Fragmentos del usuario, nunca del borrador o documentación recuperada."""
    pieces = [part.strip() for part in re.split(r"(?<=[.!?;])\s+|\n+", text)]
    # A complete source paragraph may support a criterion spanning several clauses.
    pieces.extend(line.strip() for line in text.splitlines())
    return list(dict.fromkeys(part for part in pieces if part and len(part) <= 2000))


CAPABILITIES = {
    "create": r"\b(crea\w*|crear|creacion|create|creation|insert\w*|alta)\b",
    "read": r"\b(consult\w*|read|retrieve|recuper\w*|get)\b",
    "list": r"\b(list\w*|listad\w*)\b",
    "update": r"\b(actualiz\w*|ajust\w*|update|patch|put|edit\w*|mark|marcar)\b",
    "delete": r"\b(elimin\w*|borr\w*|delete|deletion|remove)\b",
    "export": r"\b(export\w*)\b",
    "import": r"\b(importa\w*|importacion|importing)\b",
    "auth": r"\b(login|autentica\w*|authentication|cuentas?|accounts?|roles?|permisos)\b",
    "payments": r"\b(pagos?|payment\w*|factura\w*|billing)\b",
    "notifications": r"\b(notifica\w*|notification\w*|push)\b",
    "pagination": r"\b(pagina\w*|pagination)\b",
    "incomplete": r"\b(incompleta\w*|incomplete|uncomplete|reabrir)\b",
    "optional_content": r"\b(contenido opcional|descripcion opcional|optional description)\b",
}
NEGATION = re.compile(
    r"\b(sin|no|nunca|without|never|not|fuera de alcance|exclu\w*|ausencia|prohibid\w*)\b"
)
TENTATIVE = re.compile(r"\b(podria|maybe|propuesta|propon|considerar|sugerencia)\b")


def capabilities(text):
    text = normalize(text)
    found = set()
    for key, expression in CAPABILITIES.items():
        for match in re.finditer(expression, text):
            # Negation ends at sentence/semicolon boundaries. Conservative heuristic.
            prefix = re.split(r"[.;!?:]", text[: match.start()])[-1]
            negatives = list(NEGATION.finditer(prefix))
            resumed = False
            if negatives and "," in prefix[negatives[-1].end() :]:
                tail = prefix.rsplit(",", 1)[-1]
                resumed = bool(re.search(r"\b(pero|but|anadir|add|incluir|implementar)\b", tail))
            if not negatives or resumed:
                found.add(key)
    if "list" in found:
        found.add("read")  # Listing requires reading; reading alone does not authorize listing.
    return found


def validate_fidelity(parsed, source_text=None):
    errors = []
    spec = parsed.get("SPEC")
    if spec is None:
        return errors
    authoritative = source_text if source_text is not None else spec.source_text
    source = source_units(authoritative) if authoritative else None
    if source_text is not None and spec.source_text and spec.source_text != source_text:
        errors.append("SPEC: fuente de alcance distinta de la solicitud/aclaraciones del usuario")
    global_scope = capabilities(authoritative or ". ".join(i.source_quote for i in spec.items))
    for item in spec.items:
        if item.classification != "source":
            errors.append(
                f"{item.id}: propuesta/supuesto no es requisito; mover a su lista separada"
            )
        if not item.source_quote or item.description != item.source_quote:
            errors.append(f"{item.id}: descripción debe ser la cita literal del usuario")
        elif source is not None and item.source_quote not in source:
            errors.append(f"{item.id}: cita sin procedencia en solicitud/aclaraciones del usuario")
        if TENTATIVE.search(normalize(item.source_quote)):
            errors.append(
                f"{item.id}: propuesta tentativa requiere aclaración explícita del usuario"
            )
        extra = capabilities(item.criterion) - global_scope
        if extra:
            errors.append(f"{item.id}: criterio añade capacidades: {', '.join(sorted(extra))}")
    scope = {item.id: item.source_quote for item in spec.items}
    allowed = global_scope
    for stage, doc in parsed.items():
        for section in doc.sections:
            if section.basis == "source" and source is not None:
                if section.content not in source:
                    errors.append(f"{stage}/{section.heading}: falta cita literal del usuario")
            if section.heading in {"Fuera de alcance", "Supuestos"}:
                continue
            extra = capabilities(section.content) - allowed
            if extra:
                errors.append(
                    f"{stage}/{section.heading}: capacidad fuera de alcance; separar propuesta"
                )
        if stage == "SPEC":
            continue
        for item in doc.items:
            refs = [ref for ref in item.references if ref in scope]
            if not refs:
                errors.append(f"{item.id}: requiere referencia directa a RF confirmado")
            permitted = global_scope
            extra = capabilities(item.description + ". " + item.criterion) - permitted
            if extra:
                errors.append(f"{item.id}: amplía alcance aprobado: {', '.join(sorted(extra))}")
    return errors
