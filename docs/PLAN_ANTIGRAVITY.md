# AI-Context-Manager — Implementation Plan

A Python CLI tool that acts as a "context filter" between local development files and AI agents, solving the **context bloat** problem by merging, deduplicating, and pruning documentation into a single token-efficient payload.

---

## Directory Structure

```text
ai-context-manager/
├── pyproject.toml
├── README.md
├── PLAN.md                        # ← this plan (committed to repo)
├── config/
│   └── global_agents.md           # Sample global agent definitions
├── library/
│   ├── roles/
│   │   └── architect.md           # Sample role
│   └── skills/
│       └── hardware_diag.md       # Sample skill
├── src/
│   └── ai_context_manager/
│       ├── __init__.py
│       ├── main.py                # Typer CLI entry point
│       ├── daemon.py              # Watchdog background watcher
│       ├── core/
│       │   ├── __init__.py
│       │   ├── discovery.py       # File discovery & hierarchy
│       │   ├── parser.py          # Markdown → sections dict
│       │   ├── resolver.py        # Merge + conflict resolution
│       │   └── optimizer.py       # Token counting & pruning
│       ├── library/
│       │   ├── __init__.py
│       │   └── manager.py         # Skills & Roles loader
│       └── utils/
│           ├── __init__.py
│           ├── tokens.py          # tiktoken helpers
│           └── config_loader.py   # YAML/TOML config handling
└── tests/
    ├── conftest.py
    ├── test_discovery.py
    ├── test_parser.py
    ├── test_resolver.py
    ├── test_optimizer.py
    └── test_library.py
```

## Tech Stack

| Dependency | Purpose |
|---|---|
| `typer[all]>=0.9` | CLI framework |
| `rich>=13.0` | Beautiful terminal output (tables, panels, progress) |
| `tiktoken>=0.5` | Token counting (OpenAI tokenizer) |
| `watchdog>=3.0` | Background file monitoring |
| `mistune>=3.0` | Fast Markdown parsing |
| `pyyaml>=6.0` | YAML config support |
| `pydantic>=2.0` | Data models with validation |

Dev dependencies: `pytest`, `pytest-cov`, `ruff`

---

## Phase 1: Project Scaffolding, CLI & Discovery

**Goal:** Bootable CLI that discovers and lists all context files in a project tree.

### Files to Create

#### [NEW] [pyproject.toml](file:///Users/michaldyzma/projects/moje/ai-context-manager/pyproject.toml)
- Project metadata, dependencies, `[project.scripts]` entry point `ai-ctx`
- Dev dependencies group for `pytest`, `ruff`

#### [NEW] [\_\_init\_\_.py](file:///Users/michaldyzma/projects/moje/ai-context-manager/src/ai_context_manager/__init__.py)
- Package version (`__version__ = "0.1.0"`)

#### [NEW] [main.py](file:///Users/michaldyzma/projects/moje/ai-context-manager/src/ai_context_manager/main.py)
- `typer.Typer()` app with commands: `discover`, `build`, `watch`, `info`
- `discover` command uses `rich` to print a table of found files with source type, path, and size

#### [NEW] [discovery.py](file:///Users/michaldyzma/projects/moje/ai-context-manager/src/ai_context_manager/core/discovery.py)
- `ContextSource` enum: `PROJECT`, `GLOBAL`, `LIBRARY`
- `DiscoveredFile` Pydantic model: `path`, `source_type`, `priority`
- `discover_files(project_dir, global_dir, library_dir) → list[DiscoveredFile]`
- Search patterns: `AGENTS.md`, `claude.md`, `.clauderc`, `*.md` in config/library dirs

#### [NEW] [config_loader.py](file:///Users/michaldyzma/projects/moje/ai-context-manager/src/ai_context_manager/utils/config_loader.py)
- Load `~/.config/ai-context-manager/config.yaml` (global dir paths, token limits, default behavior)
- Fallback defaults if config doesn't exist

### Verification — Phase 1

```bash
# Install in editable mode
pip install -e ".[dev]"

# Run discover command on the repo itself
ai-ctx discover .

# Run unit tests
pytest tests/test_discovery.py -v
```

Expected: `rich` table listing any `.md` files found, categorized by source type.

---

## Phase 2: Parsing & Merging Engine

**Goal:** Parse Markdown files into section dictionaries and resolve conflicts using hierarchical priority.

### Files to Create

#### [NEW] [parser.py](file:///Users/michaldyzma/projects/moje/ai-context-manager/src/ai_context_manager/core/parser.py)
- `parse_markdown(text: str) → dict[str, SectionContent]`
- Split on `##` headers → dict keyed by header name
- `SectionContent` Pydantic model: `header`, `body`, `bullet_items: list[str]`, `source_type`
- Handle malformed Markdown gracefully (log warning via `rich.console`, continue)

#### [NEW] [resolver.py](file:///Users/michaldyzma/projects/moje/ai-context-manager/src/ai_context_manager/core/resolver.py)
- `resolve(sources: list[DiscoveredFile]) → MergedContext`
- **Priority rules:** Project > Global > Library
- **Conflict resolution:**
  - Duplicate `##` headers → keep highest-priority version
  - `## Skills` / list sections → merge & deduplicate bullet items
- `MergedContext` Pydantic model: `sections`, `source_files`, `conflicts_resolved: list[str]`

### Verification — Phase 2

```bash
pytest tests/test_parser.py tests/test_resolver.py -v
```

Test cases:
1. Parse a well-formed `.md` → correct section dict
2. Local `## Identity` overrides global `## Identity`
3. `## Skills` bullets from both files are merged, duplicates removed
4. Malformed `.md` logs a warning but doesn't crash

---

## Phase 3: Skills & Roles Library

**Goal:** Implement the library system that loads reusable skill/role templates and injects only relevant ones.

### Files to Create

#### [NEW] [manager.py](file:///Users/michaldyzma/projects/moje/ai-context-manager/src/ai_context_manager/library/manager.py)
- `LibraryManager(library_dir: Path)`
- `load_roles() → list[RoleTemplate]` — parse `library/roles/*.md`
- `load_skills() → list[SkillTemplate]` — parse `library/skills/*.md`
- `match_skills(context_text: str) → list[SkillTemplate]` — keyword-based matching

#### [NEW] Sample library files
- `library/roles/architect.md` — sample role with YAML front-matter (`tags:`, `description:`)
- `library/skills/hardware_diag.md` — sample skill triggered by hardware keywords

#### CLI Addition
- `ai-ctx library list` — `rich` table showing available roles/skills
- `ai-ctx library match <project_dir>` — show which skills would be injected

### Verification — Phase 3

```bash
pytest tests/test_library.py -v
ai-ctx library list
ai-ctx library match .
```

Expected: Library items listed with tags; only relevant skills matched for a given project.

---

## Phase 4: Token Optimization & Background Daemon

**Goal:** Add `tiktoken`-based metrics, pruning logic, and a `watchdog`-powered background watcher.

### Files to Create

#### [NEW] [tokens.py](file:///Users/michaldyzma/projects/moje/ai-context-manager/src/ai_context_manager/utils/tokens.py)
- `count_tokens(text: str, model: str = "gpt-4") → int` — using `tiktoken`
- `TokenReport` Pydantic model: `raw_tokens`, `optimized_tokens`, `savings_pct`

#### [NEW] [optimizer.py](file:///Users/michaldyzma/projects/moje/ai-context-manager/src/ai_context_manager/core/optimizer.py)
- `optimize(merged: MergedContext, max_tokens: int) → OptimizedContext`
- Cleaning steps:
  1. Strip empty lines, Markdown comments, boilerplate preambles
  2. Collapse redundant whitespace
  3. Remove low-priority sections if over token budget
- `OptimizedContext` model: `text`, `token_report`, `pruned_sections: list[str]`

#### [NEW] [daemon.py](file:///Users/michaldyzma/projects/moje/ai-context-manager/src/ai_context_manager/daemon.py)
- `watchdog.Observer` monitoring project + global dirs for `.md` changes
- On change → re-run full pipeline → write `ACTIVE_CONTEXT.md`
- **Idempotency:** only write if content hash differs from previous output
- Graceful shutdown on `SIGINT`/`SIGTERM`

#### CLI Commands
- `ai-ctx build [DIR]` — one-shot build with `rich` report panel:
  - Files found, conflicts resolved, token savings (before/after bar)
- `ai-ctx watch [DIR]` — start daemon mode
- `ai-ctx info` — show current config, library stats, token limits

### Verification — Phase 4

```bash
pytest tests/test_optimizer.py -v

# One-shot build
ai-ctx build .

# Check token report output
ai-ctx build . --verbose
```

Expected: `rich` panel showing raw vs. optimized token count, percentage savings, list of pruned sections.

---

## Critical Constraints (All Phases)

| Constraint | Details |
|---|---|
| **Python 3.10+** | Type hints everywhere, `match` statements where appropriate |
| **Pydantic v2** | All data structures as Pydantic `BaseModel` |
| **Error handling** | Malformed Markdown → `rich` warning to stderr, continue processing |
| **Idempotency** | Daemon only writes output when content actually changes |
| **CLI output** | All user-facing output via `rich` (tables, panels, progress bars) |
| **Token metrics** | `tiktoken` used for all token counting and optimization reports |

---

## Summary

| Phase | Deliverable | Key Dependencies |
|---|---|---|
| **1** | CLI skeleton + file discovery | `typer`, `rich`, `pydantic` |
| **2** | Markdown parser + merge engine | `mistune` |
| **3** | Skills & Roles library system | YAML front-matter parsing |
| **4** | Token optimizer + background daemon | `tiktoken`, `watchdog` |
