"""Tests de agents/runtime.py."""

import subprocess
from types import SimpleNamespace

from agents import runtime
from agents.common import read_json


def _config(paths, tmp_path, **overrides):
    defaults = {
        "run_id": "run-test",
        "log_path": paths.log,
        "checkpoint_path": paths.checkpoint,
        "agents_dir": paths.agents_dir,
        "max_retries": 2,
    }
    defaults.update(overrides)
    return runtime.RunConfig(**defaults)


def test_log_message_writes_and_prints(tmp_path, capsys):
    log_path = tmp_path / "runs" / "night-shift.log"
    runtime.log_message(log_path, "run-1", "hola")
    assert "hola" in log_path.read_text(encoding="utf-8")
    assert "hola" in capsys.readouterr().out


def test_load_save_and_reset_state(project_paths):
    checkpoint = runtime.load_state(
        project_paths.checkpoint, "run-1", ["triage", "reporter"]
    )
    assert checkpoint["run_id"] == "run-1"
    assert checkpoint["pending_steps"] == ["triage", "reporter"]

    checkpoint["completed_steps"].append("triage")
    runtime.save_state(checkpoint, project_paths.checkpoint)
    assert read_json(project_paths.checkpoint)["completed_steps"] == ["triage"]

    reset = runtime.reset_state(
        "run-2", ["triage", "reporter"], project_paths.checkpoint
    )
    assert reset["run_id"] == "run-2"
    assert reset["completed_steps"] == []


def test_run_agent_script_missing(project_paths):
    config = _config(project_paths, project_paths.root)
    assert runtime.run_agent_script("missing.py", "triage", config) is False
    assert "no encontrado" in project_paths.log.read_text(encoding="utf-8")


def test_run_agent_script_success(project_paths, monkeypatch):
    (project_paths.agents_dir / "triage.py").write_text("", encoding="utf-8")
    config = _config(project_paths, project_paths.root)
    monkeypatch.setattr(
        runtime.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stdout="linea uno\nlinea dos\n", stderr=""
        ),
    )
    assert runtime.run_agent_script("triage.py", "triage", config) is True
    log = project_paths.log.read_text(encoding="utf-8")
    assert "completado" in log
    assert "linea uno" in log


def test_run_agent_script_success_without_stdout(project_paths, monkeypatch):
    (project_paths.agents_dir / "triage.py").write_text("", encoding="utf-8")
    config = _config(project_paths, project_paths.root)
    monkeypatch.setattr(
        runtime.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stdout="", stderr=""
        ),
    )
    assert runtime.run_agent_script("triage.py", "triage", config) is True


def test_run_agent_script_retries_and_fails(project_paths, monkeypatch):
    (project_paths.agents_dir / "triage.py").write_text("", encoding="utf-8")
    config = _config(project_paths, project_paths.root, max_retries=2)
    monkeypatch.setattr(
        runtime.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=1, stdout="", stderr="fallo"
        ),
    )
    monkeypatch.setattr(runtime.time, "sleep", lambda _seconds: None)
    assert runtime.run_agent_script("triage.py", "triage", config) is False
    log = project_paths.log.read_text(encoding="utf-8")
    assert "falló tras 2 intentos" in log


def test_run_agent_script_timeout(project_paths, monkeypatch):
    (project_paths.agents_dir / "triage.py").write_text("", encoding="utf-8")
    config = _config(project_paths, project_paths.root, max_retries=1)

    def raise_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="triage.py", timeout=1)

    monkeypatch.setattr(runtime.subprocess, "run", raise_timeout)
    assert runtime.run_agent_script("triage.py", "triage", config) is False
    assert "timeout" in project_paths.log.read_text(encoding="utf-8")


def test_run_agent_script_oserror(project_paths, monkeypatch):
    (project_paths.agents_dir / "triage.py").write_text("", encoding="utf-8")
    config = _config(project_paths, project_paths.root, max_retries=1)

    def raise_oserror(*args, **kwargs):
        raise OSError("sin permiso")

    monkeypatch.setattr(runtime.subprocess, "run", raise_oserror)
    assert runtime.run_agent_script("triage.py", "triage", config) is False
    assert "error inesperado" in project_paths.log.read_text(encoding="utf-8")


def test_run_steps_dry_run_and_skip(project_paths):
    steps = [
        {"script": "triage.py", "step": "triage"},
        {"script": "reporter.py", "step": "reporter"},
    ]
    checkpoint = runtime.load_state(
        project_paths.checkpoint, "run-1", ["triage", "reporter"]
    )
    config = _config(project_paths, project_paths.root, dry_run=True)
    success, fail = runtime.run_steps(steps, checkpoint, config)
    assert (success, fail) == (2, 0)
    assert checkpoint["completed_steps"] == ["triage", "reporter"]
    assert checkpoint["pending_steps"] == []


def test_run_steps_skips_completed(project_paths):
    steps = [
        {"script": "triage.py", "step": "triage"},
        {"script": "reporter.py", "step": "reporter"},
    ]
    checkpoint = runtime.load_state(
        project_paths.checkpoint, "run-1", ["triage", "reporter"]
    )
    checkpoint["completed_steps"] = ["triage"]
    checkpoint["pending_steps"] = ["reporter"]
    config = _config(project_paths, project_paths.root, dry_run=True)
    success, fail = runtime.run_steps(steps, checkpoint, config)
    assert (success, fail) == (1, 0)
    assert checkpoint["completed_steps"] == ["triage", "reporter"]


def test_run_steps_failure_breaks(project_paths, monkeypatch):
    steps = [
        {"script": "triage.py", "step": "triage"},
        {"script": "reporter.py", "step": "reporter"},
    ]
    checkpoint = runtime.load_state(
        project_paths.checkpoint, "run-1", ["triage", "reporter"]
    )
    config = _config(project_paths, project_paths.root)
    monkeypatch.setattr(runtime, "run_agent_script", lambda *args: False)
    success, fail = runtime.run_steps(steps, checkpoint, config)
    assert (success, fail) == (0, 1)
    assert checkpoint["retry_count"] == 1
    assert "Deteniendo corrida" in project_paths.log.read_text(encoding="utf-8")


def test_run_steps_waits_between_steps(project_paths, monkeypatch):
    steps = [
        {"script": "triage.py", "step": "triage"},
        {"script": "reporter.py", "step": "reporter"},
    ]
    checkpoint = runtime.load_state(
        project_paths.checkpoint, "run-1", ["triage", "reporter"]
    )
    config = _config(
        project_paths,
        project_paths.root,
        wait_seconds=lambda _step: 7,
    )
    sleeps = []
    monkeypatch.setattr(runtime, "run_agent_script", lambda *args: True)
    monkeypatch.setattr(runtime.time, "sleep", sleeps.append)
    success, fail = runtime.run_steps(steps, checkpoint, config)
    assert (success, fail) == (2, 0)
    assert sleeps == [7]


def test_wait_for_min_hours_stops_immediately(project_paths):
    config = _config(project_paths, project_paths.root)
    runtime.wait_for_min_hours(0, 6, config, should_stop=lambda: True)
    assert not project_paths.log.exists()


def test_wait_for_min_hours_emits_heartbeat(project_paths, monkeypatch):
    config = _config(project_paths, project_paths.root)
    clock = iter([0.0, 0.0, 10.0, 3600.0])
    monkeypatch.setattr(runtime.time, "time", lambda: next(clock))
    monkeypatch.setattr(runtime.time, "sleep", lambda _seconds: None)
    runtime.wait_for_min_hours(0, 1, config)
    log = project_paths.log.read_text(encoding="utf-8")
    assert "[HEARTBEAT]" in log
