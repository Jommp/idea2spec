# Arquitectura y decisiones verificables

## Referencia académica

```mermaid
flowchart LR
    A[Solicitud sintética] --> B[Análisis manual]
    B --> C[Documentación técnica]
    C --> D[Redacción SPEC PLAN TASKS]
    D --> E[Revisión humana]
    E -->|Cambios| B
    E -->|Aprobación| F[Registro manual]
```

No se midió productividad empresarial. El objetivo es un flujo revisable, sin prometer SLA ni ahorro automático.

## Sistema propuesto

```mermaid
flowchart TD
    CLI[CLI: datos sintéticos] --> Gate[Validar entrada]
    Gate --> Read[LLM elige lectura MCP con presupuesto]
    Read --> Learn[Microsoft Learn MCP remoto]
    Read --> Draft[Generador parametrizado SPEC PLAN TASKS]
    Draft --> Provenance[RF desde citas del usuario; validar alcance]
    Provenance --> Review[interrupt: revisar/refinar/confirmar]
    Review -->|Refinar etapa abierta| Draft
    Review -->|Confirmar| Approval[Checkpoint: aprobación y texto exactos]
    Approval --> Save[Persistir sin sobrescribir]
    Save -->|Error| Retry[interrupt: persistencia pendiente]
    Retry -->|Retomar mismo texto| Save
    Save -->|SPEC o PLAN guardado| Read
    Save -->|TASKS guardado| Joint[Validación conjunta]
    Joint --> PubApproval[interrupt: contenido destino SHA256]
    PubApproval -->|Local| END[END]
    PubApproval -->|Aprobación específica| Journal[Diario durable de POST]
    Journal --> GitHub[GitHub REST Issues]
    GitHub --> END
```

El [grafo real](graph.mmd) se genera con `draw_mermaid()` y se compara automáticamente con la salida del comando `--graph`. El dibujo anterior es conceptual; el generado tiene correspondencia con los nodos reales, incluido `persistence_pause`.

`State` en `graph.py` contiene hilo, etapa, solicitud, `scope_source`, revisión, borrador, aprobados, referencias, presupuestos, propuesta/hash y resultado. `pending_save` conserva etapa, Markdown exacto y SHA-256. La confirmación actualiza aprobación y pendiente en un paso anterior al I/O. Los puntos de entrada usan durability="sync", comprobado también con salida abrupta del proceso antes del guardado. La recuperación no pasa por selección de herramientas ni generación. Tras guardar, se vacía la pendiente y se avanza. Un estado bloqueado no es finalización exitosa.

La fuente de alcance empieza en la solicitud. Solo una aclaración explícita de alcance o una respuesta a una pregunta abierta puede ampliarla antes de confirmar SPEC. Los comentarios de revisión y errores no autorizan capacidades. Las etapas cerradas no se editan. El modelo selecciona citas de una enumeración de fragmentos del usuario y el código construye desde ellas las descripciones RF; no acepta un cuerpo RF libre. Criterios y propuestas siguen necesitando revisión humana.

`SqliteSaver` conserva continuidad del hilo; `SqliteStore` conserva únicamente una preferencia aprobada entre hilos. El diario de publicación es otro SQLite: reserva el hash antes de escribir, devuelve el resultado persistido si ya fue publicado y detiene resultados inciertos. No se promete transacción distribuida ni reconciliación automática.

Solo `search_docs` se expone al modelo. `validate_artifacts` y la publicación protegida se ejecutan de forma determinista. Microsoft Learn se consulta mediante MCP Streamable HTTP real, descubrimiento y esquema, sin sustitución REST. La lectura se aísla en un proceso con timeout que también limita la limpieza del SDK/DNS.

| Elegida | Alternativa | Razón | Coste / limitación |
|---|---|---|---|
| Ollama 4B instalado | API de pago u otro modelo | Contrato local y coste adicional cero | Revisión semántica necesaria; GPU limitada |
| LangGraph | LangChain solo | Estado, rutas, interrupción y recuperación | API versionada; complejidad de persistencia |
| Python | n8n de la referencia | Tests reproducibles de alcance, hashes y recuperación | Instalación y mantenimiento de código |
| CLI y un generador por etapa | Web UI o varios agentes | Alcance mínimo y una política compartida | Sin edición visual ni agentes revisores |
| Citas RF y capacidades conocidas | Solo prompt | Limita autoridad del modelo y detecta ampliaciones conocidas | No certifica semántica completa ni exhaustividad |
| Checkpoint de aprobación y reintento de I/O | Regenerar tras error | Preserva exactamente la decisión humana | Requiere espacio/permisos disponibles; no reescribe archivos ajenos |
| SDK LangSmith local | Cloud automático | Evaluación reproducible sin envío | Capturas de plataforma pendientes |
| Historial intacto y export-ignore | Reescritura no autorizada | Preservar contrato/evidencia y respetar autorización | Historial aún tiene identificadores/rutas; ZIP público excluye contrato |
