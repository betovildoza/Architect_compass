"""Línea de comandos de Compass: los subcomandos scan, symbols, init y graph, y la verificación de dependencias al arrancar."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from compass import __version__
from compass.cli_ui import (
    count_scannable_files,
    download_grammars,
    esc,
    make_console,
    make_progress,
    print_summary_table,
    print_symbols_table,
)
from compass.requirements_check import describe_missing, missing_requirements


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------

def cmd_scan(args: argparse.Namespace) -> int:
    from compass.core import ArchitectCompass

    root = _resolve_root(args)
    if not root.is_dir():
        _err(f"--root no existe o no es directorio: {root}")
        return 1

    config_path = _resolve_config(args)
    if config_path is not None and not config_path.is_file():
        _err(f"--config no existe: {config_path}")
        return 1

    output_dir = _resolve_output(args, root)
    console, bundle = make_console(quiet=args.quiet)

    if not args.quiet:
        console.print(
            f"[bold cyan]Compass scan[/bold cyan] · root=[green]{esc(root)}[/green]"
        )

    try:
        compass = ArchitectCompass(
            force_full=args.full,
            project_root=root,
            config_path=config_path,
            output_dir=output_dir,
        )
    except Exception as e:
        return _fatal("Error inicializando ArchitectCompass", e, args.verbose)

    total = 0
    if not args.quiet:
        try:
            total = count_scannable_files(
                project_root=compass.project_root,
                text_extensions=compass.text_extensions,
                ignore_folders=compass.ignore_folders,
                ignore_files=compass.ignore_files,
                ignore_patterns=compass.ignore_patterns,
            )
        except Exception:
            total = 0

    progress = make_progress(
        total=total, console=console, bundle=bundle, quiet=args.quiet,
    )

    t0 = time.time()
    with progress:
        compass._progress_callback = progress.callback()
        try:
            compass.analyze()
        except Exception as e:
            return _fatal("Error en analyze()", e, args.verbose)
        finally:
            compass._progress_callback = None

    _apply_finalize_skips(compass, args)

    try:
        compass.finalize()
    except Exception as e:
        return _fatal("Error en finalize()", e, args.verbose)

    elapsed = time.time() - t0

    if not args.quiet:
        console.print()
        print_summary_table(console, bundle, compass.atlas)
        console.print(
            f"[dim]Outputs en[/dim] [cyan]{esc(compass.map_dir)}[/cyan] "
            f"[dim]· {elapsed:.2f}s[/dim]"
        )

    return 0


def _apply_finalize_skips(compass, args: argparse.Namespace) -> None:
    if args.no_graph:
        compass._emit_graph_html = lambda: None
    if args.no_diff:
        original = compass._compute_metrics

        def metrics_no_diff():
            original()
            compass.atlas.pop("delta", None)
        compass._compute_metrics = metrics_no_diff
    if args.no_history:
        compass._rotate_history = lambda: None


def cmd_symbols(args: argparse.Namespace) -> int:
    sys.path.insert(0, str(Path(__file__).parent.parent.absolute()))
    try:
        import architect_symbols as sym_module
    except Exception as e:
        print(f"ERROR no se pudo importar architect_symbols: {e}", file=sys.stderr)
        return 1

    root = _resolve_root(args)
    if not root.is_dir():
        _err(f"--root no existe o no es directorio: {root}")
        return 1

    output = (
        Path(args.output).resolve()
        if args.output
        else (root / ".map" / "symbols.json")
    )

    console, bundle = make_console(quiet=args.quiet)
    if not args.quiet:
        console.print(
            f"[bold cyan]Compass symbols[/bold cyan] · "
            f"root=[green]{esc(root)}[/green]"
        )

    t0 = time.time()
    try:
        result = sym_module.build_symbols(root, verbose=args.verbose)
    except Exception as e:
        return _fatal("Error en build_symbols", e, args.verbose)
    elapsed = time.time() - t0
    result["elapsed_seconds"] = round(elapsed, 3)

    symbols_tier = "tree-sitter (enriquecido)"
    result["symbols_tier"] = symbols_tier
    if not args.quiet and not args.stdout:
        console.print(
            f"[dim]símbolos js/ts/php: tier [bold]{symbols_tier}[/bold] "
            f"· python: ast[/dim]"
        )

    if args.stdout:
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        if not args.quiet:
            stats = result.get("stats", {})
            print_symbols_table(console, bundle, stats, elapsed, output)
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    from compass.template_io import (
        LOCAL_CONFIG_NAME,
        LOCAL_HELP_NAME,
        ensure_local_template,
    )

    root = _resolve_root(args)
    if not root.is_dir():
        _err(f"--root no existe o no es directorio: {root}")
        return 1

    map_dir = _resolve_output(args, root)
    map_dir.mkdir(parents=True, exist_ok=True)
    script_dir = Path(__file__).parent.parent.absolute()

    json_path = map_dir / LOCAL_CONFIG_NAME
    md_path = map_dir / LOCAL_HELP_NAME
    json_existed = json_path.exists()
    md_existed = md_path.exists()

    ensure_local_template(map_dir, script_dir)

    console, _ = make_console(quiet=args.quiet)
    if not args.quiet:
        console.print(
            f"[bold cyan]Compass init[/bold cyan] · root=[green]{esc(root)}[/green]"
        )
        console.print(
            f"  {LOCAL_CONFIG_NAME}: "
            f"{'[yellow]ya existía[/yellow]' if json_existed else '[green]creado[/green]'}  "
            f"({esc(json_path)})"
        )
        console.print(
            f"  {LOCAL_HELP_NAME}:   "
            f"{'[yellow]ya existía[/yellow]' if md_existed else '[green]creado[/green]'}  "
            f"({esc(md_path)})"
        )
    return 0


def cmd_graph(args: argparse.Namespace) -> int:
    from compass.graph_emitter import build_graph_html

    root = _resolve_root(args)
    map_dir = _resolve_output(args, root)
    atlas_path = map_dir / "atlas.json"
    dot_path = map_dir / "connectivity.dot"
    out_path = map_dir / "graph.html"

    console, _ = make_console(quiet=args.quiet)

    if not atlas_path.is_file():
        _err(f"No existe atlas.json en {map_dir} - corré `compass scan` primero.")
        return 1
    if not dot_path.is_file():
        _err(f"No existe connectivity.dot en {map_dir} - corré `compass scan` primero.")
        return 1

    try:
        atlas = json.loads(atlas_path.read_text(encoding="utf-8"))
    except Exception as e:
        _err(f"atlas.json ilegible: {e}")
        return 1
    try:
        dot_content = dot_path.read_text(encoding="utf-8")
    except Exception as e:
        _err(f"connectivity.dot ilegible: {e}")
        return 1

    edges = _rebuild_edges_from_atlas(atlas)
    external_nodes = _rebuild_external_nodes_from_atlas(atlas)
    cycles = atlas.get("cycles", []) or []
    orphans = atlas.get("orphans", []) or []
    external_tiers = atlas.get("external_tiers", {}) or {}
    entry_points = atlas.get("entry_points", []) or []
    graph_config = atlas.get("graph_config") or {}

    file_nodes = set(orphans)
    for (s, t, _et, kind) in edges:
        file_nodes.add(s)
        if kind == "file":
            file_nodes.add(t)

    try:
        html = build_graph_html(
            dot_content=dot_content,
            project_name=atlas.get("project_name", "project"),
            generated_at=atlas.get("generated_at", ""),
            node_count=len(file_nodes),
            edge_count=len(edges),
            cycle_count=len(cycles),
            edges=edges,
            external_nodes=external_nodes,
            orphans=orphans,
            cycles=cycles,
            graph_config=graph_config,
            external_tiers=external_tiers,
            entry_points=entry_points,
        )
    except Exception as e:
        return _fatal("Error generando graph.html", e, args.verbose)

    out_path.write_text(html, encoding="utf-8")
    if not args.quiet:
        console.print(
            f"[bold cyan]Compass graph[/bold cyan] · "
            f"[green]regenerado[/green] {esc(out_path)}"
        )
        console.print(
            f"  nodes={len(file_nodes)} edges={len(edges)} "
            f"externals={len(external_nodes)} cycles={len(cycles)}"
        )
    return 0


def _rebuild_edges_from_atlas(atlas: Dict[str, Any]):
    """Devuelve una tupla (origen, destino, "uses", kind) por arista de connectivity.outbound."""
    out = []
    outbound = atlas.get("connectivity", {}).get("outbound", []) or []
    files_known = set(atlas.get("files", {}).keys())
    externals_known = set((atlas.get("external_tiers") or {}).keys())
    for line in outbound:
        if " -> " not in line:
            continue
        try:
            src, tgt = line.split(" -> ", 1)
        except ValueError:
            continue
        src = src.strip()
        tgt = tgt.strip()
        if tgt in files_known:
            kind = "file"
        elif tgt in externals_known or tgt.startswith("[EXTERNAL:"):
            kind = "external"
        else:
            kind = "external_legacy"
        out.append((src, tgt, "uses", kind))
    return out


def _rebuild_external_nodes_from_atlas(atlas: Dict[str, Any]) -> Dict[str, str]:
    tiers = atlas.get("external_tiers", {}) or {}
    return {label: label for label in tiers.keys()}


# ---------------------------------------------------------------------------
# Helpers: resolución de rutas y errores
# ---------------------------------------------------------------------------

def _resolve_root(args: argparse.Namespace) -> Path:
    candidate = getattr(args, "root", None)
    if candidate is None:
        candidate = getattr(args, "path", None)
    if candidate is None:
        return Path.cwd().resolve()
    return Path(candidate).resolve()


def _resolve_config(args: argparse.Namespace) -> Optional[Path]:
    cfg = getattr(args, "config", None)
    if cfg is None:
        return None
    return Path(cfg).resolve()


def _resolve_output(args: argparse.Namespace, root: Path) -> Path:
    out = getattr(args, "output", None)
    if out is None:
        return (root / ".map").resolve()
    return Path(out).resolve()


def _err(msg: str) -> None:
    print(f"compass: error: {msg}", file=sys.stderr)


def _fatal(prefix: str, exc: Exception, verbose: bool) -> int:
    if verbose:
        import traceback
        traceback.print_exc()
    else:
        print(f"compass: {prefix}: {exc}", file=sys.stderr)
        print("compass: repetí con --verbose para ver el stack trace.", file=sys.stderr)
    return 2


# ---------------------------------------------------------------------------
# Parser construction
# ---------------------------------------------------------------------------

def _add_global_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "-r", "--root", default=None, metavar="PATH",
        help="Directorio raíz del proyecto a analizar (default: cwd).",
    )
    parser.add_argument(
        "-c", "--config", default=None, metavar="PATH",
        help="Ruta a un mapper_config.json explícito (override del global del repo).",
    )
    parser.add_argument(
        "-o", "--output", default=None, metavar="DIR",
        help="Destino del directorio de outputs (default: <root>/.map).",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true",
        help="Mostrar más detalle (incluye stack trace en errores).",
    )
    parser.add_argument(
        "-q", "--quiet", action="store_true",
        help=(
            "Apaga los encabezados, las barras de progreso, el aviso de la bajada de grammars "
            "y lo que cada subcomando imprime al final. No apaga los errores, ni lo que scan "
            "imprime aparte: el aviso de la config local y el resumen de texto."
        ),
    )


class _HelpfulParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        self.print_help(sys.stderr)
        print(f"\ncompass: error: {message}", file=sys.stderr)
        sys.exit(2)


def _make_parser() -> argparse.ArgumentParser:
    parser = _HelpfulParser(
        prog="compass",
        description=(
            "Architect's Compass - auditoría estructural multi-stack. "
            "Subcomandos: scan (default), symbols, init, graph."
        ),
        epilog="Ejemplo: `compass scan ./mi-proyecto --full --no-history`",
    )
    parser.add_argument(
        "--version", action="version", version=f"compass {__version__}",
        help="Muestra la versión y sale.",
    )
    sub = parser.add_subparsers(
        dest="command", metavar="COMMAND", parser_class=_HelpfulParser,
    )

    p_scan = sub.add_parser(
        "scan",
        help="Análisis + auditoría completa (default si no se pasa subcomando).",
        description=(
            "Escanea el proyecto, construye atlas + grafo, calcula métricas "
            "y emite todos los outputs en <root>/.map/."
        ),
    )
    p_scan.add_argument(
        "path", nargs="?", default=None,
        help="Path al proyecto (alternativa a --root).",
    )
    _add_global_flags(p_scan)
    p_scan.add_argument(
        "--full", action="store_true",
        help="Fuerza re-scan completo, ignora cache de fingerprints.",
    )
    p_scan.add_argument(
        "--no-diff", action="store_true",
        help="No calcular delta vs snapshot previo.",
    )
    p_scan.add_argument(
        "--no-graph", action="store_true",
        help="No emitir graph.html (más rápido en CI sin display).",
    )
    p_scan.add_argument(
        "--no-history", action="store_true",
        help="No rotar snapshot a .map/history/ (modo efímero).",
    )
    p_scan.set_defaults(func=cmd_scan)

    p_sym = sub.add_parser(
        "symbols",
        help="Extrae funciones/clases/firmas a .map/symbols.json.",
        description=(
            "Pipeline paralelo al scan principal: extrae símbolos por archivo "
            "(Python con ast; JS/TS/PHP con tree-sitter) para contexto LLM."
        ),
    )
    p_sym.add_argument(
        "path", nargs="?", default=None,
        help="Path al proyecto (alternativa a --root).",
    )
    _add_global_flags(p_sym)
    p_sym.add_argument(
        "--stdout", action="store_true",
        help="Imprimir el JSON a stdout en vez de escribirlo a disco.",
    )
    p_sym.set_defaults(func=cmd_symbols)

    p_init = sub.add_parser(
        "init",
        help="Crea .map/compass.local.{json,md} en el proyecto actual.",
        description=(
            "Siembra los templates de configuración local. Idempotente: "
            "no pisa archivos existentes."
        ),
    )
    p_init.add_argument(
        "path", nargs="?", default=None,
        help="Path al proyecto donde inicializar (default: cwd).",
    )
    _add_global_flags(p_init)
    p_init.set_defaults(func=cmd_init)

    p_graph = sub.add_parser(
        "graph",
        help="Re-emite graph.html desde atlas.json existente (sin re-scan).",
        description=(
            "Útil iterando sobre estilos del renderer: regenera el HTML del "
            "grafo leyendo atlas.json + connectivity.dot ya escritos."
        ),
    )
    p_graph.add_argument(
        "path", nargs="?", default=None,
        help="Path al proyecto (alternativa a --root).",
    )
    _add_global_flags(p_graph)
    p_graph.set_defaults(func=cmd_graph)

    return parser


def _normalize_default_argv(argv: List[str]) -> List[str]:
    if not argv:
        return ["scan"]
    valid_commands = {"scan", "symbols", "init", "graph"}
    for token in argv:
        if token.startswith("-"):
            if token in ("-h", "--help", "--version"):
                return argv
            continue
        if token in valid_commands:
            return argv
        looks_like_path = (
            "/" in token or "\\" in token or token in (".", "..")
            or Path(token).exists()
        )
        if looks_like_path:
            return ["scan"] + argv
        return argv
    return ["scan"] + argv


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    argv = _normalize_default_argv(list(argv))

    parser = _make_parser()
    args = parser.parse_args(argv)

    if not hasattr(args, "func"):
        parser.print_help()
        return 1

    try:
        missing = missing_requirements(
            on_download=lambda names, fetch: download_grammars(names, fetch, quiet=args.quiet)
        )
        if missing:
            for line in describe_missing(missing, Path(__file__).parent.parent):
                _err(line)
            return 3
        return args.func(args)
    except KeyboardInterrupt:
        print("\ncompass: interrumpido por el usuario.", file=sys.stderr)
        return 130


def main_scan(argv: Optional[List[str]] = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    return main(["scan"] + list(argv))


def main_symbols(argv: Optional[List[str]] = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    return main(["symbols"] + list(argv))


if __name__ == "__main__":
    sys.exit(main())