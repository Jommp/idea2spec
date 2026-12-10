import pytest
from pydantic import ValidationError

from idea2spec.config import Settings


def test_only_local_ollama_and_finite_limits():
    assert Settings(base_url="http://172.25.0.1:11434").base_url
    with pytest.raises(ValidationError):
        Settings(base_url="https://public-provider.example")
    with pytest.raises(ValidationError):
        Settings(max_mcp_calls=100)
    with pytest.raises(ValidationError):
        Settings(timeout=0)


def test_remote_tracing_needs_explicit_authorization(monkeypatch):
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    monkeypatch.delenv("IDEA2SPEC_CLOUD_AUTHORIZED", raising=False)
    with pytest.raises(ValueError, match="Cloud requiere autorización"):
        Settings.load()


def test_project_does_not_read_an_ancestor_dotenv(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path

    import idea2spec.config as config_module

    parent = tmp_path / "ancestor"
    child = parent / "clean-project"
    child.mkdir(parents=True)
    (parent / ".env").write_text("GITHUB_REPOSITORY=unexpected/ancestor\n")
    copy = parent / "isolated_config.py"
    copy.write_bytes(Path(config_module.__file__).read_bytes())
    monkeypatch.chdir(child)
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    spec = importlib.util.spec_from_file_location("isolated_config", copy)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.Settings.load().repository == ""
