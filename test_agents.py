"""
Pruebas unitarias básicas para los agentes de NightShift-SecOps Guard.
Ejecutar: pytest test_agents.py -v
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
    """Verifica que los 6 agentes existan en la carpeta agents/."""
    agents_dir = Path("agents")
    expected_agents = [
        "triage_security.py",
        "patch_worker_security.py",
        "quality_gate_security.py",
        "triage_seo.py",
        "patch_seo.py",
        "morning_brief.py",
    ]

    for agent_file in expected_agents:
        agent_path = agents_dir / agent_file
        assert agent_path.exists(), f"Agente faltante: {agent_file}"


def test_orchestrator_exists():
    """Verifica que el orquestador exista."""
    assert Path("orchestrator.py").exists(), "orchestrator.py no existe"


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


if __name__ == "__main__":
    test_checkpoint_structure()
    test_agents_exist()
    test_orchestrator_exists()
    test_requirements_exist()
    test_env_example_exists()
    test_gitignore_ignores_secrets()
    print("✅ Todas las pruebas básicas pasaron.")
