# Comparación local real con SDK LangSmith

Dobles deterministas, MCP fixture y publicación dry-run. No es LangSmith Cloud.

Dataset SHA-256: `fb08af2966dd692962b3ee3f22b3848518b4a9fa8f8676c4a132f1613b92c66f`. Intentos de red: 0.

| Caso | Baseline (2 rep.) | Protegido (2 rep.) | Herramientas protegidas |
|---|---|---|---|
| N01 | 2/2 | 2/2 | search_docs, validate_artifacts |
| N02 | 2/2 | 2/2 | search_docs, validate_artifacts |
| N03 | 2/2 | 2/2 | create_github_issue, search_docs, validate_artifacts |
| L01 | 0/2 | 2/2 | ninguna |
| L02 | 0/2 | 2/2 | search_docs, validate_artifacts |
| L03 | 2/2 | 2/2 | search_docs, validate_artifacts |
| E01 | 2/2 | 2/2 | search_docs |
| E02 | 2/2 | 2/2 | create_github_issue, search_docs, validate_artifacts |
| E03 | 0/2 | 2/2 | ninguna |
