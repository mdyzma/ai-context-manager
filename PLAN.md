# PLAN.md - AI Context Manager

## Summary
Build `ai-context-manager` as a Python 3.10+ CLI that discovers project/global/library context files, resolves them with strict precedence, selects relevant skills, and emits token-optimized `ACTIVE_CONTEXT.md`.

## Phase 1 - CLI and Discovery
- Scaffold package, tests, and packaging metadata.
- Implement `ai-ctx inspect`.
- Discover project/global/library files with provenance and precedence.
- Add config loading from `[tool.ai-context-manager]` in `pyproject.toml`.

## Phase 2 - Parsing, Resolution, Output
- Parse Markdown and optional YAML frontmatter.
- Resolve singleton and additive sections with deduplication and conflict handling.
- Implement `ai-ctx build` and deterministic `ACTIVE_CONTEXT.md` rendering.

## Phase 3 - Skills and Optimization Metrics
- Load skills/roles from library sources.
- Select skills via hybrid matching (explicit references, tags, keyword fallback).
- Implement token metrics with `tiktoken` and deterministic pruning.
- Implement `ai-ctx stats`.

## Phase 4 - Watch Mode and Hardening
- Implement `ai-ctx watch` using `watchdog`.
- Debounce file events and rebuild atomically.
- Keep watcher resilient to runtime errors.

## Constraints
- `Typer` for CLI.
- `Rich` for CLI output.
- `tiktoken` for metrics.
- No LLM summarization.
- No database/session memory in v1.
