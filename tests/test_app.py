"""Tests de app.py (API Flask)."""

import json
import os
import queue

import pytest

import app as web_app


@pytest.fixture(autouse=True)
def _reset_app_state():
    web_app.app.config["TESTING"] = True
    web_app.app.config["WTF_CSRF_ENABLED"] = False
    web_app.is_running = False
    while not web_app.log_queue.empty():
        try:
            web_app.log_queue.get_nowait()
        except queue.Empty:
            break
    yield
    web_app.is_running = False


@pytest.fixture()
def client():
    web_app.app.config["TESTING"] = True
    return web_app.app.test_client()


def test_index(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"NightShift" in response.data


def test_status(client, project_paths):
    project_paths.checkpoint.write_text(
        json.dumps(
            {
                "run_id": "run-1",
                "completed_steps": ["triage"],
                "pending_steps": ["reporter"],
                "retry_count": 2,
            }
        ),
        encoding="utf-8",
    )
    response = client.get("/api/status")
    data = response.get_json()
    assert data["run_id"] == "run-1"
    assert data["completed_steps"] == ["triage"]
    assert data["retry_count"] == 2
    assert data["is_running"] is False


def test_status_non_dict_checkpoint(client, project_paths):
    project_paths.checkpoint.write_text("[]", encoding="utf-8")
    data = client.get("/api/status").get_json()
    assert data["run_id"] == ""


def test_logs(client, project_paths):
    project_paths.log.write_text("linea de log", encoding="utf-8")
    assert client.get("/api/logs").get_json()["logs"] == "linea de log"


def test_report_latest(client, project_paths):
    old_report = project_paths.runs_dir / "morning-report-2026-01-01.md"
    new_report = project_paths.runs_dir / "morning-report-2026-01-02.md"
    old_report.write_text("viejo", encoding="utf-8")
    new_report.write_text("nuevo", encoding="utf-8")
    os.utime(old_report, (1, 1))
    os.utime(new_report, (2, 2))
    assert client.get("/api/report").get_json()["report"] == "nuevo"


def test_report_empty(client, project_paths):
    assert client.get("/api/report").get_json()["report"] == ""


def test_report_missing_dir(client, monkeypatch, tmp_path):
    monkeypatch.setattr(web_app, "REPORT_DIR", tmp_path / "missing")
    assert client.get("/api/report").get_json()["report"] == ""


def test_tasks_crud(client, project_paths):
    payload = {
        "id": "task-001",
        "type": "seo",
        "title": "Revisar meta tags",
        "description": "desc",
        "target_files": ["index.html"],
        "severity": "high",
    }
    response = client.post("/api/tasks", json=payload)
    assert response.status_code == 200
    task = response.get_json()["task"]
    assert task["id"] == "task-001"
    assert task["type"] == "seo"

    tasks = client.get("/api/tasks").get_json()["tasks"]
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Revisar meta tags"

    checkpoint = json.loads(project_paths.checkpoint.read_text(encoding="utf-8"))
    assert "custom_task-001" in checkpoint["pending_steps"]

    response = client.delete("/api/tasks/task-001")
    assert response.get_json()["status"] == "deleted"
    assert client.get("/api/tasks").get_json()["tasks"] == []


def test_add_task_invalid_id(client):
    assert client.post("/api/tasks", json={"id": "bad id!"}).status_code == 400


def test_add_task_defaults_and_normalizes(client):
    response = client.post("/api/tasks", json={})
    task = response.get_json()["task"]
    assert task["id"].startswith("task-")
    assert task["type"] == "security"
    assert task["severity"] == "medium"
    assert task["target_files"] == []

    response = client.post(
        "/api/tasks",
        json={"id": "task-2", "type": "otro", "severity": "extremo"},
    )
    task = response.get_json()["task"]
    assert task["type"] == "security"
    assert task["severity"] == "medium"


def test_add_task_non_dict_body(client):
    response = client.post("/api/tasks", json=[])
    assert response.status_code == 200


def test_delete_task_invalid_id(client):
    assert client.delete("/api/tasks/bad%20id").status_code == 400


def test_tasks_non_list_file(client, project_paths):
    project_paths.custom_tasks.write_text("{}", encoding="utf-8")
    assert client.get("/api/tasks").get_json()["tasks"] == []


def test_list_integrations(client, project_paths):
    integrations = client.get("/api/integrations").get_json()["integrations"]
    assert len(integrations) == len(web_app.INTEGRATION_TEMPLATES)
    assert integrations["github"]["configured"] is False


def test_save_integration_filters_fields(client, project_paths):
    response = client.post(
        "/api/integrations/github",
        json={
            "GITHUB_TOKEN": "token-de-prueba",
            "GITHUB_REPOSITORY": "Beer17/LLMHackaton",
            "campo-desconocido": "ignorado",
        },
    )
    assert response.status_code == 200
    saved = json.loads(project_paths.integrations.read_text(encoding="utf-8"))
    assert set(saved["github"]) == {"GITHUB_TOKEN", "GITHUB_REPOSITORY"}
    assert "campo-desconocido" not in saved["github"]
    assert oct(os.stat(project_paths.integrations).st_mode & 0o777) == "0o600"
    assert client.get("/api/integrations").get_json()["integrations"]["github"][
        "configured"
    ]


def test_save_integration_chmod_error(client, project_paths, monkeypatch):
    def raise_oserror(*args, **kwargs):
        raise OSError("sin permisos")

    monkeypatch.setattr(web_app.os, "chmod", raise_oserror)
    response = client.post(
        "/api/integrations/github", json={"GITHUB_TOKEN": "token"}
    )
    assert response.status_code == 200


def test_save_integration_invalid(client):
    assert (
        client.post("/api/integrations/desconocida", json={}).status_code == 400
    )


def test_save_integration_non_dict_body(client, project_paths):
    response = client.post("/api/integrations/github", json=[])
    assert response.status_code == 200


def test_test_integration_invalid(client):
    assert client.post("/api/integrations/desconocida/test").status_code == 400


def test_test_integration_not_configured(client, project_paths):
    assert client.post("/api/integrations/github/test").status_code == 400


@pytest.mark.parametrize("integration_id", list(web_app.INTEGRATION_TEMPLATES))
def test_test_integration_configured(client, integration_id):
    template = web_app.INTEGRATION_TEMPLATES[integration_id]
    payload = {field: "valor" for field in template["fields"]}
    assert (
        client.post(f"/api/integrations/{integration_id}", json=payload).status_code
        == 200
    )
    response = client.post(f"/api/integrations/{integration_id}/test")
    assert response.status_code == 200
    assert response.get_json()["status"] == "success"


def test_test_integration_default_message(monkeypatch):
    monkeypatch.setitem(
        web_app.INTEGRATION_TEMPLATES,
        "custom",
        {"name": "Custom", "fields": ["CUSTOM_KEY"], "description": "custom"},
    )
    assert web_app._integration_result("custom", {"CUSTOM_KEY": "x"}) == (
        "✅ Conexión exitosa"
    )


def test_run_invalid_run_id(client):
    assert client.post("/api/run", json={"run_id": "bad id!"}).status_code == 400


def test_run_conflict(client):
    web_app.is_running = True
    response = client.post("/api/run", json={"run_id": "ns-2026-01-01-01"})
    assert response.status_code == 409


def test_run_starts_thread(client, monkeypatch):
    started = []

    class FakeThread:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def start(self):
            started.append(self.kwargs)

    monkeypatch.setattr(web_app.threading, "Thread", FakeThread)
    web_app.log_queue.put("entrada vieja\n")
    response = client.post("/api/run", json={"run_id": "ns-2026-01-01-01"})
    assert response.status_code == 200
    assert response.get_json()["status"] == "started"
    assert len(started) == 1
    assert web_app.log_queue.empty()


def test_run_thread_start_error(client, monkeypatch):
    class BrokenThread:
        def __init__(self, **kwargs):
            pass

        def start(self):
            raise RuntimeError("no se pudo iniciar")

    monkeypatch.setattr(web_app.threading, "Thread", BrokenThread)
    response = client.post("/api/run", json={"run_id": "ns-2026-01-01-01"})
    assert response.status_code == 500
    assert web_app.is_running is False


class _FakeProcess:
    def __init__(self, returncode=0, stdout_lines=("linea\n",)):
        self.stdout = iter(stdout_lines)
        self.returncode = returncode

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def wait(self):
        return self.returncode


def test_run_orchestrator_success(monkeypatch):
    monkeypatch.setattr(
        web_app.subprocess,
        "Popen",
        lambda *args, **kwargs: _FakeProcess(returncode=0),
    )
    output = queue.Queue()
    web_app.run_orchestrator("run-1", output)
    lines = []
    while not output.empty():
        lines.append(output.get_nowait())
    joined = "".join(lines)
    assert "Corrida completada exitosamente" in joined
    assert lines[-1] == "__STREAM_END__"
    assert web_app.is_running is False


def test_run_orchestrator_failure(monkeypatch):
    monkeypatch.setattr(
        web_app.subprocess,
        "Popen",
        lambda *args, **kwargs: _FakeProcess(returncode=2, stdout_lines=()),
    )
    output = queue.Queue()
    web_app.run_orchestrator("run-1", output)
    joined = "".join(
        output.get_nowait() for _ in range(output.qsize())
    )
    assert "código 2" in joined


def test_run_orchestrator_oserror(monkeypatch):
    def raise_oserror(*args, **kwargs):
        raise OSError("no existe")

    monkeypatch.setattr(web_app.subprocess, "Popen", raise_oserror)
    output = queue.Queue()
    web_app.run_orchestrator("run-1", output)
    joined = "".join(
        output.get_nowait() for _ in range(output.qsize())
    )
    assert "Error ejecutando orchestrator" in joined


def test_stream_heartbeat_and_end(monkeypatch):
    class FakeQueue:
        def __init__(self):
            self.responses = [queue.Empty, "linea de log\n", "__STREAM_END__"]

        def get(self, timeout):
            response = self.responses.pop(0)
            if response is queue.Empty:
                raise queue.Empty
            return response

    fake_queue = FakeQueue()
    monkeypatch.setattr(web_app, "log_queue", fake_queue)
    web_app.app.config["TESTING"] = True
    client = web_app.app.test_client()
    response = client.get("/api/stream")
    assert b"heartbeat" in response.data
    assert b"linea de log" in response.data
    assert b'"type": "end"' in response.data


def test_mutating_api_requires_csrf_token(client):
    web_app.app.config["WTF_CSRF_ENABLED"] = True
    test_client = web_app.app.test_client()

    rejected = test_client.post("/api/tasks", json={"title": "Sin CSRF"})
    assert rejected.status_code == 400

    get_response = test_client.get("/")
    csrf_token = get_response.get_data(as_text=True).split('name="csrf-token" content="', 1)[1].split('"', 1)[0]
    assert csrf_token

    accepted = test_client.post(
        "/api/tasks",
        json={"title": "Con CSRF"},
        headers={"X-CSRFToken": csrf_token},
    )
    assert accepted.status_code == 200
