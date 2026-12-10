# Cierre local de H02 y H05

Procedencia técnica: `448efa51f5bf02d3cfeda57636bebeb88a30bbb9`.
La distribución añade únicamente el cierre H02/H05 sobre esa base. No es una
repetición de la auditoría ni de las ejecuciones reales del LLM.

## H05: distribución independiente

El repositorio original conserva sus 22 commits y la SPEC privada intactos.
El respaldo completo adicional `private-evidence/release-backup/original-22.bundle`
se verifica con `git bundle verify`; nunca debe publicarse.

La copia `dist/idea2spec-public` tiene una raíz Git nueva, rama `public-u4`, sin
remoto ni tags. Autor y committer: `Jommp <43457015+Jommp@users.noreply.github.com>`.
No se modifica Git global. La fecha del commit se hereda de la base técnica para
permitir reconstrucciones deterministas; no representa una nueva medición.

Se copian solamente archivos versionados de la base y adiciones H02/H05 enumeradas.
Se excluyen físicamente la SPEC privada y `.gitattributes`, sin depender de
`export-ignore`. No se copian `.git`, configuraciones privadas, materiales docentes,
entornos, `.env`, bases de datos, outputs ni respaldos. Los `SPEC.md` de pruebas
sintéticas sí se conservan. Los gráficos son Mermaid y SVG de comparación;
no hay capturas raster de escritorios o metadatos personales.

`release-provenance.json` identifica la base y los SHA-256 de la distribución.
Los informes en `docs/evidence/audit/` y `historical/`, incluido `integrity.json`,
conservan sus bytes y describen el estado original auditado. No certifican este
nuevo historial. Sus referencias a archivos privados no implican redistribución.
El manifiesto nuevo cubre los documentos actualizados, sin falsear los hashes
de las evidencias anteriores.

Desde el repositorio original, con destino aún inexistente:

```bash
python3 -m scripts.prepare_public
```

El preparador pertenece exclusivamente al original. En la copia pública el auditor
funciona sin SPEC privada, commits antiguos, credenciales ni remoto:

```bash
uv run --no-sync python -m scripts.audit
```

Comprueba árbol, blobs de todas las refs, metadatos de commits, identidades,
manifiesto y formatos JSON/JSONL/SVG. Guarda `.idea2spec/public-privacy.json` sin
sobrescribir evidencia histórica. Un escaneo por patrones no garantiza ausencia
absoluta de secretos desconocidos. Los reportes de validación de esta liberación
se entregan aparte para evitar circularidad entre manifiesto, commit y reporte.

## H02: Phoenix local

Phoenix `22.3.0` importa los 36 Run existentes mediante su API local. No se repiten
LLM, MCP, GitHub ni evaluación. El SDK LangSmith y el agente permanecen intactos;
las dependencias opcionales de Phoenix se aíslan mediante uvx.

Desde la raíz de la copia pública:

```bash
UV_CACHE_DIR="$PWD/.cache/uv" UV_TOOL_DIR="$PWD/.idea2spec/uv-tools" \
  uvx --from arize-phoenix==22.3.0 python scripts/phoenix_local.py
```

Abrir `http://127.0.0.1:6006`, proyecto `idea2spec-sdk-local`. Seleccionar un intervalo
que incluya **10 de diciembre de 2026, 03:00 UTC**, fecha de los registros originales.
Filtrar tags N01/L01/E01 (normal/límite/error) y baseline/protected. Caso, variante
y repetición están en metadatos. Un caso de error controlado no implica un fallo
SDK. La comparación medida permanece en `audit/evaluation/comparison.md` y
`results.json`; no se inventa otra puntuación ni evaluación Phoenix.

Ctrl+C cierra el servicio. Cada inicio usa una base temporal nueva y reimporta
los registros. Añadir `--check` al comando verifica importación/lectura y cierra.
La primera ejecución descarga paquetes públicos; después puede usarse `uvx --offline`
con el caché preparado. HTTP y gRPC se enlazan exclusivamente a `127.0.0.1`.
Se desactivan telemetría, recursos externos, actualización de costes y asistente.
El proceso bloquea conexiones y DNS fuera de loopback; el cliente ignora proxies.
No necesita claves ni envía trazas fuera del equipo. No habilitar Playground,
modelos externos ni exportaciones desde la interfaz.

La adaptación conserva input/output, timestamps, tags y metadatos. Cada Run raíz
es un span CHAIN independiente. Trace ID: UUID original sin guiones; span ID:
primeros 16 hexadecimales de SHA-256 del Run ID, comprobando colisiones. Se conservan
ambos IDs originales en metadatos. No se crean padres, tokens, costes, spans de
herramientas ni tiempos intermedios. La duración deriva de timestamps SDK del
fixture determinista y no mide una inferencia real de Ollama.

`docs/evidence/release/phoenix-check.json` registra importación, lectura posterior
y respuesta HTTP de la interfaz; no es una captura. Los Run son evidencia nativa
del SDK LangSmith; Phoenix es una visualización derivada. **La aceptación académica
de esta alternativa y las capturas humanas siguen pendientes.**

## Publicación posterior: requiere autorización

No publicar el respaldo ni cambiar la visibilidad del remoto original. Se propone
añadir una rama al remoto privado, conservando `master`. Solo tras autorizar el
hash exacto de la copia pública:

```bash
cd dist/idea2spec-public
git status --short
git rev-parse HEAD
git remote add origin https://github.com/Jommp/idea2spec.git
git push origin HEAD:refs/heads/public-u4
```

Si la rama ya existe, detenerse y revisar; nunca forzar. Esto mantiene el remoto
privado: sus colaboradores autorizados siguen teniendo acceso al historial antiguo.
Para una distribución abierta debe autorizarse un remoto vacío independiente;
nunca hacer público el remoto original. No se crea el tag `unidad_4`.
