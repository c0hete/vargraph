"""Modelos de datos del grafo."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Literal


NodeKind = Literal["constant", "config", "env_var"]


@dataclass(frozen=True)
class Node:
    """Una variable trackeable del proyecto."""

    id: str
    kind: NodeKind
    type: str
    value: str
    defined_in: str
    source_path: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(frozen=True)
class Edge:
    """Relación entre un nodo y un lugar del código."""

    src: str
    dst: str
    relation: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass
class Graph:
    """Grafo completo serializable a JSON."""

    schema_version: int
    generated_utc: str
    project_root_sha: str
    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "generated_utc": self.generated_utc,
            "project_root_sha": self.project_root_sha,
            "nodes": [node.to_dict() for node in self.nodes],
            "edges": [edge.to_dict() for edge in self.edges],
        }

    def get_node(self, node_id: str) -> Node | None:
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None

    def edges_from(self, node_id: str) -> list[Edge]:
        return [edge for edge in self.edges if edge.src == node_id]
