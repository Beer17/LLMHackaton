"""Tests de los cuatro agentes de NightShift-SecOps Guard."""

import json

from agents import patch_worker, reporter, triage, verifier
from agents.common import read_json


# ============================================================
# Triage
# ============================================================
def test_triage_default_checkpoint(project_paths):
    checkpoint = triage.load_checkpoint()
    assert checkpoint["run_id"].startswith("ns-")
    assert checkpoint["pending_steps"] == triage.STEP_NAMES


def test_triage_scan_security_targets():
    tasks = triage.scan_security_targets()
    assert tasks and tasks[0]["task_id"] == "cve-example-001"


def test_triage_audit_seo_targets():
    tasks = triage.audit_seo_targets()
    assert tasks and tasks[0]["task_id"] == "seo-meta-001"


def test_triage_generate_task_spec():
    task = {
        "task_id": "test-001",
        "tipo": "vulnerability_patch",
        "severidad": "high",
        "target_files": ["src/auth/utils.py"],
        "constraints": {"max_lines_changed": 40},
    }
    spec = triage.generate_task_spec(task, "run-001")
    assert spec["task_id"] == "test-001"
    assert spec["type"] == "vulnerability_patch"
    assert spec["run_id"] == "run-001"


def test_triage_main_security(project_paths, monkeypatch, capsys):
    monkeypatch.setattr(
        triage,
        "scan_security_targets",
        lambda: [
            {
                "task_id": "cve-001",
                "tipo": "vulnerability_patch",
                "severidad": "high",
                "target_files": ["src/auth/utils.py"],
                "constraints": {"max_lines_changed": 40},
            }
        ],
    )
    monkeypatch.setattr(triage, "audit_seo_targets", lambda: [])
    triage.main()

    spec = read_json(project_paths.task_spec)
    assert spec["task_id"] == "cve-001"
    checkpoint = read_json(project_paths.checkpoint)
    assert "triage" in checkpoint["completed_steps"]
    assert checkpoint["active_task_id"] == "cve-001"
    assert "Tarea de seguridad generada" in capsys.readouterr().out


def test_triage_main_seo(project_paths, monkeypatch):
    monkeypatch.setattr(triage, "scan_security_targets", lambda: [])
    monkeypatch.setattr(
        triage,
        "audit_seo_targets",
        lambda: [
            {
                "task_id": "seo-001",
                "tipo": "seo_fix",
                "target_files": ["index.html"],
                "constraints": {"max_files": 10},
            }
        ],
    )
    triage.main()
    spec = read_json(project_paths.task_spec_seo)
    assert spec["task_id"] == "seo-001"


def test_triage_main_no_tasks(project_paths, monkeypatch, capsys):
    monkeypatch.setattr(triage, "scan_security_targets", lambda: [])
    monkeypatch.setattr(triage, "audit_seo_targets", lambda: [])
    triage.main()
    assert "No se encontraron tareas" in capsys.readouterr().out
    checkpoint = read_json(project_paths.checkpoint)
    assert "triage" in checkpoint["completed_steps"]


def test_triage_main_already_completed(project_paths, capsys):
    triage.save_checkpoint(
        {
            "run_id": "run-1",
            "completed_steps": ["triage"],
            "pending_steps": [],
            "active_task_id": None,
            "retry_count": 0,
        }
    )
    triage.main()
    assert "Paso ya completado" in capsys.readouterr().out


# ============================================================
# Patch Worker
# ============================================================
def test_patch_worker_load_task_spec_security_and_seo(project_paths):
    assert patch_worker.load_task_spec() == {}
    project_paths.task_spec.write_text(
        json.dumps({"task_id": "cve-001"}), encoding="utf-8"
    )
    assert patch_worker.load_task_spec()["task_id"] == "cve-001"
    project_paths.task_spec.unlink()
    project_paths.task_spec_seo.write_text(
        json.dumps({"task_id": "seo-001"}), encoding="utf-8"
    )
    assert patch_worker.load_task_spec()["task_id"] == "seo-001"


def test_apply_patch_with_tirion():
    result = patch_worker.apply_patch_with_tirion(
        {"run_id": "run-1", "task_id": "cve-001"}
    )
    assert result["status"] == "patched"
    assert result["supervised_by"] == "omega"
    assert result["recipe"] == "52"


def test_patch_worker_main_no_spec(project_paths, capsys):
    patch_worker.main()
    assert "No se encontró task_spec" in capsys.readouterr().out


def test_patch_worker_main_security(project_paths):
    project_paths.task_spec.write_text(
        json.dumps({"run_id": "run-1", "task_id": "cve-001"}), encoding="utf-8"
    )
    patch_worker.main()
    result = read_json(project_paths.patch_result)
    assert result["task_id"] == "cve-001"
    checkpoint = read_json(project_paths.checkpoint)
    assert "patch_worker" in checkpoint["completed_steps"]


def test_patch_worker_main_seo(project_paths):
    project_paths.task_spec_seo.write_text(
        json.dumps(
            {"run_id": "run-1", "task_id": "seo-001", "type": "seo_fix"}
        ),
        encoding="utf-8",
    )
    patch_worker.main()
    result = read_json(project_paths.patch_result_seo)
    assert result["task_id"] == "seo-001"


def test_patch_worker_main_already_completed(project_paths, capsys):
    patch_worker.save_checkpoint(
        {"run_id": "run-1", "completed_steps": ["patch_worker"]}
    )
    patch_worker.main()
    assert "Paso ya completado" in capsys.readouterr().out


# ============================================================
# Verifier
# ============================================================
def test_verifier_load_patch_result(project_paths):
    assert verifier.load_patch_result() == {}
    project_paths.patch_result.write_text(
        json.dumps({"task_id": "cve-001"}), encoding="utf-8"
    )
    assert verifier.load_patch_result()["task_id"] == "cve-001"


def test_query_sonarqube_mcp():
    gate = verifier.query_sonarqube_mcp({"run_id": "run-1", "task_id": "cve-001"})
    assert gate["quality_gate"] == "PASSED"
    assert gate["new_vulnerabilities"] == 0
    assert gate["new_bugs"] == 0


def test_verifier_main_no_patch(project_paths, capsys):
    verifier.main()
    assert "No se encontró patch_result" in capsys.readouterr().out


def test_verifier_main_security(project_paths):
    project_paths.patch_result.write_text(
        json.dumps({"run_id": "run-1", "task_id": "cve-001"}), encoding="utf-8"
    )
    verifier.main()
    gate = read_json(project_paths.gate_result)
    assert gate["task_id"] == "cve-001"
    checkpoint = read_json(project_paths.checkpoint)
    assert "verifier" in checkpoint["completed_steps"]


def test_verifier_main_seo(project_paths):
    project_paths.patch_result_seo.write_text(
        json.dumps({"run_id": "run-1", "task_id": "seo-001"}), encoding="utf-8"
    )
    verifier.main()
    gate = read_json(project_paths.gate_result_seo)
    assert gate["task_id"] == "seo-001"


def test_verifier_main_already_completed(project_paths, capsys):
    verifier.save_checkpoint(
        {"run_id": "run-1", "completed_steps": ["verifier"]}
    )
    verifier.main()
    assert "Paso ya completado" in capsys.readouterr().out


# ============================================================
# Reporter
# ============================================================
def test_reporter_read_log(project_paths):
    assert reporter.read_log() == ""
    project_paths.log.write_text("contenido de log", encoding="utf-8")
    assert reporter.read_log() == "contenido de log"


def test_reporter_estado_agente():
    checkpoint = {"completed_steps": ["triage"]}
    assert "Completado" in reporter._estado_agente("triage", checkpoint)
    assert "Pendiente" in reporter._estado_agente("reporter", checkpoint)


def test_generate_morning_report():
    checkpoint = {
        "run_id": "run-001",
        "completed_steps": ["triage", "patch_worker", "verifier"],
        "pending_steps": ["reporter"],
        "active_task_id": "cve-001",
        "retry_count": 0,
    }
    report = reporter.generate_morning_report(checkpoint, "log de prueba")
    assert "run-001" in report
    assert "Completado" in report
    assert "log de prueba" in report


def test_reporter_main(project_paths):
    project_paths.checkpoint.write_text(
        json.dumps(
            {
                "run_id": "run-001",
                "completed_steps": ["triage"],
                "pending_steps": ["reporter"],
            }
        ),
        encoding="utf-8",
    )
    project_paths.log.write_text("log de prueba", encoding="utf-8")
    reporter.main()
    reports = list(project_paths.runs_dir.glob("morning-report-*.md"))
    assert len(reports) == 1
    assert "run-001" in reports[0].read_text(encoding="utf-8")
