"""Checkpoint, memoria aprobada y diario de escritura: responsabilidades separadas."""

import json
import os
import re
import sqlite3
from contextlib import contextmanager
from uuid import uuid4

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.store.sqlite import SqliteStore

from .domain import ControlError


def thread_name(value: str) -> str:
    if not re.fullmatch(r"[a-f0-9]{32}", value):
        raise ControlError("THREAD_ID inválido (se esperan 32 dígitos hexadecimales)")
    return value


@contextmanager
def persistence(directory):
    directory.mkdir(parents=True, exist_ok=True)
    with SqliteSaver.from_conn_string(str(directory / "checkpoints.sqlite")) as saver:
        with SqliteStore.from_conn_string(str(directory / "preferences.sqlite")) as store:
            store.setup()
            yield saver, store


def save_document(root, thread_id, stage, text):
    thread_name(thread_id)
    if stage not in {"SPEC", "PLAN", "TASKS"}:
        raise ControlError("Nombre documental no permitido")
    folder = root / thread_id
    if root.is_symlink() or folder.is_symlink():
        raise ControlError("Destino simbólico no permitido")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stage}.md"
    if path.is_symlink():
        raise ControlError("Archivo simbólico no permitido")
    if path.exists():
        if path.read_text(encoding="utf-8") != text:
            raise ControlError("Existe un archivo diferente: no se sobrescribe")
        return
    temporary = folder / f".{stage}.{uuid4().hex}.pending"
    try:
        with temporary.open("x", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, path)  # Atomic publication, never replaces an existing file.
        except FileExistsError:
            if path.is_symlink() or path.read_text(encoding="utf-8") != text:
                raise ControlError("Existe un archivo diferente: no se sobrescribe") from None
    finally:
        temporary.unlink(missing_ok=True)  # Only our uniquely-created temporary file.


class PublicationJournal:
    """Reserva durable antes del POST. Incierto/fallido no se reintenta automáticamente."""

    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS publication "
                "(hash TEXT PRIMARY KEY, status TEXT NOT NULL, result TEXT)"
            )

    def connect(self):
        return sqlite3.connect(self.path)

    def reserve(self, digest):
        with self.connect() as db:
            try:
                db.execute("INSERT INTO publication VALUES (?, 'pending', NULL)", (digest,))
                return None
            except sqlite3.IntegrityError:
                status, result = db.execute(
                    "SELECT status,result FROM publication WHERE hash=?", (digest,)
                ).fetchone()
                if status == "published":
                    return json.loads(result)
                raise ControlError(
                    "Publicación incierta/fallida: reconciliar con GitHub antes de repetir"
                ) from None

    def finish(self, digest, status, result=None):
        with self.connect() as db:
            db.execute(
                "UPDATE publication SET status=?,result=? WHERE hash=?",
                (status, json.dumps(result), digest),
            )
