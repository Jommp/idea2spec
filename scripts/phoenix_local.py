"""Visualización derivada local de Runs SDK existentes; no ejecuta el agente."""

import argparse
import hashlib
import ipaddress
import json
import os
import socket
import time
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from uuid import UUID


def adapt(source):
    spans = []
    for row in source["runs"]:
        run = row["run"]
        if run.get("parent_run_id"):
            raise ValueError("Este importador mínimo solo acepta los Runs raíz existentes")
        spans.append(
            {
                "name": run["name"],
                "context": {
                    "trace_id": UUID(run["trace_id"]).hex,
                    "span_id": hashlib.sha256(run["id"].encode()).hexdigest()[:16],
                },
                "span_kind": "CHAIN",
                "parent_id": None,
                "start_time": run["start_time"],
                "end_time": run["end_time"],
                "status_code": "ERROR" if run["error"] else "UNSET",
                "status_message": run["error"] or "",
                "attributes": {
                    "input.value": json.dumps(run["inputs"], ensure_ascii=False),
                    "input.mime_type": "application/json",
                    "output.value": json.dumps(run["outputs"], ensure_ascii=False),
                    "output.mime_type": "application/json",
                    "tag.tags": run["tags"],
                    "metadata": {
                        **run["metadata"],
                        "langsmith_run_id": run["id"],
                        "langsmith_trace_id": run["trace_id"],
                        "evidence_origin": source["origin"],
                        "visualization": "Phoenix adaptation of deterministic fixtures",
                    },
                },
            }
        )
    if len({s["context"]["span_id"] for s in spans}) != len(spans):
        raise ValueError("IDs duplicados")
    return spans


def local_address(address):
    host = address[0]
    if host != "localhost" and not ipaddress.ip_address(host).is_loopback:
        raise RuntimeError("Solo se permite red loopback")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verifica importación y cierra")
    parser.add_argument("--port", type=int, default=6006)
    parser.add_argument(
        "--source", type=Path, default=Path("docs/evidence/audit/evaluation/sdk-runs.json")
    )
    parser.add_argument("--report", type=Path, default=Path(".idea2spec/phoenix-check.json"))
    args = parser.parse_args()
    source_bytes = args.source.read_bytes()
    spans = adapt(json.loads(source_bytes))
    # No heredar claves, exporters ni configuración de servicios del operador.
    for key in list(os.environ):
        if key.startswith(("PHOENIX_", "OTEL_", "LANGSMITH_", "LANGCHAIN_")) or key in {
            "OPENAI_API_KEY",
            "ANTHROPIC_API_KEY",
            "GITHUB_TOKEN",
        }:
            del os.environ[key]
    os.environ.update(
        PHOENIX_HOST="127.0.0.1",
        PHOENIX_PORT=str(args.port),
        PHOENIX_TELEMETRY_ENABLED="false",
        PHOENIX_ALLOW_EXTERNAL_RESOURCES="false",
        PHOENIX_DISABLE_MODEL_COST_AUTO_UPDATE="true",
        PHOENIX_DISABLE_AGENT_ASSISTANT="true",
        LANGSMITH_TRACING="false",
        LANGCHAIN_TRACING_V2="false",
    )
    connect = socket.socket.connect
    connect_ex = socket.socket.connect_ex
    resolve = socket.getaddrinfo
    bind = socket.socket.bind
    blocked = []
    bindings = []

    def guarded_bind(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            local_address(address)
            bindings.append({"host": address[0], "port": address[1]})
        return bind(sock, address)

    def guarded_connect(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6):
            try:
                local_address(address)
            except (ValueError, RuntimeError):
                blocked.append("external_connection")
                raise RuntimeError("Conexión externa bloqueada") from None
        return connect(sock, address)

    def guarded_connect_ex(sock, address):
        local_address(address)
        return connect_ex(sock, address)

    def guarded_resolve(host, *params, **kwargs):
        if host is not None:
            local_address((host, 0))
        return resolve(host, *params, **kwargs)

    with (
        patch.object(socket.socket, "connect", guarded_connect),
        patch.object(socket.socket, "connect_ex", guarded_connect_ex),
        patch.object(socket, "getaddrinfo", guarded_resolve),
        patch.object(socket.socket, "bind", guarded_bind),
    ):
        import httpx
        import phoenix as px

        px.launch_app(use_temp_dir=True)
        try:
            with httpx.Client(base_url=f"http://127.0.0.1:{args.port}", trust_env=False) as client:
                endpoint = "/v1/projects/idea2spec-sdk-local/spans"
                response = client.post("/v1/projects", json={"name": "idea2spec-sdk-local"})
                response.raise_for_status()
                response = client.post(endpoint, json={"data": spans})
                response.raise_for_status()
                for _ in range(50):
                    response = client.get(endpoint, params={"limit": 100})
                    response.raise_for_status()
                    imported = response.json()["data"]
                    if len(imported) == len(spans):
                        break
                    time.sleep(0.2)
                assert len(imported) == len(spans)
                assert {s["context"]["span_id"] for s in imported} == {
                    s["context"]["span_id"] for s in spans
                }
                originals = {s["context"]["span_id"]: s for s in spans}
                for span in imported:
                    original = originals[span["context"]["span_id"]]
                    for key in ("start_time", "end_time"):
                        assert datetime.fromisoformat(span[key]) == datetime.fromisoformat(
                            original[key]
                        )
                    assert span["parent_id"] is None
                    assert span["context"]["trace_id"] == original["context"]["trace_id"]
                assert client.get("/").status_code == 200
            report = {
                "source_sha256": hashlib.sha256(source_bytes).hexdigest(),
                "source_runs": len(spans),
                "phoenix_spans_read_back": len(imported),
                "phoenix_version": px.__version__,
                "host": "127.0.0.1",
                "python_listener_bindings": bindings,
                "ui_http_status": 200,
                "original_times_ids_and_root_relationships_verified": True,
                "blocked_external_connections": len(blocked),
                "llm_executions": 0,
                "native_langsmith_cloud": False,
                "academic_acceptance": "pending",
            }
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(report, indent=2) + "\n")
            print(json.dumps(report, indent=2), flush=True)
            print(
                f"Interfaz: http://127.0.0.1:{args.port} — proyecto idea2spec-sdk-local", flush=True
            )
            if not args.check:
                while True:
                    time.sleep(1)
        except KeyboardInterrupt:
            pass
        finally:
            px.close_app()


if __name__ == "__main__":
    main()
