from __future__ import annotations

from pathlib import Path

from ai_context_manager.models import SourceKind, SourceRecord
from ai_context_manager.parser import parse_source


def _source(path: Path, kind: SourceKind = SourceKind.PROJECT, priority: int = 300) -> SourceRecord:
    return SourceRecord(path=path, kind=kind, priority=priority, origin_name=path.name, mtime=path.stat().st_mtime)


def test_parser_extracts_frontmatter_and_sections(tmp_path: Path) -> None:
    doc = tmp_path / "AGENTS.md"
    doc.write_text(
        "---\nname: Test\ntags: [python]\n---\n## Identity\nSenior engineer\n\n## Rules\n- Use pytest\n",
        encoding="utf-8",
    )

    parsed = parse_source(_source(doc))

    assert parsed.frontmatter["name"] == "Test"
    assert len(parsed.sections) == 2
    assert parsed.sections[1].items == ["Use pytest"]


def test_parser_treats_clauderc_as_plain_text(tmp_path: Path) -> None:
    doc = tmp_path / ".clauderc"
    doc.write_text("Use strict typing\n", encoding="utf-8")

    parsed = parse_source(_source(doc))

    assert len(parsed.sections) == 1
    assert parsed.sections[0].heading == "Instructions"
    assert "Use strict typing" in parsed.sections[0].body
