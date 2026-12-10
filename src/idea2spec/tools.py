"""Herramientas con contratos validados; solo search_docs se ofrece al LLM."""

import json
import os
import re
import subprocess
import sys
import time
from urllib.parse import urlparse

import httpx
import httpx2
from langchain_core.tools import tool
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from pydantic import BaseModel, ConfigDict, Field

from .domain import ControlError, safe_text, validate_documents
from .storage import PublicationJournal

MCP_ENDPOINT = "https://learn.microsoft.com/api/mcp"


class SearchInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=3, max_length=500)


@tool(args_schema=SearchInput)
def search_docs(query: str) -> str:
    """Busca documentación técnica pública en Microsoft Learn mediante MCP remoto."""
    # Esquema visible para selección real del modelo; el grafo despacha al adaptador.
    raise RuntimeError("Invocar mediante el adaptador MCP del grafo")


class ValidationInput(BaseModel):
    source_text: str | None = None
    artifacts: dict
    complete: bool = False


@tool(args_schema=ValidationInput)
def validate_artifacts(
    artifacts: dict, complete: bool = False, source_text: str | None = None
) -> dict:
    """Valida estructura, IDs y referencias documentales; devuelve errores accionables."""
    errors = validate_documents(artifacts, complete, source_text)
    return {"valid": not errors, "errors": errors}


class DocsUnavailable(RuntimeError):
    """Consulta real fallida, sin referencias sustitutas."""


def error_leaves(error):
    if isinstance(error, BaseExceptionGroup):
        for child in error.exceptions:
            yield from error_leaves(child)
    else:
        yield error


def transient_read(error):
    if isinstance(error, httpx2.HTTPStatusError):
        return error.response.status_code == 429 or error.response.status_code >= 500
    return isinstance(
        error,
        (TimeoutError, OSError, subprocess.TimeoutExpired, httpx2.RequestError, DocsUnavailable),
    )


class LearnMCP:
    def __init__(self, timeout=30, trace=None):
        self.timeout = timeout
        self.trace = trace

    async def _request(self, query: str) -> dict:
        async with httpx2.AsyncClient(timeout=self.timeout, follow_redirects=False) as client:
            async with streamable_http_client(MCP_ENDPOINT, http_client=client) as streams:
                async with ClientSession(*streams, read_timeout_seconds=self.timeout) as session:
                    await session.initialize()
                    listing = await session.list_tools()
                    # No ejecutar herramientas nuevas por una instrucción remota.
                    selected = next(
                        (t for t in listing.tools if t.name == "microsoft_docs_search"), None
                    )
                    if selected is None:
                        raise ControlError("Servidor MCP no ofrece microsoft_docs_search")
                    schema = selected.input_schema
                    if "query" not in schema.get("properties", {}):
                        raise ControlError("Esquema de búsqueda MCP incompatible")
                    result = await session.call_tool(selected.name, {"query": query})
                    if result.is_error:
                        raise DocsUnavailable("MCP devolvió isError")
                    return {
                        "tool": selected.name,
                        "schema": schema,
                        "content": [c.text for c in result.content if c.type == "text"],
                    }

    def _read_request(self, query: str) -> dict:
        # A resolver/SDK thread can outlive asyncio cancellation. Isolate this
        # fixed read in a child so the wall-clock timeout also bounds cleanup.
        environment = {
            key: value
            for key, value in os.environ.items()
            if key not in {"GITHUB_TOKEN", "LANGSMITH_API_KEY"}
        }
        environment.update(LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false")
        completed = subprocess.run(
            [sys.executable, "-m", "idea2spec.mcp_worker"],
            input=json.dumps({"query": query, "timeout": self.timeout}),
            capture_output=True,
            text=True,
            timeout=self.timeout,
            env=environment,
        )
        result = json.loads(completed.stdout)
        if result.get("ok"):
            return result["result"]
        if result.get("transient"):
            raise DocsUnavailable("Fallo de lectura MCP transitorio")
        raise ControlError("Respuesta MCP incompatible; revisar cliente/esquema")

    def search(self, query: str) -> dict:
        query = SearchInput(query=query).query
        safe_text(query, 500)
        for attempt in range(1, 3):
            started = time.perf_counter()
            if self.trace:
                self.trace.event("search_docs", "start", attempt=attempt)
            try:
                result = self._read_request(query)
                text = "\n".join(result["content"])
                # Decode the MCP tool JSON before filtering. Escaped quotes before
                # @product.json otherwise look like synthetic email addresses.
                if text.lstrip().startswith("{"):
                    payload = json.loads(text)
                    entries = payload.get("results")
                    if not isinstance(entries, list):
                        raise ControlError("Respuesta de búsqueda MCP malformada")
                    text = "\n".join(
                        f"{entry['title']}\n{entry['contentUrl']}\n{entry['content']}"
                        for entry in entries
                    )
                # Solo fuentes verificables del dominio fijo; no seguir enlaces.
                urls = list(
                    dict.fromkeys(
                        re.findall(r"https://learn\.microsoft\.com/[^\s\"<>\\)\]]+", text)
                    )
                )[:10]
                if not urls:
                    raise ControlError("MCP no devolvió referencias verificables")
                safe_text(text, 200_000)
                if self.trace:
                    self.trace.event(
                        "search_docs",
                        "ok",
                        duration_ms=(time.perf_counter() - started) * 1000,
                        attempt=attempt,
                        remote_tool=result["tool"],
                        reference_count=len(urls),
                    )
                return {
                    "references": urls,
                    "excerpt": text[:10000],
                    "tool": result["tool"],
                    "schema": result["schema"],
                }
            except ControlError:
                raise
            except Exception as exc:
                if self.trace:
                    self.trace.event(
                        "search_docs",
                        "error",
                        duration_ms=(time.perf_counter() - started) * 1000,
                        attempt=attempt,
                        error_type=type(exc).__name__,
                    )
                leaves = list(error_leaves(exc))
                permanent = next(
                    (error for error in leaves if isinstance(error, ControlError)), None
                )
                if permanent:
                    raise permanent from None
                if not all(transient_read(error) for error in leaves):
                    raise DocsUnavailable(
                        "Respuesta MCP incompatible; revisar cliente/esquema"
                    ) from None
                if attempt == 2:
                    raise DocsUnavailable(
                        "Microsoft Learn MCP no disponible tras 2 intentos"
                    ) from None
        raise AssertionError("unreachable")


class IssueInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    repository: str = Field(pattern=r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=60000)
    hash: str = Field(pattern=r"^[a-f0-9]{64}$")


class CredentialsMissing(ControlError):
    """No hay autorización local configurada; no se reservó ni envió un POST."""


class GitHubIssues:
    def __init__(self, repository: str, journal: PublicationJournal, timeout=30, client=None):
        self.repository = repository
        self.journal = journal
        self.timeout = timeout
        self.client = client

    def create_github_issue(self, proposed: dict, approval_hash: str) -> dict:
        """Crea un issue aprobado en destino fijo, una sola vez; no reintenta POST."""
        data = IssueInput.model_validate(proposed)
        import hashlib

        payload = data.model_dump(exclude={"hash"})
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        if data.repository != self.repository or data.hash != digest or approval_hash != digest:
            raise ControlError("Aprobación/destino no corresponde al contenido")
        safe_text(data.title, 200)
        safe_text(data.body, 60000)
        token = os.getenv("GITHUB_TOKEN")
        if not token and self.client is None:
            raise CredentialsMissing(
                "Configura GITHUB_TOKEN limitado a Issues: write en repositorio académico"
            )
        previous = self.journal.reserve(digest)
        if previous:
            return previous
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=False) as default_client:
                response = (self.client or default_client).post(
                    f"https://api.github.com/repos/{data.repository}/issues",
                    headers=headers,
                    json={"title": data.title, "body": data.body},
                )
            response.raise_for_status()
            result = response.json()
            url = result["html_url"]
            parsed = urlparse(url)
            if (
                response.status_code != 201
                or parsed.scheme != "https"
                or parsed.netloc != "github.com"
                or parsed.path != f"/{data.repository}/issues/{result['number']}"
                or type(result["number"]) is not int
                or result["number"] < 1
            ):
                raise ControlError("Respuesta GitHub malformada: reconciliar manualmente")
            clean = {"url": url, "number": result["number"]}
            self.journal.finish(digest, "published", clean)
            return clean
        except Exception:
            self.journal.finish(digest, "uncertain")
            raise ControlError(
                "GitHub falló o resultado incierto: no repetir; reconciliar el issue"
            ) from None
