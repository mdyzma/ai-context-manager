from __future__ import annotations

import re
from pathlib import Path

import yaml

from .models import ParsedDocument, SectionBlock, SourceRecord

_COMMENT_RE = re.compile(r"<!--.*?-->", flags=re.DOTALL)
_HEADER_RE = re.compile(r"^##\s+(.+?)\s*$")
_ITEM_RE = re.compile(r"^\s*[-*+]\s+(.+?)\s*$")


def normalize_text(value: str) -> str:
    stripped = _COMMENT_RE.sub("", value)
    compact = " ".join(stripped.split())
    return compact.casefold()


def _extract_frontmatter(text: str) -> tuple[dict[str, object], str]:
    if not text.startswith("---\n"):
        return {}, text

    end_marker = text.find("\n---\n", 4)
    if end_marker == -1:
        return {}, text

    raw = text[4:end_marker]
    body = text[end_marker + 5 :]
    parsed = yaml.safe_load(raw)
    return (parsed if isinstance(parsed, dict) else {}), body


def _to_section(heading: str, lines: list[str]) -> SectionBlock:
    joined = "\n".join(lines).strip()
    items: list[str] = []
    for line in lines:
        match = _ITEM_RE.match(line)
        if match:
            items.append(match.group(1).strip())
    return SectionBlock(
        heading=heading,
        normalized_heading=normalize_text(heading),
        body=joined,
        items=items,
    )


def _parse_markdown_sections(text: str) -> list[SectionBlock]:
    lines = text.splitlines()
    sections: list[SectionBlock] = []
    current_heading = "Instructions"
    current_lines: list[str] = []

    for line in lines:
        match = _HEADER_RE.match(line)
        if match:
            if current_lines:
                sections.append(_to_section(current_heading, current_lines))
            current_heading = match.group(1).strip()
            current_lines = []
            continue
        current_lines.append(line)

    if current_lines:
        sections.append(_to_section(current_heading, current_lines))

    if not sections:
        sections.append(_to_section("Instructions", []))
    return sections


def parse_source(source: SourceRecord) -> ParsedDocument:
    raw_text = Path(source.path).read_text(encoding="utf-8")

    if source.path.name == ".clauderc" or source.path.suffix.lower() != ".md":
        section = SectionBlock(
            heading="Instructions",
            normalized_heading=normalize_text("Instructions"),
            body=raw_text.strip(),
            items=[],
        )
        return ParsedDocument(source=source, frontmatter={}, sections=[section], raw_text=raw_text)

    frontmatter, body = _extract_frontmatter(raw_text)
    sections = _parse_markdown_sections(body)
    return ParsedDocument(source=source, frontmatter=frontmatter, sections=sections, raw_text=raw_text)
