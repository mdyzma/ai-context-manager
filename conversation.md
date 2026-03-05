## Project Overview: AI-Context-Manager

The **AI-Context-Manager** is a Python-based CLI utility designed to serve as a "context filter" between your local development environment and AI agents. Its primary goal is to solve the "context bloat" problem by intelligently merging, deduplicating, and pruning local documentation (like `.clauderc`, `AGENTS.md`, and project-specific instructions) into a single, token-efficient payload.

Operating as a background-ready tool, it ensures that when you interact with an LLM, you aren't paying for redundant headers or irrelevant global rules that don't apply to your current project.

---

## Core Requirements

### 1. Functional Requirements

* **Context Unification:** Merge instructions from multiple sources (Global, Project, and Agent-specific).
* **Token Optimization:** * Remove duplicate instructions.
* Strip boilerplate text.
* Prioritize project-specific overrides over global defaults.


* **Library Management:** Maintain a local "Skills & Roles" library containing reusable agent personas and specialized capabilities.
* **Hierarchical Resolution:** Implement a cascading priority system:
1. **Project-level** (e.g., `./.clauderc`, `./AGENTS.md`) — *Highest Priority*
2. **Global-level** (e.g., `~/.config/ai/global_agents.md`)
3. **Library-level** (Internal templates) — *Lowest Priority*



### 2. Technical Stack

* **Language:** Python 3.10+
* **CLI Framework:** `Typer` or `Click` for command handling.
* **File Monitoring:** `Watchdog` (for the background operation mode).
* **Data Handling:** `PyYAML` or `TOML` for configuration; `pathlib` for robust file traversal.
* **Token Counting:** `tiktoken` to provide real-time estimates of context size.

---

## Proposed Architecture

### Data Sources

| Source Type | Example Filename | Description |
| --- | --- | --- |
| **Global Context** | `~/.ai_global_context` | General preferences (e.g., "Always use tabs," "Be concise"). |
| **Agent Definitions** | `AGENTS.md` | Specific roles like "Senior Python Dev" or "Security Auditor." |
| **Project Context** | `claude.md` | Specifics about the current codebase, tech stack, and goals. |
| **Skills Library** | `/library/skills/` | Pre-defined snippets for Git operations, Unit Testing, etc. |

---

## Key Features & Skills

### Background "Daemon" Mode

The tool can run in the background, monitoring changes to your context files. When a file is saved, it automatically regenerates a `PROMPT_CONTEXT.tmp` (or similar) file that you can pipe directly into your AI workflow.

### Smart Cleaning Logic

Instead of a simple concatenation, the manager uses logic to:

* Identify **Conflicting Instructions:** If the global file says "Use JavaScript" but the project says "Use TypeScript," it discards the global rule.
* **Cross-Reference:** Only include "Skills" from the library if they are tagged or mentioned in the current project context.

---

## Development Roadmap

1. **Phase 1: CLI & Discovery.** Build the ability to locate and read all relevant `.md` and config files in a directory tree.
2. **Phase 2: Merging Engine.** Create the logic to resolve conflicts and remove exact-match duplicates.
3. **Phase 3: Library System.** Implement the "Skills" and "Roles" folder structure.
4. **Phase 4: Optimization.** Add token counting and heuristic-based pruning (removing least-relevant info first).


To function as a **Unified Short-Term Memory**, your `ai-context-manager` needs to act as a bridge between your static local files and the dynamic runtime of agents like **Claude Code**, **OpenClaw**, or **Agent0**.

In this architecture, "Short-Term Memory" isn't just a log of what was said; it is the **active state**—the specific subset of your knowledge base that is currently "in-scope" for the task at hand.

---

## Architecture: Unified Memory Fabric

The tool should output a **Standardized Context Block** that these agents can ingest. Since most modern agents support the **Model Context Protocol (MCP)** or direct file-injection, your tool will manage the "Active Context" by monitoring your project and updating a unified "working memory" file.

### 1. Unified Context Format

To be readable by most agents, the manager should generate a `MEMORY.md` or `.ai_context.json` that follows a structured schema:

* **`<identity>`**: Merged definitions from `AGENTS.md`.
* **`<current_sprint>`**: Extracted from project `claude.md`.
* **`<active_skills>`**: Only the relevant code snippets/tools from your library.
* **`<state>`**: Recent decisions made in the last few turns (short-term history).

### 2. Integration with Popular Agents

| Agent | Integration Method | Role of AI-Context-Manager |
| --- | --- | --- |
| **Claude Code** | MCP / File Watcher | Automatically updates the files Claude reads via `claude mcp add`. |
| **OpenClaw** | CLI Pipe | Provides a clean, cleaned string to the shell environment. |
| **Agent0** | State Injection | Passes the "Unified Context" into the agent's memory initialization. |
| **Gemini / Codex** | System Prompt | Compresses global + local context into the system message tokens. |

---

## Functional Requirements for "Memory" Mode

### Deduplication & Cleaning Logic

The "Short-Term Memory" must be hyper-efficient to save tokens.

* **Conflict Resolution:** If `global_AGENTS.md` says "Use PEP8" but `local_AGENTS.md` says "Use Google Style," the tool must **discard** the global rule entirely rather than including both.
* **Token Pruning:** Use `tiktoken` to check the size. If the context exceeds a set limit (e.g., 2,000 tokens), it should start "rolling" the memory—summarizing older project goals to make room for new technical constraints.

### The "Skill Picker" (Background Skill Injection)

Instead of loading your *entire* library of 50 skills, the manager scans your current `project_AGENTS.md`.

* If it sees keywords like `SATA` or `Asus` (from your hardware context), it injects the "Hardware Diagnostic" skill.
* If it sees `FastAPI`, it injects the "API Security" skill.

---

## Technical Next Step: The "Context-Sync" Daemon

I can provide a Python script using `watchdog` that monitors your `.md` files and automatically generates a cleaned, token-optimized `ACTIVE_CONTEXT.md`.

**Would you like me to write the Python core for the file-watching and merging logic?**

---

[Building an AI Agent with Memory](https://www.youtube.com/watch?v=WsGVXiWzTpI)
This video explains the patterns of context engineering and how to maintain short-term memory in AI agents, which is essential for your project's goal of creating a unified memory fabric.

Long term memory - will be covered by sqlite or postgres pgvector db storing summaries and project between sessions and between projects.


draft of the initial directory structure and a basic `pyproject.toml` to get the repository started:

This is a solid foundation for a tool that balances high-level agent instructions with the specific constraints of your local environment (like your **Asus Sabertooth** hardware specs or project-specific coding styles).

Below is a professional repository structure and a `pyproject.toml` configured for a modern Python CLI application.

### 1. Project Directory Structure

This structure separates the core logic from the "Library" of skills and handles the hierarchical context files you mentioned.

```text
ai-context-manager/
├── pyproject.toml                # Project metadata and dependencies
├── README.md
├── .gitignore
├── config/
│   ├── global_agents.md          # Global agent definitions
│   └── global_claude.md          # Global instructions
├── library/                      # Reusable skills and roles
│   ├── roles/
│   │   └── architect.md
│   └── skills/
│       └── hardware_diag.md
├── src/
│   └── ai_context_manager/
│       ├── __init__.py
│       ├── main.py               # CLI Entry point (Typer/Click)
│       ├── daemon.py             # Background watcher (Watchdog)
│       ├── core/
│       │   ├── resolver.py       # Hierarchical unification logic
│       │   ├── optimizer.py      # Markdown pruning & token saving
│       │   └── parser.py         # MD to AST conversion
│       └── utils/
│           ├── tokens.py         # tiktoken integration
│           └── config_loader.py  # Finds local vs global files
└── tests/
    └── test_resolver.py

```

---

### 2. Initial `pyproject.toml`

I’ve included `typer` for the CLI, `watchdog` for the background process, and `tiktoken` for the token optimization features.

```toml
[project]
name = "ai-context-manager"
version = "0.1.0"
description = "Hierarchical context optimizer and manager for AI agents"
authors = [
    {name = "Your Name", email = "your.email@example.com"}
]
dependencies = [
    "typer[all]>=0.9.0",      # CLI framework
    "watchdog>=3.0.0",       # Background file monitoring
    "tiktoken>=0.5.0",       # Token counting
    "mistune>=3.0.0",        # Fast Markdown parsing
    "pyyaml>=6.0.1",         # Configuration management
    "pathlib>=1.0.1",        # Robust path handling
    "rich>=13.0.0",          # Beautiful CLI output
]
requires-python = ">=3.10"

[project.scripts]
ai-ctx = "ai_context_manager.main:app"

[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

```

---

### 3. Key Logic for the "Hierarchical Resolver"

The `resolver.py` should follow this logic to ensure project-level files override global ones without duplicating data:

1. **Discovery:** Locate `~/.config/ai/global_agents.md` and `./agents.md`.
2. **Section Mapping:** Parse Markdown into sections based on `##` headers.
3. **Conflict Resolution:** * If `## Identity` exists in both, discard the global one.
* If `## Skills` exists in both, merge them but remove duplicate bullet points.


4. **Minification:** Strip empty lines, comments, and non-essential formatting to save tokens.

Keeping your "Second Brain" as a separate, specialized tool is actually a **superior architectural choice** for several reasons. In the world of AI systems, this is known as **Separating Knowledge from Context**.

Think of it this way: Your `ai-context-manager` is the "Executive Function" (working memory), while the "Second Brain" is the "Cerebral Cortex" (long-term storage).

### Why Separation is the Winning Strategy

| Feature | `ai-context-manager` (The Executive) | `second-brain` (The Library) |
| --- | --- | --- |
| **Goal** | Filter, prune, and inject info *right now*. | Store, index, and relate info *forever*. |
| **Scope** | Current project files, active session. | Personal notes, hardware logs, PDF docs. |
| **Storage** | Ephemeral or temporary `.md` files. | Persistent SQLite/Vector DB. |
| **Speed** | Sub-second (background daemon). | Slower (semantic search & retrieval). |

---

### The "Modular Intelligence" Advantage

By keeping them separate, you gain three major technical benefits:

1. **Fault Isolation:** If you mess up a SQL query in your Second Brain, your `ai-context-manager` can still function using your local `AGENTS.md`.
2. **Tool Agnostic:** You can swap out your Second Brain (e.g., move from SQLite to Obsidian or a Knowledge Graph) without rewriting your CLI's context-cleaning logic.
3. **Token Efficiency:** The Second Brain serves as a "RAG" (Retrieval-Augmented Generation) source. The `ai-context-manager` only asks the Second Brain for the **top 3 most relevant snippets** rather than dumping the whole database into the AI's window.

---

### How they should talk to each other

Your `ai-context-manager` should treat the Second Brain as just another **Source** in its hierarchy, but with "Search" capability:

* **Step 1:** `ai-context-manager` reads your local `project_AGENTS.md`.
* **Step 2:** It sees a keyword (e.g., "Asus Sabertooth").
* **Step 3:** It sends a "Query" to your `second-brain` tool: `second-brain search "Asus Sabertooth Mark 2 specs"`.
* **Step 4:** It receives the specific details (e.g., "6 SATA ports, 1 used") and **injects** them into the final clean context.

### Recommended Next Step

Since you're building both, I recommend defining a **Simple API or CLI contract** between them. For example, your `second-brain` could have a command like:
`brain query "topic" --limit 5 --format markdown`.

---

[AI Knowledge Management with Claude Code and Obsidian](https://www.youtube.com/watch?v=FKDcQJKg9rU)
This video demonstrates a real-world architecture where a "team" of specialized AI agents manages a second brain (Obsidian), showing exactly how separating storage from active task execution improves impact and reliability.

To make the **ai-context-manager** a truly professional-grade tool, it needs to move beyond simple file merging and into **Active Context Orchestration**.

Based on current trends in "Context Engineering," here are the high-value features you should include to ensure your agents (Claude Code, Agent0, etc.) operate at peak efficiency with minimum token waste.

---

### 1. Dynamic "Just-in-Time" Injection

Instead of loading all your hardware specs and project rules at once, the tool should only inject them when "triggered" by the conversation.

* **Keyword Triggers:** If the user mentions "storage" or "SATA," the manager pulls your Asus Sabertooth SATA configuration from the Second Brain.
* **Task-Based Tailoring:** If the agent is in "Debugging Mode," the manager injects error-handling patterns. If it’s in "Feature Mode," it swaps those for architectural patterns.

### 2. Semantic Pruning & "Context Distillation"

Standard deduplication is good, but **Semantic Pruning** is better.

* **Redundancy Check:** If two files say "Use PEP8" and "Follow Python style guides," the optimizer should condense this into one 3-token instruction: `Style: PEP8`.
* **Distill Tool:** Give the agent a command like `ai-ctx distill`. The agent can call this to summarize the last 20 messages into a 1-paragraph "State Summary," then the manager wipes the middle history to save thousands of tokens.

### 3. Model Context Protocol (MCP) Server

Since you want this to work with the "most popular agentic solutions," you should build an **MCP Server** interface into the CLI.

* **Standardization:** MCP is the new industry standard (pushed by Anthropic) for how agents talk to local data.
* **Plug-and-Play:** Instead of manual copy-pasting, a tool like **Claude Desktop** or **Claude Code** can "connect" to your `ai-context-manager` as a background server and query it directly for the "Cleaned Context."

### 4. Automated "Context Rot" Prevention

As sessions get longer, agents get "confused" by old, irrelevant info (Context Rot).

* **Rolling Buffer:** The manager can automatically "shave" the oldest part of the project context if it detects the token count hitting a certain threshold (e.g., 80% of the model's limit).
* **Placeholder Replacement:** When info is pruned, replace it with a tiny 1-line placeholder: `[Previous hardware logs pruned. Call 'brain search' to retrieve.]`.

---

### 5. Multi-Agent Role Synchronization

If you use multiple agents (one for coding, one for testing), they need a **Shared Identity**.

* **Global AGENTS.md Sync:** Ensure that if the "Architect" agent makes a decision, it is instantly written to the shared context so the "Developer" agent knows about it without you having to repeat yourself.

### Feature Summary Table

| Feature | Benefit | Implementation |
| --- | --- | --- |
| **MCP Support** | Instant compatibility with Claude/IDE agents. | `mcp-python-sdk` |
| **Semantic Pruner** | Massive token savings (~30-50%). | NLP-based string similarity. |
| **Just-in-Time RAG** | Keeps context window focused. | Keyword mapping to Second Brain. |
| **Conflict Resolver** | Prevents agent "hallucination" from mixed rules. | Hierarchical logic (Local > Global). |

---

### Suggested Next Step

I can draft a **"Context Specification" (YAML or JSON)** that defines how your "Skills" and "Roles" should be formatted so the manager can parse them effectively.

**Would you like to see how a "Skill" file should look to be "Prunable" by your tool?**


However, to move from a *concept* to a *project* that an agent like **Claude Code** or **Codex** can build from scratch without getting "lost," you need to provide a **Technical Specification (Spec-Kit)**. Agents perform best when given a modular roadmap rather than a single giant prompt.

Here is how to structure your implementation plan to ensure the agent builds it correctly:

### 1. The "Source of Truth" (The `SPEC.md`)

Before asking the agent to code, ask it to: *"Read our conversation and draft a `SPEC.md` file."* This file should be the permanent reference point. It must include:

* **The Hierarchy Rules:** Explicitly define that `./project/AGENTS.md` overrides `~/.config/global_AGENTS.md`.
* **The Merging Logic:** Specify that duplicate headers are replaced, but lists (like `## Skills`) are merged and de-duplicated.
* **The "Cleaning" Rules:** List exactly what to strip (e.g., Markdown comments, empty lines, redundant "In this project..." preambles).

### 2. Implementation Phases (The "Divide and Conquer" Strategy)

Do not ask the agent to "Build the whole tool." Instead, feed it one phase at a time to maintain high code quality:

* **Phase 1: Discovery & Parser.** * *Task:* Find files in the hierarchy and parse them into a dictionary of "Sections" (headers and content).
* *Verification:* "Show me the dictionary output for a dummy global and local file."


* **Phase 2: The Resolver Engine.**
* *Task:* Implement the logic that merges those dictionaries based on your priority rules.
* *Verification:* Run a test case where a local "Coding Style" replaces a global one.


* **Phase 3: The Optimizer (Pruner).**
* *Task:* Implement the `tiktoken` counter and the text-stripping regex.
* *Verification:* Compare the token count of raw input vs. cleaned output.


* **Phase 4: The Daemon & CLI.**
* *Task:* Wrap it in `Typer` and add the `watchdog` background sync.



### 3. Critical Constraints to Add

To make the agent's work "production-ready," include these technical requirements in your initial prompt:

* **Type Safety:** "Use Python 3.10+ type hints and Pydantic models for the context data structures."
* **Idempotency:** "The background daemon must ensure that the output file is only updated if the *content* actually changes, to avoid triggering infinite loops in other file-watchers."
* **Error Handling:** "If a Markdown file is malformed, log a warning to `stderr` but continue merging other files."

### 4. The "Second Brain" Interface

Since you decided to keep this separate, define the **Interface Contract** now.

> **Requirement:** "The tool must support a `--search-brain` flag that calls an external command (`sb-query`) and appends the result to a special `## External Knowledge` section."
