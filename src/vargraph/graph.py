"""Construcción, persistencia y validación del grafo."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from .models import Edge, Graph, Node
from .resolver import find_references
from .scanner import scan_project


# DOC_VAR: SCHEMA_VERSION
SCHEMA_VERSION: int = 1
GRAPH_FILENAME = "vargraph.json"


def project_root_sha(project_root: Path) -> str:
    """Hash estable de los archivos relevantes del proyecto.

    Sirve para detectar drift: si el SHA cambia entre builds, hay código nuevo.
    """
    digest = hashlib.sha256()
    relevant_extensions = {".py", ".md", ".toml", ".yaml", ".yml", ".env", ".txt"}
    files: list[Path] = []
    for path in project_root.rglob("*"):
        if not path.is_file():
            continue
        if any(part.startswith(".") and part not in {".env"} for part in path.parts):
            if path.name in {"vargraph.json"}:
                continue
            if path.suffix.lower() not in relevant_extensions and not path.name.startswith(".env"):
                continue
        if path.suffix.lower() in relevant_extensions or path.name.startswith(".env"):
            files.append(path)
    files.sort()
    for path in files:
        rel = path.relative_to(project_root).as_posix()
        try:
            content = path.read_bytes()
        except OSError:
            continue
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(content)
    return digest.hexdigest()


def build_graph(project_root: Path) -> Graph:
    """Escanea el proyecto y construye el grafo completo."""
    nodes = scan_project(project_root)
    edges: list[Edge] = []
    for node in nodes:
        edges.extend(find_references(node, project_root))
    return Graph(
        schema_version=SCHEMA_VERSION,
        generated_utc=datetime.now(timezone.utc).isoformat(),
        project_root_sha=project_root_sha(project_root),
        nodes=nodes,
        edges=edges,
    )


def save_graph(graph: Graph, project_root: Path) -> Path:
    """Persiste el grafo en docs/vargraph.json."""
    docs_dir = project_root / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    target = docs_dir / GRAPH_FILENAME
    target.write_text(
        json.dumps(graph.to_dict(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return target


def load_graph(project_root: Path) -> Graph:
    """Carga el grafo persistido. Lanza FileNotFoundError si no existe."""
    target = project_root / "docs" / GRAPH_FILENAME
    payload = json.loads(target.read_text(encoding="utf-8"))
    nodes = [Node(**node_data) for node_data in payload["nodes"]]
    edges = [Edge(**edge_data) for edge_data in payload["edges"]]
    return Graph(
        schema_version=payload["schema_version"],
        generated_utc=payload["generated_utc"],
        project_root_sha=payload["project_root_sha"],
        nodes=nodes,
        edges=edges,
    )


def graph_exists(project_root: Path) -> bool:
    return (project_root / "docs" / GRAPH_FILENAME).exists()


def check_drift(project_root: Path) -> list[str]:
    """Compara el grafo persistido contra uno reconstruido. Devuelve lista de errores."""
    if not graph_exists(project_root):
        return ["No existe docs/vargraph.json. Ejecuta --build primero."]
    persisted = load_graph(project_root)
    fresh = build_graph(project_root)
    errors: list[str] = []
    if persisted.project_root_sha != fresh.project_root_sha:
        errors.append(
            f"Drift detectado: SHA persistido={persisted.project_root_sha[:12]}... "
            f"actual={fresh.project_root_sha[:12]}... Ejecuta --sync."
        )
    persisted_ids = {node.id for node in persisted.nodes}
    fresh_ids = {node.id for node in fresh.nodes}
    added = fresh_ids - persisted_ids
    removed = persisted_ids - fresh_ids
    if added:
        errors.append(f"Variables nuevas no en grafo: {sorted(added)}")
    if removed:
        errors.append(f"Variables borradas o sin marker: {sorted(removed)}")
    return errors
