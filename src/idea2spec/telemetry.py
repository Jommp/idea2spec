"""Metadatos locales: no registrar prompts, textos, parámetros ni excepciones crudas."""

import json
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from .domain import CONTROL_VERSION


class Trace:
    def __init__(
        self,
        directory: Path,
        thread_id: str,
        model: str,
        case_id: str = "manual",
        kind: str = "interactive",
        repetition: int = 1,
    ):
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / f"{thread_id}.jsonl"
        self.meta = dict(
            thread_id=thread_id,
            run_id=str(uuid4()),
            model=model,
            case_id=case_id,
            type=kind,
            repetition=repetition,
            controls_version=CONTROL_VERSION,
        )

    def event(self, node: str, result: str, duration_ms: float = 0, **metadata):
        # El llamador solo aporta códigos y contadores, nunca contenido del usuario.
        record = {
            **self.meta,
            "timestamp": datetime.now(UTC).isoformat(),
            "node": node,
            "result": result,
            "duration_ms": round(duration_ms, 2),
            **metadata,
        }
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")

    @contextmanager
    def span(self, node: str):
        start = time.perf_counter()
        self.event(node, "start")
        try:
            yield
        except Exception as error:
            self.event(
                node, "error", (time.perf_counter() - start) * 1000, error_type=type(error).__name__
            )
            raise
        else:
            self.event(node, "ok", (time.perf_counter() - start) * 1000)
