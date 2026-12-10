"""Lectura MCP fija en proceso acotado; protocolo interno JSON por stdin/stdout."""

import asyncio
import json
import sys

from .tools import LearnMCP, SearchInput, error_leaves, transient_read


def main():
    try:
        payload = json.load(sys.stdin)
        query = SearchInput(query=payload["query"]).query
        timeout = payload["timeout"]
        if not isinstance(timeout, int) or not 1 <= timeout <= 30:
            raise ValueError("Timeout inválido")
        result = asyncio.run(LearnMCP(timeout)._request(query))
        output = {"ok": True, "result": result}
    except Exception as error:
        output = {
            "ok": False,
            "transient": all(transient_read(e) for e in error_leaves(error)),
            "error_type": type(error).__name__,
        }
    print(json.dumps(output))
    return 0 if output["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
