"""Scanner: encuentra markers DOC_VAR: y extrae tipo/valor de la asignación."""
from __future__ import annotations

import re
from pathlib import Path

from .models import Node, NodeKind

# DOC_VAR: MARKER_PATTERN
MARKER_PATTERN = re.compile(r"^\s*#\s*DOC_VAR:\s*([A-Za-z_][A-Za-z0-9_]*)\s*$")

# DOC_VAR: MAX_LOOKAHEAD
MAX_LOOKAHEAD: int = 3

ASSIGNMENT_PATTERNS: list[re.Pattern[str]] = [
    re.compile(
        r"^\s*(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*:\s*(?P<type>[^=]+?)\s*=\s*(?P<value>.+?)\s*$"
    ),
    re.compile(
        r"^\s*(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?P<value>.+?)\s*$"
    ),
]

EXCLUDE_DIRS = {
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    ".pytest_cache",
    ".idea",
    ".vscode",
}

EXCLUDE_FILES = {
    "vargraph.json",
}


def iter_python_files(project_root: Path) -> list[Path]:
    """Devuelve archivos .py del proyecto, excluyendo directorios y artefactos irrelevantes."""
    result: list[Path] = []
    for path in project_root.rglob("*.py"):
        if any(part in EXCLUDE_DIRS for part in path.parts):
            continue
        if path.name in EXCLUDE_FILES:
            continue
        result.append(path)
    return sorted(result)


def find_marker_line(lines: list[str], index: int) -> tuple[str, int] | None:
    """Si la línea en `index` es un marker, devuelve (nombre, índice). Si no, None."""
    if index >= len(lines):
        return None
    match = MARKER_PATTERN.match(lines[index])
    if match:
        return match.group(1), index
    return None


def parse_assignment(line: str) -> tuple[str, str | None, str] | None:
    """Extrae (nombre, tipo, valor) de una línea de asignación. None si no matchea."""
    for _index, pattern in enumerate(ASSIGNMENT_PATTERNS):
        match = pattern.match(line)
        if not match:
            continue
        groups = match.groupdict()
        name = groups.get("name")
        value = groups.get("value")
        if not name or value is None:
            continue
        inferred_type: str | None = groups.get("type")
        if inferred_type is not None:
            inferred_type = inferred_type.strip()
        return name, inferred_type, value.strip()
    return None


def classify_kind(source_path: str, var_id: str) -> NodeKind:
    """Heurística simple para clasificar la variable."""
    normalized = source_path.replace("\\", "/").lower()
    if normalized.endswith((".env", ".env.example")):
        return "env_var"
    if "config" in normalized or var_id.endswith("_CONFIG"):
        return "config"
    return "constant"


def scan_file(path: Path, project_root: Path) -> list[Node]:
    """Escanea un archivo en busca de nodos. Devuelve lista vacía si nada matchea."""
    rel = path.relative_to(project_root).as_posix()
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return []
    lines = text.splitlines()
    nodes: list[Node] = []

    for index, _line in enumerate(lines):
        marker = find_marker_line(lines, index)
        if marker is None:
            continue
        declared_name, marker_line = marker
        for offset in range(1, MAX_LOOKAHEAD + 1):
            next_index = marker_line + offset
            if next_index >= len(lines):
                break
            assignment = parse_assignment(lines[next_index])
            if assignment is None:
                continue
            actual_name, inferred_type, value = assignment
            if actual_name != declared_name:
                continue
            nodes.append(
                Node(
                    id=actual_name,
                    kind=classify_kind(rel, actual_name),
                    type=inferred_type or "unknown",
                    value=value,
                    defined_in=f"{rel}:{next_index + 1}",
                    source_path=rel,
                )
            )
            break
    return nodes


def scan_project(project_root: Path) -> list[Node]:
    """Escanea todos los archivos .py del proyecto."""
    all_nodes: list[Node] = []
    for path in iter_python_files(project_root):
        all_nodes.extend(scan_file(path, project_root))
    return all_nodes
