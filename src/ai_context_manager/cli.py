from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from .config import build_config
from .discovery import discover_sources
from .io import atomic_write
from .library import load_skill_definitions, select_active_skills
from .models import ParsedDocument, SourceKind, TokenReport
from .optimizer import build_token_report, count_tokens, prune_for_budget
from .parser import parse_source
from .renderer import render_active_context
from .resolver import resolve_documents
from .watcher import watch_paths

app = typer.Typer(help="AI Context Manager CLI", add_completion=False)


def _console(no_color: bool) -> Console:
    return Console(no_color=no_color)


def _documents_from_sources(
    sources,
    skipped: list[str],
) -> list[ParsedDocument]:
    docs: list[ParsedDocument] = []
    for source in sources:
        try:
            docs.append(parse_source(source))
        except Exception as exc:  # pragma: no cover - defensive
            skipped.append(f"parse_error:{source.path}:{exc}")
    return docs


def _resolved_text_for_matching(identity: list[str], instructions) -> str:
    lines = list(identity)
    lines.extend(item.text for item in instructions)
    return "\n".join(lines)


def _run_pipeline(
    cwd: Path,
    output: Path | None,
    model: str | None,
    max_tokens: int | None,
    verbose: bool,
    no_color: bool,
    write_output: bool,
) -> tuple[str, TokenReport, object]:
    cfg = build_config(cwd=cwd, output=output, model=model, max_tokens=max_tokens, verbose=verbose, no_color=no_color)

    discovery = discover_sources(cfg.cwd)
    docs = _documents_from_sources(discovery.sources, discovery.skipped)

    resolution = resolve_documents(docs, skipped=discovery.skipped)

    library_docs = [
        doc
        for doc in docs
        if doc.source.kind in {SourceKind.LIBRARY_SKILL, SourceKind.LIBRARY_ROLE}
    ]
    skills = load_skill_definitions(library_docs, cwd=cfg.cwd)

    resolved_text = _resolved_text_for_matching(resolution.identity, resolution.instructions)
    selected_skills, initial_pruned = select_active_skills(skills, resolved_text, limit=5)
    resolution.active_skills = selected_skills
    resolution.pruned_items.extend(initial_pruned)

    total_before_resolution = 0
    for doc in docs:
        _, count = count_tokens(doc.raw_text, cfg.model)
        total_before_resolution += count

    rendered_preview = render_active_context(resolution, None)
    _, dedup_count = count_tokens(rendered_preview, cfg.model)

    resolved_for_budget = prune_for_budget(
        resolution,
        model=cfg.model,
        max_tokens=cfg.max_tokens,
        estimate_text=rendered_preview,
    )

    rendered_intermediate = render_active_context(resolved_for_budget, None)
    _, after_conflict_count = count_tokens(rendered_intermediate, cfg.model)

    report = build_token_report(
        resolved_for_budget,
        rendered_intermediate,
        cfg.model,
        total_before_resolution=total_before_resolution,
        total_after_dedup=dedup_count,
        total_after_conflict=after_conflict_count,
    )
    rendered_final = render_active_context(resolved_for_budget, report)

    report = build_token_report(
        resolved_for_budget,
        rendered_final,
        cfg.model,
        total_before_resolution=total_before_resolution,
        total_after_dedup=dedup_count,
        total_after_conflict=after_conflict_count,
    )
    rendered_final = render_active_context(resolved_for_budget, report)

    if write_output:
        atomic_write(cfg.output, rendered_final)

    return rendered_final, report, discovery


def _print_report(console: Console, report: TokenReport) -> None:
    table = Table(title="Optimization Metrics")
    table.add_column("Metric")
    table.add_column("Value")
    table.add_row("Model", report.model)
    table.add_row("Encoding", report.encoding)
    table.add_row("Total tokens", str(report.total_tokens))
    table.add_row("Before resolution", str(report.total_before_resolution))
    table.add_row("After dedup", str(report.total_after_dedup))
    table.add_row("After conflict", str(report.total_after_conflict))
    table.add_row("Duplicate removals", str(report.removed_duplicates))
    table.add_row("Conflict removals", str(report.removed_conflicts))
    table.add_row("Savings", f"{report.savings_pct}%")
    table.add_row("Pruned items", str(len(report.pruned_for_budget)))
    console.print(table)


@app.command("inspect")
def inspect_command(
    cwd: Path = typer.Option(Path("."), "--cwd", exists=True, file_okay=False, dir_okay=True),
    verbose: bool = typer.Option(False, "--verbose"),
    no_color: bool = typer.Option(False, "--no-color"),
) -> None:
    console = _console(no_color)
    discovery = discover_sources(cwd)

    table = Table(title="Discovered Sources")
    table.add_column("Kind")
    table.add_column("Priority", justify="right")
    table.add_column("Path")
    table.add_column("Origin")

    for source in discovery.sources:
        table.add_row(source.kind.value, str(source.priority), str(source.path), source.origin_name)

    if not discovery.sources:
        console.print("No supported sources found.")
    else:
        console.print(table)

    if verbose:
        console.print("\nWatch directories:")
        for directory in discovery.watch_dirs:
            console.print(f"- {directory}")

    if discovery.skipped:
        console.print("\nSkipped candidates:")
        for item in discovery.skipped:
            console.print(f"- {item}")


@app.command("build")
def build_command(
    cwd: Path = typer.Option(Path("."), "--cwd", exists=True, file_okay=False, dir_okay=True),
    output: Path | None = typer.Option(None, "--output"),
    model: str | None = typer.Option(None, "--model"),
    max_tokens: int | None = typer.Option(None, "--max-tokens"),
    verbose: bool = typer.Option(False, "--verbose"),
    no_color: bool = typer.Option(False, "--no-color"),
) -> None:
    console = _console(no_color)
    rendered, report, _ = _run_pipeline(cwd, output, model, max_tokens, verbose, no_color, write_output=True)
    _print_report(console, report)
    if verbose:
        console.print("\nPreview:")
        console.print(rendered)


@app.command("stats")
def stats_command(
    cwd: Path = typer.Option(Path("."), "--cwd", exists=True, file_okay=False, dir_okay=True),
    output: Path | None = typer.Option(None, "--output"),
    model: str | None = typer.Option(None, "--model"),
    max_tokens: int | None = typer.Option(None, "--max-tokens"),
    verbose: bool = typer.Option(False, "--verbose"),
    no_color: bool = typer.Option(False, "--no-color"),
) -> None:
    console = _console(no_color)
    rendered, report, _ = _run_pipeline(cwd, output, model, max_tokens, verbose, no_color, write_output=False)
    _print_report(console, report)

    section_table = Table(title="Section Tokens")
    section_table.add_column("Section")
    section_table.add_column("Tokens", justify="right")
    for section, value in sorted(report.tokens_by_section.items()):
        section_table.add_row(section, str(value))
    console.print(section_table)

    if verbose:
        console.print("\nRendered output (not written):")
        console.print(rendered)


@app.command("watch")
def watch_command(
    cwd: Path = typer.Option(Path("."), "--cwd", exists=True, file_okay=False, dir_okay=True),
    output: Path | None = typer.Option(None, "--output"),
    model: str | None = typer.Option(None, "--model"),
    max_tokens: int | None = typer.Option(None, "--max-tokens"),
    verbose: bool = typer.Option(False, "--verbose"),
    no_color: bool = typer.Option(False, "--no-color"),
) -> None:
    console = _console(no_color)

    _, report, discovery = _run_pipeline(cwd, output, model, max_tokens, verbose, no_color, write_output=True)
    _print_report(console, report)

    def _rebuild(path: str) -> None:
        console.print(f"Detected change: {path}")
        try:
            _, latest_report, _ = _run_pipeline(cwd, output, model, max_tokens, verbose, no_color, write_output=True)
            _print_report(console, latest_report)
        except Exception as exc:  # pragma: no cover
            console.print(f"Rebuild failed: {exc}")

    watch_paths(discovery.watch_dirs, _rebuild, console)


if __name__ == "__main__":  # pragma: no cover
    app()
