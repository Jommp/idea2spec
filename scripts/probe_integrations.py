"""Prueba real MCP y capacidades del modelo instalado; sin escrituras externas."""

import argparse
import json
import os
import time
from pathlib import Path

from langchain_ollama import ChatOllama
from pydantic import BaseModel

from idea2spec.config import Settings
from idea2spec.tools import LearnMCP, search_docs


class Answer(BaseModel):
    result: str
    count: int


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model")
    parser.add_argument("--output", type=Path, default=Path("docs/evidence/integration-probe.json"))
    args = parser.parse_args()
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    settings = Settings.load()
    model = args.model or settings.model
    report = {"type": "real_integration", "model": model, "results": {}}
    llm = ChatOllama(
        base_url=settings.base_url,
        model=model,
        temperature=0,
        reasoning=False if model.startswith("qwen3.5") else None,
        num_ctx=8192,
        num_predict=2048,
        client_kwargs={"timeout": 120},
    )
    for name, operation in [
        (
            "tool_calling",
            lambda: llm.bind_tools([search_docs]).invoke(
                "Call search_docs to find Microsoft Learn REST API design guidelines. "
                "Do not answer directly."
            ),
        ),
        (
            "structured_output",
            lambda: llm.with_structured_output(Answer, method="json_schema").invoke(
                "Return result='compatible' and count=3."
            ),
        ),
        ("mcp", lambda: LearnMCP().search("REST API design guidelines")),
    ]:
        start = time.perf_counter()
        try:
            output = operation()
            if name == "tool_calling":
                output = {"tool_calls": output.tool_calls, "valid": bool(output.tool_calls)}
            elif name == "structured_output":
                output = output.model_dump()
            report["results"][name] = {"ok": True, "output": output}
        except Exception as exc:
            report["results"][name] = {"ok": False, "error_type": type(exc).__name__}
        report["results"][name]["seconds"] = round(time.perf_counter() - start, 3)
        print(
            name,
            "ok=",
            report["results"][name]["ok"],
            "seconds=",
            report["results"][name]["seconds"],
            flush=True,
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2))
    return int(
        any(
            not result["ok"] or result.get("output", {}).get("valid") is False
            for result in report["results"].values()
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
