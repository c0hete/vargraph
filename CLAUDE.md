# vargraph

Herramienta que construye un grafo de variables marcadas con `# DOC_VAR:` en proyectos Python.

## Reglas operativas

- Toda constante/configuración que deba rastrearse se marca con `# DOC_VAR: NAME`.
- El marker precede a la asignación (1-3 líneas).
- El grafo se regenera con `vargraph --sync` tras cada cambio.
- El grafo persistido se trata como **asistente**, no como fuente de verdad: si entra en
  conflicto con el código, el código gana y `--check` falla.

## Convenciones de código

- Stdlib únicamente. Cero dependencias externas.
- `from __future__ import annotations` en todos los módulos.
- Type hints en todas las funciones públicas.
- Sin `print` directo en lógica; usar `print` solo en el CLI.
- Sin side effects al importar módulos.

## Estructura

- `src/vargraph/scanner.py`: encuentra markers y extrae tipo/valor.
- `src/vargraph/resolver.py`: encuentra referencias cruzadas.
- `src/vargraph/graph.py`: serialización a JSON y drift detection.
- `src/vargraph/queries.py`: query / impact / orphans.
- `src/vargraph/context.py`: context pack compacto para IA.
- `scripts/vargraph.py`: entry point CLI.

## Dogfooding

vargraph puede aplicarse a sí mismo. Para regenerar el grafo propio:

```bash
cd C:\CODIGO\vargraph
vargraph --build
```
