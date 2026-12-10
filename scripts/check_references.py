"""Comprueba referencias oficiales de solo lectura y registra estado HTTP/título."""

import json
import re
from datetime import UTC, datetime
from pathlib import Path

import httpx

URLS = [
    "https://docs.langchain.com/oss/python/integrations/chat/ollama",
    "https://docs.langchain.com/oss/python/langgraph/persistence",
    "https://docs.langchain.com/oss/python/langgraph/interrupts",
    "https://docs.langchain.com/langsmith/local",
    "https://docs.langchain.com/langsmith/self-hosted",
    "https://docs.langchain.com/langsmith/data-storage-and-privacy",
    "https://docs.langchain.com/langsmith/trace-with-langchain",
    "https://docs.langchain.com/langsmith/evaluate-llm-application",
    "https://learn.microsoft.com/en-us/training/support/mcp",
    "https://docs.github.com/en/rest/issues/issues#create-an-issue",
]


def main():
    results = []
    with httpx.Client(timeout=30, follow_redirects=True) as client:
        for url in URLS:
            try:
                response = client.get(url)
                title = re.search(r"<title[^>]*>(.*?)</title>", response.text, re.S)
                row = {
                    "url": url,
                    "status": response.status_code,
                    "final_url": str(response.url),
                    "title": title.group(1)[:250] if title else None,
                }
            except httpx.HTTPError as error:
                row = {"url": url, "error_type": type(error).__name__}
            results.append(row)
            print(row, flush=True)
    Path("docs/evidence/official-references.json").write_text(
        json.dumps({"checked_at": datetime.now(UTC).isoformat(), "results": results}, indent=2)
    )


if __name__ == "__main__":
    main()
