from idea2spec.__main__ import parse_answer


def test_free_text_never_approves():
    assert parse_answer("sí, está bien", "review")["action"] == "refinar"
    assert parse_answer("confirmar", "review")["action"] == "confirmar"
    assert parse_answer("confirmar", "publication")["action"] != "publicar"
    assert parse_answer("publicar abc", "publication") == {"action": "publicar", "hash": "abc"}


def test_ctrl_c_keeps_durable_draft_and_can_resume(tmp_path, monkeypatch, capsys):
    import re
    import sys

    from idea2spec import __main__ as cli
    from idea2spec.config import Settings
    from tests.fixtures import DryRunPublisher, FixtureDocs, FixtureGenerator

    settings = Settings(data_dir=tmp_path / "state", output_dir=tmp_path / "outputs")
    monkeypatch.setattr(cli.Settings, "load", lambda: settings)
    monkeypatch.setattr(cli, "OllamaGenerator", lambda s: FixtureGenerator())
    monkeypatch.setattr(cli, "LearnMCP", lambda *a: FixtureDocs())
    monkeypatch.setattr(cli, "GitHubIssues", lambda *a: DryRunPublisher())
    monkeypatch.setattr(sys, "argv", ["idea2spec"])
    values = iter(["Catálogo académico"])

    def interrupted_input(prompt):
        try:
            return next(values)
        except StopIteration:
            raise KeyboardInterrupt from None

    monkeypatch.setattr("builtins.input", interrupted_input)
    assert cli.main() == 130
    output = capsys.readouterr().out
    tid = re.search(r"Sesión: ([a-f0-9]{32})", output).group(1)
    assert "SPEC" in output
    assert "https://learn.microsoft.com/test" in output
    monkeypatch.setattr(sys, "argv", ["idea2spec", "--resume", tid])
    monkeypatch.setattr("builtins.input", lambda p: "cancelar")
    assert cli.main() == 0
    output = capsys.readouterr().out
    assert "Estado recuperado: review SPEC" in output
    assert "Estado final: cancelled" in output
