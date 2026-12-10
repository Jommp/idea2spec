"""Configuración local validada; nunca serializar este objeto con secretos."""

import ipaddress
import os
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator


class Settings(BaseModel):
    base_url: str = "http://localhost:11434"
    model: str = "qwen3.5:4b"
    repository: str = ""
    data_dir: Path = Path(".idea2spec")
    output_dir: Path = Path("outputs")
    max_input: int = Field(default=8000, ge=1, le=8000)
    max_mcp_calls: int = Field(default=3, ge=1, le=3)
    max_rounds: int = Field(default=5, ge=1, le=20)
    graph_steps: int = Field(default=40, ge=10, le=200)
    timeout: int = Field(default=30, ge=1, le=30)

    @field_validator("base_url")
    @classmethod
    def local_ollama(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("OLLAMA_BASE_URL inválida")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("OLLAMA_BASE_URL no admite credenciales ni parámetros")
        host = parsed.hostname
        if host != "localhost" and not host.endswith(".local"):
            try:
                local = ipaddress.ip_address(host).is_private
            except ValueError:
                local = False
            if not local:
                raise ValueError("Ollama debe estar en localhost o una dirección privada WSL/LAN")
        # Operador configura el endpoint local/WSL; jamás procede del modelo.
        return value.rstrip("/")

    @classmethod
    def load(cls):
        load_dotenv(Path.cwd() / ".env")
        tracing = os.getenv("LANGSMITH_TRACING", "false").lower() == "true"
        if tracing and os.getenv("IDEA2SPEC_CLOUD_AUTHORIZED", "false").lower() != "true":
            raise ValueError("Cloud requiere autorización expresa y datos sintéticos revisados")
        os.environ["LANGSMITH_TRACING"] = str(tracing).lower()
        os.environ["LANGCHAIN_TRACING_V2"] = str(tracing).lower()
        return cls(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=os.getenv("OLLAMA_MODEL", "qwen3.5:4b"),
            repository=os.getenv("GITHUB_REPOSITORY", ""),
            max_input=int(os.getenv("MAX_INPUT", "8000")),
            max_mcp_calls=int(os.getenv("MAX_MCP_CALLS", "3")),
            max_rounds=int(os.getenv("MAX_ROUNDS", "5")),
            graph_steps=int(os.getenv("GRAPH_STEPS", "40")),
            timeout=int(os.getenv("READ_TIMEOUT", "30")),
        )
