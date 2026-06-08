"""Diff: compara el grafo persistido contra el estado actual del código."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from .models import Graph, Node

DiffKind = Literal["added", "removed", "modified"]


@dataclass
class NodeDiff:
    """Cambio en un nodo entre dos versiones del grafo."""

    id: str
    kind: DiffKind
    before: Node | None
    after: Node | None


@dataclass
class EdgeDiff:
    """Cambio en un edge entre dos versiones del grafo."""

    src: str
    dst: str
    kind: Literal["added", "removed"]


@dataclass
class DiffResult:
    """Resultado completo de comparar dos grafos."""

    from_sha: str
    to_sha: str
    node_diffs: list[NodeDiff] = field(default_factory=list)
    edge_diffs: list[EdgeDiff] = field(default_factory=list)

    def is_empty(self) -> bool:
        return not self.node_diffs and not self.edge_diffs


def _node_changed(persisted: Node, fresh: Node) -> bool:
    """Decide si un nodo cambió en valor, tipo o ubicación."""
    return (
        persisted.value != fresh.value
        or persisted.type != fresh.type
        or persisted.defined_in != fresh.defined_in
    )


def compute_diff(persisted: Graph, fresh: Graph) -> DiffResult:
    """Calcula deltas entre dos grafos."""
    persisted_by_id = {node.id: node for node in persisted.nodes}
    fresh_by_id = {node.id: node for node in fresh.nodes}

    node_diffs: list[NodeDiff] = []
    for node_id in sorted(fresh_by_id.keys() - persisted_by_id.keys()):
        node_diffs.append(
            NodeDiff(id=node_id, kind="added", before=None, after=fresh_by_id[node_id])
        )
    for node_id in sorted(persisted_by_id.keys() - fresh_by_id.keys()):
        node_diffs.append(
            NodeDiff(id=node_id, kind="removed", before=persisted_by_id[node_id], after=None)
        )
    for node_id in sorted(persisted_by_id.keys() & fresh_by_id.keys()):
        if _node_changed(persisted_by_id[node_id], fresh_by_id[node_id]):
            node_diffs.append(
                NodeDiff(
                    id=node_id,
                    kind="modified",
                    before=persisted_by_id[node_id],
                    after=fresh_by_id[node_id],
                )
            )

    persisted_edges = {(edge.src, edge.dst) for edge in persisted.edges}
    fresh_edges = {(edge.src, edge.dst) for edge in fresh.edges}
    edge_diffs: list[EdgeDiff] = []
    for src, dst in sorted(fresh_edges - persisted_edges):
        edge_diffs.append(EdgeDiff(src=src, dst=dst, kind="added"))
    for src, dst in sorted(persisted_edges - fresh_edges):
        edge_diffs.append(EdgeDiff(src=src, dst=dst, kind="removed"))

    return DiffResult(
        from_sha=persisted.project_root_sha,
        to_sha=fresh.project_root_sha,
        node_diffs=node_diffs,
        edge_diffs=edge_diffs,
    )


def render_diff_text(diff: DiffResult) -> str:
    """Render legible para humanos. Formato DSL que también puede parsear un agente."""
    lines: list[str] = [
        "# vargraph diff",
        f"from: {diff.from_sha[:12]}",
        f"to:   {diff.to_sha[:12]}",
        "",
    ]
    if diff.is_empty():
        lines.append("(sin cambios)")
        return "\n".join(lines) + "\n"

    for nd in diff.node_diffs:
        if nd.kind == "added":
            assert nd.after is not None
            lines.append(
                f"[+node] {nd.after.id}:{nd.after.type}:{nd.after.value} @ {nd.after.defined_in}"
            )
        elif nd.kind == "removed":
            assert nd.before is not None
            lines.append(
                f"[-node] {nd.before.id}:{nd.before.type}:{nd.before.value} @ {nd.before.defined_in}"
            )
        else:
            assert nd.before is not None and nd.after is not None
            changes: list[str] = []
            if nd.before.value != nd.after.value:
                changes.append(f"value: {nd.before.value} -> {nd.after.value}")
            if nd.before.type != nd.after.type:
                changes.append(f"type: {nd.before.type} -> {nd.after.type}")
            if nd.before.defined_in != nd.after.defined_in:
                changes.append(f"location: {nd.before.defined_in} -> {nd.after.defined_in}")
            lines.append(f"[~node] {nd.id} @ {nd.after.defined_in} ({'; '.join(changes)})")

    for ed in diff.edge_diffs:
        marker = "+" if ed.kind == "added" else "-"
        lines.append(f"[{marker}edge] {ed.src} -> {ed.dst}")

    return "\n".join(lines) + "\n"


def diff_to_dict(diff: DiffResult) -> dict[str, object]:
    """Serializa el diff a un dict listo para json.dumps. Es el contrato de salida JSON."""
    return {
        "tool": "vargraph",
        "schema_version": 1,
        "from_sha": diff.from_sha,
        "to_sha": diff.to_sha,
        "node_diffs": [
            {
                "id": nd.id,
                "kind": nd.kind,
                "before": nd.before.to_dict() if nd.before else None,
                "after": nd.after.to_dict() if nd.after else None,
            }
            for nd in diff.node_diffs
        ],
        "edge_diffs": [
            {"src": ed.src, "dst": ed.dst, "kind": ed.kind}
            for ed in diff.edge_diffs
        ],
    }
