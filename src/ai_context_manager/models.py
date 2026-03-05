from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class SourceKind(str, Enum):
    PROJECT = "project"
    GLOBAL = "global"
    LIBRARY_SKILL = "library_skill"
    LIBRARY_ROLE = "library_role"


@dataclass(slots=True)
class SourceRecord:
    path: Path
    kind: SourceKind
    priority: int
    origin_name: str
    mtime: float


@dataclass(slots=True)
class SectionBlock:
    heading: str
    normalized_heading: str
    body: str
    items: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ParsedDocument:
    source: SourceRecord
    frontmatter: dict[str, object]
    sections: list[SectionBlock]
    raw_text: str


@dataclass(slots=True)
class RuleItem:
    text: str
    normalized_text: str
    section: str
    source: SourceRecord
    confidence: float = 1.0


@dataclass(slots=True)
class SkillDefinition:
    name: str
    kind: str
    tags: list[str]
    keywords: list[str]
    body: str
    source: SourceRecord
    score: int = 0
    explicit: bool = False
    local: bool = False


@dataclass(slots=True)
class ResolutionResult:
    identity: list[str]
    instructions: list[RuleItem]
    active_skills: list[SkillDefinition]
    sources_used: list[SourceRecord]
    sources_skipped: list[str]
    pruned_items: list[str]
    removed_duplicates: int = 0
    removed_conflicts: int = 0


@dataclass(slots=True)
class TokenReport:
    model: str
    encoding: str
    total_tokens: int
    tokens_by_section: dict[str, int]
    removed_duplicates: int
    removed_conflicts: int
    pruned_for_budget: list[str]
    total_before_resolution: int = 0
    total_after_dedup: int = 0
    total_after_conflict: int = 0
    savings_pct: float = 0.0


@dataclass(slots=True)
class AppConfig:
    cwd: Path
    output: Path
    model: str
    max_tokens: int
    verbose: bool
    no_color: bool
