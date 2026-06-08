"""Queries sobre el grafo: query puntual, impact analysis, orphans."""
from __future__ import annotations

from .models import Graph, Node


class NodeNotFoundError(LookupError):
    """Se pidió una query sobre un nodo que no existe en el grafo."""


def query(graph: Graph, node_id: str) -> tuple[Node, list[str]]:
    """Devuelve (nodo, lista de referencias) o levanta NodeNotFoundError."""
    node = graph.get_node(node_id)
    if node is None:
        raise NodeNotFoundError(f"Nodo '{node_id}' no existe en el grafo.")
    references = [edge.dst for edge in graph.edges_from(node_id)]
    return node, references


def impact(graph: Graph, node_id: str) -> tuple[Node, list[str]]:
    """Alias semántico de query(): muestra qué se afecta si cambia este nodo."""
    return query(graph, node_id)


def orphans(graph: Graph) -> list[Node]:
    """Nodos definidos pero sin referencias salientes."""
    nodes_with_edges = {edge.src for edge in graph.edges}
    return [node for node in graph.nodes if node.id not in nodes_with_edges]
