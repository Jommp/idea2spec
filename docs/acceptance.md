# Auditoría contra SPEC y rúbrica U4

Actualización H02/H05: [cierre técnico local](release-local.md). La distribución pública tiene historial independiente; la SPEC y los originales privados no se incluyen. Phoenix ofrece una interfaz alternativa local cuya aceptación docente continúa pendiente. La matriz siguiente conserva las conclusiones de la auditoría original; no acredita publicación ni aceptación posterior.

La SPEC de trabajo se conserva sin modificación. Se leyó íntegramente la rúbrica oficial de siete páginas, sin redistribuirla. No se asignan puntos ni se presume aceptación docente. **Validado** significa evidencia disponible; **pendiente** conserva explícitamente la brecha.

| Contrato SPEC | Implementación / evidencia | Estado |
|---|---|---|
| Problema, 3 tareas y fuera de alcance | README; arquitectura; solo documentos y publicación protegida | Validado |
| Python, uv, dependencias fijadas, Ollama único | requirements/pyproject; instalación limpia; N01/N02/L03 reales con 4B | Validado |
| Un generador SPEC → PLAN → TASKS | llm.py; grafo real; conversaciones de integración | Validado |
| Estado, checkpoint y store separados | State, SqliteSaver, SqliteStore; prueba de dos procesos y segundo hilo | Validado |
| Revisión y confirmación explícita por etapa | tests de aclaración, cancelación, texto libre, Ctrl+C y reanudación | Validado |
| No convertir propuestas en requisitos | Citas enumeradas, RF compilados, fuente separada del feedback, propuestas no operativas | Validado con límites semánticos explícitos |
| PLAN/TASKS conservan alcance y trazabilidad | Fuente congelada, RF existentes, cobertura, dependencias y capacidades conocidas; regresiones H03 | Validado; no prueba semántica universal |
| Guardar exactamente aprobado, sin regenerar al recuperar | pending_save, SHA-256, persistence_pause, publicación atómica; tres procesos/fallos repetidos | Validado |
| Nombres seguros y no sobreescritura | storage.py; rutas/links/archivo ajeno; fallo fsync sin archivo parcial | Validado |
| Límites, tiempos y reintentos | Configuración finita; MCP worker; 2 intentos de lectura transitoria; límites de rondas | Validado |
| MCP remoto real con descubrimiento | Microsoft Learn; conversaciones N01/N02/L03; no sustitución REST | Validado |
| Tres herramientas tipadas, una propia | search_docs, validate_artifacts, create_github_issue; esquemas y docstrings | Validado |
| GitHub real, aprobación/hash/destino | Issue #1 aprobado expresamente, 201, GET idéntico, replay sin POST | Validado |
| Permisos mínimos | PAT limitado declarado por operador; GET lectura y 201 escritura; sin inferir scopes no introspectables | Validado con atestación de alcance mínimo |
| Sin duplicación y errores explícitos | Diario durable; 401/403/500/timeout/malformado; replay real en proceso nuevo | Validado |
| Configuración/secreto sin fugas | .env ignorado, tests sin credenciales, dotenv solo cwd, auditoría de blobs y secretos configurados | Validado en árbol/exportación; historial pendiente |
| SDK LangSmith local | evaluate upload_results=False, 36 Runs SDK con tags/metadatos, proyección permitida, cero red | Validado local |
| Dataset previo inmutable y antes/después | SHA original, 9 casos × 2 × 2 variantes, controles vs baseline aislado | Validado con dobles; no benchmark de LLM |
| Integración y evidencia nativa | Mismo 4B y MCP, tres casos reales; aprobación de actor de prueba claramente etiquetada | Validado |
| Rechazo, jailbreak, fuente maliciosa y PII | Tests automatizados, E03 y regresiones; sin efectos de escritura | Validado |
| Riesgos, recuperación y aprendizajes | governance.md y reporte de corrección | Validado |
| Diagramas alineados | graph.mmd generado y cotejado; arquitectura conceptual con pending_save | Validado |
| Calidad y reproducibilidad | Ruff, formato, suite y evaluación; carpeta limpia sin dotenv ancestro | Validado |
| Índice, integridad y conservación de fallos | evidence/README.md, hashes de archivos y archivos privados verificados | Validado |
| Historial sin rutas/PII innecesaria antes de distribuir Git | SPEC original y metadatos previos conservados; no se reescribió | Pendiente de autorización/decisión de privacidad |
| Capturas en plataforma LangSmith | JSON/Run local y SVG no son capturas Cloud | Pendiente de autorización Cloud o aceptación docente alternativa |
| Acceso docente al repositorio privado | URL existente, visibilidad no cambiada, sin push autorizado | Pendiente comprobar acceso docente tras publicación autorizada |
| Capturas, formato de reporte y video | Guion e índice disponibles; no se fabrica grabación/capturas | Pendiente humano |
| Tag y publicación unidad_4 | No se creó tag ni se hizo push | Pendiente autorización expresa |

## Rúbrica oficial y evidencia faltante

| Sección oficial | Qué está respaldado | Qué falta para reclamar el nivel completo |
|---|---|---|
| 1. Problema y alcance (15), pp. 1/4 | Tareas verificables, exclusiones, aprobación, requisitos y costes/límites | Capturas numeradas de entrada/proceso y árbol |
| 2. Diseño (20), pp. 1/2/4/5 | Arquitectura referencia/propuesta, grafo real, State, checkpoint/store y recuperación; decisiones justificadas | Capturas de arquitectura, grafo y estado con pie |
| 3. Funcionamiento (25), pp. 2/3/5/6 | README/entorno limpio, modelo gratuito, 3 herramientas, MCP y GitHub reales, mínimos permisos | Capturas terminal/conversación/servicio/config; código en GitHub con acceso lector docente, aún sin push autorizado |
| 4. Pruebas (20), pp. 2/6 | Tabla 9 casos, esperado/obtenido, herramientas, repeticiones, SDK Runs locales, fallos y correcciones | Captura LangSmith normal/límite/error o aceptación docente de la alternativa local |
| 5. Riesgos (20), pp. 2/6/7 | Matriz, guardrails de código, mismo dataset antes/después, dos aprendizajes y falsos positivos | Captura comparación en LangSmith o aceptación docente; capturas del guardrail/jailbreak |

La regla de evidencia de p. 3 exige capturas numeradas con pies; los archivos técnicos disponibles no sustituyen automáticamente esas capturas. Las pp. 6–7 exigen trazas/comparación en LangSmith. No se declara completa la rúbrica mientras esas brechas y la lectura docente sigan pendientes.
