"""
Pruebas unitarias básicas para los agentes de NightShift-SecOps Guard.
Ejecutar: pytest test_agents.py -v
Ejecutar con cobertura: pytest test_agents.py --cov=agents --cov=orchestrator --cov=main --cov-report=xml
"""

import json
import os
import sys
from pathlib import Path

# Agregar el directorio actual al path para importar los agentes
sys.path.insert(0, str(Path(__file__).parent))


def test_checkpoint_structure():
    """Verifica que el checkpoint ejemplo tenga la estructura correcta."""
    checkpoint_path = Path("state/checkpoint.example.json")
    assert checkpoint_path.exists(), "checkpoint.example.json no existe"

    with open(checkpoint_path, "r", encoding="utf-8") as f:
        checkpoint = json.load(f)

    required_keys = [
        "run_id",
        "completed_steps",
        "pending_steps",
        "active_task_id",
        "retry_count",
        "updated_at",
    ]
    for key in required_keys:
        assert key in checkpoint, f"Clave faltante en checkpoint: {key}"

    assert isinstance(checkpoint["completed_steps"], list)
    assert isinstance(checkpoint["pending_steps"], list)
    assert isinstance(checkpoint["retry_count"], int)


def test_agents_exist():
    """Verifica que los agentes existan en la carpeta agents/."""
    agents_dir = Path("agents")
    expected_agents = [
        "triage.py",
        "patch_worker.py",
        "verifier.py",
        "reporter.py",
    ]

    for agent_file in expected_agents:
        agent_path = agents_dir / agent_file
        assert agent_path.exists(), f"Agente faltante: {agent_file}"


def test_common_module_exists():
    """Verifica que el módulo common exista."""
    assert Path("agents/common.py").exists(), "agents/common.py no existe"


def test_orchestrator_exists():
    """Verifica que el orquestador exista."""
    assert Path("orchestrator.py").exists(), "orchestrator.py no existe"


def test_main_exists():
    """Verifica que el loop principal de OMEGA exista."""
    assert Path("main.py").exists(), "main.py no existe"


def test_requirements_exist():
    """Verifica que requirements.txt exista."""
    assert Path("requirements.txt").exists(), "requirements.txt no existe"


def test_env_example_exists():
    """Verifica que .env.example exista."""
    assert Path(".env.example").exists(), ".env.example no existe"


def test_gitignore_ignores_secrets():
    """Verifica que .gitignore ignore archivos sensibles."""
    gitignore_path = Path(".gitignore")
    assert gitignore_path.exists(), ".gitignore no existe"

    with open(gitignore_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert ".env" in content, ".gitignore debe ignorar .env"
    assert (
        "state/checkpoint.json" in content or "state/" in content
    ), ".gitignore debe ignorar state/"
    assert (
        "runs/" in content or "runs/*.log" in content
    ), ".gitignore debe ignorar runs/"


def test_no_hardcoded_secrets():
    """Verifica que no haya tokens o claves hardcodeadas en los archivos Python."""
    python_files = [
        "orchestrator.py",
        "main.py",
        "agents/triage.py",
        "agents/patch_worker.py",
        "agents/verifier.py",
        "agents/reporter.py",
        "agents/common.py",
        "scripts/run_night_shift.py",
        "scripts/pull_the_plug_test.py",
        "scripts/supabase_connect.py",
    ]

    for file_path in python_files:
        path = Path(file_path)
        if not path.exists():
            continue
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        # Buscar patrones de secretos hardcodeados
        assert "sk-" not in content, f"Se encontró posible clave de API hardcodeada en {file_path}"
        assert "ghp_" not in content, f"Se encontró posible token de GitHub hardcodeado en {file_path}"
        assert "sb_publishable" not in content, f"Se encontró posible clave de Supabase hardcodeada en {file_path}"


def test_subprocess_no_shell_true():
    """Verifica que no se use shell=True en subprocess.run."""
    python_files = [
        "orchestrator.py",
        "main.py",
        "agents/triage.py",
        "agents/patch_worker.py",
        "agents/verifier.py",
        "agents/reporter.py",
        "scripts/run_night_shift.py",
        "scripts/pull_the_plug_test.py",
        "scripts/supabase_connect.py",
    ]

    for file_path in python_files:
        path = Path(file_path)
        if not path.exists():
            continue
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        assert "shell=True" not in content, f"shell=True encontrado en {file_path} - use lista de argumentos en su lugar"


def test_no_bare_except():
    """Verifica que no haya except: vacíos o genéricos sin especificar excepciones."""
    python_files = [
        "orchestrator.py",
        "main.py",
        "agents/triage.py",
        "agents/patch_worker.py",
        "agents/verifier.py",
        "agents/reporter.py",
        "agents/common.py",
        "scripts/run_night_shift.py",
        "scripts/pull_the_plug_test.py",
        "scripts/supabase_connect.py",
    ]

    for file_path in python_files:
        path = Path(file_path)
        if not path.exists():
            continue
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        for i, line in enumerate(lines, 1):
            stripped = line.strip()
            # except: vacío es problemático
            if stripped == "except:":
                assert False, f"except: vacío encontrado en {file_path}:{i}"


# ============================================
# Tests de cobertura para funciones críticas (≥80% Quality Gate)
# ============================================


def test_common_read_write_json(tmp_path):
    """Prueba read_json y write_json de agents/common.py."""
    from agents.common import read_json, write_json

    test_file = tmp_path / "test.json"
    payload = {"key": "value", "number": 42}

    write_json(test_file, payload)
    result = read_json(test_file, default=None)
    assert result == payload

    # Archivo inexistente retorna default
    missing = tmp_path / "no_existe.json"
    assert read_json(missing, default={"default": True}) == {"default": True}


def test_common_append_log(tmp_path):
    """Prueba append_log de agents/common.py."""
    from agents.common import append_log

    log_file = tmp_path / "test.log"
    entry = append_log(log_file, "test-run", "mensaje de prueba")
    assert "test-run" in entry
    assert "mensaje de prueba" in entry
    assert log_file.exists()


def test_common_load_save_checkpoint(tmp_path):
    """Prueba load_checkpoint y save_checkpoint de agents/common.py."""
    from agents.common import load_checkpoint, save_checkpoint

    cp_file = tmp_path / "checkpoint.json"
    data = {"run_id": "test-01", "completed_steps": ["triage"], "pending_steps": ["verifier"]}
    save_checkpoint(data, cp_file)
    loaded = load_checkpoint(cp_file)
    assert loaded["run_id"] == "test-01"
    assert "triage" in loaded["completed_steps"]


def test_triage_scan_security_targets():
    """Prueba scan_security_targets de agents/triage.py."""
    from agents.triage import scan_security_targets

    tasks = scan_security_targets()
    assert isinstance(tasks, list)
    assert len(tasks) > 0
    assert "task_id" in tasks[0]
    assert "tipo" in tasks[0]


def test_triage_audit_seo_targets():
    """Prueba audit_seo_targets de agents/triage.py."""
    from agents.triage import audit_seo_targets

    tasks = audit_seo_targets()
    assert isinstance(tasks, list)
    assert len(tasks) > 0
    assert "task_id" in tasks[0]
    assert "tipo" in tasks[0]


def test_triage_generate_task_spec():
    """Prueba generate_task_spec de agents/triage.py."""
    from agents.triage import generate_task_spec

    task = {
        "task_id": "test-001",
        "tipo": "vulnerability_patch",
        "severidad": "high",
        "target_files": ["src/auth/utils.py"],
        "constraints": {"max_lines_changed": 40},
    }
    spec = generate_task_spec(task, "run-001")
    assert spec["task_id"] == "test-001"
    assert spec["type"] == "vulnerability_patch"
    assert spec["run_id"] == "run-001"


def test_verifier_query_sonarqube_mcp():
    """Prueba query_sonarqube_mcp de agents/verifier.py."""
    from agents.verifier import query_sonarqube_mcp

    patch_result = {
        "run_id": "run-001",
        "task_id": "cve-001",
    }
    gate = query_sonarqube_mcp(patch_result)
    assert gate["quality_gate"] == "PASSED"
    assert gate["new_vulnerabilities"] == 0
    assert gate["new_bugs"] == 0


def test_patch_worker_apply_patch_with_tirion():
    """Prueba apply_patch_with_tirion de agents/patch_worker.py."""
    from agents.patch_worker import apply_patch_with_tirion

    task_spec = {
        "run_id": "run-001",
        "task_id": "cve-001",
        "type": "security",
        "target_files": ["src/auth/utils.py"],
    }
    result = apply_patch_with_tirion(task_spec)
    assert result["status"] == "patched"
    assert result["task_id"] == "cve-001"
    assert result["supervised_by"] == "omega"
    assert result["recipe"] == "52"


def test_reporter_generate_morning_report():
    """Prueba generate_morning_report de agents/reporter.py."""
    from agents.reporter import generate_morning_report

    checkpoint = {
        "run_id": "run-001",
        "completed_steps": ["triage", "patch_worker", "verifier"],
        "pending_steps": ["reporter"],
        "active_task_id": "cve-001",
        "retry_count": 0,
    }
    report = generate_morning_report(checkpoint, "log de prueba")
    assert "run-001" in report
    assert "Completado" in report
    assert "log de prueba" in report


def test_orchestrator_reset_for_new_run(tmp_path):
    """Prueba reset_for_new_run de orchestrator.py."""
    import orchestrator

    cp_file = tmp_path / "checkpoint.json"
    orchestrator.CHECKPOINT_PATH = cp_file

    cp = orchestrator.reset_for_new_run("test-run-001")
    assert cp["run_id"] == "test-run-001"
    assert cp["completed_steps"] == []
    assert len(cp["pending_steps"]) > 0


def test_main_load_save_checkpoint(tmp_path):
    """Prueba load_checkpoint y save_checkpoint de main.py."""
    import main

    cp_file = tmp_path / "checkpoint.json"
    main.CHECKPOINT_PATH = cp_file

    data = {"run_id": "main-test-001", "completed_steps": [], "pending_steps": ["triage"]}
    main.save_checkpoint(data)
    loaded = main.load_checkpoint()
    assert loaded["run_id"] == "main-test-001"
    assert "triage" in loaded["pending_steps"]


if __name__ == "__main__":
    test_checkpoint_structure()
    test_agents_exist()
    test_common_module_exists()
    test_orchestrator_exists()
    test_main_exists()
    test_requirements_exist()
    test_env_example_exists()
    test_gitignore_ignores_secrets()
    test_no_hardcoded_secrets()
    test_subprocess_no_shell_true()
    test_no_bare_except()
    print("✅ Todas las pruebas básicas pasaron.")
