from __future__ import annotations

from pathlib import Path

from ai_context_manager.discovery import discover_sources
from ai_context_manager.models import SourceKind


def test_discovery_finds_project_global_and_library(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / ".git").mkdir()

    nested = root / "apps" / "service"
    nested.mkdir(parents=True)
    (nested / "AGENTS.md").write_text("# agents\n", encoding="utf-8")

    global_file = tmp_path / "global_agents.md"
    global_file.write_text("# global\n", encoding="utf-8")

    library = nested / "library"
    (library / "skills").mkdir(parents=True)
    (library / "roles").mkdir(parents=True)
    (library / "skills" / "fastapi.md").write_text("# skill\n", encoding="utf-8")
    (library / "roles" / "architect.md").write_text("# role\n", encoding="utf-8")

    monkeypatch.setattr("ai_context_manager.discovery.GLOBAL_FILES", (str(global_file),))

    result = discover_sources(nested)

    kinds = {source.kind for source in result.sources}
    assert SourceKind.PROJECT in kinds
    assert SourceKind.GLOBAL in kinds
    assert SourceKind.LIBRARY_SKILL in kinds
    assert SourceKind.LIBRARY_ROLE in kinds


def test_discovery_ignores_unsupported_names(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / ".git").mkdir()
    (root / "notes.md").write_text("# ignored\n", encoding="utf-8")

    monkeypatch.setattr("ai_context_manager.discovery.GLOBAL_FILES", ())

    result = discover_sources(root)
    assert all(source.origin_name != "notes.md" for source in result.sources)
