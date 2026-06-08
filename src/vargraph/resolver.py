"""Resolver: encuentra referencias cruzadas a cada nodo del grafo."""
from __future__ import annotations

import re
from pathlib import Path

from .models import Edge, Node
from .scanner import EXCLUDE_DIRS


WORD_BOUNDARY = r"\b"


def reference_pattern(node_id: str) -> re.Pattern[str]:
    """Regex que matchea el identificador como token completo (no como substring)."""
    return re.compile(WORD_BOUNDARY + re.escape(node_id) + WORD_BOUNDARY)


def iter_relevant_files(project_root: Path) -> list[Path]:
    """Archivos donde buscar referencias: .py, .md, .env*, .toml, .yaml, .yml.

    Excluye artefactos generados (vargraph.json) para evitar auto-referencias.
    """
    suffixes = {".py", ".md", ".env", ".toml", ".yaml", ".yml", ".txt"}
    result: list[Path] = []
    for path in project_root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in EXCLUDE_DIRS for part in path.parts):
            continue
        if path.name in {"vargraph.json", "package-lock.json"}:
            continue
        if path.suffix.lower() in suffixes or path.name.startswith(".env"):
            result.append(path)
    return sorted(result)


def find_references(node: Node, project_root: Path) -> list[Edge]:
    """Devuelve edges de tipo 'referenced_in' para todas las apariciones de node.id.

    No excluye el archivo de definición: las referencias intra-archivo también importan.
    """
    pattern = reference_pattern(node.id)
    defined_line = int(node.defined_in.rsplit(":", 1)[-1])
    edges: list[Edge] = []
    for path in iter_relevant_files(project_root):
        rel = path.relative_to(project_root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            if rel == node.source_path and line_number == defined_line:
                continue
            if pattern.search(line):
                edges.append(
                    Edge(
                        src=node.id,
                        dst=f"{rel}:{line_number}",
                        relation="referenced_in",
                    )
                )
    return edges
