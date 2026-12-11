from typer.testing import CliRunner

from daily_cli.cli import app


def test_init_add_task_and_show(tmp_path):
    cfg = tmp_path / "config.toml"
    runner = CliRunner()
    assert runner.invoke(app, ["init", "--path", str(cfg)]).exit_code == 0
    # Keep only offline providers for the test
    tasks_file = tmp_path / "tasks.json"
    cfg.write_text(f'order=["tasks"]\n[providers.tasks]\nfile="{tasks_file}"\n')
    res = runner.invoke(app, ["task", "add", "Push daily-cli", "--config", str(cfg)])
    assert res.exit_code == 0, res.output
    res = runner.invoke(app, ["--config", str(cfg)])
    assert res.exit_code == 0, res.output
    assert "Push daily-cli" in res.output
    res = runner.invoke(app, ["task", "done", "1", "--config", str(cfg)])
    assert "✓" in res.output
