"""Consola de la CLI de Compass con rich: las barras de progreso del escaneo y de la bajada de grammars, las tablas del final y el aviso de lectores."""

from __future__ import annotations

import fnmatch
import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from compass.defaults import DEFAULT_LANGUAGE_GRAMMARS


# ---------------------------------------------------------------------------
# rich
# ---------------------------------------------------------------------------

def _import_rich() -> Dict[str, Any]:
    from rich.console import Console
    from rich.markup import escape
    from rich.progress import (
        BarColumn,
        MofNCompleteColumn,
        Progress,
        SpinnerColumn,
        TextColumn,
        TimeElapsedColumn,
    )
    from rich.table import Table
    return {
        "Console": Console,
        "Progress": Progress,
        "BarColumn": BarColumn,
        "MofNCompleteColumn": MofNCompleteColumn,
        "SpinnerColumn": SpinnerColumn,
        "TextColumn": TextColumn,
        "TimeElapsedColumn": TimeElapsedColumn,
        "Table": Table,
        "escape": escape,
    }


def esc(value: Any) -> str:
    return _import_rich()["escape"](str(value))


def make_console(quiet: bool = False, stderr: bool = False):
    bundle = _import_rich()
    return bundle["Console"](quiet=quiet, emoji=False, stderr=stderr), bundle


# ---------------------------------------------------------------------------
# Barra de progreso
# ---------------------------------------------------------------------------

class _NullProgress:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def callback(self) -> Optional[Callable]:
        return None


class _RichProgress:
    def __init__(self, total: int, console, bundle: Dict[str, Any]):
        self._total = total
        Progress = bundle["Progress"]
        TextColumn = bundle["TextColumn"]
        BarColumn = bundle["BarColumn"]
        MofN = bundle["MofNCompleteColumn"]
        TimeElapsed = bundle["TimeElapsedColumn"]
        self._progress = Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofN(),
            TextColumn("·"),
            TimeElapsed(),
            TextColumn("· [dim]{task.fields[fname]}[/dim]"),
            console=console,
            transient=False,
        )
        self._task_id = None

    def __enter__(self):
        self._progress.__enter__()
        self._task_id = self._progress.add_task(
            "[cyan]Scanning[/cyan]",
            total=self._total or None,
            fname="",
        )
        return self

    def __exit__(self, *a):
        return self._progress.__exit__(*a)

    def callback(self) -> Callable:
        def cb(rel_path: str, scanned: int, reused: int):
            display = rel_path
            if len(display) > 60:
                display = "…" + display[-59:]
            self._progress.update(self._task_id, advance=1, fname=esc(display))
        return cb


def make_progress(total: int, console, bundle, quiet: bool = False):
    if quiet:
        return _NullProgress()
    return _RichProgress(total=total, console=console, bundle=bundle)


# ---------------------------------------------------------------------------
# Bajada de las grammars de tree-sitter
# ---------------------------------------------------------------------------

def download_grammars(
    names: List[str], fetch: Callable[[str], None], quiet: bool,
) -> None:
    console, bundle = make_console(quiet=quiet, stderr=True)
    console.print(
        "Bajando de GitHub las grammars de tree-sitter que faltan, una sola vez: "
        + ", ".join(names),
        highlight=False,
    )
    progress = bundle["Progress"](
        bundle["SpinnerColumn"]("line"),
        bundle["TextColumn"]("{task.description}"),
        bundle["BarColumn"](),
        bundle["MofNCompleteColumn"](),
        bundle["TimeElapsedColumn"](),
        console=console,
        transient=False,
    )
    with progress:
        task_id = progress.add_task("", total=len(names))
        for name in names:
            progress.update(task_id, description=f"grammar {name}")
            try:
                fetch(name)
            except Exception:
                progress.update(task_id, description=f"no se pudo bajar la grammar {name}")
                return
            progress.advance(task_id)


# ---------------------------------------------------------------------------
# Conteo previo de archivos, para el total de la barra
# ---------------------------------------------------------------------------

def count_scannable_files(
    project_root: Path,
    text_extensions,
    ignore_folders,
    ignore_files,
    ignore_patterns,
) -> int:
    count = 0
    text_set = tuple(text_extensions)
    for root, dirs, files in os.walk(project_root):
        dirs[:] = [d for d in dirs if d not in ignore_folders]
        for fname in files:
            if not any(fname.endswith(e) for e in text_set):
                continue
            rel = os.path.relpath(
                os.path.join(root, fname), project_root,
            ).replace("\\", "/")
            if not _is_ignored(fname, rel, ignore_files, ignore_patterns):
                count += 1
    return count


def _is_ignored(fname: str, rel: str, ignore_files, ignore_patterns) -> bool:
    if rel in ignore_files:
        return True
    return any(
        fnmatch.fnmatch(fname, p) or fnmatch.fnmatch(rel, p)
        for p in ignore_patterns
    )


# ---------------------------------------------------------------------------
# Colores y tablas del final
# ---------------------------------------------------------------------------

def health_color(score: float) -> str:
    if score is None:
        return "white"
    if score < 50:
        return "red"
    if score < 70:
        return "yellow"
    return "green"


def print_summary_table(console, bundle, atlas: Dict[str, Any]) -> None:
    console.print(_summary_table(bundle, _summary_figures(atlas)))
    _print_reader_notice(console, atlas)


def _summary_figures(atlas: Dict[str, Any]) -> Dict[str, Any]:
    summary = atlas.get("summary", {}) or {}
    graph_filters = atlas.get("graph_filters", {}) or {}
    return {
        "health_total": atlas.get("health", {}).get("total", 0) or 0,
        "structural": atlas.get("audit", {}).get("structural_health", 0) or 0,
        "total_files": summary.get("total_files", 0),
        "relevant": summary.get("relevant_files", 0),
        "orphans": len(atlas.get("orphans", []) or []),
        "ambiguous": len(atlas.get("ambiguous", []) or []),
        "cycles": len(atlas.get("cycles", []) or []),
        "externals": len(atlas.get("external_tiers") or {}),
        "rendered_edges": graph_filters.get("rendered_edges", 0),
        "delta": atlas.get("delta"),
    }


def _summary_table(bundle: Dict[str, Any], figures: Dict[str, Any]):
    h_color = health_color(figures["health_total"])
    s_color = health_color(figures["structural"])
    table = bundle["Table"](
        title="Architect's Compass - Resumen",
        title_style="bold cyan",
        show_header=True,
        header_style="bold magenta",
        expand=False,
    )
    table.add_column("Métrica", style="dim", width=24)
    table.add_column("Valor", justify="right")
    table.add_row(
        "Health Score",
        f"[bold {h_color}]{figures['health_total']}/100[/bold {h_color}]",
    )
    table.add_row(
        "Structural Health",
        f"[{s_color}]{figures['structural']}%[/{s_color}]",
    )
    table.add_row(
        "Files (total / relevant)",
        f"{figures['total_files']} / {figures['relevant']}",
    )
    orphans = figures["orphans"]
    orphan_color = _orphan_color(orphans, figures["total_files"])
    table.add_row("Orphans", f"[{orphan_color}]{orphans}[/{orphan_color}]")
    ambiguous = figures["ambiguous"]
    ambiguous_color = "yellow" if ambiguous > 0 else "green"
    table.add_row(
        "Ambiguous", f"[{ambiguous_color}]{ambiguous}[/{ambiguous_color}]",
    )
    cycles = figures["cycles"]
    cycle_color = "red" if cycles > 0 else "green"
    table.add_row("Cycles", f"[{cycle_color}]{cycles}[/{cycle_color}]")
    table.add_row("External nodes", str(figures["externals"]))
    table.add_row("Rendered edges", str(figures["rendered_edges"]))
    if figures["delta"]:
        table.add_row("Delta vs prev", _delta_value(figures["delta"]))
    return table


def _orphan_color(orphans: int, total_files: int) -> str:
    if orphans > max(total_files, 1) * 0.3:
        return "red"
    return "yellow" if orphans > 0 else "green"


def _delta_value(delta: Dict[str, Any]) -> str:
    sign = (delta.get("health_delta", {}) or {}).get("total", 0)
    d_color = "green" if sign > 0 else ("red" if sign < 0 else "white")
    return f"[{d_color}]{sign:+}[/{d_color}] health"


def _reader_fallbacks(scanner_tiers: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    with_regex: List[str] = []
    without_reader: List[str] = []
    for language in sorted(scanner_tiers):
        tier = scanner_tiers[language]
        if language not in DEFAULT_LANGUAGE_GRAMMARS or not isinstance(tier, str):
            continue
        if tier.startswith("tree-sitter"):
            continue
        if tier == "none":
            without_reader.append(language)
        else:
            with_regex.append(language)
    return with_regex, without_reader


def _print_reader_notice(console, atlas: Dict[str, Any]) -> None:
    audit = atlas.get("audit") or {}
    with_regex, without_reader = _reader_fallbacks(audit.get("scanner_tiers") or {})
    if with_regex:
        console.print(
            "Leídos con regex y no con tree-sitter, porque lo pide "
            "language_grammars en la config: " + ", ".join(with_regex),
            style="yellow", highlight=False,
        )
    if without_reader:
        console.print(
            "Sin lector, porque language_grammars en la config apaga "
            "tree-sitter y no hay regex: " + ", ".join(without_reader),
            style="yellow", highlight=False,
        )


def print_symbols_table(
    console, bundle, stats: Dict[str, Any], elapsed: float, output: Path,
) -> None:
    Table = bundle["Table"]
    table = Table(
        title="Symbols extraction",
        title_style="bold cyan",
        header_style="bold magenta",
        show_header=True,
    )
    table.add_column("Métrica", style="dim")
    table.add_column("Valor", justify="right")
    table.add_row("Files scanned", str(stats.get("files_scanned", 0)))
    table.add_row("Files with symbols", str(stats.get("files_with_symbols", 0)))
    table.add_row("Functions", str(stats.get("functions", 0)))
    table.add_row("Classes", str(stats.get("classes", 0)))
    warn_count = stats.get("warnings", 0)
    warn_color = "red" if warn_count > 0 else "green"
    table.add_row("Warnings", f"[{warn_color}]{warn_count}[/{warn_color}]")
    table.add_row("Elapsed", f"{elapsed:.2f}s")
    console.print(table)
    console.print(f"[dim]Output:[/dim] [cyan]{esc(output)}[/cyan]")