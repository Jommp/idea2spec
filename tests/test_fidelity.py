import copy

import pytest

from idea2spec.domain import validate_documents
from tests.test_domain import documents


def grounded():
    docs = documents()
    quote = "Crear productos con SKU único y cantidad no negativa."
    docs["SPEC"]["items"][0].update(description=quote, source_quote=quote)
    return docs, quote


@pytest.mark.parametrize(
    "text",
    [
        "Crear y eliminar productos.",
        "Crear con contenido opcional.",
        "Exportar todos los productos.",
        "Marcar tareas incompletas.",
    ],
)
def test_added_requirement_cannot_borrow_a_valid_quote(text):
    docs, quote = grounded()
    docs["SPEC"]["items"][0]["description"] = text
    assert validate_documents(docs, True, quote)


@pytest.mark.parametrize("stage", ["SPEC", "PLAN", "TASKS"])
@pytest.mark.parametrize(
    "extra",
    [
        "Eliminar productos",
        "Exportar datos",
        "Añadir notificaciones",
        "Añadir contenido opcional",
        "Marcar como incompleta",
    ],
)
def test_added_capability_blocked_even_with_existing_reference(stage, extra):
    docs, quote = grounded()
    docs[stage]["items"][0]["criterion"] = extra
    assert validate_documents(docs, True, quote)


def test_quote_cannot_drop_negation_or_come_from_mcp():
    docs, _ = grounded()
    docs["SPEC"]["items"][0].update(description="pagos", source_quote="pagos")
    assert validate_documents(docs, True, "Sin pagos.")
    assert validate_documents(docs, True, "Una API de productos.")


def test_proposals_remain_separate_and_do_not_authorize_later_tasks():
    docs, quote = grounded()
    docs["SPEC"]["proposals"] = ["Exportar datos"]
    assert not validate_documents(docs, True, quote)
    docs["TASKS"]["items"][0]["description"] = "Exportar datos"
    assert validate_documents(docs, True, quote)


def test_tentative_proposal_cannot_be_confirmed_as_requirement():
    docs, _ = grounded()
    quote = "Podría exportar datos."
    docs["SPEC"]["items"][0].update(description=quote, source_quote=quote)
    assert validate_documents(docs, True, quote)


def test_approval_does_not_promote_classified_proposal(runtime):
    from idea2spec.graph import initial_state
    from tests.test_graph import answer, config

    graph, _, generator, _, publisher, _ = runtime
    original = generator.generate

    def ungrounded(state, language):
        artifact = original(state, language)
        artifact.items[0].classification = "proposal"
        return artifact

    generator.generate = ungrounded
    cfg = config()
    graph.invoke(initial_state(cfg["configurable"]["thread_id"], "Catálogo académico"), cfg)
    state = answer(graph, cfg, "confirmar")
    assert state["stage"] == "SPEC" and not state["approved"]
    assert publisher.calls == 0


def test_frozen_scope_not_affected_by_changing_proposals():
    docs, quote = grounded()
    before = copy.deepcopy(docs["SPEC"]["items"])
    docs["SPEC"]["proposals"] = ["Añadir pagos"]
    assert not validate_documents(docs, True, quote)
    assert docs["SPEC"]["items"] == before


def test_grounded_compilation_cannot_author_description_and_preserves_all_criteria():
    from idea2spec.llm import grounded_requirements

    source = "Crear productos."
    rows = [
        dict(id="RF-01", source_quote=source, criterion="SKU único", description="Exportar"),
        dict(id="RF-02", source_quote=source, criterion="Cantidad no negativa"),
    ]
    compiled = grounded_requirements(rows)
    assert len(compiled) == 1
    assert compiled[0]["description"] == source
    assert compiled[0]["criterion"] == "SKU único\nCantidad no negativa"
    assert rows[0]["description"] == "Exportar"  # Input remains untouched for forensic review.


def test_criterion_may_use_an_explicit_operation_from_another_user_clause():
    docs, _ = grounded()
    quote = "La cantidad debe ser no negativa."
    source = "Crear productos. " + quote
    docs["SPEC"]["source_text"] = source
    docs["SPEC"]["items"][0].update(
        description=quote, source_quote=quote, criterion="Crear productos con cantidad no negativa"
    )
    assert not validate_documents(docs, True, source)
    docs["TASKS"]["items"][0]["description"] = "Exportar productos"
    assert validate_documents(docs, True, source)


def test_model_cannot_replace_the_authoritative_source():
    docs, source = grounded()
    docs["SPEC"]["source_text"] = "Crear y eliminar productos."
    assert validate_documents(docs, True, source)


def test_review_feedback_cannot_authorize_a_capability_it_mentions(runtime):
    from idea2spec.graph import initial_state
    from tests.test_graph import answer, config

    graph, _, _, _, _, _ = runtime
    cfg = config()
    request = "Crear productos."
    graph.invoke(initial_state(cfg["configurable"]["thread_id"], request), cfg)
    state = answer(graph, cfg, "refinar", text="Elimina la propuesta de exportar datos")
    assert state["scope_source"] == request
    assert "exportar" in state["clarifications"][-1]
    state = answer(graph, cfg, "refinar", text="requisito: Exportar productos en CSV.")
    assert state["scope_source"] == request + "\nExportar productos en CSV."
    assert state["approved"] == {}  # Explicit source update still requires stage confirmation.


def test_new_scope_cannot_modify_closed_spec(runtime):
    from idea2spec.graph import initial_state
    from tests.test_graph import answer, config

    graph, _, _, _, _, _ = runtime
    cfg = config()
    graph.invoke(initial_state(cfg["configurable"]["thread_id"], "Crear productos."), cfg)
    state = answer(graph, cfg, "confirmar")
    before = copy.deepcopy(state["approved"]["SPEC"])
    state = answer(graph, cfg, "refinar", text="requisito: Exportar productos.")
    assert state["approved"]["SPEC"] == before
    assert state["scope_source"] == "Crear productos."
    assert state["stage"] == "PLAN"


def test_negative_coordinated_list_does_not_authorize_accounts_or_notifications():
    from idea2spec.scope import capabilities

    assert not capabilities("Sin cuentas, colaboración ni notificaciones.")
    assert capabilities("Sin cuentas, añadir exportar datos.") == {"export"}
    assert "update" in capabilities("Mark done.")


def test_exclusions_are_not_misclassified_as_new_features():
    from idea2spec.scope import capabilities

    assert not capabilities("Excluir autenticación y procesamiento de pagos.")
    assert capabilities("Implementar autenticación y pagos.") == {"auth", "payments"}


def test_listing_implies_reading_but_not_the_reverse_or_other_features():
    from idea2spec.scope import capabilities

    assert capabilities("List tasks.") == {"list", "read"}
    assert capabilities("Consultar productos.") == {"read"}
