from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path

from .models import ParsedDocument, SkillDefinition, SourceKind
from .parser import normalize_text

_EXPLICIT_RE = re.compile(r"@(?P<kind>skill|role):(?P<name>[A-Za-z0-9_\-./ ]+)")


def _to_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    return []


def _is_local(path: Path, cwd: Path) -> bool:
    try:
        path.resolve().relative_to((cwd / "library").resolve())
        return True
    except ValueError:
        return False


def load_skill_definitions(docs: Iterable[ParsedDocument], cwd: Path) -> list[SkillDefinition]:
    skills: list[SkillDefinition] = []

    for doc in docs:
        if doc.source.kind not in {SourceKind.LIBRARY_SKILL, SourceKind.LIBRARY_ROLE}:
            continue

        frontmatter = doc.frontmatter
        name = str(frontmatter.get("name", doc.source.path.stem)).strip()
        kind = str(frontmatter.get("kind", "skill" if doc.source.kind == SourceKind.LIBRARY_SKILL else "role")).strip().lower()
        tags = [normalize_text(tag) for tag in _to_list(frontmatter.get("tags", []))]
        keywords = [normalize_text(keyword) for keyword in _to_list(frontmatter.get("keywords", []))]

        body_parts: list[str] = []
        for section in doc.sections:
            if section.body.strip():
                body_parts.append(section.body.strip())
        body = "\n\n".join(body_parts).strip()

        skills.append(
            SkillDefinition(
                name=name,
                kind=kind,
                tags=tags,
                keywords=keywords,
                body=body,
                source=doc.source,
                local=_is_local(doc.source.path, cwd),
            )
        )

    deduped: dict[tuple[str, str], SkillDefinition] = {}
    for skill in skills:
        key = (skill.kind, normalize_text(skill.name))
        existing = deduped.get(key)
        if existing is None:
            deduped[key] = skill
            continue

        if skill.local and not existing.local:
            deduped[key] = skill
            continue

        if skill.source.priority > existing.source.priority:
            deduped[key] = skill

    return sorted(deduped.values(), key=lambda item: (item.kind, normalize_text(item.name)))


def extract_explicit_references(text: str) -> set[tuple[str, str]]:
    matches: set[tuple[str, str]] = set()
    for match in _EXPLICIT_RE.finditer(text):
        matches.add((match.group("kind"), normalize_text(match.group("name"))))
    return matches


def _tokenize(text: str) -> set[str]:
    normalized = normalize_text(text)
    return {token for token in re.split(r"[^a-z0-9_+\-]+", normalized) if token}


def select_active_skills(
    skills: list[SkillDefinition],
    resolved_text: str,
    limit: int = 5,
) -> tuple[list[SkillDefinition], list[str]]:
    tokens = _tokenize(resolved_text)
    normalized_text = normalize_text(resolved_text)
    explicit = extract_explicit_references(resolved_text)

    explicit_matches: list[SkillDefinition] = []
    heuristic_matches: list[SkillDefinition] = []

    for skill in skills:
        name_norm = normalize_text(skill.name)
        role_kind = "role" if skill.kind == "role" else "skill"

        score = 0
        is_explicit = (role_kind, name_norm) in explicit
        if is_explicit:
            score += 100

        if name_norm and name_norm in normalized_text:
            score += 50

        for tag in skill.tags:
            if tag in tokens:
                score += 20

        body_text = normalize_text(skill.body)
        for keyword in skill.keywords:
            if keyword in tokens:
                score += 8
            elif keyword and keyword in body_text:
                score += 3

        skill.score = score
        skill.explicit = is_explicit

        if is_explicit:
            explicit_matches.append(skill)
        elif score > 0:
            heuristic_matches.append(skill)

    explicit_matches.sort(key=lambda item: (-item.score, not item.local, normalize_text(item.name)))
    heuristic_matches.sort(key=lambda item: (-item.score, not item.local, normalize_text(item.name)))

    selected: list[SkillDefinition] = []
    selected_keys: set[tuple[str, str]] = set()

    for skill in explicit_matches:
        key = (skill.kind, normalize_text(skill.name))
        if key in selected_keys:
            continue
        selected.append(skill)
        selected_keys.add(key)

    heuristic_kept: list[SkillDefinition] = []
    heuristic_pruned: list[str] = []

    for skill in heuristic_matches:
        key = (skill.kind, normalize_text(skill.name))
        if key in selected_keys:
            continue
        if len(heuristic_kept) >= limit:
            heuristic_pruned.append(f"skill_limit:{skill.kind}:{skill.name}")
            continue
        heuristic_kept.append(skill)
        selected_keys.add(key)

    selected.extend(heuristic_kept)
    return selected, heuristic_pruned
