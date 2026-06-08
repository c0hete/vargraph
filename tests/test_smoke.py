"""Smoke tests: validación básica del grafo sobre el propio vargraph."""
from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from vargraph.graph import build_graph, graph_exists, load_graph, save_graph  # noqa: E402
from vargraph.queries import NodeNotFoundError, query  # noqa: E402


def test_build_graph_finds_documented_vars() -> None:
    project_root = Path(__file__).resolve().parents[1]
    graph = build_graph(project_root)
    ids = {node.id for node in graph.nodes}
    assert "MAX_LOOKAHEAD" in ids
    assert "SCHEMA_VERSION" in ids
    assert "MARKER_PATTERN" in ids


def test_query_existing_node_returns_definition_and_refs() -> None:
    project_root = Path(__file__).resolve().parents[1]
    graph = build_graph(project_root)
    node, refs = query(graph, "MAX_LOOKAHEAD")
    assert node.id == "MAX_LOOKAHEAD"
    assert node.value == "3"
    assert len(refs) > 0


def test_query_missing_node_raises_not_found() -> None:
    project_root = Path(__file__).resolve().parents[1]
    graph = build_graph(project_root)
    try:
        query(graph, "DEFINITELY_NOT_A_VAR_xyz")
    except NodeNotFoundError:
        return
    raise AssertionError("Should have raised NodeNotFoundError")


def test_save_and_reload_preserves_sha() -> None:
    project_root = Path(__file__).resolve().parents[1]
    graph = build_graph(project_root)
    save_graph(graph, project_root)
    assert graph_exists(project_root)
    reloaded = load_graph(project_root)
    assert reloaded.project_root_sha == graph.project_root_sha
