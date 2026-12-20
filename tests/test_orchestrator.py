"""Tests de orchestrator.py."""

import json
import re
import threading

import pytest

import orchestrator
from agents.common import read_json


@pytest.fixture(autouse=True)
def _reset_shutdown_flag():
    orchestrator.shutdown_requested = False
    yield
    orchestrator.shutdown_requested = False


def test_log_writes_to_log_path(project_paths):
    orchestrator.log("mensaje", "run-1")
    assert "mensaje" in project_paths.log.read_text(encoding="utf-8")


def test_load_checkpoint_default_and_existing(project_paths):
    checkpoint = orchestrator.load_checkpoint()
    assert checkpoint["run_id"] == ""
    assert checkpoint["pending_steps"] == orchestrator.STEP_NAMES

    project_paths.checkpoint.write_text(
        json.dumps({"run_id": "run-1", "completed_steps": []}), encoding="utf-8"
    )
    assert orchestrator.load_checkpoint()["run_id"] == "run-1"


def test_save_and_reset_checkpoint(project_paths):
    orchestrator.save_checkpoint({"run_id": "run-1", "completed_steps": []})
    assert read_json(project_paths.checkpoint)["run_id"] == "run-1"

    checkpoint = orchestrator.reset_for_new_run("run-2")
    assert checkpoint["run_id"] == "run-2"
    assert checkpoint["completed_steps"] == []
    assert len(checkpoint["pending_steps"]) == 4


def test_run_agent_delegates_to_runtime(project_paths, monkeypatch):
    captured = {}

    def fake_run_agent_script(script_name, step_name, config):
        captured["script"] = script_name
        captured["step"] = step_name
        captured["config"] = config
        return True

    monkeypatch.setattr(orchestrator, "run_agent_script", fake_run_agent_script)
    assert orchestrator.run_agent("triage.py", "triage", "run-1", max_retries=2)
    assert captured["script"] == "triage.py"
    assert captured["step"] == "triage"
    assert captured["config"].run_id == "run-1"
    assert captured["config"].max_retries == 2


def test_wait_for_min_hours_delegates(project_paths, monkeypatch):
    captured = {}

    def fake_wait(start_time, min_hours, config, should_stop):
        captured["start"] = start_time
        captured["hours"] = min_hours
        captured["config"] = config
        captured["should_stop"] = should_stop

    monkeypatch.setattr(
        orchestrator, "runtime_wait_for_min_hours", fake_wait
    )
    orchestrator.wait_for_min_hours(1.0, 6, "run-1", should_stop=lambda: False)
    assert captured["start"] == 1.0
    assert captured["hours"] == 6
    assert captured["config"].run_id == "run-1"
    assert callable(captured["should_stop"])


def test_handle_signal_saves_checkpoint(project_paths):
    orchestrator.save_checkpoint(
        {
            "run_id": "run-1",
            "completed_steps": ["triage"],
            "pending_steps": ["patch_worker", "verifier", "reporter"],
        }
    )
    with pytest.raises(SystemExit):
        orchestrator.handle_signal(15, None)

    assert orchestrator.shutdown_requested is True
    checkpoint = read_json(project_paths.checkpoint)
    assert checkpoint["shutdown_requested"] is True
    assert checkpoint["completed_steps"] == ["triage"]
    assert checkpoint["pending_steps"] == ["patch_worker", "verifier", "reporter"]


def test_install_signal_handlers(monkeypatch):
    calls = []
    monkeypatch.setattr(
        orchestrator.signal, "signal", lambda sig, handler: calls.append(sig)
    )
    orchestrator.install_signal_handlers()
    assert calls == [orchestrator.signal.SIGTERM, orchestrator.signal.SIGINT]


def test_run_pull_the_plug_test(project_paths):
    orchestrator.run_pull_the_plug_test("run-1")
    checkpoint = read_json(project_paths.checkpoint)
    assert checkpoint["completed_steps"] == ["triage", "patch_worker"]
    assert checkpoint["pending_steps"] == ["verifier", "reporter"]
    assert "PULL-THE-PLUG TEST COMPLETADO" in project_paths.log.read_text(
        encoding="utf-8"
    )


def test_main_dry_run(project_paths, monkeypatch):
    monkeypatch.setattr(orchestrator, "install_signal_handlers", lambda: None)
    orchestrator.main(["--run-id", "run-1", "--dry-run", "--min-hours", "0"])

    checkpoint = read_json(project_paths.checkpoint)
    assert checkpoint["run_id"] == "run-1"
    assert checkpoint["completed_steps"] == orchestrator.STEP_NAMES
    log = project_paths.log.read_text(encoding="utf-8")
    assert "=== FIN CORRIDA ===" in log
    assert "Pasos completados: 4" in log


def test_main_skips_completed_steps(project_paths, monkeypatch):
    orchestrator.save_checkpoint(
        {
            "run_id": "run-1",
            "completed_steps": ["triage"],
            "pending_steps": ["patch_worker", "verifier", "reporter"],
        }
    )
    monkeypatch.setattr(orchestrator, "install_signal_handlers", lambda: None)
    orchestrator.main(["--run-id", "run-1", "--dry-run", "--min-hours", "0"])

    checkpoint = read_json(project_paths.checkpoint)
    assert checkpoint["completed_steps"].count("triage") == 1
    assert checkpoint["completed_steps"] == orchestrator.STEP_NAMES


def test_main_resets_checkpoint_for_new_run(project_paths, monkeypatch):
    orchestrator.save_checkpoint(
        {"run_id": "old-run", "completed_steps": ["triage"]}
    )
    monkeypatch.setattr(orchestrator, "install_signal_handlers", lambda: None)
    orchestrator.main(["--run-id", "new-run", "--dry-run", "--min-hours", "0"])

    checkpoint = read_json(project_paths.checkpoint)
    assert checkpoint["run_id"] == "new-run"
    assert checkpoint["completed_steps"] == orchestrator.STEP_NAMES


def test_main_pull_the_plug_flag(project_paths, monkeypatch):
    monkeypatch.setattr(orchestrator, "install_signal_handlers", lambda: None)
    orchestrator.main(["--run-id", "run-1", "--pull-the-plug-test"])
    assert "PULL-THE-PLUG TEST COMPLETADO" in project_paths.log.read_text(
        encoding="utf-8"
    )


def test_main_unattended(project_paths, monkeypatch):
    monkeypatch.setattr(orchestrator, "install_signal_handlers", lambda: None)
    orchestrator.main(
        [
            "--run-id",
            "run-1",
            "--dry-run",
            "--unattended",
            "--min-hours",
            "0",
        ]
    )
    assert "modo vigilancia" in project_paths.log.read_text(encoding="utf-8")


def test_main_failure_exits_with_error(project_paths, monkeypatch):
    monkeypatch.setattr(orchestrator, "install_signal_handlers", lambda: None)
    monkeypatch.setattr(
        orchestrator, "run_steps", lambda *args, **kwargs: (0, 1)
    )
    with pytest.raises(SystemExit) as excinfo:
        orchestrator.main(["--run-id", "run-1", "--dry-run", "--min-hours", "0"])
    assert excinfo.value.code == 1
    assert "Pasos fallidos: 1" in project_paths.log.read_text(encoding="utf-8")


def test_main_generates_default_run_id(project_paths, monkeypatch):
    monkeypatch.setattr(orchestrator, "install_signal_handlers", lambda: None)
    orchestrator.main(["--dry-run", "--min-hours", "0"])
    checkpoint = read_json(project_paths.checkpoint)
    assert re.fullmatch(r"ns-\d{4}-\d{2}-\d{2}-01", checkpoint["run_id"])


def test_install_signal_handlers_in_thread(monkeypatch):
    calls = []
    monkeypatch.setattr(
        orchestrator.signal, "signal", lambda sig, handler: calls.append(sig)
    )
    worker = threading.Thread(target=orchestrator.install_signal_handlers)
    worker.start()
    worker.join()
    assert calls == []
