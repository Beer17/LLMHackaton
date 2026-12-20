"""Tests de los scripts auxiliares."""

import sys
from types import ModuleType, SimpleNamespace

import pytest

import scripts.pull_the_plug_test as pull_test
import scripts.run_night_shift as night_shift
import scripts.supabase_connect as supabase_connect
from agents.common import read_json


# ============================================================
# run_night_shift.py
# ============================================================
def test_run_night_shift_dry_run(project_paths):
    code = night_shift.run_night_shift("run-1", 1, dry_run=True)
    assert code == 0
    checkpoint = read_json(project_paths.checkpoint)
    assert checkpoint["run_id"] == "run-1"
    assert checkpoint["completed_steps"] == [
        "triage",
        "patch_worker",
        "verifier",
        "reporter",
    ]
    assert checkpoint["total_hours_planned"] == 1
    assert "=== FIN CORRIDA DESATENDIDA ===" in project_paths.log.read_text(
        encoding="utf-8"
    )


def test_run_night_shift_failure(project_paths, monkeypatch):
    monkeypatch.setattr(
        night_shift, "run_steps", lambda *args, **kwargs: (0, 1)
    )
    assert night_shift.run_night_shift("run-1", 1, dry_run=True) == 1
    assert "Pasos fallidos: 1" in project_paths.log.read_text(encoding="utf-8")


def test_run_night_shift_main(monkeypatch):
    captured = {}

    def fake_run(run_id, hours, dry_run):
        captured.update(run_id=run_id, hours=hours, dry_run=dry_run)
        return 0

    monkeypatch.setattr(night_shift, "run_night_shift", fake_run)
    assert night_shift.main(["--run-id", "run-x", "--hours", "2", "--dry-run"]) == 0
    assert captured == {"run_id": "run-x", "hours": 2, "dry_run": True}


# ============================================================
# pull_the_plug_test.py
# ============================================================
def test_pull_the_plug_success(project_paths):
    assert pull_test.run_test("run-1") is True
    checkpoint = read_json(project_paths.checkpoint)
    assert checkpoint["completed_steps"] == pull_test.STEPS_SEQUENCE
    assert "COMPLETADO EXITOSAMENTE" in project_paths.log.read_text(
        encoding="utf-8"
    )


def test_pull_the_plug_invalid_checkpoint(project_paths, monkeypatch):
    monkeypatch.setattr(
        pull_test, "load_checkpoint", lambda: {"completed_steps": []}
    )
    assert pull_test.run_test("run-1") is False
    assert "Checkpoint inválido" in project_paths.log.read_text(encoding="utf-8")


def test_pull_the_plug_verifier_already_completed(project_paths, monkeypatch):
    monkeypatch.setattr(
        pull_test,
        "load_checkpoint",
        lambda: {"completed_steps": ["triage", "patch_worker", "verifier"]},
    )
    assert pull_test.run_test("run-1") is False


def test_pull_the_plug_missing_final_step(project_paths, monkeypatch):
    states = iter(
        [
            {"completed_steps": ["triage", "patch_worker"]},
            {"completed_steps": ["triage"]},
        ]
    )
    monkeypatch.setattr(pull_test, "load_checkpoint", lambda: next(states))
    assert pull_test.run_test("run-1") is False
    assert "FALTANTE" in project_paths.log.read_text(encoding="utf-8")


@pytest.mark.parametrize(("result", "expected"), [(True, 0), (False, 1)])
def test_pull_the_plug_main(monkeypatch, result, expected):
    monkeypatch.setattr(pull_test, "run_test", lambda run_id: result)
    assert pull_test.main(["--run-id", "run-x"]) == expected


# ============================================================
# supabase_connect.py
# ============================================================
def test_supabase_missing_credentials(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    with pytest.raises(SystemExit):
        supabase_connect.get_supabase_client()


def test_supabase_client_created(monkeypatch):
    class FakeClient:
        pass

    fake_module = ModuleType("supabase")
    fake_module.Client = FakeClient
    fake_module.create_client = lambda url, key: FakeClient()
    monkeypatch.setitem(sys.modules, "supabase", fake_module)
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon-key")
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    assert isinstance(
        supabase_connect.get_supabase_client(), FakeClient
    )


def test_supabase_client_import_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "supabase", None)
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon-key")
    with pytest.raises(SystemExit):
        supabase_connect.get_supabase_client()


def _fake_client(result=None, error=None):
    class FakeQuery:
        def select(self, *_args):
            return self

        def limit(self, *_args):
            return self

        def execute(self):
            if error is not None:
                raise error
            return result

    class FakeClient:
        def table(self, _name):
            return FakeQuery()

    return FakeClient()


def test_supabase_connection_success(monkeypatch):
    monkeypatch.setattr(
        supabase_connect,
        "get_supabase_client",
        lambda: _fake_client(result=SimpleNamespace(data=[{"id": 1}])),
    )
    assert supabase_connect.test_connection() is True


def test_supabase_connection_failure(monkeypatch):
    monkeypatch.setattr(
        supabase_connect,
        "get_supabase_client",
        lambda: _fake_client(error=OSError("sin conexión")),
    )
    assert supabase_connect.test_connection() is False


@pytest.mark.parametrize(("result", "expected"), [(True, 0), (False, 1)])
def test_supabase_main(monkeypatch, result, expected):
    monkeypatch.setattr(
        supabase_connect, "test_connection", lambda: result
    )
    assert supabase_connect.main() == expected
