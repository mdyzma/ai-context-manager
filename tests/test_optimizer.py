from __future__ import annotations

from pathlib import Path

from ai_context_manager.models import ResolutionResult, RuleItem, SkillDefinition, SourceKind, SourceRecord
from ai_context_manager.optimizer import build_token_report, prune_for_budget


def _source(name: str, kind: SourceKind = SourceKind.PROJECT) -> SourceRecord:
    path = Path("/") / f"tmp/{name}"
    return SourceRecord(path=path, kind=kind, priority=300, origin_name=name, mtime=0.0)


def test_prune_removes_non_explicit_skills_first() -> None:
    src = _source("AGENTS.md")
    resolution = ResolutionResult(
        identity=["Senior Engineer"],
        instructions=[
            RuleItem(text="Use strict linting across the entire service and dependencies", normalized_text="", section="Rules", source=src),
        ],
        active_skills=[
            SkillDefinition(name="Explicit", kind="skill", tags=[], keywords=[], body="critical", source=src, score=1, explicit=True),
            SkillDefinition(name="HeuristicLow", kind="skill", tags=[], keywords=[], body="large text " * 30, source=src, score=1, explicit=False),
            SkillDefinition(name="HeuristicHigh", kind="skill", tags=[], keywords=[], body="large text " * 30, source=src, score=99, explicit=False),
        ],
        sources_used=[src],
        sources_skipped=[],
        pruned_items=[],
    )

    pruned = prune_for_budget(
        resolution,
        model="gpt-4o-mini",
        max_tokens=30,
        estimate_text="\n".join([item.text for item in resolution.instructions]),
    )

    names = [skill.name for skill in pruned.active_skills]
    assert "Explicit" in names
    assert "HeuristicLow" not in names


def test_build_token_report_tracks_counts() -> None:
    src = _source("AGENTS.md")
    resolution = ResolutionResult(
        identity=["Engineer"],
        instructions=[RuleItem(text="Use pytest", normalized_text="use pytest", section="Rules", source=src)],
        active_skills=[],
        sources_used=[src],
        sources_skipped=[],
        pruned_items=["x"],
        removed_duplicates=2,
        removed_conflicts=1,
    )

    report = build_token_report(
        resolution=resolution,
        rendered_text="# Active Context\n",
        model="gpt-4o-mini",
        total_before_resolution=100,
        total_after_dedup=80,
        total_after_conflict=70,
    )

    assert report.total_before_resolution == 100
    assert report.removed_duplicates == 2
    assert report.removed_conflicts == 1
