from __future__ import annotations

from pathlib import Path

from ai_context_manager.library import load_skill_definitions, select_active_skills
from ai_context_manager.models import SourceKind, SourceRecord
from ai_context_manager.parser import parse_source


def _source(path: Path, kind: SourceKind, priority: int) -> SourceRecord:
    return SourceRecord(path=path, kind=kind, priority=priority, origin_name=path.name, mtime=path.stat().st_mtime)


def test_explicit_include_is_always_selected(tmp_path: Path) -> None:
    skills_dir = tmp_path / "library" / "skills"
    skills_dir.mkdir(parents=True)
    skill = skills_dir / "api_security.md"
    skill.write_text(
        "---\nname: API Security\nkind: skill\ntags: [fastapi,security]\nkeywords: [auth]\n---\n## Instructions\nUse strict auth checks\n",
        encoding="utf-8",
    )

    docs = [parse_source(_source(skill, SourceKind.LIBRARY_SKILL, 100))]
    definitions = load_skill_definitions(docs, cwd=tmp_path)

    selected, _ = select_active_skills(definitions, "Need @skill:API Security for this FastAPI service")
    assert [item.name for item in selected] == ["API Security"]


def test_tag_match_scores_higher_than_keyword_only(tmp_path: Path) -> None:
    skills_dir = tmp_path / "library" / "skills"
    skills_dir.mkdir(parents=True)

    first = skills_dir / "first.md"
    first.write_text(
        "---\nname: FastAPI Guard\nkind: skill\ntags: [fastapi]\nkeywords: [auth]\n---\n## Instructions\nA\n",
        encoding="utf-8",
    )

    second = skills_dir / "second.md"
    second.write_text(
        "---\nname: Generic Auth\nkind: skill\nkeywords: [security]\n---\n## Instructions\nB\n",
        encoding="utf-8",
    )

    docs = [
        parse_source(_source(first, SourceKind.LIBRARY_SKILL, 100)),
        parse_source(_source(second, SourceKind.LIBRARY_SKILL, 100)),
    ]
    definitions = load_skill_definitions(docs, cwd=tmp_path)

    selected, _ = select_active_skills(definitions, "This FastAPI service needs security")
    assert selected[0].name == "FastAPI Guard"
