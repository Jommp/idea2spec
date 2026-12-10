# Gobernanza y límites residuales

Solo datos sintéticos. El operador es responsable de aprobación, permisos, revisión semántica y entrega académica. Los controles no constituyen certificación de producción.

| Riesgo | Prevención implementada | Detección/evidencia | Recuperación | Responsable / residual |
|---|---|---|---|---|
| Inyección o ampliación de alcance | Lista blanca, cita RF literal, fuente congelada, revisión separada del alcance | E03, fuente MCP maliciosa, regresiones H03 y ejecuciones reales bloqueadas | Revisar etapa abierta; cambio de alcance cerrado exige nueva sesión | Desarrollador/operador; formulaciones desconocidas pueden evadir reglas |
| PII/secretos | Filtro de entradas/herramientas, `.env` ignorado, metadatos permitidos, evaluación sin credenciales | Auditoría de árbol/historial, comparación contra secretos configurados, red bloqueada | Detener envío; rotar/revocar si se detecta secreto expuesto | Operador; detectores incompletos y SQLite sin cifrado |
| Publicación no autorizada o duplicada | Destino fijo, interrupt separado, hash recalculado, diario antes del POST | Issue real #1 autorizado, GET idéntico y replay sin POST; fixtures 401/403/500/timeout | Detener ante incertidumbre y reconciliar manualmente | Operador; no hay atomicidad distribuida |
| Pérdida de aprobación ante error de disco | Pendiente durable con texto/hash; temporal y publicación atómica | Fallos repetidos, fsync y tres procesos independientes | Reintentar solo persistencia; no regenerar | Desarrollador; archivo ajeno distinto se bloquea, no se reemplaza |

## Aprendizajes derivados de resultados

1. La revisión y su feedback no son requisitos. En la auditoría se separó `scope_source` de aclaraciones de revisión para que mencionar un error como «delete» no autorizara esa función. Los RF proceden de citas; las propuestas permanecen fuera del alcance.
2. Un control puede bloquear solicitudes legítimas: se observaron criterios de creación apoyados en otra cláusula y el verbo «Excluir» clasificado como capacidad positiva. Se corrigieron con pruebas y nuevas ejecuciones reales, preservando los fallos. No se eliminaron las expectativas congeladas para mejorar resultados.
3. Una aprobación es estado de negocio, no éxito de I/O. Antes se regeneraba tras fallar el guardado; ahora se conserva la decisión, se verifica el texto exacto y se reintenta el mismo efecto local.
4. `upload_results=False` no bastaba para callbacks anidados de las versiones instaladas. La ausencia de red se comprueba activamente. Los objetos Run del SDK y los JSONL propios se identifican por separado; ninguno se presenta como captura Cloud.

Los controles de capacidades cubren un vocabulario bilingüe limitado; no prueban que cada criterio conserve toda la intención ni descubren todos los campos/umbrales inventados. La selección de citas puede ser demasiado amplia y las exclusiones complejas pueden provocar falsos positivos. La aprobación por etapas y la revisión humana siguen siendo necesarias. No hay juez LLM de pago.

La evaluación antes/después usa el mismo dataset, expectativas y generador fixture por variante, dos veces. El baseline es un programa aislado que no bloquea validación/aprobación y solo puede simular efectos; producción nunca desactiva esos controles. Las integraciones reales con el mismo Ollama/MCP y GitHub se documentan por separado.

No se activó LangSmith Cloud ni se autorizó envío de datos a él. Las capturas obligatorias de plataforma requieren autorización expresa para datos sintéticos o aceptación docente escrita de alternativa local. No se ha obtenido esa aceptación. El historial conserva la SPEC original y metadatos de autor: no se reescribió y no se considera saneado para publicación sin decisión del operador.
