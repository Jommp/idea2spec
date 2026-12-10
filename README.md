# Idea2Spec · Unidad 4

Agente académico local que transforma solicitudes sintéticas en `SPEC.md`, `PLAN.md` y `TASKS.md`. Un único generador parametrizado, Ollama `qwen3.5:4b`, LangGraph, SQLite, Microsoft Learn MCP y publicación opcional por GitHub REST. No genera aplicaciones ni ejecuta comandos del usuario.

La revisión H01–H06 está en [docs/audit-corrections.md](docs/audit-corrections.md). El [cierre H02/H05](docs/release-local.md) documenta la distribución con historial independiente, sin SPEC privada, y la visualización local de evidencias mediante Phoenix. El historial original se conserva exclusivamente como respaldo privado.

## Instalar con uv

Entorno comprobado: Python 3.12, uv, Ollama local con el modelo indicado ya instalado. No se descargan modelos automáticamente ni se utilizan APIs comerciales de LLM. Dependencias y backend fijados en `requirements.txt`; `pyproject.toml` obtiene sus dependencias de ese archivo.

```bash
uv venv --python python3 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
uv pip install -e . --no-deps --no-build-isolation
cp .env.example .env
```

Configura `OLLAMA_BASE_URL` y `OLLAMA_MODEL` en `.env`. En WSL comprueba el acceso al servicio: el localhost de Windows puede diferir del de WSL; se admiten localhost, IP privada o nombre `.local`. No pegues tokens en conversaciones. Si el caché del usuario está restringido: `export UV_CACHE_DIR="$PWD/.cache/uv"`.

```bash
ollama list
uv run --no-sync python -m scripts.probe_integrations
uv run --no-sync python -m idea2spec
uv run --no-sync python -m idea2spec --resume THREAD_ID
uv run --no-sync python -m idea2spec --graph
```

La sonda hace lecturas reales de Ollama/MCP; no publica. `python -m idea2spec` también funciona con el entorno activado. `uv run --no-sync` respeta las versiones instaladas; no es necesario `uv sync`.

## Revisión y alcance

Cada etapa muestra borrador, pendientes y referencias. `confirmar` acepta exactamente esa etapa; `refinar <texto>` o texto libre revisa su borrador; `cancelar` termina. Ningún texto libre equivale a aprobación. Para añadir/cambiar alcance explícitamente mientras SPEC está abierta, usa `refinar requisito: <oración completa>`. Las respuestas a preguntas bloqueantes también se conservan como fuente del usuario. Una vez confirmada SPEC, cambiar requisitos exige cancelar y crear otra sesión.

Los requisitos RF se construyen desde citas literales de la solicitud y aclaraciones de alcance, no desde prosa libre del modelo ni documentación MCP. Las propuestas y los supuestos se muestran separados y no conceden capacidades. Los comentarios de revisión y errores del validador no se convierten en fuente de alcance. PLAN/TASKS referencian exclusivamente RF confirmados; la fuente original queda congelada en SPEC. Una misma cita no crea RF repetidos: sus criterios se conservan juntos.

La validación comprueba procedencia, estructura, IDs, cobertura, dependencias y ciertas ampliaciones de capacidades mediante reglas bilingües. No verifica semántica completa, exhaustividad, todos los campos nuevos ni todas las formulaciones lingüísticas. Puede haber falsos positivos/negativos: revisa los criterios, propuestas y decisiones antes de confirmar. Una sugerencia no pasa a RF simplemente por confirmar un borrador inválido.

Solo se escriben documentos confirmados en `outputs/<thread_id>/`. El checkpoint registra primero documento aprobado, texto exacto y SHA-256 pendiente de guardar. Si falla el disco, `retomar` solo reintenta ese guardado; conserva aprobación y contenido incluso tras reiniciar. La escritura usa un temporal propio y publicación atómica sin reemplazar archivos ajenos. Los borradores no se escriben como Markdown.

Ctrl+C conserva el último checkpoint durable. Si sales antes de introducir la solicitud aún no hay checkpoint. Las sesiones antiguas sin procedencia no se convierten silenciosamente: los documentos cerrados siguen inmutables y puede ser necesario iniciar una nueva sesión para generar documentos con el contrato reforzado.

Preferencia de idioma aprobada entre hilos:

```bash
uv run --no-sync python -m idea2spec --language English --remember-language
```

Checkpoint de corto plazo, store de preferencias y diario de publicación están separados en `.idea2spec/*.sqlite`, excluidos de Git. No están cifrados; protege el directorio con permisos del sistema operativo.

## GitHub y aprobación separada

Configura `GITHUB_REPOSITORY=owner/academic-repository` y `GITHUB_TOKEN` en `.env`. Usa un fine-grained PAT limitado a ese repositorio con Issues: Read and write y Metadata: Read-only. No se extraen ni muestran credenciales.

Tras TASKS, la CLI presenta destino, título, cuerpo y hash exactos. Solo `publicar <hash>` autoriza el POST; confirmar una etapa no autoriza publicar. `local` termina sin efectos externos. Sin token, se conserva el interrupt para configurar credenciales o terminar localmente. El diario reserva el hash antes del POST, nunca reintenta escrituras y bloquea resultados inciertos hasta reconciliación manual.

H01 produjo un único [issue real autorizado](https://github.com/Jommp/idea2spec/issues/1) en un repositorio privado. Se verificó por GET y se reanudó desde otro proceso con un adaptador que prohíbe POST: no hubo duplicación. La prueba usó documentos y MCP fixture declarados; el grafo y GitHub REST fueron reales. Las pruebas Ollama/MCP son independientes.

```bash
uv run --no-sync python -m scripts.github_check --preflight
```

No ejecutes otra preparación/publicación de prueba sin revisar su contenido y obtener autorización específica. El permiso mínimo del PAT se respalda por la configuración del operador; los GET no permiten introspección completa de sus restricciones. La creación 201 sí prueba la escritura autorizada. No borres el diario para repetir un timeout; busca el título de sesión y reconcilia el estado remoto.

## Pruebas y evidencia local

```bash
uv run --no-sync python -m scripts.verify
uv run --no-sync python -m pytest -q
uv run --no-sync python -m eval.run --output .idea2spec/evaluation-manual
uv run --no-sync python -m scripts.clean_check
uv run --no-sync python -m scripts.audit
```

`verify` ejecuta Ruff, formato, tests, evaluación SDK local, grafo real y diff-check; falla con código no cero ante regresiones. El dataset original de nueve casos conserva su SHA-256 y expectativas, con dos repeticiones por variante. Baseline y protegido usan el mismo doble determinista y fuentes fixture, sin credenciales de escritura ni red. No equivale a medir calidad estadística de Ollama.

El evaluador exporta objetos `Run` reales devueltos por `langsmith.evaluate(..., upload_results=False)`, con metadatos y etiquetas. Los JSONL propios se identifican aparte. La instrumentación LangChain anidada se desactiva para evitar subidas involuntarias; un interceptor exige cero intentos de red. `LANGSMITH_TRACING=false` y `LANGCHAIN_TRACING_V2=false` son predeterminados.

La visualización alternativa usa Phoenix local e importa los 36 Run existentes sin nuevas inferencias: [procedimiento](docs/release-local.md). Su aceptación docente y las capturas humanas permanecen pendientes. El propietario ha descartado Cloud y claves externas. El código opcional de Cloud se conserva desactivado; no debe habilitarse para este procedimiento.

Integraciones reales separadas, sin publicación:

```bash
uv run --no-sync python -m scripts.run_real --case N01
uv run --no-sync python -m scripts.run_real --case N02
uv run --no-sync python -m scripts.run_real --case L03
```

Estos scripts usan un actor de prueba para confirmar/revisar etapas, no constituyen aceptación humana final. La [evidencia](docs/evidence/README.md) distingue pruebas automatizadas, SDK con dobles, ejecuciones reales y fallos relevantes. Se conservaron los originales históricos en un archivo privado con hashes, sin reescribir Git.

## Límites y entrega

Hasta 8,000 caracteres por entrada; 3 consultas MCP por etapa; 2 intentos totales en lecturas transitorias; timeout externo 30 s; 5 refinamientos por etapa; 40 pasos por turno; inferencia acotada por tokens y timeout de lectura 180 s. Un bloqueo no es éxito ni activa publicación. Los modelos pueden inventar o malinterpretar aun con estos controles.

Arquitectura, decisiones y memoria: [architecture.md](docs/architecture.md). Riesgos: [governance.md](docs/governance.md). Auditoría SPEC/rúbrica: [acceptance.md](docs/acceptance.md). Licencias: [licenses.md](docs/licenses.md). Capturas y guion humano: [demo.md](docs/demo.md).

No hay CI, web UI, contenedores ni despliegue remoto. La instalación local reproducible es el despliegue U4. No se hizo push, no se creó `unidad_4` ni se cambió la visibilidad del repositorio. La aprobación del issue no autoriza esas acciones.
