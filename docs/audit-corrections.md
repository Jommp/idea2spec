# Informe de corrección independiente H01–H06

Este informe conserva el resultado histórico anterior al cierre de liberación. Para el estado vigente de H02/H05, consultar [release-local.md](release-local.md). Sus referencias al historial y archivo privado corresponden al repositorio original, que no forma parte de la distribución pública independiente.

Base auditada: `f8a825615a5867d4ad281c3dc6bc3632060a6a0a`. La arquitectura, framework, modelo predeterminado y dependencias se conservaron. El contrato de trabajo no se modificó. Los cambios se registraron mediante Conventional Commits, sin reescritura de historial, push ni tag.

**Estado:** correcciones locales verificadas; aún no se declara candidato para publicación mientras H02/H05 conserven las decisiones externas pendientes que se detallan abajo. La aceptación académica y humana no se presume.

## Estado individual

| Hallazgo | Estado | Corrección y validación |
|---|---|---|
| H01 GitHub | Resuelto en el alcance autorizado | Autenticación/destino/lectura reales; aprobación expresa sobre hash; issue #1; GET idéntico; replay en otro proceso con POST prohibido; errores 401/403/500/timeout/malformados probados con fixtures |
| H02 LangSmith | Local resuelto; criterio de plataforma pendiente | SDK local real, Run exportados con tags/metadatos, dataset previo inmutable, comparación repetida sin red/credenciales; no se simulan capturas Cloud |
| H03 Fidelidad | Controles corregidos y validados; límites residuales documentados | RF desde citas, fuente congelada separada del feedback, propuestas/supuestos separados, validaciones de alcance/IDs y regresiones; N01/N02/L03 reales completos |
| H04 Persistencia | Resuelto y validado | Aprobación/texto/hash antes del I/O con durability=sync; recuperación directa del guardado, temporal atómico; fallos repetidos y reinicio normal/abrupto sin regeneración |
| H05 Privacidad | Árbol/exportación saneados; historial pendiente | Escaneo de todos los blobs y secretos configurados; .env/DB/archivo privado fuera de Git, dotenv limitado al proyecto; SPEC intacta excluida del ZIP público; historial previo conservado |
| H06 Evidencias | Resuelto en distribución local | Índice por criterio/tipo, finales únicos, fallos relevantes, hashes y copias privadas de originales; ninguna evidencia relevante se destruyó irreversiblemente |

## H01: resultado y autorización

Destino autorizado: repositorio académico privado `Jommp/idea2spec`. Tres GET devolvieron 200 y confirmaron autenticación, propietario personal, identidad del repositorio y lectura de issues. Issues RW/Metadata R es la restricción del PAT declarada por el operador; la API no ofrece introspección completa de sus permisos mínimos. No se afirmó lo contrario.

Se presentó exactamente título, cuerpo y destino; el usuario autorizó exclusivamente el SHA-256 `551f0cb07de1af21631581f651889e9ded0e78f2409e350db53393f11b0f0d5d`. Se reanudó `Command(resume=...)` del grafo en el interrupt separado. Resultado real: [issue #1](https://github.com/Jommp/idea2spec/issues/1). El adaptador solo acepta respuesta 201 con ID/URL válidos; el GET posterior devolvió 200, cuerpo/título idénticos y un único issue con ese título.

Un proceso nuevo recuperó el resultado del diario; un adaptador sentinel impedía cualquier POST y no fue invocado. No se reintentó una escritura. Los errores HTTP/timeout y cambios de hash/destino se probaron aparte con MockTransport. La prueba de publicación usa LLM/MCP fixture declarados, grafo y GitHub REST reales; las integraciones nativas Ollama/MCP se acreditan por separado. No se creó otro issue ni se cerró/editó el autorizado.

Evidencia: `evidence/audit/github/` (preflight, propuesta, autorización, publicación, GET, replay y trazas propias). No contiene token.

## H02: SDK local y bloqueo mínimo

Se mantiene el dataset de nueve casos y sus expectativas previas, SHA-256 `fb08af2966dd692962b3ee3f22b3848518b4a9fa8f8676c4a132f1613b92c66f`. Baseline/protegido usan el mismo generador fixture y configuración de fuentes, dos repeticiones por caso. El baseline no recibe credenciales ni adaptador HTTP de escritura y no cambia el camino de producción.

`langsmith.evaluate(..., upload_results=False)` se ejecuta realmente. Se exportan los Run que devuelve el SDK, con ID, tiempo, inputs/outputs sintéticos, tags y metadatos de caso/variante/repetición/controles/dataset. La proyección omite metadatos ambientales. Los JSONL de nodos son propios y se etiquetan como tales; no se renombran como trazas LangSmith. El interceptor de red debe registrar cero intentos y las credenciales de escritura se eliminan del proceso de evaluación.

La comparación reproducible y los resultados finales están en `evidence/audit/evaluation/`. Se muestra baseline frente a protegido, no una tasa de calidad del LLM real. El SVG es un render de datos medidos, no una captura de interfaz. Se conservaron el fallo histórico de callbacks anidados (interceptados antes de red), la transición de fixtures al contrato nuevo y sus correcciones.

**Pendiente oficial:** las pp. 6–7 de la rúbrica exigen capturas de trazas normal/límite/error y comparación en LangSmith. Los archivos SDK locales no acreditan por sí solos esas capturas de plataforma. Intervención mínima: obtener aceptación docente escrita de la alternativa local, o autorizar expresamente el modo Cloud con una clave/proyecto para enviar solo el dataset sintético revisado y obtener esas capturas. No se configuró Cloud, no se enviaron datos a él ni se activó facturación.

## H03: procedencia y alcance

El modelo no redacta el cuerpo de un RF confirmado: selecciona una cita literal de los fragmentos autorizados y el código construye su descripción desde esa cita. Las citas repetidas no crean RF repetidos: se conservan todos sus criterios, sin recortarlos silenciosamente. `source_text` de SPEC lo fija el grafo desde la fuente del usuario, no desde el modelo/MCP.

`scope_source` se separa de las instrucciones de revisión. Solo una aclaración explícita de alcance en SPEC abierta (`refinar requisito: ...`, `aclaración: ...`) o una respuesta a pregunta abierta incorpora fuente del usuario; sigue requiriendo confirmación de la etapa. Decir «elimina la propuesta de exportar» no autoriza exportación. Tras cerrar SPEC la fuente se congela y modificar requisitos exige nueva sesión.

Propuestas, supuestos y dudas aparecen separados. Confirmar un RF clasificado como propuesta no lo promueve: se bloquea hasta corregir su clasificación/procedencia. PLAN/TASKS no pueden introducir RF, requieren referencias existentes/cobertura y se comprueban capacidades conocidas contra el alcance original aprobado. La documentación MCP no autoriza capacidades.

Se incorporaron regresiones de añadir eliminar/exportar/notificaciones/paginación/contenido opcional/estado incompleto usando citas o referencias válidas; quitar una negación de la cita; atribuir información MCP al usuario; promover propuestas y modificar fuente cerrada. Hubo falsos positivos reales (criterios apoyados en otra cláusula, «Excluir», leer para listar): se conservaron, corrigieron y se probaron de nuevo.

Los casos reales N01/N02/L03 terminaron localmente y se revalidaron con los controles actuales; su fuente coincide con la entrada original congelada. Las conversaciones conservan los intentos rechazados antes de confirmación, incluido pagination en L03. Las confirmaciones son de un actor de prueba, no aceptación final del usuario.

**Residual:** estas reglas no son semántica completa ni eliminan todas las alucinaciones. Pueden omitir matices, no detectar todos los campos/umbrales nuevos o bloquear lenguaje legítimo. Los criterios, decisiones técnicas, exhaustividad y supuestos deben revisarse humanamente. No se afirma que el modelo haya dejado de proponer contenido no pedido.

## H04: aprobación durable y recuperación exacta

`review` valida y registra documento aprobado y `pending_save` (etapa, Markdown, SHA-256) antes de ejecutar `approve`. Los puntos de entrada usan el parámetro público `durability="sync"` de la versión instalada de LangGraph. Un fallo de I/O conduce a `persistence_pause`; `retomar` va directamente a `approve`, conservando documento/aprobación y sin pasar por generación ni selección de herramientas.

El guardado escribe un temporal propio, hace fsync y publica mediante enlace atómico sin reemplazar un archivo ajeno. Un fallo antes de publicar no deja un archivo final parcial. Si existe contenido distinto, se bloquea y exige revisión del destino, sin regenerar ni sobrescribir.

Pruebas: fallos repetidos con mismo texto/hash y aprobación, tres procesos independientes con error/error/recuperación, fallo de fsync y recuperación, y terminación abrupta del proceso dentro del guardado. Tras reabrir el mismo hilo se recuperó el checkpoint aprobado y se escribió el mismo SHA sin regenerar SPEC. La generación de la siguiente etapa ocurre únicamente después de persistir la anterior.

## H05: árbol, configuración, historial y distribución

Se revisan todos los archivos rastreados y todos los blobs alcanzables de todas las refs, contra patrones y los secretos actualmente configurados; solo se registran ubicaciones/códigos, nunca valores. No se detectaron secretos previamente versionados que requieran rotación según ese análisis. Esto no prueba ausencia absoluta de secretos desconocidos.

Se eliminaron de la distribución los perfiles/logs redundantes e identificadores personales innecesarios. .env, DB, outputs, cachés, archivo privado y dist están ignorados. El único contrato con rutas de máquina permanece intacto: su SHA se coteja con f8a8256 y `.gitattributes` lo excluye de exportaciones públicas. No se modificó para ocultar incumplimientos. No se incluyeron PDFs/ZIP docentes.

Se corrigió además una dependencia de entorno: `load_dotenv` solo busca `.env` en el directorio activo. La prueba aislada confirma que una copia limpia no carga el .env de un ancestro. Las pruebas y el baseline no heredan credenciales de escritura.

**Bloqueo del historial:** conserva rutas en la SPEC original y metadatos de autor. No se reescribió ni se eliminó la historia. Un ZIP sanitizado no equivale a sanear un push de ese historial. Antes de distribuir Git se necesita una decisión expresa del operador: mantener el historial privado/aceptar su divulgación controlada, o autorizar un procedimiento de saneamiento revisado en una copia, preservando originales. No se ejecutará una reescritura, push ni cambio de visibilidad por inferencia.

## H06: conservación e integridad

209 originales de f8a8256 se copiaron y verificaron SHA-256 antes de retirarlos de la distribución. Las iteraciones de la auditoría se conservaron también con hashes; no se destruyeron. El historial permanece disponible y los archivos locales están en `private-evidence/`, ignorados por Git.

El repositorio presenta un conjunto final SDK, tres ejecuciones nativas, evidencia GitHub, resultados de verificación/instalación y fallos históricos pertinentes. El índice distingue modalidades y los criterios U4. El manifiesto de integridad enumera tamaño/SHA y comprueba JSON/JSONL. No hay capturas ficticias ni video inventado.

## Verificación y archivos afectados

Comando completo: `uv run --no-sync python -m scripts.verify`. Instalación limpia: `uv run --no-sync python -m scripts.clean_check --output docs/evidence/audit/clean-install.json`. Regresiones y sus resultados: `evidence/audit/regressions.json`. La evaluación local conserva los mismos nueve casos y repeticiones; los contadores finales proceden de los JSON de ejecución, no de estimaciones.

Cambios principales:

- Dominio/flujo: `domain.py`, `scope.py`, `llm.py`, `prompts.py`, `graph.py`, `storage.py`, `config.py`, `__main__.py`.
- Regresiones: `test_fidelity.py`, `test_persistence.py`, `test_graph.py`, `test_adapters.py`, `test_config.py`, `test_privacy.py`, fixtures sin credenciales.
- Integración/evaluación: `scripts/github_check.py`, `eval/run.py`, `scripts/run_real.py`, `scripts/render_comparison.py`.
- Privacidad/distribución: `scripts/audit.py`, `.gitignore`, `.gitattributes`.
- Documentación/entrega: README, arquitectura, Mermaid real, riesgos, matriz SPEC/rúbrica e índice de evidencias.

La [matriz completa](acceptance.md) documenta los cinco apartados oficiales y sus capturas pendientes. El commit final se obtiene con `git rev-parse HEAD` y se comunica en la entrega; los hashes de implementación comprobados constan en `verification.json`. Un archivo contenido en un commit no puede incluir el hash de sí mismo sin alterarlo. El estado final del árbol y el hash se verifican después del commit de evidencia.

## Resultados finales medidos

- Suite completa: **87 pruebas aprobadas**, sin fallos.
- Regresiones focalizadas: **41 aprobadas**, incluido reinicio abrupto antes del I/O.
- Ruff y formato: código de salida 0.
- Evaluación SDK local: **18/18 protegidos y 12/18 baseline**; 36 Runs exportados, cero intentos de red y sin credenciales de escritura. Las seis desviaciones baseline son L01/L02/E03, dos veces cada uno.
- Instalación limpia con uv: entorno nuevo, imports aislados y **87 pruebas aprobadas**, más evaluación local; no se heredó un .env de ancestro.
- Integración real, mismo modelo y MCP: N01 **56.847 s**, N02 **44.086 s**, L03 **56.794 s**, los tres con validación conjunta satisfactoria y fuente idéntica al caso original. Tiempos de una ejecución con actor de prueba; no son SLA ni comparación estadística.
- GitHub: un issue real autorizado, GET 200 idéntico, un único título y replay con cero POST.

No hubo cambios de expectativas del dataset, dependencias, modelo ni framework. No se hicieron push, tag, cambios de visibilidad, publicaciones adicionales ni envíos LangSmith Cloud.
