"""Una verificación local, código no cero ante regresiones; usa uv para Python."""

import argparse
import hashlib
import json
import os
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", type=Path)
    args = parser.parse_args()
    root = Path.cwd()
    work = root / ".idea2spec" / "verifications" / uuid4().hex
    work.mkdir(parents=True)
    commands = [
        ["uv", "run", "--no-sync", "ruff", "check", "src", "tests", "eval", "scripts"],
        ["uv", "run", "--no-sync", "ruff", "format", "--check", "src", "tests", "eval", "scripts"],
        ["uv", "run", "--no-sync", "python", "-m", "pytest", "-q"],
        [
            "uv",
            "run",
            "--no-sync",
            "python",
            "-m",
            "eval.run",
            "--output",
            str(work / "evaluation"),
        ],
        ["uv", "run", "--no-sync", "python", "-m", "idea2spec", "--graph"],
        ["git", "diff", "--check"],
    ]
    records = []
    env = {
        **os.environ,
        "UV_CACHE_DIR": str(root / ".cache" / "uv"),
        "LANGSMITH_TRACING": "false",
        "LANGCHAIN_TRACING_V2": "false",
    }
    for command in commands:
        started = time.perf_counter()
        result = subprocess.run(command, capture_output=True, text=True, env=env)
        record = {
            "command": [arg.replace(str(root), "<repo>") for arg in command],
            "exit_code": result.returncode,
            "seconds": round(time.perf_counter() - started, 3),
            "stdout": result.stdout.replace(str(root), "<repo>"),
            "stderr": result.stderr.replace(str(root), "<repo>"),
        }
        records.append(record)
        print(" ".join(record["command"]), "=>", result.returncode, flush=True)
        if result.returncode:
            print(record["stdout"], record["stderr"])
            break
    files = sorted(
        path
        for directory in ("src", "tests", "eval", "scripts")
        for path in Path(directory).rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    )
    files += [Path("requirements.txt"), Path("pyproject.toml")]
    report = {
        "checked_at": datetime.now(UTC).isoformat(),
        "records": records,
        "files_sha256": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "success": len(records) == len(commands) and all(r["exit_code"] == 0 for r in records),
    }
    (work / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        args.export.write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print("Resultado:", "PASS" if report["success"] else "FAIL", "Reporte:", work / "report.json")
    return int(not report["success"])


if __name__ == "__main__":
    raise SystemExit(main())
