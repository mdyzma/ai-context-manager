from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .models import SourceKind, SourceRecord


PROJECT_FILENAMES = (
    "AGENTS.md",
    "agents.md",
    "CLAUDE.md",
    "claude.md",
    ".clauderc",
    ".ai-context.md",
)

GLOBAL_FILES = (
    "~/.config/ai/AGENTS.md",
    "~/.config/ai/agents.md",
    "~/.config/ai/global_agents.md",
    "~/.config/ai/CLAUDE.md",
    "~/.config/ai/global_claude.md",
    "~/.ai_global_context",
)


@dataclass(slots=True)
class DiscoveryResult:
    sources: list[SourceRecord]
    skipped: list[str]
    watch_dirs: list[Path]


def find_git_root(cwd: Path) -> Path:
    current = cwd.resolve()
    for parent in [current, *current.parents]:
        if (parent / ".git").exists():
            return parent
    return current


def _project_chain(cwd: Path, git_root: Path) -> list[Path]:
    chain: list[Path] = []
    current = cwd
    while True:
        chain.append(current)
        if current == git_root:
            break
        if current.parent == current:
            break
        current = current.parent
    return chain


def discover_sources(cwd: Path) -> DiscoveryResult:
    cwd = cwd.resolve()
    git_root = find_git_root(cwd)
    chain = _project_chain(cwd, git_root)

    sources: list[SourceRecord] = []
    skipped: list[str] = []

    for depth, directory in enumerate(chain):
        for filename in PROJECT_FILENAMES:
            candidate = directory / filename
            if not candidate.is_file():
                continue
            sources.append(
                SourceRecord(
                    path=candidate,
                    kind=SourceKind.PROJECT,
                    priority=300 - depth,
                    origin_name=filename,
                    mtime=candidate.stat().st_mtime,
                )
            )

    for raw_path in GLOBAL_FILES:
        candidate = Path(raw_path).expanduser().resolve()
        if candidate.is_file():
            sources.append(
                SourceRecord(
                    path=candidate,
                    kind=SourceKind.GLOBAL,
                    priority=200,
                    origin_name=candidate.name,
                    mtime=candidate.stat().st_mtime,
                )
            )
        else:
            skipped.append(f"global_missing:{candidate}")

    local_library = cwd / "library"
    global_library = Path("~/.config/ai/library").expanduser().resolve()

    def add_library_files(root: Path, base_priority: int) -> None:
        if not root.exists():
            skipped.append(f"library_missing:{root}")
            return

        roles_dir = root / "roles"
        skills_dir = root / "skills"

        for role_file in sorted(roles_dir.glob("*.md")) if roles_dir.exists() else []:
            sources.append(
                SourceRecord(
                    path=role_file,
                    kind=SourceKind.LIBRARY_ROLE,
                    priority=base_priority,
                    origin_name=role_file.name,
                    mtime=role_file.stat().st_mtime,
                )
            )

        for skill_file in sorted(skills_dir.glob("*.md")) if skills_dir.exists() else []:
            sources.append(
                SourceRecord(
                    path=skill_file,
                    kind=SourceKind.LIBRARY_SKILL,
                    priority=base_priority,
                    origin_name=skill_file.name,
                    mtime=skill_file.stat().st_mtime,
                )
            )

    add_library_files(local_library, 100)
    add_library_files(global_library, 90)

    sources.sort(key=lambda item: (-item.priority, str(item.path)))

    watch_dirs = [*chain]
    if local_library.exists():
        watch_dirs.extend([local_library, local_library / "skills", local_library / "roles"])
    if global_library.exists():
        watch_dirs.extend([global_library, global_library / "skills", global_library / "roles"])

    unique_watch_dirs: list[Path] = []
    seen = set()
    for directory in watch_dirs:
        resolved = directory.resolve()
        if resolved in seen or not resolved.exists():
            continue
        seen.add(resolved)
        unique_watch_dirs.append(resolved)

    return DiscoveryResult(sources=sources, skipped=skipped, watch_dirs=unique_watch_dirs)
