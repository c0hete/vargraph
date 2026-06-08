# vargraph

Herramienta que construye un grafo de variables marcadas con `# DOC_VAR:` en proyectos Python.

## Reglas operativas

- Toda constante/configuración que deba rastrearse se marca con `# DOC_VAR: NAME`.
- El marker precede a la asignación (1-3 líneas).
- El grafo se regenera con `vargraph --sync` tras cada cambio.
- El grafo persistido se trata como **asistente**, no como fuente de verdad: si entra en
  conflicto con el código, el código gana y `--check` falla.

## Convenciones de código

- Stdlib únicamente en el runtime. Cero dependencias externas.
- `from __future__ import annotations` en todos los módulos.
- Type hints en todas las funciones públicas.
- Sin `print` directo en lógica; usar `print` solo en el CLI.
- Sin side effects al importar módulos.

## Estructura

- `src/vargraph/scanner.py`: encuentra markers y extrae tipo/valor.
- `src/vargraph/resolver.py`: encuentra referencias cruzadas.
- `src/vargraph/graph.py`: serialización a JSON y drift detection.
- `src/vargraph/queries.py`: query / impact / orphans.
- `src/vargraph/diff.py`: diff entre grafos (text + json).
- `src/vargraph/context.py`: context pack compacto para IA.
- `src/vargraph/cli.py`: entry point CLI.

## Dogfooding

vargraph puede aplicarse a sí mismo. Para regenerar el grafo propio:

```bash
cd C:\CODIGO\vargraph
vargraph --sync
```

## Pipeline mínimo (gates)

Todo PR o commit a vargraph debe pasar estos gates:

| Gate | Comando | Bloquea merge |
|---|---|---|
| Lint | `ruff check .` | sí |
| Tests | `pytest` | sí |
| Security | `bandit -r src/` | warning, no bloquea |
| Secrets | `gitleaks detect` | sí |
| Drift código↔graph | `vargraph --check` | sí |

## Rol en el toolkit

vargraph es el componente **indexer** del toolkit de Jose. Produce `docs/vargraph.json`
como artefacto principal. Otros tools consumen ese JSON.

### Inputs
- Código fuente del proyecto (archivos `.py`, `.md`, `.env*`, `.toml`, `.yaml`, `.yml`)
- Markers `# DOC_VAR: NAME` opt-in en el código

### Outputs
- `docs/vargraph.json`: grafo con nodos, edges, SHA del proyecto.
- `vargraph --diff --format json`: diff estructurado listo para commit_crafter.
- `vargraph --context`: context pack compacto para inyección a IA.

### Contratos (estables desde v0.1)
- `schema_version` siempre presente en el JSON.
- Exit codes: `0` OK, `1` drift/error de validación, `2` error de uso.
- CLI standalone (`python -m vargraph.cli`) y API Python (`from vargraph.graph import build_graph`).
- Formatos: `--format text` (default) y `--format json` (para diffs).

### Tools que consumen vargraph

| Tool | Estado | Consume |
|---|---|---|
| `commit_crafter` | planeado | `vargraph --diff --format json` |
| `context_loader` | planeado | `vargraph --context` |
| `preflight` (existe como skill) | evolución futura | `vargraph.json` para saber qué constantes son críticas |
| `docs_guard` (existe en security-check) | futuro: extraer a paquete | artefacto paralelo, no depende de vargraph |
