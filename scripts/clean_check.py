"""Reproduce instalación README en carpeta temporal limpia, sin Git anidado."""

import argparse
import json
import os
import shutil
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("docs/evidence/clean-install.json"))
    args = parser.parse_args()
    root = Path.cwd()
    clean = root / ".idea2spec" / "clean-checks" / uuid4().hex
    clean.mkdir(parents=True)
    tracked = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True)
    for name in tracked.stdout.decode().split("\0"):
        if not name:
            continue
        target = clean / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / name, target)
    commands = [
        ["uv", "venv", "--python", "python3", ".venv"],
        ["uv", "pip", "install", "--python", ".venv/bin/python", "-r", "requirements.txt"],
        [
            "uv",
            "pip",
            "install",
            "--python",
            ".venv/bin/python",
            "-e",
            ".",
            "--no-deps",
            "--no-build-isolation",
        ],
        [
            "uv",
            "run",
            "--no-sync",
            "python",
            "-c",
            "from pathlib import Path; import idea2spec, sys; "
            "assert Path(idea2spec.__file__).resolve().is_relative_to(Path.cwd() / 'src'); "
            "assert Path(sys.prefix).resolve() == (Path.cwd() / '.venv').resolve()",
        ],
        ["uv", "run", "--no-sync", "python", "-m", "idea2spec", "--help"],
        ["uv", "run", "--no-sync", "python", "-m", "idea2spec", "--graph"],
        ["uv", "run", "--no-sync", "python", "-m", "pytest", "-q"],
        ["uv", "run", "--no-sync", "python", "-m", "eval.run", "--output", ".idea2spec/eval-clean"],
    ]
    env = {
        key: value
        for key, value in os.environ.items()
        if key
        not in {
            "VIRTUAL_ENV",
            "PYTHONPATH",
            "PYTHONHOME",
            "UV_PROJECT_ENVIRONMENT",
            "GITHUB_TOKEN",
            "LANGSMITH_API_KEY",
            "OLLAMA_MODEL",
            "GITHUB_REPOSITORY",
        }
    }
    env.update(
        UV_CACHE_DIR=str(root / ".cache" / "uv"),
        UV_PYTHON_DOWNLOADS="never",
        UV_NO_PROGRESS="1",
        LANGSMITH_TRACING="false",
        LANGCHAIN_TRACING_V2="false",
    )
    records = []
    for command in commands:
        started = time.perf_counter()
        result = subprocess.run(command, cwd=clean, env=env, capture_output=True, text=True)
        record = {
            "command": command,
            "exit_code": result.returncode,
            "seconds": round(time.perf_counter() - started, 3),
        }
        # No registrar stderr de instaladores: puede incluir configuración local.
        if "pytest" in command or "eval.run" in command:
            record["stdout"] = result.stdout.replace(str(clean), "<clean>")
        records.append(record)
        print(" ".join(command), "=>", result.returncode, flush=True)
        if result.returncode:
            break
    report = {
        "checked_at": datetime.now(UTC).isoformat(),
        "source": "tracked working-tree snapshot",
        "new_virtual_environment": True,
        "copied_env_or_database": False,
        "nested_git": False,
        "records": records,
        "success": len(records) == len(commands) and all(r["exit_code"] == 0 for r in records),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print("Carpeta limpia:", "PASS" if report["success"] else "FAIL")
    return int(not report["success"])


if __name__ == "__main__":
    raise SystemExit(main())
