"""Context pack: resumen compacto del proyecto para inyectar a una IA."""
from __future__ import annotations

from collections import defaultdict

from .models import Graph


def render_context(graph: Graph, project_name: str) -> str:
    """Genera un resumen en texto plano, optimizado para tokens."""
    lines: list[str] = []
    short_sha = graph.project_root_sha[:12]
    lines.append(f"# PROJECT CONTEXT: {project_name}")
    lines.append(
        f"[variables: {len(graph.nodes)} | edges: {len(graph.edges)} | sha: {short_sha}]"
    )
    lines.append("")

    by_node: dict[str, list[str]] = defaultdict(list)
    for edge in graph.edges:
        by_node[edge.src].append(edge.dst)

    if graph.nodes:
        lines.append("## Tracked variables")
        for node in sorted(graph.nodes, key=lambda n: n.id):
            refs = by_node.get(node.id, [])
            ref_summary = ",".join(refs) if refs else "(sin referencias)"
            lines.append(
                f"{node.id}:{node.type}:{node.value}  @ {node.defined_in}  -> {ref_summary}"
            )
        lines.append("")

    if graph.nodes:
        lines.append("## Summary")
        lines.append(f"- Total tracked: {len(graph.nodes)}")
        lines.append(f"- Total references: {len(graph.edges)}")
        unique_files = {edge.dst.split(':')[0] for edge in graph.edges}
        lines.append(f"- Files using tracked vars: {len(unique_files)}")
        lines.append(f"- Generated: {graph.generated_utc}")

    return "\n".join(lines) + "\n"
