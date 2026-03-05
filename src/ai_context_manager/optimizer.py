from __future__ import annotations

from dataclasses import replace

import tiktoken

from .models import ResolutionResult, TokenReport


def _encoding_for_model(model: str) -> tuple[str, tiktoken.Encoding]:
    try:
        encoding = tiktoken.encoding_for_model(model)
        return encoding.name, encoding
    except KeyError:
        encoding = tiktoken.get_encoding("cl100k_base")
        return "cl100k_base", encoding


def count_tokens(text: str, model: str) -> tuple[str, int]:
    encoding_name, encoding = _encoding_for_model(model)
    return encoding_name, len(encoding.encode(text))


def _estimate_resolution_tokens(resolution: ResolutionResult, model: str) -> dict[str, int]:
    sections = {
        "identity": "\n".join(resolution.identity),
        "instructions": "\n".join(item.text for item in resolution.instructions),
        "active_skills": "\n".join(f"{skill.name}\n{skill.body}" for skill in resolution.active_skills),
        "source_summary": "\n".join(str(source.path) for source in resolution.sources_used),
    }
    token_map: dict[str, int] = {}
    for name, content in sections.items():
        _, token_count = count_tokens(content, model)
        token_map[name] = token_count
    return token_map


def prune_for_budget(
    resolution: ResolutionResult,
    model: str,
    max_tokens: int,
    estimate_text: str,
) -> ResolutionResult:
    pruned = replace(
        resolution,
        identity=list(resolution.identity),
        instructions=list(resolution.instructions),
        active_skills=list(resolution.active_skills),
        pruned_items=list(resolution.pruned_items),
    )

    baseline_text = estimate_text.strip() or _serialize_resolution(pruned)
    if baseline_text == estimate_text.strip():
        # Include skills in the token estimate even if the caller passes only
        # instruction text.
        baseline_text = baseline_text + "\n" + _serialize_resolution(pruned)
    _, total = count_tokens(baseline_text, model)

    if total <= max_tokens:
        return pruned

    while total > max_tokens:
        heuristic_indices = [
            index
            for index, skill in enumerate(pruned.active_skills)
            if not skill.explicit
        ]
        if not heuristic_indices:
            break
        index_to_drop = min(heuristic_indices, key=lambda idx: pruned.active_skills[idx].score)
        removed_skill = pruned.active_skills.pop(index_to_drop)
        pruned.pruned_items.append(f"pruned_skill:{removed_skill.kind}:{removed_skill.name}")
        _, total = count_tokens(_serialize_resolution(pruned), model)

    if total > max_tokens:
        seen_paragraphs: set[str] = set()
        kept_instructions = []
        for item in pruned.instructions:
            text = item.text.strip()
            if text.startswith(("-", "*", "+")):
                kept_instructions.append(item)
                continue
            if len(text.split()) < 12:
                kept_instructions.append(item)
                continue
            key = " ".join(text.lower().split())
            if key in seen_paragraphs:
                pruned.pruned_items.append(f"pruned_paragraph_duplicate:{text[:40]}")
                continue
            seen_paragraphs.add(key)
            kept_instructions.append(item)
        pruned.instructions = kept_instructions
        _, total = count_tokens(_serialize_resolution(pruned), model)

    if total > max_tokens:
        compressed = []
        for item in pruned.instructions:
            words = item.text.split()
            if len(words) > 18:
                shrunk = " ".join(words[:12]) + " ..."
                compressed.append(replace(item, text=shrunk))
                pruned.pruned_items.append(f"compressed_instruction:{item.text[:40]}")
            else:
                compressed.append(item)
        pruned.instructions = compressed

    return pruned


def _serialize_resolution(resolution: ResolutionResult) -> str:
    instruction_lines = "\n".join(rule.text for rule in resolution.instructions)
    skills = "\n".join(f"{skill.name}: {skill.body}" for skill in resolution.active_skills)
    return "\n".join([
        "\n".join(resolution.identity),
        instruction_lines,
        skills,
    ])


def build_token_report(
    resolution: ResolutionResult,
    rendered_text: str,
    model: str,
    total_before_resolution: int,
    total_after_dedup: int,
    total_after_conflict: int,
) -> TokenReport:
    encoding_name, total_tokens = count_tokens(rendered_text, model)
    tokens_by_section = _estimate_resolution_tokens(resolution, model)

    if total_before_resolution <= 0:
        savings_pct = 0.0
    else:
        savings_pct = ((total_before_resolution - total_tokens) / total_before_resolution) * 100

    return TokenReport(
        model=model,
        encoding=encoding_name,
        total_tokens=total_tokens,
        tokens_by_section=tokens_by_section,
        removed_duplicates=resolution.removed_duplicates,
        removed_conflicts=resolution.removed_conflicts,
        pruned_for_budget=list(resolution.pruned_items),
        total_before_resolution=total_before_resolution,
        total_after_dedup=total_after_dedup,
        total_after_conflict=total_after_conflict,
        savings_pct=round(savings_pct, 2),
    )
