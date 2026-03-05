from __future__ import annotations

import re
from collections import defaultdict

from .models import ParsedDocument, ResolutionResult, RuleItem
from .parser import normalize_text

_SINGLETON_SECTIONS = {
    "identity",
    "persona",
    "role",
    "coding style",
    "tech stack",
    "constraints",
}

_ADDITIVE_SECTIONS = {
    "instructions",
    "rules",
    "skills",
    "preferences",
    "checklist",
}

_USE_RE = re.compile(r"\b(use|do not use)\s+([a-z0-9_+\- ]+)\b", flags=re.IGNORECASE)
_ALWAYS_RE = re.compile(r"\b(always|never)\s+([a-z0-9_+\- ]+)\b", flags=re.IGNORECASE)


def _is_singleton(normalized_heading: str) -> bool:
    return normalized_heading in _SINGLETON_SECTIONS


def _is_additive(normalized_heading: str) -> bool:
    return normalized_heading in _ADDITIVE_SECTIONS


def _split_items(body: str) -> list[str]:
    items: list[str] = []
    for line in body.splitlines():
        clean = line.strip()
        if clean:
            items.append(clean)
    return items


def _detect_contradiction(lhs: str, rhs: str) -> bool:
    left = normalize_text(lhs)
    right = normalize_text(rhs)

    if ("use javascript" in left and "use typescript" in right) or (
        "use javascript" in right and "use typescript" in left
    ):
        return True

    if ("tabs" in left and "spaces" in right) or ("tabs" in right and "spaces" in left):
        return True

    if ("pytest" in left and "unittest" in right) or ("pytest" in right and "unittest" in left):
        return True

    left_use = _USE_RE.search(left)
    right_use = _USE_RE.search(right)
    if left_use and right_use:
        same_target = left_use.group(2).strip() == right_use.group(2).strip()
        opposite = left_use.group(1).strip() != right_use.group(1).strip()
        if same_target and opposite:
            return True

    left_always = _ALWAYS_RE.search(left)
    right_always = _ALWAYS_RE.search(right)
    if left_always and right_always:
        same_target = left_always.group(2).strip() == right_always.group(2).strip()
        opposite = left_always.group(1).strip() != right_always.group(1).strip()
        if same_target and opposite:
            return True

    return False


def resolve_documents(docs: list[ParsedDocument], skipped: list[str] | None = None) -> ResolutionResult:
    singleton_values: dict[str, str] = {}
    identity: list[str] = []

    instructions: list[RuleItem] = []
    additive_index: dict[str, set[str]] = defaultdict(set)

    removed_duplicates = 0
    removed_conflicts = 0

    for doc in docs:
        for section in doc.sections:
            heading = section.normalized_heading
            values = section.items or _split_items(section.body)

            if _is_singleton(heading):
                candidate = section.body.strip() or "\n".join(values).strip()
                if not candidate:
                    continue
                if heading in singleton_values:
                    existing = singleton_values[heading]
                    if normalize_text(existing) == normalize_text(candidate):
                        removed_duplicates += 1
                    else:
                        removed_conflicts += 1
                    continue
                singleton_values[heading] = candidate
                if heading in {"identity", "persona", "role"}:
                    identity.append(candidate)
                continue

            section_name = section.heading.strip() if section.heading.strip() else "Instructions"
            if not values and section.body.strip():
                values = [section.body.strip()]

            if not values:
                continue

            for raw_item in values:
                normalized = normalize_text(raw_item)
                if not normalized:
                    continue
                if normalized in additive_index[section_name]:
                    removed_duplicates += 1
                    continue

                conflicts = [
                    existing
                    for existing in instructions
                    if _detect_contradiction(existing.text, raw_item)
                ]
                if conflicts:
                    removed_conflicts += 1
                    continue

                additive_index[section_name].add(normalized)
                instructions.append(
                    RuleItem(
                        text=raw_item,
                        normalized_text=normalized,
                        section=section_name,
                        source=doc.source,
                        confidence=1.0,
                    )
                )

    return ResolutionResult(
        identity=identity,
        instructions=instructions,
        active_skills=[],
        sources_used=[doc.source for doc in docs],
        sources_skipped=list(skipped or []),
        pruned_items=[],
        removed_duplicates=removed_duplicates,
        removed_conflicts=removed_conflicts,
    )
