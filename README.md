# vargraph

Red de variables marcadas con `# DOC_VAR: NAME` para proyectos Python. Construye un grafo
de "qué constante está definida dónde y qué la usa", lo serializa a JSON y expone queries
para entender impacto, dependencias y cobertura documental.

## Instalar (modo editable)

```bash
pip install -e C:\CODIGO\vargraph
```

## Uso

```bash
# Construir el grafo desde el directorio de un proyecto
cd C:\CODIGO\JRAM\infraestructura\security-check
vargraph --build

# Verificar que no hay drift entre el código y el grafo persistido
vargraph --check

# Reconstruir + verificar
vargraph --sync

# Consultar una variable específica
vargraph --query MAX_PORTS_PER_CHECK

# Ver qué se afecta si cambio una variable
vargraph --impact CONNECT_TIMEOUT_SECONDS

# Listar variables definidas pero nunca referenciadas
vargraph --orphans

# Generar context pack compacto (inyectable a una IA)
vargraph --context
```

## Marker

En cualquier archivo Python:

```python
# DOC_VAR: MAX_PORTS_PER_CHECK
MAX_PORTS_PER_CHECK: int = 50
```

La línea del marker debe preceder a la asignación. El scanner extrae nombre, tipo (si está
anotado) y valor literal.

## Artefactos generados

- `docs/vargraph.json`: grafo serializado (nodos, edges, metadata).
- Se regenera con `--build` o `--sync`.
- Drift se detecta con `--check`.

## Filosofía

- Opt-in: solo entra al grafo lo marcado con `DOC_VAR:`.
- Cero dependencias externas (stdlib Python).
- Standalone: no requiere LSP, ni indexadores externos, ni CI.
- El grafo se considera **asistente**, no fuente de verdad. El código manda.
