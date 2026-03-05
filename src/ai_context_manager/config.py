from __future__ import annotations

import tomllib
from pathlib import Path

from .models import AppConfig


DEFAULT_OUTPUT = "ACTIVE_CONTEXT.md"
DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_MAX_TOKENS = 2000


def _find_pyproject(start: Path) -> Path | None:
    current = start.resolve()
    for parent in [current, *current.parents]:
        candidate = parent / "pyproject.toml"
        if candidate.is_file():
            return candidate
    return None


def load_pyproject_config(cwd: Path) -> dict[str, object]:
    pyproject = _find_pyproject(cwd)
    if pyproject is None:
        return {}

    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    tool = data.get("tool", {})
    if not isinstance(tool, dict):
        return {}

    raw = tool.get("ai-context-manager", {})
    return raw if isinstance(raw, dict) else {}


def build_config(
    cwd: Path,
    output: Path | None,
    model: str | None,
    max_tokens: int | None,
    verbose: bool,
    no_color: bool,
) -> AppConfig:
    cwd = cwd.resolve()
    loaded = load_pyproject_config(cwd)

    default_output = str(loaded.get("output", DEFAULT_OUTPUT))
    default_model = str(loaded.get("model", DEFAULT_MODEL))
    raw_max = loaded.get("max_tokens", DEFAULT_MAX_TOKENS)

    try:
        default_max = int(raw_max)
    except (TypeError, ValueError):
        default_max = DEFAULT_MAX_TOKENS

    final_output = output if output is not None else Path(default_output)
    if not final_output.is_absolute():
        final_output = (cwd / final_output).resolve()

    final_model = model if model else default_model
    final_max = max_tokens if max_tokens is not None else default_max

    return AppConfig(
        cwd=cwd,
        output=final_output,
        model=final_model,
        max_tokens=final_max,
        verbose=verbose,
        no_color=no_color,
    )
