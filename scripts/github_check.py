"""H01: lecturas de permisos y propuesta; POST solo con hash autorizado por el usuario."""

import argparse
import json
import os
from pathlib import Path
from uuid import uuid4

import httpx
from langgraph.types import Command

from eval.run import load_dataset
from idea2spec.config import Settings
from idea2spec.domain import Artifact, Item, Section
from idea2spec.graph import build_graph, initial_state
from idea2spec.scope import source_units
from idea2spec.storage import PublicationJournal, persistence
from idea2spec.telemetry import Trace
from idea2spec.tools import GitHubIssues
from tests.fixtures import FixtureDocs

ROOT = Path("docs/evidence/audit/github")
STATE = Path(".idea2spec/github-audit")


class SyntheticDocuments:
    """Doble declarado de LLM. GitHub REST y el grafo son reales."""

    def select_tools(self, state):
        return [{"name": "search_docs", "args": {"query": "REST API design"}}]

    def generate(self, state, language):
        stage = state["stage"]
        quotes = source_units(state["request"])
        from idea2spec.domain import SECTIONS

        sections = [
            Section(heading=h, content="Prueba académica sintética H01; sin datos reales.")
            for h in SECTIONS[stage]
        ]
        if stage == "SPEC":
            items = [
                Item(
                    id="RF-01",
                    description=quotes[0],
                    source_quote=quotes[0],
                    criterion="Se verifica el catálogo académico según la solicitud.",
                ),
                Item(
                    id="RF-02",
                    description=quotes[1],
                    source_quote=quotes[1],
                    criterion="El título vacío produce 400.",
                ),
            ]
        else:
            items = [
                Item(
                    id="P-01" if stage == "PLAN" else "T-01",
                    description="Implementar y comprobar los RF confirmados.",
                    criterion="Se verifican RF-01 y RF-02 con datos sintéticos.",
                    references=["RF-01", "RF-02"],
                )
            ]
        return Artifact(stage=stage, sections=sections, items=items)


def preflight(settings):
    token = os.getenv("GITHUB_TOKEN")
    report = {
        "type": "real_read_only_preflight",
        "repository": settings.repository,
        "token_present": bool(token),
        "requests": [],
        "minimum_permissions": "Issues RW / Metadata R attested by operator; not introspectable",
        "write_verified": False,
        "success": False,
    }
    if not token or not settings.repository:
        report["blocker"] = "Configurar token y repositorio; no se enviaron solicitudes"
        return report
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    with httpx.Client(timeout=30, follow_redirects=False, headers=headers) as client:
        data = {}
        for path in (
            "/user",
            f"/repos/{settings.repository}",
            f"/repos/{settings.repository}/issues?per_page=1&state=all",
        ):
            response = client.get("https://api.github.com" + path)
            report["requests"].append({"endpoint": path, "status": response.status_code})
            if response.status_code != 200:
                report["blocker"] = "Autenticación/acceso insuficiente; no se hizo POST"
                return report
            data[path] = response.json()
        user, repo = data["/user"], data[f"/repos/{settings.repository}"]
        report.update(
            authenticated_owner_matches=user.get("login") == repo.get("owner", {}).get("login"),
            repository_identity_matches=repo.get("full_name") == settings.repository,
            personal_owner=repo.get("owner", {}).get("type") == "User",
            private_repository=repo.get("private") is True,
            issues_enabled=repo.get("has_issues") is True,
        )
        report["success"] = all(
            report[key]
            for key in (
                "authenticated_owner_matches",
                "repository_identity_matches",
                "personal_owner",
                "issues_enabled",
            )
        )
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--approve-sha", help="Solo tras autorización expresa sobre proposal.md")
    args = parser.parse_args()
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    settings = Settings.load()
    settings.data_dir = STATE
    settings.output_dir = STATE / "outputs"
    ROOT.mkdir(parents=True, exist_ok=True)
    if args.preflight:
        report = preflight(settings)
        (ROOT / "preflight.json").write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2))
        return int(not report["success"])
    if args.verify:
        proposed = json.loads((ROOT / "proposal.json").read_text())
        published = json.loads((ROOT / "publication.json").read_text())["publication"]
        headers = {
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
        }
        with httpx.Client(headers=headers, timeout=30, follow_redirects=False) as client:
            result = client.get(
                f"https://api.github.com/repos/{settings.repository}/issues/{published['number']}"
            )
            result.raise_for_status()
            actual = result.json()
            listing = client.get(
                f"https://api.github.com/repos/{settings.repository}/issues?state=all&per_page=100"
            )
            listing.raise_for_status()
            count = sum(issue.get("title") == proposed["title"] for issue in listing.json())
        report = {
            "type": "real_read_after_write",
            "issue_url": published["url"],
            "get_status": result.status_code,
            "title_and_body_match_approved": actual["title"] == proposed["title"]
            and actual["body"] == proposed["body"],
            "matching_issues": count,
            "success": actual["title"] == proposed["title"]
            and actual["body"] == proposed["body"]
            and count == 1,
        }
        (ROOT / "verification.json").write_text(json.dumps(report, indent=2))
        print(json.dumps(report, indent=2))
        return int(not report["success"])
    if not (args.prepare or args.approve_sha):
        parser.error("Selecciona --preflight, --prepare o --approve-sha")
    saved = STATE / "session.json"
    if args.prepare and saved.exists():
        raise ValueError("Ya hay propuesta. Revisar la existente, no crear sesiones duplicadas")
    tid = uuid4().hex if args.prepare else json.loads(saved.read_text())["thread_id"]
    trace = Trace(ROOT / "traces", tid, "synthetic-documents-fixture", "N03", "real_github")
    publisher = GitHubIssues(settings.repository, PublicationJournal(STATE / "publications.sqlite"))
    with persistence(STATE) as (saver, store):
        graph = build_graph(
            settings, SyntheticDocuments(), FixtureDocs(), publisher, saver, store, trace
        )
        cfg = {"configurable": {"thread_id": tid}}
        if args.prepare:
            cases, _ = load_dataset()
            case = next(case for case in cases if case["id"] == "N03")
            state = graph.invoke(initial_state(tid, case["input"]), cfg, durability="sync")
            for _ in range(3):
                pending = state["__interrupt__"][0].value
                if pending["kind"] != "review" or pending["errors"]:
                    raise ValueError("No es posible confirmar la etapa de prueba")
                state = graph.invoke(
                    Command(resume={"action": "confirmar"}), cfg, durability="sync"
                )
            if state["__interrupt__"][0].value["kind"] != "publication":
                raise ValueError("Falta interrupt separado de publicación")
            proposed = state["proposed"]
            if not proposed:
                raise ValueError("Configura destino académico antes de preparar")
            saved.parent.mkdir(parents=True, exist_ok=True)
            saved.write_text(json.dumps({"thread_id": tid, "hash": proposed["hash"]}))
            (ROOT / "proposal.json").write_text(json.dumps(proposed, indent=2, ensure_ascii=False))
            (ROOT / "proposal.md").write_text(
                f"Destino: https://github.com/{proposed['repository']}/issues\n\n"
                f"Título: {proposed['title']}\n\nSHA-256: {proposed['hash']}\n\n"
                "Contenido exacto a publicar:\n\n" + proposed["body"]
            )
            print("Propuesta preparada; ningún POST. Revisar", ROOT / "proposal.md")
            print("Hash:", proposed["hash"])
        else:
            before = graph.get_state(cfg).values
            if before.get("status") == "published":
                # Durable replay in a fresh process: never invoke POST a second time.
                class NoPost:
                    attempts = 0

                    def post(self, *args, **kwargs):
                        self.attempts += 1
                        raise AssertionError("Replay must never POST")

                sentinel = NoPost()
                publisher.client = sentinel
                result = publisher.create_github_issue(before["proposed"], args.approve_sha)
                report = {
                    "type": "real_github_journal_replay",
                    "post_repeated": sentinel.attempts != 0,
                    "result": result,
                    "thread_id": tid,
                }
                (ROOT / "replay.json").write_text(json.dumps(report, indent=2))
                print(json.dumps(report, indent=2))
                return 0
            result = graph.invoke(
                Command(resume={"action": "publicar", "hash": args.approve_sha}),
                cfg,
                durability="sync",
            )
            report = {
                "type": "real_github_integration",
                "status": result["status"],
                "publication": result.get("publication"),
                "errors": result.get("errors"),
                "thread_id": tid,
                "proposal_sha256": args.approve_sha,
                "llm_and_mcp": "explicit fixtures; REST and approval graph real",
            }
            (ROOT / "publication.json").write_text(json.dumps(report, indent=2))
            print(json.dumps(report, indent=2))
            return int(result["status"] != "published")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
