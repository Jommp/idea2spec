"""Render local de datos SDK medidos; NO es captura de LangSmith Cloud."""

import argparse
import hashlib
import html
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    data = json.loads(args.results.read_text())
    records = data["records"]
    ids = list(dict.fromkeys(row["case_id"] for row in records))
    rows = []
    for case in ids:
        counts = []
        for variant in ("baseline", "protected"):
            selected = [r for r in records if r["case_id"] == case and r["variant"] == variant]
            counts.append(f"{sum(r['passed'] for r in selected)}/{len(selected)}")
        rows.append((case, *counts))
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="600">',
        '<rect width="1000" height="600" fill="#f8fafc"/>',
    ]

    def line(x, y, value, size=18):
        svg.append(
            f'<text x="{x}" y="{y}" font-family="monospace" font-size="{size}" '
            f'fill="#102a43">{html.escape(value)}</text>'
        )

    line(25, 35, "SDK LangSmith local: comparación de controles", 24)
    line(25, 65, "Dobles deterministas · mismas 9 entradas · 2 repeticiones · sin Cloud", 16)
    line(25, 100, "Caso")
    line(250, 100, "Baseline")
    line(500, 100, "Protegido")
    for i, row in enumerate(rows):
        for x, value in zip((25, 250, 500), row, strict=True):
            line(x, 135 + i * 35, value)
    line(25, 480, f"Intentos de red: {data['network_attempts']}", 16)
    line(25, 515, "Render de resultados medidos; NO es una captura de plataforma.", 16)
    line(25, 550, "SHA256 fuente: " + hashlib.sha256(args.results.read_bytes()).hexdigest(), 12)
    svg.append("</svg>")
    target = args.results.with_name("comparison.svg")
    target.write_text("\n".join(svg))
    print(target)


if __name__ == "__main__":
    main()
