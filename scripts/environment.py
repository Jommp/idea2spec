"""Hardware efectivo y licencias instaladas, sin variables de entorno ni secretos."""

import argparse
import importlib.metadata
import json
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("docs/evidence/environment.json"))
    args = parser.parse_args()
    results = {
        "checked_at": datetime.now(UTC).isoformat(),
        "python": platform.python_version(),
        "platform": platform.system(),
    }
    for name, command in {
        "gpu": [
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.used,utilization.gpu",
            "--format=csv,noheader",
        ],
        "ollama": ["ollama", "--version"],
        "loaded_models": ["ollama", "ps"],
        "memory": ["free", "-m"],
        "cpu": ["lscpu"],
        "uv": ["uv", "--version"],
    }.items():
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=10)
            results[name] = {
                "exit_code": result.returncode,
                "output": result.stdout[:7000],
                "stderr": result.stderr[:500],
            }
        except (OSError, subprocess.TimeoutExpired) as error:
            results[name] = {"error_type": type(error).__name__}
    args.output.write_text(json.dumps(results, indent=2))
    rows = [
        "# Licencias de dependencias instaladas",
        "",
        "Inventario de metadatos; conservar los avisos de cada dependencia al redistribuir.",
        "El modelo no está incluido en el repositorio.",
        "",
        "| Dependencia | Versión | Licencia declarada (extracto) |",
        "|---|---|---|",
    ]
    for dist in sorted(
        importlib.metadata.distributions(), key=lambda d: d.metadata["Name"].lower()
    ):
        if dist.metadata["Name"] == "idea2spec":
            continue
        metadata = dist.metadata
        license_value = (
            metadata.get("License-Expression")
            or metadata.get("License")
            or "; ".join(
                c.split(" :: ")[-1]
                for c in metadata.get_all("Classifier", [])
                if c.startswith("License")
            )
            or "No declarada; revisar distribución"
        )
        license_value = " ".join(license_value.split())[:120].replace("|", "/")
        rows.append(f"| {metadata['Name']} | {dist.version} | {license_value} |")
    Path("docs/licenses.md").write_text("\n".join(rows) + "\n")
    print("Hardware y licencias registrados")


if __name__ == "__main__":
    main()
