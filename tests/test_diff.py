"""Tests del módulo diff."""
from __future__ import annotations

import json
import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from vargraph.diff import compute_diff, diff_to_dict, render_diff_text  # noqa: E402
from vargraph.models import Edge, Graph, Node  # noqa: E402


def _empty_graph(sha: str = "a") -> Graph:
    return Graph(schema_version=1, generated_utc="t", project_root_sha=sha, nodes=[], edges=[])


def _node(node_id: str, value: str = "1", defined_in: str = "f.py:1") -> Node:
    return Node(
        id=node_id,
        kind="constant",
        type="int",
        value=value,
        defined_in=defined_in,
        source_path="f.py",
    )


def test_diff_empty_when_identical() -> None:
    g = _empty_graph()
    assert compute_diff(g, g).is_empty()


def test_diff_detects_added_node() -> None:
    base = _empty_graph("a")
    modified = Graph(
        schema_version=1,
        generated_utc="t",
        project_root_sha="b",
        nodes=[_node("X")],
        edges=[],
    )
    d = compute_diff(base, modified)
    assert len(d.node_diffs) == 1
    assert d.node_diffs[0].kind == "added"
    assert d.node_diffs[0].id == "X"


def test_diff_detects_removed_node() -> None:
    base = Graph(
        schema_version=1,
        generated_utc="t",
        project_root_sha="a",
        nodes=[_node("X")],
        edges=[],
    )
    modified = _empty_graph("b")
    d = compute_diff(base, modified)
    assert len(d.node_diffs) == 1
    assert d.node_diffs[0].kind == "removed"


def test_diff_detects_modified_value() -> None:
    base = Graph(
        schema_version=1,
        generated_utc="t",
        project_root_sha="a",
        nodes=[_node("X", value="1")],
        edges=[],
    )
    modified = Graph(
        schema_version=1,
        generated_utc="t",
        project_root_sha="b",
        nodes=[_node("X", value="2")],
        edges=[],
    )
    d = compute_diff(base, modified)
    assert len(d.node_diffs) == 1
    assert d.node_diffs[0].kind == "modified"


def test_diff_detects_added_and_removed_edges() -> None:
    base = _empty_graph("a")
    modified = Graph(
        schema_version=1,
        generated_utc="t",
        project_root_sha="b",
        nodes=[_node("X")],
        edges=[Edge(src="X", dst="other.py:10", relation="referenced_in")],
    )
    d = compute_diff(base, modified)
    assert len(d.edge_diffs) == 1
    assert d.edge_diffs[0].kind == "added"
    assert d.edge_diffs[0].src == "X"


def test_render_diff_text_includes_added_marker() -> None:
    base = _empty_graph("a")
    modified = Graph(
        schema_version=1,
        generated_utc="t",
        project_root_sha="b",
        nodes=[_node("MAX_PORTS")],
        edges=[],
    )
    text = render_diff_text(compute_diff(base, modified))
    assert "[+node]" in text
    assert "MAX_PORTS" in text


def test_render_diff_text_shows_no_changes_marker() -> None:
    g = _empty_graph("same")
    text = render_diff_text(compute_diff(g, g))
    assert "(sin cambios)" in text


def test_diff_to_dict_is_json_serializable_and_has_schema() -> None:
    base = _empty_graph("aaa")
    modified = Graph(
        schema_version=1,
        generated_utc="t",
        project_root_sha="bbb",
        nodes=[_node("X")],
        edges=[],
    )
    payload = diff_to_dict(compute_diff(base, modified))
    serialized = json.dumps(payload)
    assert "vargraph" in serialized
    reparsed = json.loads(serialized)
    assert reparsed["tool"] == "vargraph"
    assert reparsed["schema_version"] == 1
    assert reparsed["from_sha"] == "aaa"
    assert reparsed["to_sha"] == "bbb"
    assert isinstance(reparsed["node_diffs"], list)
    assert isinstance(reparsed["edge_diffs"], list)
