"""CLI de vargraph: entry point."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .context import render_context
from .graph import build_graph, check_drift, graph_exists, load_graph, save_graph
from .queries import NodeNotFoundError, impact, orphans, query


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="vargraph",
        description="Construye y consulta el grafo de variables marcadas con DOC_VAR:",
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path.cwd(),
        help="Raíz del proyecto a escanear (default: cwd).",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--build", action="store_true", help="Construye y persiste el grafo.")
    group.add_argument("--check", action="store_true", help="Verifica que no haya drift.")
    group.add_argument("--sync", action="store_true", help="Reconstruye y persiste el grafo.")
    group.add_argument("--query", metavar="NAME", help="Muestra definición y referencias de NAME.")
    group.add_argument("--impact", metavar="NAME", help="Alias de --query (impacto de cambiar NAME).")
    group.add_argument("--orphans", action="store_true", help="Lista variables sin referencias.")
    group.add_argument("--context", action="store_true", help="Genera context pack compacto.")
    return parser.parse_args(argv)


def _project_name(project_root: Path) -> str:
    return project_root.resolve().name


def cmd_build(project_root: Path) -> int:
    graph = build_graph(project_root)
    target = save_graph(graph, project_root)
    print(f"vargraph: {len(graph.nodes)} nodos, {len(graph.edges)} edges -> {target}")
    return 0


def cmd_check(project_root: Path) -> int:
    errors = check_drift(project_root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    graph = load_graph(project_root)
    print(f"vargraph OK ({len(graph.nodes)} nodos, {len(graph.edges)} edges)")
    return 0


def cmd_sync(project_root: Path) -> int:
    cmd_build(project_root)
    return cmd_check(project_root)


def cmd_query(project_root: Path, name: str) -> int:
    if not graph_exists(project_root):
        print("ERROR: No existe docs/vargraph.json. Ejecuta --build primero.", file=sys.stderr)
        return 2
    graph = load_graph(project_root)
    try:
        node, references = query(graph, name)
    except NodeNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"{node.id}  ({node.kind}, tipo: {node.type}, valor: {node.value})")
    print(f"  Definido en:  {node.defined_in}")
    if references:
        print(f"  Referenciado en ({len(references)}):")
        for ref in references:
            print(f"    - {ref}")
    else:
        print("  Referenciado en: (ninguno)")
    return 0


def cmd_impact(project_root: Path, name: str) -> int:
    return cmd_query(project_root, name)


def cmd_orphans(project_root: Path) -> int:
    if not graph_exists(project_root):
        print("ERROR: No existe docs/vargraph.json. Ejecuta --build primero.", file=sys.stderr)
        return 2
    graph = load_graph(project_root)
    orphan_list = orphans(graph)
    if not orphan_list:
        print("vargraph: 0 orphans.")
        return 0
    print(f"vargraph: {len(orphan_list)} orphans")
    for node in orphan_list:
        print(f"  - {node.id}  ({node.defined_in})")
    return 0


def cmd_context(project_root: Path) -> int:
    if not graph_exists(project_root):
        print("ERROR: No existe docs/vargraph.json. Ejecuta --build primero.", file=sys.stderr)
        return 2
    graph = load_graph(project_root)
    print(render_context(graph, _project_name(project_root)))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    project_root = args.project_root.resolve()
    if not project_root.is_dir():
        print(f"ERROR: {project_root} no es un directorio.", file=sys.stderr)
        return 2
    if args.build:
        return cmd_build(project_root)
    if args.check:
        return cmd_check(project_root)
    if args.sync:
        return cmd_sync(project_root)
    if args.query:
        return cmd_query(project_root, args.query)
    if args.impact:
        return cmd_impact(project_root, args.impact)
    if args.orphans:
        return cmd_orphans(project_root)
    if args.context:
        return cmd_context(project_root)
    parse_args(["--help"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
