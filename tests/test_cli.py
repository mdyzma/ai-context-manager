from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from ai_context_manager.cli import app


runner = CliRunner()


def test_inspect_command_runs(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    (repo / "AGENTS.md").write_text("## Rules\n- Use pytest\n", encoding="utf-8")

    result = runner.invoke(app, ["inspect", "--cwd", str(repo)])
    assert result.exit_code == 0
    assert "Discovered Sources" in result.output


def test_build_writes_output(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    (repo / "AGENTS.md").write_text("## Rules\n- Use pytest\n", encoding="utf-8")

    output = repo / "ACTIVE_CONTEXT.md"
    result = runner.invoke(app, ["build", "--cwd", str(repo), "--output", str(output)])
    assert result.exit_code == 0
    assert output.exists()


def test_stats_does_not_write_when_output_missing(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    (repo / "AGENTS.md").write_text("## Rules\n- Use pytest\n", encoding="utf-8")

    result = runner.invoke(app, ["stats", "--cwd", str(repo)])
    assert result.exit_code == 0
    assert "Optimization Metrics" in result.output


def test_watch_calls_watcher(monkeypatch, tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".git").mkdir()
    (repo / "AGENTS.md").write_text("## Rules\n- Use pytest\n", encoding="utf-8")

    called = {"watch": False}

    def fake_watch(paths, callback, console):
        called["watch"] = True

    monkeypatch.setattr("ai_context_manager.cli.watch_paths", fake_watch)

    result = runner.invoke(app, ["watch", "--cwd", str(repo)])
    assert result.exit_code == 0
    assert called["watch"] is True
