from __future__ import annotations

from collections import defaultdict

from .models import ResolutionResult, TokenReport


def render_active_context(resolution: ResolutionResult, report: TokenReport | None = None) -> str:
    lines: list[str] = ["# Active Context", "", "## Identity"]

    if resolution.identity:
        lines.extend(f"- {entry}" for entry in resolution.identity)
    else:
        lines.append("- (none)")

    lines.extend(["", "## Project Instructions"])

    if resolution.instructions:
        grouped = defaultdict(list)
        for item in resolution.instructions:
            grouped[item.section].append(item.text)
        for section in sorted(grouped.keys()):
            lines.append(f"### {section}")
            lines.extend(f"- {entry}" for entry in grouped[section])
    else:
        lines.append("- (none)")

    lines.extend(["", "## Active Skills"])
    if resolution.active_skills:
        for skill in sorted(resolution.active_skills, key=lambda item: (item.kind, item.name.casefold())):
            lines.append(f"### {skill.kind.title()}: {skill.name}")
            lines.append(f"Source: `{skill.source.path}`")
            if skill.tags:
                lines.append(f"Tags: {', '.join(skill.tags)}")
            if skill.body:
                lines.append("")
                lines.append(skill.body)
            lines.append("")
    else:
        lines.append("- (none)")

    lines.extend(["", "## Source Summary"])
    if resolution.sources_used:
        lines.append("Included:")
        for source in resolution.sources_used:
            lines.append(f"- {source.kind.value}: {source.path}")
    else:
        lines.append("- Included: none")

    if resolution.sources_skipped:
        lines.append("Skipped:")
        lines.extend(f"- {item}" for item in resolution.sources_skipped)
    else:
        lines.append("- Skipped: none")

    lines.extend(["", "## Optimization Metrics"])
    if report is None:
        lines.append("- metrics pending")
    else:
        lines.append(f"- model: {report.model}")
        lines.append(f"- encoding: {report.encoding}")
        lines.append(f"- total tokens: {report.total_tokens}")
        lines.append(f"- before resolution: {report.total_before_resolution}")
        lines.append(f"- after deduplication: {report.total_after_dedup}")
        lines.append(f"- after conflict removal: {report.total_after_conflict}")
        lines.append(f"- duplicate removals: {report.removed_duplicates}")
        lines.append(f"- conflict removals: {report.removed_conflicts}")
        lines.append(f"- savings: {report.savings_pct}%")
        if report.pruned_for_budget:
            lines.append("- pruned:")
            lines.extend(f"  - {item}" for item in report.pruned_for_budget)
        else:
            lines.append("- pruned: none")

    return "\n".join(lines).rstrip() + "\n"
