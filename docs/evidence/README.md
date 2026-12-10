# Índice de evidencias

El [cierre H02/H05](../release-local.md) añade la comprobación local de Phoenix en `release/phoenix-check.json`. Los informes de `audit/` y `historical/`, incluido `integrity.json`, conservan sus bytes y describen el estado original auditado. El manifiesto `release-provenance.json` de la distribución independiente comprueba los archivos efectivamente distribuidos; no atribuye los resultados históricos al nuevo historial. Los respaldos privados mencionados aquí se conservan únicamente en el repositorio original.

Ningún archivo se presenta como una captura de plataforma si no lo es. La [auditoría](../audit-corrections.md) resume estados H01–H06 y la [matriz](../acceptance.md) enlaza los criterios oficiales.

| Ruta | Tipo y qué demuestra | Hallazgo / rúbrica |
|---|---|---|
| audit/github/preflight.json | GET reales: identidad, repositorio privado y lectura; mínimo del token declarado por operador | H01; sección 3 |
| audit/github/proposal.md / proposal.json | Destino, título, cuerpo y SHA exactos aprobados | H01; secciones 1/3/5 |
| audit/github/publication.json | Issue #1 real tras Command(resume=publicar, hash) | H01; sección 3 |
| audit/github/verification.json | GET remoto coincide con título/cuerpo aprobados; un único título | H01; secciones 3/5 |
| audit/github/replay.json | Nuevo proceso, diario durable y adaptador que prohíbe POST: cero duplicación | H01; secciones 3/5 |
| audit/evaluation/results.json / comparison.md | SDK ejecutado localmente; 9 casos, esperado/obtenido/herramientas, 2 repeticiones por variante | H02; secciones 4/5 |
| audit/evaluation/sdk-runs.json | Proyección permitida de 36 Run reales devueltos por SDK LangSmith, con tags/metadatos | H02; sección 4; NO captura Cloud |
| audit/evaluation/traces/*.jsonl | Logs estructurados PROPIOS del grafo con dobles; no son trazas LangSmith | H02; sección 4 |
| audit/evaluation/comparison.svg | Render de resultados medidos; no captura ni interfaz de LangSmith | H02; sección 5 local |
| audit/real/N01, N02, L03 | Ollama 4B y MCP reales: conversaciones, reportes, documentos y logs propios | H03; secciones 3/4 |
| audit/regressions.json | Resultados de pruebas automatizadas de H03/H04/H05, persistencia SQLite real y errores inyectados declarados | H03/H04/H05; secciones 2/4/5 |
| audit/verification.json | Comando completo: lint, formato, tests, SDK local, grafo y diff; hashes de implementación | Todas; calidad |
| audit/clean-install.json | Entorno nuevo, imports de copia limpia, tests y SDK local; sin .env ancestro | H05; sección 3 |
| audit/privacy.json | Escaneo de árbol, blobs de todo el historial y secretos configurados; límites y bloqueos | H05; sección 5 |
| audit/integrity.json | SHA-256/tamaño de cada evidencia final, JSON/JSONL parseables y ubicación de originales | H06; todas |
| historical/integration-probe-before-fix.json | Fallo real SDK MCP anterior y tool calling que sí funcionó | Fallo/corrección; secciones 3/4 |
| historical/mcp-filter-diagnostic.json | Falso positivo de filtrado JSON/MCP, diagnóstico sanitizado | H05; secciones 4/5 |
| historical/scope-before.md | Artefacto histórico real que añadía DELETE; no se presenta como resultado vigente | H03 antes; sección 4 |
| historical/provenance-failure/ | Ejecución real inicial de H03 bloqueada antes de aprobación; versión corregida en audit/real/N01 | H03 antes/después; sección 4 |
| historical/failures.json | Fallos históricos relevantes, incluido SDK local que intentaba subir callbacks (interceptados) | H02; sección 4 |
| historical/manifest.json | 209 originales f8a8256 conservados byte a byte y en Git | H06 |
| historical/audit-iterations.json | 140 archivos de iteraciones de auditoría conservados localmente con hashes y resumen de fallos | H03/H06 |
| historical/official-references.json | Referencias públicas verificadas; no incluye el PDF docente | Fuente técnica |

Los documentos de las pruebas reales son sintéticos. Sus confirmaciones están efectuadas por un actor de prueba y **no constituyen aceptación final del operador**. Los runs locales no tienen enlaces Cloud. Las pruebas de errores de disco/HTTP son fixtures identificadas; SQLite, reinicios de proceso, MCP y el issue real se distinguen expresamente.

## Capturas humanas pendientes

| Numeración propuesta | Captura real requerida | Estado |
|---|---|---|
| S1 | Solicitud/proceso sintético y árbol del repositorio | Datos disponibles; imagen pendiente |
| S2 | Arquitectura, Mermaid generado, State y reanudación/memoria | Código/pruebas disponibles; imagen pendiente |
| S3 | Instalación README, conversación con herramientas, MCP/.gitignore y resultado GitHub | Registros y issue real disponibles; imagen pendiente |
| S4 | LangSmith normal/límite/error y fallo/corrección | SDK local exportado; captura de plataforma pendiente o alternativa docente |
| S5 | Guardrail, jailbreak bloqueado y comparación antes/después en LangSmith | Tests/SVG local disponibles; plataforma pendiente o alternativa docente |

Ocultar credenciales, correos y PII en las capturas. No se creó un video ni se afirma envío en plataforma. Los originales completos están en `private-evidence/`, ignorados por Git, y el historial no se reescribió. La eliminación de redundancias de la distribución es reversible; no se destruyeron los originales.
