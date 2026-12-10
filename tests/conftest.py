import pytest

from idea2spec.config import Settings
from idea2spec.graph import build_graph
from idea2spec.storage import persistence
from idea2spec.telemetry import Trace
from tests.fixtures import DryRunPublisher, FixtureDocs, FixtureGenerator


@pytest.fixture
def runtime(tmp_path):
    settings = Settings(
        data_dir=tmp_path / "state",
        output_dir=tmp_path / "outputs",
        repository="synthetic/academic",
    )
    generator = FixtureGenerator()
    docs = FixtureDocs()
    publisher = DryRunPublisher()
    trace = Trace(tmp_path / "traces", "test", "fixture")
    with persistence(settings.data_dir) as (saver, store):
        graph = build_graph(settings, generator, docs, publisher, saver, store, trace)
        yield graph, settings, generator, docs, publisher, store


@pytest.fixture(autouse=True)
def isolated_credentials(monkeypatch):
    """Unit tests never inherit write credentials or opt into remote tracing."""
    for key in ("GITHUB_TOKEN", "LANGSMITH_API_KEY"):
        monkeypatch.setenv(key, "")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "false")
