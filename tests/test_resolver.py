from __future__ import annotations

from pathlib import Path

from ai_context_manager.models import SourceKind, SourceRecord
from ai_context_manager.parser import parse_source
from ai_context_manager.resolver import resolve_documents


def _source(path: Path, kind: SourceKind, priority: int) -> SourceRecord:
    return SourceRecord(path=path, kind=kind, priority=priority, origin_name=path.name, mtime=path.stat().st_mtime)


def test_project_identity_overrides_global(tmp_path: Path) -> None:
    project = tmp_path / "AGENTS.md"
    global_doc = tmp_path / "global_agents.md"

    project.write_text("## Identity\nProject Persona\n", encoding="utf-8")
    global_doc.write_text("## Identity\nGlobal Persona\n", encoding="utf-8")

    docs = [
        parse_source(_source(project, SourceKind.PROJECT, 300)),
        parse_source(_source(global_doc, SourceKind.GLOBAL, 200)),
    ]

    result = resolve_documents(docs)
    assert result.identity == ["Project Persona"]


def test_additive_dedup_and_conflict_detection(tmp_path: Path) -> None:
    high = tmp_path / "AGENTS.md"
    low = tmp_path / "global_agents.md"

    high.write_text("## Rules\n- Use TypeScript\n- Always lint\n", encoding="utf-8")
    low.write_text("## Rules\n- Use JavaScript\n- Always lint\n", encoding="utf-8")

    docs = [
        parse_source(_source(high, SourceKind.PROJECT, 300)),
        parse_source(_source(low, SourceKind.GLOBAL, 200)),
    ]

    result = resolve_documents(docs)

    texts = [item.text for item in result.instructions]
    assert "Use TypeScript" in texts
    assert "Use JavaScript" not in texts
    assert result.removed_duplicates >= 1
    assert result.removed_conflicts >= 1
