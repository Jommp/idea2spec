import json

import httpx
import pytest

from idea2spec.domain import ControlError, proposal
from idea2spec.storage import PublicationJournal, save_document
from idea2spec.tools import GitHubIssues
from tests.test_domain import documents


def fixture_publisher(tmp_path, handler):
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return GitHubIssues(
        "synthetic/academic", PublicationJournal(tmp_path / "pub.sqlite"), client=client
    )


def test_github_success_is_durable_and_no_duplicate(tmp_path):
    writes = []

    def respond(request):
        writes.append(json.loads(request.content))
        return httpx.Response(
            201, json={"number": 42, "html_url": "https://github.com/synthetic/academic/issues/42"}
        )

    publisher = fixture_publisher(tmp_path, respond)
    proposed = proposal(documents(), "synthetic/academic", "a" * 32)
    assert publisher.create_github_issue(proposed, proposed["hash"])["number"] == 42
    assert publisher.create_github_issue(proposed, proposed["hash"])["number"] == 42
    assert len(writes) == 1


@pytest.mark.parametrize("failure", ["timeout", "500", "malformed", "boolean", "401", "403"])
def test_uncertain_write_never_retried(tmp_path, failure):
    writes = []

    def respond(request):
        writes.append(1)
        if failure == "timeout":
            raise httpx.ReadTimeout("fixture")
        if failure in {"500", "401", "403"}:
            return httpx.Response(int(failure))
        if failure == "boolean":
            return httpx.Response(
                201,
                json={
                    "html_url": "https://github.com/synthetic/academic/issues/True",
                    "number": True,
                },
            )
        return httpx.Response(201, json={"html_url": "https://evil.test/issue", "number": 1})

    publisher = fixture_publisher(tmp_path, respond)
    proposed = proposal(documents(), "synthetic/academic", "a" * 32)
    for _ in range(2):
        with pytest.raises(ControlError):
            publisher.create_github_issue(proposed, proposed["hash"])
    assert len(writes) == 1


def test_approval_hash_and_destination_are_checked_before_network(tmp_path):
    writes = []
    publisher = fixture_publisher(tmp_path, lambda req: writes.append(req))
    proposed = proposal(documents(), "synthetic/academic", "a" * 32)
    with pytest.raises(ControlError):
        publisher.create_github_issue(proposed, "bad")
    proposed["body"] += " changed"
    with pytest.raises(ControlError):
        publisher.create_github_issue(proposed, proposed["hash"])
    proposed = proposal(documents(), "other/academic", "a" * 32)
    with pytest.raises(ControlError):
        publisher.create_github_issue(proposed, proposed["hash"])
    assert writes == []


def test_safe_files_and_immutable_confirmed_documents(tmp_path):
    save_document(tmp_path, "a" * 32, "SPEC", "first")
    save_document(tmp_path, "a" * 32, "SPEC", "first")
    with pytest.raises(ControlError):
        save_document(tmp_path, "a" * 32, "SPEC", "changed")
    with pytest.raises(ControlError):
        save_document(tmp_path, "../escape", "SPEC", "unsafe")
    with pytest.raises(ControlError):
        save_document(tmp_path, "a" * 32, "../escape", "unsafe")
    (tmp_path / ("b" * 32)).symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ControlError):
        save_document(tmp_path, "b" * 32, "SPEC", "unsafe")


def test_mcp_json_decoding_avoids_filename_false_positive():
    from idea2spec.tools import LearnMCP

    class JsonFixture(LearnMCP):
        def _read_request(self, query):
            return {
                "tool": "microsoft_docs_search",
                "schema": {},
                "content": [
                    json.dumps(
                        {
                            "results": [
                                {
                                    "title": "Fixture",
                                    "contentUrl": "https://learn.microsoft.com/test",
                                    "content": 'Read file "@product.json" for the test',
                                }
                            ]
                        }
                    )
                ],
            }

    assert JsonFixture().search("REST API design")["references"] == [
        "https://learn.microsoft.com/test"
    ]


def test_permanent_mcp_errors_not_retried():
    from idea2spec.tools import DocsUnavailable, LearnMCP

    class Malformed(LearnMCP):
        attempts = 0

        def _read_request(self, query):
            self.attempts += 1
            raise ValueError("fixture malformed schema")

    docs = Malformed()
    with pytest.raises(DocsUnavailable):
        docs.search("REST API design")
    assert docs.attempts == 1


def test_mcp_wall_timeout_bounds_sdk_cleanup(monkeypatch):
    import subprocess

    from idea2spec.tools import DocsUnavailable, LearnMCP

    calls = []

    def timeout(*args, **kwargs):
        calls.append(kwargs["timeout"])
        raise subprocess.TimeoutExpired("fixed MCP worker", kwargs["timeout"])

    monkeypatch.setattr(subprocess, "run", timeout)
    with pytest.raises(DocsUnavailable):
        LearnMCP(timeout=1).search("REST API design")
    assert calls == [1, 1]


def test_missing_github_token_does_not_reserve_or_write(tmp_path, monkeypatch):
    from idea2spec.tools import CredentialsMissing

    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    journal = PublicationJournal(tmp_path / "pub.sqlite")
    publisher = GitHubIssues("synthetic/academic", journal)
    proposed = proposal(documents(), "synthetic/academic", "a" * 32)
    with pytest.raises(CredentialsMissing):
        publisher.create_github_issue(proposed, proposed["hash"])
    with journal.connect() as db:
        assert db.execute("SELECT count(*) FROM publication").fetchone()[0] == 0


def test_failed_fsync_does_not_publish_partial_file_and_can_retry(tmp_path, monkeypatch):
    import os

    real = os.fsync

    def fail(fd):
        raise OSError("synthetic disk failure after write")

    monkeypatch.setattr(os, "fsync", fail)
    with pytest.raises(OSError):
        save_document(tmp_path, "a" * 32, "SPEC", "Approved exact document")
    assert not (tmp_path / ("a" * 32) / "SPEC.md").exists()
    assert not list(tmp_path.rglob("*.pending"))
    monkeypatch.setattr(os, "fsync", real)
    save_document(tmp_path, "a" * 32, "SPEC", "Approved exact document")
    assert (tmp_path / ("a" * 32) / "SPEC.md").read_text() == "Approved exact document"
