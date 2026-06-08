"""Smoke test: aplica vargraph sobre sí mismo y valida el output."""
from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from vargraph.graph import build_graph, load_graph, graph_exists  # noqa: E402
from vargraph.queries import NodeNotFoundError, query  # noqa: E402


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]

    print("[smoke] Building graph for vargraph itself...")
    graph = build_graph(project_root)
    print(f"[smoke] {len(graph.nodes)} nodes, {len(graph.edges)} edges")

    expected_ids = {"MAX_LOOKAHEAD", "SCHEMA_VERSION", "MARKER_PATTERN"}
    found_ids = {node.id for node in graph.nodes}
    missing = expected_ids - found_ids
    if missing:
        print(f"[smoke] FAIL: missing tracked vars: {missing}")
        return 1
    print(f"[smoke] All expected vars present: {sorted(expected_ids)}")

    print("[smoke] Querying MAX_LOOKAHEAD...")
    try:
        node, references = query(graph, "MAX_LOOKAHEAD")
    except NodeNotFoundError:
        print("[smoke] FAIL: MAX_LOOKAHEAD not found")
        return 1
    print(f"[smoke]   defined_in={node.defined_in}, refs={len(references)}")
    if not references:
        print("[smoke] FAIL: MAX_LOOKAHEAD should have references")
        return 1

    print("[smoke] Persisting and reloading...")
    from vargraph.graph import save_graph
    target = save_graph(graph, project_root)
    print(f"[smoke] saved -> {target}")
    if not graph_exists(project_root):
        print("[smoke] FAIL: graph_exists returned False after save")
        return 1

    reloaded = load_graph(project_root)
    if reloaded.project_root_sha != graph.project_root_sha:
        print("[smoke] FAIL: SHA mismatch after reload")
        return 1
    print(f"[smoke] reload OK, sha={reloaded.project_root_sha[:12]}...")

    print("[smoke] PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
